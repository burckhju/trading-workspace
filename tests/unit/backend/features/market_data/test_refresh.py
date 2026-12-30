import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from tests.unit.backend.providers.frankfurt_quotes.test_public import (
    public_settings,
    wire,
)
from tests.unit.backend.providers.frankfurt_quotes.test_schema import NOW
from tests.unit.backend.providers.vontobel_markets.test_adapter import _html, _identity

from app.core.config import Settings
from app.core.config.settings import MarketDataRefreshSettings, VontobelMarketsSettings
from app.core.di import ApplicationContainer
from app.features.market_data.service import refresh as module
from app.features.market_data.service.refresh import MarketDataRefreshRuntime
from app.features.market_data.service.refresh_catalog import (
    RefreshInstrument,
    read_catalog,
)
from app.features.market_data.service.types import WarrantQuoteRequest
from app.main import create_application
from app.providers.frankfurt_quotes.client import FrankfurtSnapshotClient
from app.providers.frankfurt_quotes.schema import FrankfurtSourceError
from app.providers.vontobel_markets.adapter import VontobelMarketsWarrantQuoteAdapter


def runtime(**settings):
    config = Settings(
        environment="test",
        market_data={"refresh": {"enabled": True, "warrants_interval_seconds": 300, **settings}},
    )
    result = MarketDataRefreshRuntime(ApplicationContainer.build(config), timer=lambda: 1000)
    result._pace = AsyncMock()
    result._pace_underlying = AsyncMock()
    return result


@asynccontextmanager
async def session_context(session):
    yield session


@pytest.mark.asyncio
async def test_catalog_schedule_rechecks_new_instruments_and_keeps_independent_intervals(
    monkeypatch,
):
    value = runtime(auto_configure=True)
    first = RefreshInstrument(uuid4(), "One", "DE000VH2LU21")
    second = RefreshInstrument(uuid4(), "Two", "DE000VV00123")
    stock = RefreshInstrument(uuid4(), "Stock", "US91324P1021", listing_id=uuid4())
    catalog = AsyncMock(return_value=([first], [stock]))
    monkeypatch.setattr(module, "read_catalog", catalog)
    value._warrant = AsyncMock(return_value={"reason": "quote"})
    value._underlying = AsyncMock(return_value={"reason": "eod"})
    value._configure_underlying = AsyncMock(return_value={"status": "BLOCKED"})
    await value.run_once()
    await value.run_once()
    value._warrant.assert_awaited_once_with(first)
    value._underlying.assert_awaited_once_with(stock)
    catalog.return_value = ([first, second], [stock])
    await value.run_once()
    assert value._warrant.await_count == 2
    value.timer = lambda: 1301
    await value.run_once()
    assert value._warrant.await_count == 4
    assert value._underlying.await_count == 1
    assert len(value.status()["jobs"]) == 4
    catalog.return_value = ([], [])
    await value.run_once()
    assert value.jobs == value._due == {}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("general", "gettex_override", "expect_gettex"),
    [
        (False, None, False),
        (True, None, True),
        (False, True, True),
        (True, False, False),
    ],
)
async def test_gettex_switch_only_changes_gettex_mapping_jobs(
    monkeypatch, general, gettex_override, expect_gettex
):
    value = runtime(auto_configure=general, auto_configure_gettex=gettex_override)
    warrant = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013", issuer="Vontobel")
    stock = RefreshInstrument(uuid4(), "Underlying", None, listing_id=uuid4())
    value.container = SimpleNamespace(
        database=object(),
        gettex=object(),
        frankfurt=SimpleNamespace(settings=public_settings()),
        vontobel=object(),
    )
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=([warrant], [stock])))
    pending = AsyncMock(return_value={warrant.id: warrant.isin})
    monkeypatch.setattr(module, "read_gettex_setup_requests", pending)
    value._run_lane = AsyncMock()

    await value.run_once()

    kinds = {key.split(":")[0] for key in value.jobs}
    assert "WARRANT_QUOTES" in kinds and "UNDERLYING_EOD" in kinds
    assert ("GETTEX_MAPPING" in kinds) == expect_gettex
    assert pending.await_count == int(expect_gettex)
    for kind in ("FRANKFURT_MAPPING", "VONTOBEL_MAPPING", "EODHD_MAPPING"):
        assert (kind in kinds) == general


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("enabled", "general", "override", "expected"),
    [
        (True, False, None, False),
        (True, False, True, True),
        (True, True, False, False),
        (False, False, True, False),
    ],
)
async def test_vontobel_switch_is_issuer_scoped_and_independent(
    monkeypatch, enabled, general, override, expected
):
    value = runtime(
        auto_configure=general,
        auto_configure_gettex=False,
        auto_configure_vontobel=override,
    )
    warrant = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013", issuer="Vontobel")
    other = RefreshInstrument(uuid4(), "Other", "DE000SYN0021", issuer="HSBC")
    stock = RefreshInstrument(uuid4(), "Underlying", None, listing_id=uuid4())
    value.container = SimpleNamespace(
        database=object(),
        gettex=object(),
        frankfurt=SimpleNamespace(settings=public_settings()),
        vontobel=object() if enabled else None,
    )
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=([warrant, other], [stock])))
    pending = AsyncMock()
    monkeypatch.setattr(module, "read_gettex_setup_requests", pending)
    value._run_lane = AsyncMock()

    await value.run_once()

    assert (f"VONTOBEL_MAPPING:{warrant.id}" in value.jobs) is expected
    assert f"VONTOBEL_MAPPING:{other.id}" not in value.jobs
    assert (f"FRANKFURT_MAPPING:{warrant.id}" in value.jobs) is general
    assert any(key.startswith("EODHD_MAPPING:") for key in value.jobs) is general
    pending.assert_not_awaited()


@pytest.mark.asyncio
async def test_disabled_gettex_skips_setup_and_preserves_the_request(monkeypatch):
    value = runtime(auto_configure=False, auto_configure_gettex=True)
    assert value.container.gettex is None
    warrant = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013")
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=([warrant], [])))
    pending = AsyncMock()
    monkeypatch.setattr(module, "read_gettex_setup_requests", pending)
    value._warrant = AsyncMock(return_value={"status": "MISSING"})
    await value.run_once()
    pending.assert_not_awaited()
    assert list(value.jobs) == [f"WARRANT_QUOTES:{warrant.id}"]


@pytest.mark.asyncio
async def test_gettex_staggered_publication_rechecks_once_after_the_file_cooldown():
    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013")
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    interval = value.settings.discovery_interval_seconds
    cooldown = value.container.settings.market_data.gettex_delayed.unavailable_retry_seconds
    clock = 1000
    value.timer = lambda: clock
    mismatch = {"status": "BLOCKED", "reason": "GETTEX_DISCOVERY_WINDOWS_DIFFER"}
    operation = AsyncMock(side_effect=[mismatch, mismatch, {"status": "AVAILABLE"}])

    await value._job(key, item, interval, operation)
    assert value.jobs[key]["status"] == "BLOCKED"
    assert value.jobs[key]["retry_after_seconds"] == cooldown
    clock += cooldown - 1
    await value._job(key, item, interval, operation)
    assert operation.await_count == 1
    clock += 1
    await value._job(key, item, interval, operation)
    assert operation.await_count == 2
    assert value._due[key] == clock + interval
    clock += cooldown
    await value._job(key, item, interval, operation)
    assert operation.await_count == 2
    clock += interval - cooldown
    await value._job(key, item, interval, operation)
    assert value.jobs[key]["status"] == "AVAILABLE"


@pytest.mark.asyncio
@pytest.mark.parametrize("recovered", [True, False])
async def test_gettex_held_bad_ask_rechecks_one_later_publication(monkeypatch, recovered):
    value = runtime(auto_configure_gettex=True)
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013", held=True)
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    clock = 1000
    value.timer = lambda: clock
    now = datetime(2026, 12, 28, 10, tzinfo=UTC)
    monkeypatch.setattr(module, "datetime", Mock(now=Mock(return_value=now)))
    blocked = {"status": "SKIPPED", "reason": "GETTEX_ROW_ASK_NOT_POSITIVE"}
    verified = {"status": "CONFIGURED", "reason": "GETTEX_DISCOVERY_VERIFIED"}
    discovery = AsyncMock(side_effect=[blocked, verified if recovered else blocked])
    monkeypatch.setattr(module, "discover_gettex_route", discovery)
    session = AsyncMock()
    value.container = SimpleNamespace(
        settings=value.container.settings,
        database=SimpleNamespace(session_context=lambda: session_context(session)),
    )
    targets = frozenset({item.isin, "DE000SYN0021"})

    async def operation():
        return await value._configure_gettex(item, targets)

    await value._job(key, item, 3600, operation)
    assert value.jobs[key]["status"] == "BLOCKED"
    assert value.jobs[key]["reason"] == blocked["reason"]
    assert value.jobs[key]["last_success_at"] is None
    assert value.jobs[key]["next_run_at"] == now + timedelta(minutes=15)
    clock += 899
    await value._job(key, item, 3600, operation)
    discovery.assert_awaited_once()
    session.execute.assert_not_awaited()
    clock += 1
    await value._job(key, item, 3600, operation)
    assert discovery.await_count == 2
    assert discovery.await_args.kwargs["discovery_isins"] == targets
    assert discovery.await_args.kwargs["expected_isin"] == item.isin
    assert value.jobs[key]["status"] == ("AVAILABLE" if recovered else "BLOCKED")
    assert session.commit.await_count == int(recovered)
    assert value._due[key] == clock + 3600


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("held", "when", "interval", "quotes", "expected"),
    [
        (False, "2026-12-28T10:00", 3600, 900, 3600),
        (True, "2026-12-28T10:00", 300, 300, 900),
        (True, "2026-12-28T10:00", 3600, 1800, 1800),
        (True, "2026-12-28T10:00", 7200, 900, 7200),
        (True, "2026-12-25T10:00", 3600, 900, 3600),
        (True, "2026-12-27T10:00", 3600, 900, 3600),
        (True, "2026-12-30T12:50", 3600, 900, 3600),
        (True, "2026-07-01T19:50", 3600, 900, 3600),
        (True, "2028-01-03T10:00", 3600, 900, 3600),
    ],
)
async def test_gettex_ask_retry_respects_budget_and_session(
    monkeypatch, held, when, interval, quotes, expected
):
    value = runtime(warrants_interval_seconds=quotes)
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013", held=held)
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    now = datetime.fromisoformat(when).replace(tzinfo=UTC)
    monkeypatch.setattr(module, "datetime", Mock(now=Mock(return_value=now)))
    blocked = {"status": "BLOCKED", "reason": "GETTEX_ROW_ASK_NOT_POSITIVE"}
    await value._job(key, item, interval, AsyncMock(return_value=blocked))
    assert value._due[key] == 1000 + expected
    assert value.jobs[key]["next_run_at"] == now + timedelta(seconds=expected)


@pytest.mark.asyncio
@pytest.mark.parametrize("still_held", [True, False])
async def test_gettex_ask_retry_restores_deadline_after_position_or_session_close(
    monkeypatch, still_held
):
    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013", held=True)
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    now = datetime(2026, 12, 28, 20, 40, tzinfo=UTC)
    wall = Mock(now=Mock(return_value=now))
    monkeypatch.setattr(module, "datetime", wall)
    blocked = {"status": "BLOCKED", "reason": "GETTEX_ROW_ASK_NOT_POSITIVE"}
    operation = AsyncMock(return_value=blocked)
    await value._job(key, item, 3600, operation)
    assert value._due[key] == 1900
    current = RefreshInstrument(item.id, item.name, item.isin, held=still_held)
    elapsed = 1200 if still_held else 900
    wall.now.return_value = now + timedelta(seconds=elapsed)
    value.timer = lambda: 1000 + elapsed
    await value._job(key, current, 3600, operation)
    operation.assert_awaited_once()
    assert value._due[key] == 4600
    assert value.jobs[key]["next_run_at"] == now + timedelta(hours=1)


@pytest.mark.asyncio
async def test_item_errors_are_isolated_and_disabled_scheduler_is_inert(monkeypatch):
    value = runtime()
    items = [
        RefreshInstrument(uuid4(), "One", None),
        RefreshInstrument(uuid4(), "Two", None),
    ]
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=(items, [])))
    value._warrant = AsyncMock(side_effect=[ValueError("ISIN_REQUIRED"), {"reason": "OK"}])
    await value.run_once()
    assert [job["status"] for job in value.jobs.values()] == ["ERROR", "AVAILABLE"]
    assert next(iter(value.jobs.values()))["reason"] == "ISIN_REQUIRED"
    value.settings.enabled = False
    await value.run_once()
    assert value._warrant.await_count == 2
    value.settings.enabled = True
    monkeypatch.setattr(module, "read_catalog", AsyncMock(side_effect=RuntimeError("secret URL")))
    await value.run_once()
    assert value.status()["last_error"] == "RuntimeError"
    assert value.running is False


@pytest.mark.asyncio
async def test_overlapping_cycles_and_cancellation_do_not_duplicate_or_hide_work(
    monkeypatch,
):
    value = runtime()
    catalog = AsyncMock(side_effect=asyncio.CancelledError)
    monkeypatch.setattr(module, "read_catalog", catalog)
    async with value._lock:
        await value.run_once()
    catalog.assert_not_awaited()
    with pytest.raises(asyncio.CancelledError):
        await value.run_once()
    assert value.running is False
    with pytest.raises(asyncio.CancelledError):
        await value._job("test", RefreshInstrument(uuid4(), "One", None), 300, catalog)
    assert value.jobs == {}


@pytest.mark.asyncio
async def test_job_keeps_last_success_metadata_but_does_not_relabel_failure():
    value = runtime()
    item = RefreshInstrument(uuid4(), "One", None)
    await value._job("x", item, 300, AsyncMock(return_value={"reason": "OK"}))
    previous = value.jobs["x"]["last_success_at"]
    value.timer = lambda: 1301
    await value._job("x", item, 300, AsyncMock(side_effect=RuntimeError("secret URL")))
    assert value.jobs["x"]["last_success_at"] == previous
    assert value.jobs["x"]["status"] == "ERROR"
    assert value.jobs["x"]["reason"] == "RuntimeError"
    assert value.jobs["x"]["next_run_at"] > value.jobs["x"]["checked_at"]


@pytest.mark.asyncio
async def test_vontobel_cache_keeps_retrieval_time_reassesses_age_and_checks_mapping_each_read():
    calls = []

    def respond(request):
        calls.append(request.url)
        return httpx.Response(200, text=_html())

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = VontobelMarketsWarrantQuoteAdapter(
            database=object(),
            settings=VontobelMarketsSettings(enabled=True),
            client=client,
            cache_seconds=300,
        )
        adapter._resolve_identity = AsyncMock(return_value=_identity())
        request = WarrantQuoteRequest(uuid4(), _identity().listing_id, uuid4(), datetime.now(UTC))
        first = await adapter.get_warrant_listing_quote(request)
        second = await adapter.get_warrant_listing_quote(request)
        assert len(calls) == 1
        assert adapter._resolve_identity.await_count == 2
        assert first.retrieved_at == second.retrieved_at
        assert second.data.observed_at == first.data.observed_at
        assert second.data.assessed_at >= first.data.assessed_at
        assert second.data.bid == Decimal("0.24")
        assert second.cache_status.value == "HIT"
        adapter._resolve_identity.side_effect = ValueError("disabled mapping")
        with pytest.raises(ValueError, match="disabled mapping"):
            await adapter.get_warrant_listing_quote(request)
        assert len(calls) == 1


@pytest.mark.asyncio
async def test_frankfurt_cache_preserves_retrieval_time_and_global_budget():
    import json

    timer = [1000.0]
    client = FrankfurtSnapshotClient(
        public_settings(), timer=lambda: timer[0], clock=lambda: NOW, cache_seconds=300
    )
    client._read = AsyncMock(return_value=json.dumps(wire()).encode())
    first = await client.load_public("DE000VH2LU21")
    timer[0] += 60
    second = await client.load_public("DE000VH2LU21")
    assert first[0] == second[0] and first[1] == second[1]
    assert second[2] is True
    client._read.assert_awaited_once()
    timer[0] += 301
    await client.load_public("DE000VH2LU21")
    assert client._read.await_count == 2
    with pytest.raises(FrankfurtSourceError, match="THROTTLED"):
        await client.load_public("DE000VV00123")
    assert client._read.await_count == 2


@pytest.mark.asyncio
async def test_local_held_eodhd_switch_only_schedules_held_underlyings(monkeypatch, tmp_path):
    marker = tmp_path / "held"
    value = runtime(held_eodhd_file=str(marker))
    stock = RefreshInstrument(uuid4(), "Stock", "FR0000121329", listing_id=uuid4(), held=True)
    other = RefreshInstrument(uuid4(), "Other", "US91324P1021", listing_id=uuid4())
    warrant = RefreshInstrument(uuid4(), "Warrant", "DE000VH2LU21", held=True)
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=([warrant], [other, stock])))
    value._underlying = AsyncMock(return_value={})
    value._warrant = AsyncMock(return_value={})
    discover = AsyncMock(return_value={"status": "BLOCKED"})
    monkeypatch.setattr(module, "discover_underlying", discover)
    await value.run_once()
    discover.assert_not_awaited()
    marker.write_bytes(b"held-stocks-v1\n")
    marker.chmod(0o644)
    await value.run_once()
    discover.assert_awaited_once_with(
        value.container, value.workspace_id, stock.listing_id, held_only=value._held_stocks
    )
    assert len(value.jobs) == 4
    settings = value.status()["settings"]
    assert settings["held_eodhd_enabled"] and "held_eodhd_file" not in settings
    assert not settings["auto_configure"] and not settings["gettex_setup_enabled"]
    marker.unlink()
    assert (await value._configure_underlying(stock))["reason"] == "HELD_STOCK_DISCOVERY_DISABLED"
    await value.run_once()
    assert len(value.jobs) == 3


@pytest.mark.asyncio
async def test_display_references_require_both_permissions_and_yield_to_primary(
    monkeypatch, tmp_path
):
    held = tmp_path / "held"
    references = tmp_path / "references"
    references.write_bytes(b"held-references-v1\n")
    references.chmod(0o644)
    value = runtime(held_eodhd_file=str(held), held_references_file=str(references))
    stock = RefreshInstrument(uuid4(), "Stock", "US00SYNTH011", listing_id=uuid4(), held=True)
    other = RefreshInstrument(uuid4(), "Other", "US91324P1021", listing_id=uuid4())
    monkeypatch.setattr(module, "read_catalog", AsyncMock(return_value=([], [stock, other])))
    value._underlying = AsyncMock(return_value={"status": "BLOCKED"})
    key = f"HELD_REFERENCE_EOD:{stock.id}:{stock.listing_id}"
    mapping = f"EODHD_MAPPING:{stock.id}:{stock.listing_id}"
    value._configure_underlying = AsyncMock(
        return_value={
            "status": "BLOCKED",
            "reason": "EODHD_ISIN_NOT_FOUND_ON_VENUE",
            "listing_mic": "XSTU",
            "listing_currency": "EUR",
        }
    )
    display = AsyncMock(
        return_value={"status": "MISSING", "reason": "EODHD_REFERENCE_CLOSE_MISSING"}
    )
    monkeypatch.setattr(module, "read_held_reference", display)
    await value.run_once()
    assert key not in value.jobs
    held.write_bytes(b"held-stocks-v1\n")
    held.chmod(0o644)
    await value.run_once()
    display.assert_awaited_once()
    assert value.jobs[key]["listing_mic"] == "XSTU"
    assert value.jobs[key]["lane"] == "UNDERLYINGS"
    assert value.status()["settings"]["held_references_enabled"]
    assert "held_references_file" not in value.status()["settings"]
    await value.run_once()
    display.assert_awaited_once()
    references.unlink()
    await value.run_once()
    assert key not in value.jobs
    references.write_bytes(b"held-references-v1\n")
    references.chmod(0o644)
    value._due.pop(mapping)
    value._configure_underlying.return_value = {"reason": "EODHD_MAPPING_ACTIVE"}
    await value.run_once()
    assert key not in value.jobs and value.jobs[mapping]["status"] == "AVAILABLE"
    display.assert_awaited_once()


def test_held_eodhd_marker_rejects_unexpected_files(tmp_path):
    marker = tmp_path / "held"
    settings = MarketDataRefreshSettings(held_eodhd_file=str(marker))
    marker.write_bytes(b"invalid")
    assert not settings.held_eodhd_enabled
    marker.write_bytes(b"held-stocks-v1\n")
    marker.chmod(0o666)
    assert not settings.held_eodhd_enabled
    marker.chmod(0o644)
    link = tmp_path / "link"
    link.symlink_to(marker)
    assert not MarketDataRefreshSettings(held_eodhd_file=str(link)).held_eodhd_enabled
    link.unlink()
    link.hardlink_to(marker)
    assert not settings.held_eodhd_enabled


@pytest.mark.asyncio
async def test_no_secret_or_provider_enabling_from_scheduler_settings():
    assert MarketDataRefreshSettings().auto_configure is False
    assert MarketDataRefreshSettings().warrants_interval_seconds == 900
    assert MarketDataRefreshSettings(warrants_interval_seconds=300).warrants_interval_seconds == 300
    with pytest.raises(ValidationError):
        MarketDataRefreshSettings(warrants_interval_seconds=0)
    value = runtime()
    assert value.container.eodhd is value.container.vontobel is value.container.frankfurt is None
    blocked = await value._underlying(RefreshInstrument(uuid4(), "Stock", None))
    assert blocked == {"status": "BLOCKED", "reason": "EODHD_DISABLED"}
    app = create_application(Settings(environment="test"))
    client = TestClient(app)
    assert client.get("/api/v1/market-data/refresh/status").json()["enabled"] is False
    assert client.post("/api/v1/market-data/refresh/run").status_code == 409
    app.state.market_data_refresh.settings.enabled = True
    assert client.post("/api/v1/market-data/refresh/run").status_code == 202
    assert app.state.market_data_refresh.wake.is_set()


@pytest.mark.asyncio
async def test_catalog_preserves_unlisted_underlyings_and_scopes_all_reads():
    workspace = uuid4()
    warrant = SimpleNamespace(id=uuid4(), display_name="Warrant", isin="DE000VH2LU21")
    stock = SimpleNamespace(id=uuid4(), name="Stock", isin=None)
    session = SimpleNamespace(
        scalars=AsyncMock(return_value=[]),
        execute=AsyncMock(
            side_effect=[
                Mock(
                    all=Mock(return_value=[(warrant, SimpleNamespace(legal_name="Vontobel"), True)])
                ),
                Mock(all=Mock(return_value=[(stock, None, False)])),
            ]
        ),
    )
    database = SimpleNamespace(session_context=Mock(side_effect=lambda: session_context(session)))
    warrants, stocks = await read_catalog(database, workspace)
    database.session_context.assert_called_once()
    assert warrants[0].id == warrant.id and stocks[0].listing_id is None
    assert warrants[0].held is True and stocks[0].held is False
    for call in session.execute.call_args_list:
        statement = call.args[0]
        assert workspace in statement.compile().params.values()
        assert "lifecycle_status" in str(statement)


@pytest.mark.asyncio
async def test_request_spacing_uses_provider_budget(monkeypatch):
    value = runtime()
    sleeper = AsyncMock()
    monkeypatch.setattr(module.asyncio, "sleep", sleeper)
    # Exercise the real method with a deterministic monotonic clock.
    await MarketDataRefreshRuntime._pace(value)
    await MarketDataRefreshRuntime._pace(value)
    assert sleeper.await_args.args[0] == 15


@pytest.mark.asyncio
async def test_underlying_import_uses_incremental_range_and_preserves_eod_kind():
    from app.features.market_data.domain.enums import MappingStatus, MarketDataProvider

    value = runtime()
    mapping = SimpleNamespace(
        id=uuid4(),
        status=MappingStatus.ACTIVE,
        validated_at=NOW,
        validation_message="Validated by administrative review",
        workspace_id=value.workspace_id,
        listing_id=uuid4(),
        provider_symbol="UNH",
        provider_exchange_code="US",
    )
    last_day = datetime.now(UTC).date() - timedelta(days=2)
    session = SimpleNamespace(scalar=AsyncMock(side_effect=[mapping, last_day]))
    service = SimpleNamespace(
        import_daily_prices=AsyncMock(
            return_value=SimpleNamespace(
                processed=8, provider=MarketDataProvider.EODHD, retrieved_at=NOW
            )
        )
    )
    value.container = SimpleNamespace(
        eodhd=object(),
        database=SimpleNamespace(session_context=lambda: session_context(session)),
        daily_price_import_service=lambda: session_context(service),
    )
    item = RefreshInstrument(uuid4(), "Stock", "US91324P1021", listing_id=mapping.listing_id)
    result = await value._underlying(item)
    request = service.import_daily_prices.await_args.args[0]
    assert request.mapping_id == mapping.id and request.listing_id == item.listing_id
    assert request.start_date == last_day - timedelta(days=7)
    assert request.end_date == datetime.now(UTC).date() - timedelta(days=1)
    assert result["price_type"] == "EOD" and result["execution_usable"] is False
    mapping.status = MappingStatus.DISABLED
    session.scalar.side_effect = [mapping, last_day]
    result = await value._underlying(item)
    assert result["reason"] == "VALIDATED_EODHD_MAPPING_REQUIRED"
    service.import_daily_prices.assert_awaited_once()
    assert (await value._underlying(RefreshInstrument(uuid4(), "Stock", None)))[
        "status"
    ] == "BLOCKED"


@pytest.mark.asyncio
async def test_background_scheduler_releases_leader_lock_on_shutdown():
    from app.features.market_data.service.refresh_runner import run_refresh_forever

    called = asyncio.Event()

    async def run(*, wait_for_completion):
        assert wait_for_completion is False
        called.set()

    connection = SimpleNamespace(
        scalar=AsyncMock(return_value=True), execute=AsyncMock(), commit=AsyncMock()
    )
    value = SimpleNamespace(
        workspace_id=uuid4(),
        leader=False,
        container=SimpleNamespace(
            database=SimpleNamespace(
                engine=SimpleNamespace(connect=lambda: session_context(connection))
            )
        ),
        run_once=run,
        stop=AsyncMock(),
        wake=asyncio.Event(),
        last_error=None,
    )
    task = asyncio.create_task(run_refresh_forever(value))
    await asyncio.wait_for(called.wait(), timeout=1)
    assert value.leader is True
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert value.leader is False
    assert "pg_advisory_unlock" in str(connection.execute.call_args.args[0])


@pytest.mark.asyncio
async def test_background_replica_does_not_run_without_leader_lock():
    from app.features.market_data.service.refresh_runner import run_refresh_forever

    checked = asyncio.Event()

    async def acquire(*args):
        checked.set()
        return False

    connection = SimpleNamespace(scalar=AsyncMock(side_effect=acquire), commit=AsyncMock())
    value = SimpleNamespace(
        workspace_id=uuid4(),
        leader=False,
        container=SimpleNamespace(
            database=SimpleNamespace(
                engine=SimpleNamespace(connect=lambda: session_context(connection))
            )
        ),
        run_once=AsyncMock(),
        wake=asyncio.Event(),
        last_error=None,
    )
    task = asyncio.create_task(run_refresh_forever(value))
    await asyncio.wait_for(checked.wait(), timeout=1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    value.run_once.assert_not_awaited()


@pytest.mark.asyncio
async def test_scheduler_observes_frankfurt_cooldown_after_response_and_failure(
    monkeypatch,
):
    value = runtime()
    value.container = SimpleNamespace(
        frankfurt=SimpleNamespace(
            settings=SimpleNamespace(refresh_interval_seconds=15),
            snapshots=SimpleNamespace(request_delay_seconds=lambda: 59.0),
        )
    )
    sleeper = AsyncMock()
    monkeypatch.setattr(module.asyncio, "sleep", sleeper)
    await MarketDataRefreshRuntime._pace(value)
    sleeper.assert_awaited_once_with(59.0)


@pytest.mark.asyncio
async def test_open_positions_are_first_and_entire_queue_is_visible_before_network(
    monkeypatch,
):
    value = runtime()
    catalog_only = RefreshInstrument(uuid4(), "Catalog", "DE000HM4EB12")
    held = RefreshInstrument(uuid4(), "Held", "DE000VH2LU21", held=True)
    stock = RefreshInstrument(uuid4(), "Held stock", None, held=True)
    monkeypatch.setattr(
        module, "read_catalog", AsyncMock(return_value=([catalog_only, held], [stock]))
    )
    started, release = asyncio.Event(), asyncio.Event()
    order = []

    async def quote(item):
        order.append(item.name)
        if item.held:
            started.set()
            await release.wait()
        return {"reason": "OK"}

    async def daily(item):
        order.append(item.name)
        await release.wait()
        return {"status": "BLOCKED", "reason": "EODHD_DISABLED"}

    value._warrant = quote
    value._underlying = daily
    task = asyncio.create_task(value.run_once())
    try:
        await asyncio.wait_for(started.wait(), timeout=1)
        status = value.status()
        assert status["pending_jobs"] == 3
        assert status["current_job"] == f"WARRANT_QUOTES:{held.id}"
        assert [j["name"] for j in status["jobs"]] == ["Held", "Held stock", "Catalog"]
        assert all(j["checked_at"] is None and j["next_run_at"] is None for j in status["jobs"])
    finally:
        release.set()
        await task
    assert order == ["Held", "Held stock", "Catalog"]
    assert value.status()["pending_jobs"] == 0 and value.current_job is None


@pytest.mark.asyncio
async def test_discovery_reports_safe_frankfurt_reason_instead_of_opaque_exception():
    value = runtime()
    await value._job(
        "mapping",
        RefreshInstrument(uuid4(), "Invalid identifier", "DE000PK72H6"),
        3600,
        AsyncMock(side_effect=FrankfurtSourceError("FRANKFURT_ISIN_INVALID")),
    )
    assert value.jobs["mapping"]["reason"] == "FRANKFURT_ISIN_INVALID"
    assert value.jobs["mapping"]["status"] == "ERROR"
    assert value.current_job is None


@pytest.mark.asyncio
async def test_local_gettex_pause_keeps_remaining_deadline_without_another_hour():
    from app.features.market_data.domain.enums import MarketDataProvider
    from app.features.market_data.service.errors import MarketDataRateLimitError

    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013")
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    wait = MarketDataRateLimitError(
        "GETTEX_DELAYED_REQUEST_THROTTLED",
        provider=MarketDataProvider.GETTEX_DELAYED,
        retry_after=timedelta(seconds=45),
    )
    wait.cause_reason = "GETTEX_DELAYED_ACCESS_FORBIDDEN"
    await value._job(key, item, 3600, AsyncMock(side_effect=wait))
    job = value.jobs[key]
    assert job["status"] == "DEFERRED"
    assert job["reason"] == "GETTEX_DELAYED_REQUEST_THROTTLED"
    assert job["cause_reason"] == "GETTEX_DELAYED_ACCESS_FORBIDDEN"
    assert job["next_run_at"] - job["checked_at"] == timedelta(seconds=45)
    assert job["diagnostics"]["checks"][0]["consecutive_failures"] == 0


@pytest.mark.asyncio
async def test_gettex_discovery_rate_limit_waits_without_claiming_no_match():
    from app.features.market_data.domain.enums import MarketDataProvider
    from app.features.market_data.service.errors import MarketDataRateLimitError

    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013")
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    operation = AsyncMock(
        side_effect=MarketDataRateLimitError(
            "GETTEX_DELAYED_RATE_LIMITED",
            provider=MarketDataProvider.GETTEX_DELAYED,
            retry_after=timedelta(seconds=7150),
        )
    )
    await value._job(key, item, 3600, operation)
    await value._job(key, item, 3600, operation)
    operation.assert_awaited_once()
    assert value.jobs[key]["status"] == "DEFERRED"
    assert value.jobs[key]["reason"] == "GETTEX_DISCOVERY_RATE_LIMITED"
    assert value.jobs[key]["retry_after_seconds"] == 7150
    assert (value.jobs[key]["next_run_at"] - value.jobs[key]["checked_at"]).total_seconds() == 7150


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason",
    ["GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE", "GETTEX_DISCOVERY_LAST_SESSION_NO_MATCH"],
)
async def test_gettex_closed_day_discovery_stays_pending_with_bounded_retry(monkeypatch, reason):
    value = runtime()
    item = RefreshInstrument(uuid4(), "Synthetic", "DE000SYN0013")
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    isins = frozenset({item.isin})
    discovery = AsyncMock(return_value={"status": "DEFERRED", "reason": reason})
    monkeypatch.setattr(module, "discover_gettex_route", discovery)
    # The pending request must not be deleted or acknowledged as a mapping.
    value.container = SimpleNamespace(database=None, settings=value.container.settings)

    async def operation():
        return await value._configure_gettex(item, isins)

    await value._job(key, item, 300, operation)
    await value._job(key, item, 300, operation)
    discovery.assert_awaited_once()
    assert value.jobs[key]["status"] == "DEFERRED"
    assert value.jobs[key]["reason"] == reason
    assert value.jobs[key]["retry_after_seconds"] == 3600
    assert value._due[key] == 4600
