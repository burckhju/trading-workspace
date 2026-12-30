"""Enforce the included allowance independently of purchased extra credits."""

import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock, Mock

import pytest
from tests.unit.backend.features.market_data.test_held_stocks import ACCOUNT, NOW, runtime
from tests.unit.backend.providers.shared.fakes import ManualClock

from app.features.market_data.domain.enums import MarketDataCapability, MarketDataProvider
from app.features.market_data.service.errors import (
    MarketDataBudgetExhaustedError,
    MarketDataRateLimitError,
)
from app.features.market_data.service.held_stocks import HeldStockDiscovery
from app.providers.shared.budget import DailyCallBudget

CAPABILITY = MarketDataCapability.INSTRUMENT_SEARCH


@pytest.mark.asyncio
@pytest.mark.parametrize("balance", [1, "50000", 10_000_000])
async def test_extra_credits_do_not_change_either_side_of_included_boundary(monkeypatch, balance):
    container, _, _, _, _, row, _ = runtime(monkeypatch)
    guard = HeldStockDiscovery(lambda: 0)
    provider = container.eodhd
    provider.client.get_json.side_effect = [
        {**ACCOUNT, "extraLimit": balance, "apiRequests": count} for count in (98985, 98986, 11)
    ]
    assert (await guard.lookup(container, isin=row.isin, mic="XFRA")).identity
    assert await guard.import_issue(container) == "EODHD_INCLUDED_QUOTA_LOW"
    result = await guard.lookup(container, isin=row.isin, mic="XFRA")
    assert result.reason == "EODHD_INCLUDED_QUOTA_LOW"
    assert provider.call_budget.effective_budget == 99000
    assert await provider.call_budget.usage() == 98986
    assert provider.client.get_json.await_count == 3
    provider.adapter.stock_catalog.discover_with_search.assert_awaited_once()


@pytest.mark.asyncio
async def test_partial_account_cannot_reuse_previous_approval_or_hide_rate_limit(monkeypatch):
    container, _, _, _, _, row, _ = runtime(monkeypatch)
    provider = container.eodhd
    clock = Mock(return_value=100)
    guard = HeldStockDiscovery(clock)
    provider.client.get_json.side_effect = [
        {**ACCOUNT, "extraLimit": 100},
        {**ACCOUNT, "extraLimit": None},
        MarketDataRateLimitError("429", retry_after=timedelta(seconds=900)),
        {**ACCOUNT, "extraLimit": 100},
    ]
    assert await guard.import_issue(container) is None
    result = await guard.lookup(container, isin=row.isin, mic="XFRA")
    assert result.reason == "EODHD_QUOTA_EXTRA_INVALID"
    provider.adapter.stock_catalog.discover_with_search.assert_not_awaited()
    clock.return_value = 400
    with pytest.raises(MarketDataRateLimitError):
        await guard.import_issue(container)
    clock.return_value = 1299
    assert await guard.import_issue(container) == "EODHD_HELD_DISCOVERY_COOLDOWN"
    assert provider.client.get_json.await_count == 3
    clock.return_value = 1300
    assert await guard.import_issue(container) is None


@pytest.mark.asyncio
async def test_provider_ceiling_covers_usage_during_account_read_and_never_rises(monkeypatch):
    container, _, _, _, _, row, _ = runtime(monkeypatch)
    provider = container.eodhd
    budget = DailyCallBudget(200_000, 0, ManualClock(NOW), MarketDataProvider.EODHD)
    provider.call_budget = budget
    container.settings.market_data.eodhd.daily_call_safety_reserve = 2000

    async def concurrent_usage(*args, **kwargs):
        await budget.consume(3, capability=CAPABILITY)
        return {**ACCOUNT, "extraLimit": 9, "apiRequests": 97986}

    provider.client.get_json.side_effect = concurrent_usage
    guard = HeldStockDiscovery(lambda: 0)
    denied = await guard.lookup(container, isin=row.isin, mic="XFRA")
    assert denied.reason == "EODHD_INCLUDED_QUOTA_LOW"
    assert await budget.usage() == 97989
    assert budget.effective_budget == 98000
    provider.adapter.stock_catalog.discover_with_search.assert_not_awaited()
    provider.client.get_json.side_effect = None
    provider.client.get_json.return_value = {**ACCOUNT, "dailyRateLimit": 300_000}
    assert await guard.import_issue(container) == "EODHD_INCLUDED_QUOTA_LOW"
    assert budget.effective_budget == 98000


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "reason"),
    [
        ("midnight", "EODHD_QUOTA_DAY_STALE"),
        ("wait", "EODHD_QUOTA_CHECK_EXPIRED"),
        ("withdrawal", "HELD_STOCK_DISCOVERY_DISABLED"),
    ],
)
async def test_debit_after_wait_rechecks_job_scope_and_resets_it(monkeypatch, case, reason):
    container, _, _, _, _, row, _ = runtime(monkeypatch)
    provider = container.eodhd
    provider.client.get_json.return_value = {**ACCOUNT, "extraLimit": 3}
    budget = provider.call_budget
    clock = ManualClock(NOW)
    budget.clock = clock
    guard = HeldStockDiscovery(clock.monotonic)
    attempted = AsyncMock()

    async def attempt(**kwargs):
        await budget.consume(1, capability=CAPABILITY)
        if case == "withdrawal":
            container.settings.market_data.refresh.held_eodhd_enabled = False
        else:
            clock.advance(60 if case == "wait" else 86400)
        await budget.consume(1, capability=CAPABILITY)
        await attempted()

    provider.adapter.stock_catalog.discover_with_search.side_effect = attempt
    with pytest.raises(MarketDataBudgetExhaustedError, match=reason):
        await guard.lookup(container, isin=row.isin, mic="XFRA")
    attempted.assert_not_awaited()
    assert await budget.usage() == (0 if case == "midnight" else 56)
    # Other operations share the cap but do not inherit an expired held mandate.
    assert await budget.consume(1, capability=CAPABILITY) == (1 if case == "midnight" else 57)


@pytest.mark.asyncio
async def test_concurrent_debits_share_one_atomic_cap_until_utc_rollover():
    clock = ManualClock(NOW)
    budget = DailyCallBudget(200_000, 0, clock, MarketDataProvider.EODHD)
    await budget.synchronize_usage(98998, usage_day=NOW.date(), ceiling=99000)

    async def debit():
        return await budget.consume(1, capability=CAPABILITY)

    outcomes = await asyncio.gather(*(debit() for _ in range(10)), return_exceptions=True)
    assert sum(isinstance(x, MarketDataBudgetExhaustedError) for x in outcomes) == 8
    assert await budget.usage() == 99000
    assert budget.charged == 2
    clock.advance(86400)
    await budget.synchronize_usage(100000, usage_day=NOW.date(), ceiling=0)
    assert budget.effective_budget == 200_000
    assert await debit() == 1
