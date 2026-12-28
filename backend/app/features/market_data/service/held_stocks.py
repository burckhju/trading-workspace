"""Opt-in matching of held equity underlyings on their existing primary listing."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.domain.enums import LifecycleStatus, UnderlyingType
from app.features.market.domain.errors import InvalidIsin
from app.features.market.domain.normalization import normalize_isin
from app.features.market.persistence.models import (
    CurrencyModel,
    ListingModel,
    TradingVenueModel,
    UnderlyingModel,
)
from app.features.market_data.domain.enums import MarketDataCapability
from app.features.market_data.service.errors import MarketDataError
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantModel
from app.features.trade_position.persistence.models import PositionModel, TradeModel
from app.providers.eodhd.dto import EodhdUserDto
from app.providers.eodhd.stock_catalog import StockCatalogDiscovery

if TYPE_CHECKING:
    from app.core.di import ApplicationContainer

_EXCHANGES = {"XETR": "XETRA", "XFRA": "F", "XSTU": "STU"}


async def held_stock_issue(
    session: AsyncSession,
    workspace_id: UUID,
    listing: ListingModel,
    stock: UnderlyingModel,
    mic: str,
) -> str | None:
    """Check current eligibility both before discovery and before persisting proof."""
    if not listing.is_primary or stock.type != UnderlyingType.STOCK:
        return "HELD_PRIMARY_STOCK_REQUIRED"
    if mic not in _EXCHANGES or listing.currency_code != "EUR":
        return "HELD_STOCK_VENUE_OR_CURRENCY_UNSUPPORTED"
    try:
        if not stock.isin or normalize_isin(stock.isin) != stock.isin:
            return "HELD_STOCK_ISIN_INVALID"
    except InvalidIsin:
        return "HELD_STOCK_ISIN_INVALID"

    # The database uniquely constrains the active primary listing. Do not select
    # a secondary listing, a self-referencing product or a closed position.
    product = await session.scalar(
        select(WarrantModel.id)
        .join(PositionModel, PositionModel.product_id == WarrantModel.id)
        .join(TradeModel, TradeModel.id == PositionModel.trade_id)
        .join(UnderlyingModel, UnderlyingModel.id == WarrantModel.underlying_id)
        .join(ListingModel, ListingModel.underlying_id == UnderlyingModel.id)
        .join(TradingVenueModel, TradingVenueModel.id == ListingModel.trading_venue_id)
        .join(CurrencyModel, CurrencyModel.code == ListingModel.currency_code)
        .where(
            TradeModel.workspace_id == workspace_id,
            TradeModel.cancelled_at.is_(None),
            TradeModel.product_id == WarrantModel.id,
            PositionModel.open_quantity > 0,
            PositionModel.closed_at.is_(None),
            WarrantModel.workspace_id == workspace_id,
            WarrantModel.lifecycle_status == WarrantLifecycle.ACTIVE,
            WarrantModel.isin != stock.isin,
            UnderlyingModel.id == stock.id,
            UnderlyingModel.workspace_id == workspace_id,
            UnderlyingModel.lifecycle_status == LifecycleStatus.ACTIVE,
            UnderlyingModel.type == UnderlyingType.STOCK,
            UnderlyingModel.isin == stock.isin,
            ListingModel.id == listing.id,
            ListingModel.workspace_id == workspace_id,
            ListingModel.lifecycle_status == LifecycleStatus.ACTIVE,
            ListingModel.is_primary.is_(True),
            TradingVenueModel.is_active.is_(True),
            TradingVenueModel.mic == mic,
            CurrencyModel.code == "EUR",
            CurrencyModel.is_active.is_(True),
        )
        .limit(1)
    )
    return None if product is not None else "HELD_STOCK_IDENTITY_REQUIRED"


class HeldStockDiscovery:
    """Share a short account check and failure pause across this scheduler's held stocks."""

    def __init__(self, timer: Callable[[], float]) -> None:
        self._timer = timer
        self._lock = asyncio.Lock()
        self._until = 0.0
        self._day: date | None = None
        self._ceiling = 0
        self._pause = 0.0

    async def lookup(
        self, container: ApplicationContainer, *, isin: str, mic: str
    ) -> StockCatalogDiscovery:
        async with self._lock:
            runtime = container.eodhd
            if runtime is None:
                return StockCatalogDiscovery("EODHD_DISABLED")
            if not container.settings.market_data.refresh.held_eodhd_enabled:
                return StockCatalogDiscovery("HELD_STOCK_DISCOVERY_DISABLED")
            if self._timer() < self._pause:
                return StockCatalogDiscovery("EODHD_HELD_DISCOVERY_COOLDOWN")
            try:
                issue = await self._budget_issue(container)
                if issue:
                    return StockCatalogDiscovery(issue)
                if not container.settings.market_data.refresh.held_eodhd_enabled:
                    return StockCatalogDiscovery("HELD_STOCK_DISCOVERY_DISABLED")
                result = await runtime.adapter.stock_catalog.discover_with_search(
                    isin=isin, currency="EUR", mic=mic, current_venue_only=True
                )
            except MarketDataError as exc:
                delay = exc.retry_after.total_seconds() if exc.retry_after else 0
                self._pause = self._timer() + max(300, delay)
                raise
            if result.identity is not None:
                proof = result.identity
                if (
                    proof.item.provider_exchange_code != _EXCHANGES.get(mic)
                    or proof.mic != mic
                    or proof.item.isin != isin
                    or proof.item.currency != "EUR"
                ):
                    return StockCatalogDiscovery("EODHD_HELD_STOCK_IDENTITY_CONFLICT")
            return result

    async def _budget_issue(self, container: ApplicationContainer) -> str | None:
        runtime = container.eodhd
        assert runtime is not None
        budget = runtime.call_budget
        today = budget.clock.utcnow().date()
        if self._day != today or self._timer() >= self._until:
            # EODHD /user is free. Never cache or log the response. Require the
            # actual extra balance, even though the generic DTO defaults it to 0.
            await runtime.rate_limiter.acquire()
            payload = await runtime.client.get_json(
                "/user/", capability=MarketDataCapability.INSTRUMENT_MAPPING_VALIDATION
            )
            self._day = today
            self._until = self._timer() + 300
            self._ceiling = 0
            keys = ("apiRequests", "dailyRateLimit", "extraLimit")
            if not isinstance(payload, dict) or not all(
                type(payload.get(k)) in (str, int) and str(payload[k]).isdigit() for k in keys
            ):
                return "EODHD_INCLUDED_QUOTA_UNCONFIRMED"
            try:
                user = EodhdUserDto.model_validate(payload)
            except ValidationError:
                return "EODHD_INCLUDED_QUOTA_UNCONFIRMED"
            if (
                user.apiRequestsDate != today
                or user.dailyRateLimit < 100_000
                or user.extraLimit != 0
            ):
                return "EODHD_INCLUDED_QUOTA_UNCONFIRMED"
            await budget.synchronize_usage(user.apiRequests, usage_day=today)
            self._ceiling = min(user.dailyRateLimit - 1000, budget.effective_budget)
        if not self._ceiling or today != budget.clock.utcnow().date():
            return "EODHD_INCLUDED_QUOTA_UNCONFIRMED"
        # At most exchanges, one venue catalog and one ISIN search plus the
        # subsequent normal EOD import. Include retries and the configured cost.
        settings = container.settings.market_data.eodhd
        reserve = 4 * settings.retry_max_attempts * settings.historical_eod_call_cost
        if await budget.usage() + reserve > self._ceiling:
            return "EODHD_INCLUDED_QUOTA_LOW"
        return None
