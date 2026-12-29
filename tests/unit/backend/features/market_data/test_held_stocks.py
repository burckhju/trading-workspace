"""Held-only catalog discovery, quota isolation and fail-closed matching."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from tests.unit.backend.features.market_data.test_refresh_discovery import setup
from tests.unit.backend.providers.eodhd.test_stock_catalog import catalog, stock

from app.core.config.settings import EodhdSettings
from app.features.market.domain.enums import UnderlyingType
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.service.errors import MarketDataRateLimitError
from app.features.market_data.service.held_stocks import HeldStockDiscovery
from app.features.market_data.service.refresh_discovery import discover_underlying
from app.providers.shared.budget import DailyCallBudget

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
ACCOUNT = {
    "apiRequests": "55",
    "dailyRateLimit": 100_000,
    "extraLimit": 0,
    "apiRequestsDate": "2026-12-28",
}


def runtime(monkeypatch):
    container, session, adapter, admin, underlying, venue, workspace, _ = setup(monkeypatch)
    listing = next(session.scalar.side_effect)
    listing.is_primary = True
    underlying.id = listing.underlying_id
    underlying.type = UnderlyingType.STOCK
    venue.mic = "XFRA"
    session.scalar.side_effect = [listing, None, uuid4(), uuid4(), None]
    search = adapter.stock_catalog.discover_with_search
    proof = search.return_value.identity
    proof = replace(
        proof,
        mic="XFRA",
        item=replace(proof.item, provider_exchange_code="F"),
        endpoint="/exchange-symbol-list/F",
    )
    search.return_value = replace(search.return_value, identity=proof, provider_exchange_code="F")
    container.settings = SimpleNamespace(
        market_data=SimpleNamespace(
            refresh=SimpleNamespace(held_eodhd_enabled=True), eodhd=EodhdSettings()
        )
    )
    provider = container.eodhd
    provider.call_budget = DailyCallBudget(
        100_000, 1, SimpleNamespace(utcnow=lambda: NOW), MarketDataProvider.EODHD
    )
    provider.client = SimpleNamespace(get_json=AsyncMock(return_value=ACCOUNT))
    provider.rate_limiter = SimpleNamespace(acquire=AsyncMock())
    return container, session, admin, workspace, listing, underlying, venue


@pytest.mark.asyncio
async def test_exact_primary_on_held_stock_uses_existing_admin(monkeypatch):
    container, _, admin, workspace, listing, stock_row, _ = runtime(monkeypatch)
    guard = HeldStockDiscovery(lambda: 0)
    result = await discover_underlying(container, workspace, listing.id, held_only=guard)
    assert result["reason"] == "EODHD_MAPPING_ACTIVE"
    provider = container.eodhd
    assert await provider.call_budget.usage() == 55
    provider.adapter.stock_catalog.discover_with_search.assert_awaited_once_with(
        isin=stock_row.isin, currency="EUR", mic="XFRA", current_venue_only=True
    )
    assert admin.create_or_update.await_args.args[0].listing_id == listing.id
    admin.validate.assert_awaited_once()
    await guard.lookup(container, isin=stock_row.isin, mic="XFRA")
    provider.client.get_json.assert_awaited_once()
    provider.rate_limiter.acquire.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure",
    ["not_primary", "closed", "wrong_type", "venue", "currency", "isin", "disabled", "off"],
)
async def test_ineligible_held_stock_makes_no_request(monkeypatch, failure):
    container, session, admin, workspace, listing, stock_row, venue = runtime(monkeypatch)
    if failure == "not_primary":
        listing.is_primary = False
    if failure == "closed":
        session.scalar.side_effect = [listing, None, None]
    if failure == "wrong_type":
        stock_row.type = "INDEX"
    if failure == "venue":
        venue.mic = "MUND"
    if failure == "currency":
        listing.currency_code = "USD"
    if failure == "isin":
        stock_row.isin = "FR0000121320"
    if failure == "disabled":
        session.scalar.side_effect = [listing, SimpleNamespace(status="DISABLED")]
    if failure == "off":
        container.settings.market_data.refresh.held_eodhd_enabled = False
    result = await discover_underlying(
        container, workspace, listing.id, held_only=HeldStockDiscovery(lambda: 0)
    )
    assert result["status"] == "BLOCKED"
    container.eodhd.client.get_json.assert_not_awaited()
    container.eodhd.adapter.stock_catalog.discover_with_search.assert_not_awaited()
    admin.create_or_update.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("info", "reason"),
    [
        ({**ACCOUNT, "dailyRateLimit": 20}, "EODHD_QUOTA_PLAN_INSUFFICIENT"),
        ({**ACCOUNT, "dailyRateLimit": None}, "EODHD_QUOTA_LIMIT_INVALID"),
        ({**ACCOUNT, "apiRequestsDate": "2026-12-27"}, "EODHD_QUOTA_DAY_STALE"),
        ({**ACCOUNT, "apiRequestsDate": "2026-12-29"}, "EODHD_QUOTA_DAY_INVALID"),
        ({**ACCOUNT, "apiRequestsDate": None}, "EODHD_QUOTA_DAY_INVALID"),
        ({**ACCOUNT, "apiRequestsDate": "2026-02-31"}, "EODHD_QUOTA_DAY_INVALID"),
        ({**ACCOUNT, "extraLimit": 1}, "EODHD_QUOTA_EXTRA_PRESENT"),
        ({**ACCOUNT, "apiRequests": True}, "EODHD_QUOTA_USAGE_INVALID"),
        ({**ACCOUNT, "apiRequests": "9,999"}, "EODHD_QUOTA_USAGE_INVALID"),
        ({k: v for k, v in ACCOUNT.items() if k != "extraLimit"}, "EODHD_QUOTA_EXTRA_INVALID"),
        ({**ACCOUNT, "apiRequests": 98999}, "EODHD_INCLUDED_QUOTA_LOW"),
        (None, "EODHD_INCLUDED_QUOTA_UNCONFIRMED"),
    ],
)
async def test_no_catalog_calls_without_included_quota(monkeypatch, info, reason):
    container, _, admin, workspace, listing, _, _ = runtime(monkeypatch)
    container.eodhd.client.get_json.return_value = info
    result = await discover_underlying(
        container, workspace, listing.id, held_only=HeldStockDiscovery(lambda: 0)
    )
    assert result["status"] == "BLOCKED"
    assert result["reason"] == reason
    container.eodhd.adapter.stock_catalog.discover_with_search.assert_not_awaited()
    admin.create_or_update.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["closed_during_lookup", "wrong_mic", "other_venue"])
async def test_verify_again_before_mapping(monkeypatch, change):
    container, session, admin, workspace, listing, _, _ = runtime(monkeypatch)
    if change == "closed_during_lookup":
        session.scalar.side_effect = [listing, None, uuid4(), None]
    elif change == "wrong_mic":
        venue = container.eodhd.adapter.stock_catalog.discover_with_search
        proof = replace(venue.return_value.identity, mic="XETR")
        venue.return_value = replace(venue.return_value, identity=proof)
    else:
        venue = container.eodhd.adapter.stock_catalog.discover_with_search
        proof = venue.return_value.identity
        proof = replace(proof, item=replace(proof.item, provider_exchange_code="MU"))
        venue.return_value = replace(venue.return_value, identity=proof)
    result = await discover_underlying(
        container, workspace, listing.id, held_only=HeldStockDiscovery(lambda: 0)
    )
    assert result["status"] == "BLOCKED"
    admin.create_or_update.assert_not_awaited()


@pytest.mark.asyncio
async def test_switch_removed_during_account_check_stops_catalog_request(monkeypatch):
    container, _, _, _, _, row, _ = runtime(monkeypatch)

    async def disable(*args, **kwargs):
        container.settings.market_data.refresh.held_eodhd_enabled = False
        return ACCOUNT

    container.eodhd.client.get_json.side_effect = disable
    result = await HeldStockDiscovery(lambda: 0).lookup(container, isin=row.isin, mic="XFRA")
    assert result.reason == "HELD_STOCK_DISCOVERY_DISABLED"
    container.eodhd.adapter.stock_catalog.discover_with_search.assert_not_awaited()


@pytest.mark.asyncio
async def test_shared_rate_pause_and_recovery(monkeypatch):
    container, _, _, _, _, row, _ = runtime(monkeypatch)
    timer = Mock(return_value=0)
    guard = HeldStockDiscovery(timer)
    calls = container.eodhd.client.get_json
    calls.side_effect = [
        MarketDataRateLimitError("429", retry_after=timedelta(seconds=900)),
        ACCOUNT,
    ]
    with pytest.raises(MarketDataRateLimitError):
        await guard.lookup(container, isin=row.isin, mic="XFRA")
    timer.return_value = 899
    result = await guard.lookup(container, isin=row.isin, mic="XFRA")
    assert result.reason == "EODHD_HELD_DISCOVERY_COOLDOWN"
    assert calls.await_count == 1
    timer.return_value = 900
    assert (await guard.lookup(container, isin=row.isin, mic="XFRA")).identity
    assert calls.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("exchange", ["F", "PA"])
async def test_sparse_catalog_search_does_not_fetch_any_other_market(exchange):
    adapter, client, data = catalog(exchanges=[{"Code": "F", "OperatingMIC": "XFRA"}])
    data["/exchange-symbol-list/F"] = [stock(Exchange="F", Currency="EUR", Isin=None)]
    data["/search/FR0000121329"] = [
        {
            "Code": "EXAMPLE",
            "Exchange": exchange,
            "ISIN": "FR0000121329",
            "Currency": "EUR",
            "Type": "Common Stock",
        }
    ]
    result = await adapter.stock_catalog.discover_with_search(
        isin="FR0000121329", currency="EUR", mic="XFRA", current_venue_only=True
    )
    assert (result.identity is not None) == (exchange == "F")
    assert [call.args[0] for call in client.get_json.await_args_list] == [
        "/exchanges-list/",
        "/exchange-symbol-list/F",
        "/search/FR0000121329",
    ]
