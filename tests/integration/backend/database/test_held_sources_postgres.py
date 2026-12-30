"""One real mapping, a missing EOD session, withdrawal and a process restart."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from sqlalchemy import text
from tests.integration.backend.database.test_product_document_reparse_postgres import (
    UNDERLYING_ISIN,
    WORKSPACE,
    _client,
    _migrate,
    _state,
    engine_for,
    open_position,
    saved,
)
from tests.unit.backend.providers.eodhd.test_adapter import make_adapter
from tests.unit.backend.providers.eodhd.test_stock_catalog import stock

from app.core.config import Settings
from app.core.di import ApplicationContainer
from app.features.market_data.service.refresh import MarketDataRefreshRuntime
from app.features.market_data.service.refresh_catalog import read_catalog
from app.providers.eodhd.persistence import SqlAlchemyListingCurrencyReader, SqlAlchemyMappingReader
from app.providers.shared.budget import DailyCallBudget
from app.tools.audit_held_sources import snapshot

quote_database = saved.quote_database
forbid_outbound_http = saved.forbid_outbound_http


@pytest.mark.parametrize(
    ("extra", "mode"),
    [(0, "direct"), (10000, "direct"), (10000, "identifiers"), (10000, "display")],
)
def test_withdrawal_stops_import_without_erasing_proof(
    quote_database, tmp_path, monkeypatch, extra, mode
):
    _migrate(quote_database, "head")
    marker = tmp_path / "held"
    marker.write_bytes(b"held-stocks-v1\n")
    marker.chmod(0o644)
    references = tmp_path / "references"
    workspace = UUID(WORKSPACE)

    async def exercise():
        engine = engine_for(quote_database)
        try:
            async with _client(quote_database) as (client, database):
                await open_position(client)
                now = datetime.now(UTC)
                # Keep the transport in the real import interval on every CI date.
                # A separate fixed calendar fixture checks the 2026 holiday boundary.
                days = []
                day = now.date()
                while len(days) < 20:
                    day -= timedelta(days=1)
                    if day.weekday() < 5:
                        days.insert(0, day)
                adapter, transport, _ = make_adapter()
                adapter._clock.now = now
                adapter._budget = DailyCallBudget(
                    100000, 1, adapter._clock, adapter._budget.provider
                )
                adapter.stock_catalog._budget = adapter._budget
                adapter._mappings = SqlAlchemyMappingReader(database)
                adapter._currencies = SqlAlchemyListingCurrencyReader(database)
                monkeypatch.setattr(type(adapter._rate_limiter), "acquire", AsyncMock())
                payloads = {
                    "/user/": {
                        "apiRequests": 20,
                        "dailyRateLimit": 100000,
                        "extraLimit": extra,
                        "apiRequestsDate": now.date().isoformat(),
                    },
                    "/exchanges-list/": [{"Code": "XETRA", "OperatingMIC": "XETR"}],
                    "/exchange-symbol-list/XETRA": [
                        stock(Code="SYN", Exchange="XETRA", Currency="EUR", Isin=UNDERLYING_ISIN)
                    ],
                    "/eod/SYN.XETRA": [
                        {
                            "date": day.isoformat(),
                            "open": "1",
                            "low": "1",
                            "high": "3",
                            "close": "2",
                        }
                        for day in days
                        if day != days[-3]
                    ],
                }
                if mode != "direct":
                    payloads["/exchange-symbol-list/XETRA"][0]["Isin"] = None
                    payloads[f"/search/{UNDERLYING_ISIN}"] = []
                    payloads["/id-mapping"] = {
                        "meta": {"total": 1, "limit": 1000, "offset": 0},
                        "links": {"next": None},
                        "data": [
                            {
                                "symbol": "SYN.US" if mode == "display" else "SYN.XETRA",
                                "isin": UNDERLYING_ISIN,
                            }
                        ],
                    }
                if mode == "display":
                    payloads["/exchanges-list/"].append(
                        {"Code": "US", "OperatingMIC": "XNAS, XNYS"}
                    )
                    payloads["/exchange-symbol-list/NASDAQ"] = [
                        stock(Code="SYN", Isin=UNDERLYING_ISIN)
                    ]
                    payloads["/exchange-symbol-list/NYSE"] = []
                    payloads["/eod/SYN.US"] = payloads["/eod/SYN.XETRA"][-1:]
                transport.get_json = AsyncMock(side_effect=lambda path, **_: payloads[path])
                config = Settings(
                    environment="test",
                    market_data={
                        "refresh": {
                            "enabled": True,
                            "workspace_id": workspace,
                            "held_eodhd_file": str(marker),
                            "held_references_file": str(references),
                        }
                    },
                )
                container = replace(
                    ApplicationContainer.build(config),
                    database=database,
                    eodhd=SimpleNamespace(
                        adapter=adapter,
                        call_budget=adapter._budget,
                        rate_limiter=adapter._rate_limiter,
                        client=transport,
                    ),
                )
                _, stocks = await read_catalog(database, workspace)
                item = next(s for s in stocks if s.isin == UNDERLYING_ISIN)
                assert item.held
                runner = MarketDataRefreshRuntime(container)
                runner._pace_underlying = AsyncMock()
                setup = await runner._configure_underlying(item)
                if mode == "display":
                    assert setup["reason"] == "EODHD_ISIN_NOT_FOUND_ON_VENUE"
                    assert setup["id_mapping_reason"] == "EODHD_ID_MAPPING_OTHER_VENUES_ONLY"
                    runner.jobs[f"EODHD_MAPPING:{item.id}:{item.listing_id}"] = setup
                    before = await _state(engine)
                    calls = transport.get_json.await_count
                    denied = await runner._stock_reference(item)
                    assert denied["reason"] == "EODHD_REFERENCE_DISABLED"
                    assert transport.get_json.await_count == calls
                    references.write_bytes(b"held-references-v1\n")
                    references.chmod(0o644)
                    display = await runner._stock_reference(item)
                    assert display["reason"] == "EODHD_REFERENCE_CLOSE", display
                    assert display["listing_mic"] == "XETR"
                    assert display["listing_currency"] == "EUR"
                    close = display["stock_reference"]
                    assert close["mic"] == "XNAS" and close["currency"] == "USD"
                    assert close["isin"] == UNDERLYING_ISIN and close["close"] == "2"
                    assert not close["execution_usable"]
                    primary = await runner._underlying(item)
                    assert primary["reason"] == "VALIDATED_EODHD_MAPPING_REQUIRED"
                    assert await _state(engine) == before
                    async with database.session_context() as session:
                        report = await snapshot(session, workspace, datetime.now(UTC))
                    assert report["stock_counts"]["mapping_active"] == 0
                    references.unlink()
                    calls = transport.get_json.await_count
                    denied = await runner._stock_reference(item)
                    assert denied["reason"] == "EODHD_REFERENCE_DISABLED"
                    assert transport.get_json.await_count == calls
                    return
                assert setup["reason"] == "EODHD_MAPPING_ACTIVE", setup
                if mode == "identifiers":
                    assert setup["id_mapping_reason"] == "EODHD_ID_MAPPING_VERIFIED"
                adapter._clock.now = datetime.now(UTC)
                result = await runner._underlying(item)
                assert result["processed"] == 19 and not result["execution_usable"]
                checks = sum(c.args[0] == "/user/" for c in transport.get_json.await_args_list)
                assert checks == (2 if extra else 1)
                assert await adapter._budget.usage() == (25 if mode == "identifiers" else 23)
                assert adapter._budget.effective_budget == 99000
                async with database.session_context() as session:
                    report = await snapshot(session, workspace, datetime.now(UTC))
                    assert await session.scalar(text("SHOW transaction_read_only")) == "on"
                assert report["stock_count"] == 1
                assert report["stocks"][0]["held_only"] is True
                assert report["stocks"][0]["stored_days"] == 19
                assert report["stock_counts"]["mapping_active"] == 1
                assert report["stock_counts"]["isin_verified"] == 1
                assert report["products"][0]["reference_mic"] is None
                assert report["products"][0]["unit"] is None
                assert report["products"][0]["product_currency"] is None
                assert report["document_groups"][0]["products"] == 1
                assert report["document_groups"][0]["unit_status"] == "MISSING"
                assert report["provider_calls"] == 0
                before = await _state(engine)
                calls = transport.get_json.await_count
                restarted = MarketDataRefreshRuntime(container)
                key = f"UNDERLYING_EOD:{item.id}:{item.listing_id}"
                await restarted._job(key, item, 3600, lambda: restarted._underlying(item))
                pending = restarted.jobs[key]
                assert pending["reason"] == "EODHD_HELD_IMPORT_RECENT", pending
                assert pending["status"] == "DEFERRED"
                assert 0 < pending["retry_after_seconds"] <= 3600
                assert pending["next_run_at"] - pending["checked_at"] == timedelta(
                    seconds=pending["retry_after_seconds"]
                )
                assert transport.get_json.await_count == calls
                marker.unlink()
                for run in (runner, MarketDataRefreshRuntime(container)):
                    assert (await run._underlying(item))[
                        "reason"
                    ] == "HELD_STOCK_DISCOVERY_DISABLED"
                assert transport.get_json.await_count == calls
                assert await _state(engine) == before
                marker.write_bytes(b"held-stocks-v1\n")
                marker.chmod(0o644)
                assert (await runner._underlying(replace(item, isin="US00SYNTH029")))["reason"] == (
                    "EODHD_HELD_STOCK_IDENTITY_CONFLICT"
                )
                assert transport.get_json.await_count == calls

                class Later(datetime):
                    @classmethod
                    def now(cls, tz=None):
                        return datetime.now(tz) + timedelta(hours=2)

                monkeypatch.setattr("app.features.market_data.service.refresh.datetime", Later)
                runner._pace_underlying.side_effect = marker.unlink
                assert (await runner._underlying(item))["reason"] == "HELD_STOCK_DISCOVERY_DISABLED"
                assert transport.get_json.await_count == calls
                marker.write_bytes(b"held-stocks-v1\n")
                marker.chmod(0o644)

                async def revoke_during_pacing():
                    async with engine.begin() as conn:
                        await conn.execute(
                            text(
                                "UPDATE provider_instrument_mappings SET status='DISABLED', "
                                "version=version+1 WHERE workspace_id=:ws AND listing_id=:listing"
                            ),
                            {"ws": workspace, "listing": item.listing_id},
                        )

                runner._pace_underlying.side_effect = revoke_during_pacing
                assert (await runner._underlying(item))["reason"] == "HELD_STOCK_IDENTITY_REQUIRED"
                assert transport.get_json.await_count == calls + (1 if extra else 0)
                if extra:
                    assert transport.get_json.await_args.args[0] == "/user/"
                assert await adapter._budget.usage() == (25 if mode == "identifiers" else 23)
        finally:
            await engine.dispose()

    asyncio.run(exercise())
