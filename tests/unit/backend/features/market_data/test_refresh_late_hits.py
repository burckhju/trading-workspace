"""Only accelerate a missed route or stale quota proof on specific fresh evidence."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data.test_held_stocks import ACCOUNT
from tests.unit.backend.features.market_data.test_held_stocks import runtime as account_runtime
from tests.unit.backend.features.market_data.test_refresh import runtime, session_context

from app.features.market_data.service import refresh as module
from app.features.market_data.service.held_stocks import HeldStockDiscovery
from app.features.market_data.service.refresh_catalog import RefreshInstrument
from app.providers.eodhd.included_quota import included_quota
from app.providers.vontobel_markets.configure import VontobelSetupBlocked

NOW = datetime(2026, 12, 28, 10, tzinfo=UTC)


@pytest.mark.parametrize("balance", [False, None, " 0", "0.", "0.001", "0,0", -1, Decimal("NaN")])
def test_unconfirmed_zero_never_unlocks_search(balance):
    payload = {**ACCOUNT, "extraLimit": balance}
    assert included_quota(payload, NOW.date()) == "EODHD_QUOTA_EXTRA_INVALID"


@pytest.mark.asyncio
@pytest.mark.parametrize("balance", [Decimal("0.00"), "0.000", "0", 0])
async def test_exact_counters_share_negative_result_and_recover_after_expiry(monkeypatch, balance):
    container, _, _, _, _, row, _ = account_runtime(monkeypatch)
    clock = Mock(return_value=0)
    guard = HeldStockDiscovery(clock)
    provider = container.eodhd
    provider.client.get_json.side_effect = [
        {**ACCOUNT, "extraLimit": "private text", "api_key": "secret"},
        {**ACCOUNT, "extraLimit": balance, "apiRequests": Decimal("55.0")},
    ]
    for elapsed in (0, 299):
        clock.return_value = elapsed
        result = await guard.lookup(container, isin=row.isin, mic="XFRA")
        assert result.reason == "EODHD_QUOTA_EXTRA_INVALID"
        assert "private" not in repr(vars(guard)) and "secret" not in repr(vars(guard))
    provider.client.get_json.assert_awaited_once()
    provider.adapter.stock_catalog.discover_with_search.assert_not_awaited()
    clock.return_value = 300
    assert (await guard.lookup(container, isin=row.isin, mic="XFRA")).identity
    assert await provider.call_budget.usage() == 55
    assert provider.client.get_json.await_count == 2


@pytest.mark.asyncio
async def test_midnight_during_account_read_never_spends_yesterdays_budget(monkeypatch):
    container, _, _, _, _, row, _ = account_runtime(monkeypatch)
    provider = container.eodhd
    clock = Mock(return_value=NOW)
    provider.call_budget.clock.utcnow = clock

    async def rollover(*args, **kwargs):
        clock.return_value = NOW + timedelta(days=1)
        return ACCOUNT

    provider.client.get_json.side_effect = rollover
    guard = HeldStockDiscovery(lambda: 0)
    result = await guard.lookup(container, isin=row.isin, mic="XFRA")
    assert result.reason == "EODHD_QUOTA_DAY_STALE"
    provider.adapter.stock_catalog.discover_with_search.assert_not_awaited()
    provider.client.get_json.side_effect = None
    provider.client.get_json.return_value = {**ACCOUNT, "apiRequestsDate": "2026-12-29"}
    assert (await guard.lookup(container, isin=row.isin, mic="XFRA")).identity
    assert provider.client.get_json.await_count == 2


@pytest.mark.asyncio
async def test_stale_account_day_gets_one_earlier_recheck():
    value = runtime()
    stock = RefreshInstrument(uuid4(), "Stock", "XX000SYN0011", listing_id=uuid4(), held=True)
    key = f"EODHD_MAPPING:{stock.id}:{stock.listing_id}"
    lookup = AsyncMock(return_value={"status": "BLOCKED", "reason": "EODHD_QUOTA_DAY_STALE"})
    await value._job(key, stock, 3600, lookup)
    value.timer = lambda: 1299
    await value._job(key, stock, 3600, lookup)
    lookup.assert_awaited_once()
    value.timer = lambda: 1300
    await value._job(key, stock, 3600, lookup)
    assert lookup.await_count == 2
    assert value._due[key] == 4900


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "case", ["hit", "miss", "pause", "closed", "changed", "weekend", "holiday", "slower", "error"]
)
async def test_only_a_new_held_gettex_hit_reopens_normal_discovery(monkeypatch, case):
    value = runtime(auto_configure_gettex=True)
    item = RefreshInstrument(uuid4(), "Call", "DE000SYN0013", held=case != "closed")
    key = f"GETTEX_MAPPING:{item.id}:{item.isin}"
    now = Mock(return_value=NOW)
    monkeypatch.setattr(module, "datetime", Mock(now=now))
    hint = Mock(return_value=case != "miss")
    value.container = SimpleNamespace(
        settings=value.container.settings,
        gettex=SimpleNamespace(has_pending_hit=hint),
    )
    interval = 7200 if case == "slower" else 3600
    first = {"status": "BLOCKED", "reason": "GETTEX_DISCOVERY_NO_MATCH"}
    if case == "pause":
        first["retry_after_seconds"] = 1800
    if case == "error":
        first["status"] = "ERROR"
    probe = AsyncMock(side_effect=[first, {"status": "AVAILABLE", "reason": "VERIFIED"}])
    await value._job(key, item, interval, probe)
    if case == "changed":
        value.jobs[key]["isin"] = "DE000SYN0021"
    now.return_value = NOW + timedelta(minutes=16)
    if case in {"holiday", "weekend"}:
        now.return_value = NOW + timedelta(days=4 if case == "holiday" else 5)
    value.timer = lambda: 1899
    await value._job(key, item, interval, probe)
    probe.assert_awaited_once()
    hint.assert_not_called()
    value.timer = lambda: 1900
    await value._job(key, item, interval, probe)
    await value._job(key, item, interval, probe)
    if case == "hit":
        assert probe.await_count == 2
        assert value.jobs[key]["status"] == "AVAILABLE"
        assert value._due[key] == 5500
        hint.assert_called_once_with(
            value.workspace_id, item.isin, checked_at=NOW, as_of=now.return_value
        )
    else:
        probe.assert_awaited_once()
        assert value._due[key] == 1000 + interval


@pytest.mark.asyncio
@pytest.mark.parametrize("local", [True, False])
async def test_vontobel_local_setup_block_is_not_a_transport_failure(monkeypatch, local):
    value = runtime()
    item = RefreshInstrument(uuid4(), "Call", "DE000SYN0013", held=True)
    value.container = SimpleNamespace(
        vontobel=object(),
        database=SimpleNamespace(session_context=lambda: session_context(AsyncMock())),
    )
    value._pace_other = AsyncMock()
    error = VontobelSetupBlocked("VONTOBEL_ACTIVE_LISTING_REQUIRED") if local else TimeoutError()
    monkeypatch.setattr(module, "configure_vontobel", AsyncMock(side_effect=error))
    key = f"VONTOBEL_MAPPING:{item.id}"
    await value._job(key, item, 3600, lambda: value._configure_vontobel(item))
    assert value.jobs[key]["status"] == ("BLOCKED" if local else "ERROR")
    expected = "VONTOBEL_ACTIVE_LISTING_REQUIRED" if local else "TimeoutError"
    assert value.jobs[key]["reason"] == expected
