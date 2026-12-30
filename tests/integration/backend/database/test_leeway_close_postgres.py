"""Synthetic Leeway provider, real migration, dynamic holdings and passive API."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from tests.integration.backend.learning.test_journal_write_postgres import (
    journal_database as guarded_database,
)
from tests.integration.backend.test_execution_currency_reuse_postgres import _post
from tests.integration.backend.test_realized_gross_report_postgres import (
    DECLARATION,
    _client,
)
from tests.integration.backend.test_trade_capture_safety import BASE
from tests.integration.backend.test_usd_chf_currency_references import (
    _migrate,
    _product_payload,
)

from app.core.config.settings import LeewayCloseSettings
from app.features.market_data.persistence.models import (
    LeewayClosePollModel,
    LeewayCloseReferenceModel,
)
from app.features.market_data.service.leeway_close import run_due_leeway_close
from app.providers.leeway.client import CloseReference, LeewayError

ISIN = "DE000ZZZZZZ5"
SECOND = "DE000ZZZZZY8"
CLOSE = datetime(2026, 12, 30, 13, tzinfo=UTC)
NOW = CLOSE + timedelta(minutes=20)


@pytest.fixture
def reference_database() -> Iterator[str]:
    yield from guarded_database.__wrapped__()


def test_daily_claim_free_first_passive_status_no_rule_or_pnl(reference_database, monkeypatch):
    _migrate(reference_database, "head")
    transport = AsyncMock(side_effect=AssertionError("No live HTTP allowed"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport)
    enabled = False
    monkeypatch.setattr(LeewayCloseSettings, "configured", property(lambda _self: enabled))

    async def exercise():
        nonlocal enabled
        async with _client(reference_database) as (client, database):
            common = await _product_payload(client)
            trade_ids = []
            for isin in (ISIN, SECOND):
                wager = await _post(client, "/api/v1/warrants", common | {"isin": isin})
                result = await _post(
                    client,
                    BASE + "/purchases/external",
                    {
                        "product_id": wager["id"],
                        "quantity": 10,
                        "price_per_unit": "0.20",
                        "executed_at": "2026-08-01T10:30:00Z",
                        "currency_confirmation": DECLARATION,
                        "request_id": str(uuid4()),
                    },
                )
                trade_ids.append(result["trade"]["id"])
            status_url = "/api/v1/market-data/leeway/close-status"
            assert (await client.get(status_url)).json()["configured"] is False
            ref = CloseReference(SECOND, "MUND", "EUR", Decimal("0.51"), CLOSE, NOW, True, False)
            provider = Mock(closing_reference=AsyncMock(side_effect=[ref, LeewayError("HTTP_403")]))
            kwargs = {"authorized": lambda: enabled, "clock": lambda: NOW}
            await run_due_leeway_close(database, provider, NOW, **kwargs)
            provider.closing_reference.assert_not_awaited()
            enabled = True
            assert (await client.get(status_url)).json()["reason"] == "WAITING_FOR_FIRST_CLOSE"

            await asyncio.gather(
                run_due_leeway_close(database, provider, NOW, **kwargs),
                run_due_leeway_close(database, provider, NOW, **kwargs),
            )
            assert provider.closing_reference.await_count == 2
            await run_due_leeway_close(database, provider, NOW + timedelta(minutes=1), **kwargs)
            assert provider.closing_reference.await_count == 2
            status = (await client.get(status_url)).json()
            assert status["configured"] is True
            assert status["requested"] == status["attempted"] == 2
            assert status["status"] == "HTTP_403"
            async with database.session_context() as session:
                assert len((await session.scalars(select(LeewayClosePollModel))).all()) == 1
                rows = (await session.scalars(select(LeewayCloseReferenceModel))).all()
                assert len(rows) == status["observed"] == 1
                assert rows[0].isin == SECOND and rows[0].observed_at == CLOSE
            assert status["references"][0]["price_kind"] == "LAST_PROVIDER_PRICE_REFERENCE_ONLY"
            for trade_id in trade_ids:
                normal = await client.get(
                    f"/api/v1/position-monitoring/trades/{trade_id}/product-valuation",
                    headers={"X-Display-Reference": "true"},
                )
                assert normal.status_code == 200 and normal.json()["selected_source"] != "LEEWAY"
            enabled = False
            assert (await client.get(status_url)).json()["references"] == []

    asyncio.run(exercise())
    transport.assert_not_awaited()
