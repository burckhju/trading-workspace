"""Real migrated database, synthetic provider results, passive UI vs rule APIs."""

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
from tests.integration.backend.test_realized_gross_report_postgres import DECLARATION, _client
from tests.integration.backend.test_trade_capture_safety import BASE
from tests.integration.backend.test_usd_chf_currency_references import _migrate, _product_payload

from app.core.config.settings import SparceroSettings
from app.features.market_data.persistence.models import (
    SparceroObservationModel,
    SparceroPollSlotModel,
)
from app.features.market_data.service.sparcero_refresh import run_due_sparcero_refresh
from app.providers.sparcero.client import TradePrice

ISIN = "DE000ZZZZZZ5"
SECOND = "DE000ZZZZZY8"
NOW = datetime(2026, 12, 21, 10, tzinfo=UTC)
OBSERVED = NOW - timedelta(minutes=30)
OLD = NOW - timedelta(days=3)


@pytest.fixture
def reference_database() -> Iterator[str]:
    yield from guarded_database.__wrapped__()


def test_two_slots_reference_only_and_new_isin(reference_database, monkeypatch):
    _migrate(reference_database, "head")
    transport = AsyncMock(side_effect=AssertionError("No live HTTP allowed"))
    sync = Mock(side_effect=AssertionError("No live HTTP allowed"))
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", transport)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", sync)
    monkeypatch.setattr(SparceroSettings, "configured", property(lambda _self: True))

    async def exercise():
        async with _client(reference_database) as (client, database):

            common = await _product_payload(client)

            async def create_position(isin):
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
                return result["trade"]["id"]

            trade = await create_position(ISIN)
            first = TradePrice(ISIN, "XSTU", "EUR", Decimal("0.51"), OBSERVED, NOW, "LAST_TRADE")
            old = TradePrice(SECOND, "XSTU", "EUR", Decimal("0.58"), OLD, NOW, "PREVIOUS_CLOSE")
            provider = Mock(
                latest=AsyncMock(side_effect=[[first], []]), history=AsyncMock(return_value=[old])
            )
            await run_due_sparcero_refresh(database, provider, NOW)
            await run_due_sparcero_refresh(database, provider, NOW + timedelta(minutes=1))
            provider.latest.assert_awaited_once_with([ISIN])
            provider.history.assert_not_awaited()
            second_trade = await create_position(SECOND)
            afternoon = NOW + timedelta(hours=8)
            await run_due_sparcero_refresh(database, provider, afternoon)
            await run_due_sparcero_refresh(database, provider, afternoon + timedelta(minutes=1))
            assert provider.latest.await_count == 2
            assert provider.latest.await_args.args[0] == sorted([ISIN, SECOND])
            provider.history.assert_awaited_once_with(SECOND, "XSTU", afternoon)
            async with database.session_context() as session:
                rows = (await session.scalars(select(SparceroObservationModel))).all()
                assert len(rows) == 2
                slots = (await session.scalars(select(SparceroPollSlotModel))).all()
                assert len(slots) == 2
            status = (await client.get("/api/v1/market-data/sparcero/status")).json()
            assert status["configured"] is True and status["requested"] == 2
            assert status["recent_observed"] == 0 and status["historical_observed"] == 1
            for tid, amount, kind, at in [
                (trade, "5.1", "LAST_TRADE", OBSERVED),
                (second_trade, "5.8", "PREVIOUS_CLOSE", OLD),
            ]:
                url = f"/api/v1/position-monitoring/trades/{tid}/product-valuation"
                normal = await client.get(url)
                assert normal.status_code == 200 and normal.json()["selected_source"] != "SPARCERO"
                shown = await client.get(url, headers={"X-Display-Reference": "true"})
                assert shown.status_code == 200, shown.text
                v = shown.json()
                assert v["selected_source"] == "SPARCERO" and v["status"] == "INDICATIVE"
                assert v["reference_price_type"] == kind and Decimal(
                    v["analysis_market_value"]
                ) == Decimal(amount)
                assert v["quote_observed_at"] == at.isoformat().replace("+00:00", "Z")
                assert v["quote_listing_id"] is None and v["bid"] is None and v["ask"] is None
                assert not any(
                    v[k] for k in ("execution_usable", "monitoring_usable", "valuation_usable")
                )
                history = await client.get(
                    f"{BASE}/trades/{tid}/price-history", headers={"X-Display-Reference": "true"}
                )
                assert history.status_code == 200, history.text
                series = history.json()["series"]
                assert (
                    len(series) == 1
                    and series[0]["provider"] == "SPARCERO"
                    and series[0]["warrant_listing_id"] is None
                )
                assert series[0]["price_kind"] == kind
            overview = (await client.get("/api/v1/operational-workspace/positions")).json()
            assert all(p["quote_source"] == "SPARCERO" for p in overview["positions"])
            preview = await client.get("/api/v1/operational-workspace/telegram-status-preview")
            assert preview.status_code == 200 and "Mit Bewertungswert: 2/2" in preview.text
            assert "Stop UND Ziel vollständig geprüft: 0/2" in preview.text
            assert "kein Telegram-Versand" in preview.text
            assert preview.text.count("Tagesänderung nicht belegbar") == 2

    asyncio.run(exercise())
    transport.assert_not_awaited()
    sync.assert_not_called()
