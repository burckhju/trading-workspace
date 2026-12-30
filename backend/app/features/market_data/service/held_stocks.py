"""Opt-in matching of held equity underlyings on their existing primary listing."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Select, select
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
from app.features.market_data.persistence.models import (
    DailyPriceModel,
    ProviderInstrumentMappingModel,
)
from app.features.market_data.service.errors import MarketDataError
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantModel
from app.features.trade_position.persistence.models import PositionModel, TradeModel
from app.providers.eodhd.included_quota import included_quota
from app.providers.eodhd.stock_catalog import StockCatalogDiscovery

if TYPE_CHECKING:
    from app.core.di import ApplicationContainer

_EXCHANGES = {"XETR": "XETRA", "XFRA": "F", "XSTU": "STU"}


@dataclass(frozen=True, slots=True)
class StockCatalogProof:
    """Read both existing audit encodings, without revalidating via the network."""

    isin: str
    mic: str
    currency: str
    symbol: str
    exchange: str

    held_only: bool | None

    def requires_opt_in(self, *, held: bool, general_enabled: bool) -> bool:
        if self.held_only is not None:
            return self.held_only
        # #418 did not distinguish which automatic path acquired the proof.
        # Only restrict legacy rows in the exact held scope without a general grant.
        return held and not general_enabled and self.mic in _EXCHANGES and self.currency == "EUR"

    def matches(
        self, *, isin: str | None, mic: str, currency: str, symbol: str, exchange: str
    ) -> bool:
        return (
            self.isin == isin
            and self.mic == mic
            and self.currency == currency
            and self.symbol == symbol
            and self.exchange == exchange
            and self.exchange == _EXCHANGES.get(self.mic, self.exchange)
        )


def stock_catalog_proof(message: str | None) -> StockCatalogProof | None:
    if not message or not message.startswith("{"):
        return None
    try:
        data = json.loads(message)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("source") == "EODHD_ISIN_CATALOG_V1":
        keys = ("isin", "mic", "ccy", "symbol", "exchange")
    elif data.get("source") == "EODHD_OFFICIAL_STOCK_CATALOG":
        keys = (
            "isin",
            "mic",
            "currency",
            "provider_identity",
            "provider_exchange_code",
        )
    else:
        return None
    if not all(isinstance(data.get(key), str) and data[key] for key in keys):
        return None
    held_only = data.get("held_only")
    return StockCatalogProof(
        data[keys[0]],
        data[keys[1]],
        data[keys[2]],
        data[keys[3]],
        data[keys[4]],
        held_only if isinstance(held_only, bool) else None,
    )


def valid_eod_dates(mapping: ProviderInstrumentMappingModel, now: datetime) -> Select[tuple[date]]:
    """One historical price scope for both the incremental cursor and passive count."""
    return (
        select(DailyPriceModel.trading_date)
        .join(ListingModel, ListingModel.id == DailyPriceModel.listing_id)
        .where(
            DailyPriceModel.workspace_id == mapping.workspace_id,
            ListingModel.workspace_id == mapping.workspace_id,
            DailyPriceModel.listing_id == mapping.listing_id,
            DailyPriceModel.provider == "EODHD",
            DailyPriceModel.price_type == "EOD",
            DailyPriceModel.provider_symbol == mapping.provider_symbol,
            DailyPriceModel.currency == ListingModel.currency_code,
            DailyPriceModel.quality_status == "VALID",
            DailyPriceModel.trading_date < now.date(),
            DailyPriceModel.retrieved_at <= now,
            (DailyPriceModel.source_updated_at.is_(None))
            | (DailyPriceModel.source_updated_at <= DailyPriceModel.retrieved_at),
        )
    )


async def held_import_issue(
    session: AsyncSession,
    workspace_id: UUID,
    mapping: ProviderInstrumentMappingModel,
    *,
    stock_id: UUID,
    isin: str | None,
    proof: StockCatalogProof,
) -> str | None:
    """Do not reuse a preserved mapping on an altered stock, venue or currency."""
    row = (
        await session.execute(
            select(ListingModel, UnderlyingModel, TradingVenueModel.mic)
            .join(
                ProviderInstrumentMappingModel,
                ProviderInstrumentMappingModel.listing_id == ListingModel.id,
            )
            .join(UnderlyingModel, UnderlyingModel.id == ListingModel.underlying_id)
            .join(TradingVenueModel, TradingVenueModel.id == ListingModel.trading_venue_id)
            .where(
                ProviderInstrumentMappingModel.id == mapping.id,
                ProviderInstrumentMappingModel.version == mapping.version,
                ProviderInstrumentMappingModel.workspace_id == workspace_id,
                ProviderInstrumentMappingModel.status == "ACTIVE",
                ProviderInstrumentMappingModel.validated_at == mapping.validated_at,
                ProviderInstrumentMappingModel.provider_symbol == mapping.provider_symbol,
                ProviderInstrumentMappingModel.provider_exchange_code
                == mapping.provider_exchange_code,
                ProviderInstrumentMappingModel.validation_message == mapping.validation_message,
                ListingModel.id == mapping.listing_id,
                ListingModel.workspace_id == workspace_id,
                UnderlyingModel.id == stock_id,
                UnderlyingModel.workspace_id == workspace_id,
            )
        )
    ).one_or_none()
    if row is None:
        return "HELD_STOCK_IDENTITY_REQUIRED"
    listing, stock, mic = row
    if stock.isin != isin or not proof.matches(
        isin=isin,
        mic=mic,
        currency=listing.currency_code,
        symbol=mapping.provider_symbol,
        exchange=mapping.provider_exchange_code,
    ):
        return "EODHD_HELD_STOCK_IDENTITY_CONFLICT"
    return await held_stock_issue(session, workspace_id, listing, stock, mic)


async def held_stock_issue(
    session: AsyncSession,
    workspace_id: UUID,
    listing: ListingModel,
    stock: UnderlyingModel,
    mic: str,
    *,
    display_only: bool = False,
) -> str | None:
    """Check current eligibility both before discovery and before persisting proof."""
    if not listing.is_primary or stock.type != UnderlyingType.STOCK:
        return "HELD_PRIMARY_STOCK_REQUIRED"
    if display_only:
        if mic not in {*_EXCHANGES, "MUND"} or listing.currency_code not in {"EUR", "CHF"}:
            return "HELD_STOCK_VENUE_OR_CURRENCY_UNSUPPORTED"
    elif mic not in _EXCHANGES or listing.currency_code != "EUR":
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
            CurrencyModel.code == listing.currency_code,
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
        self._quota_issue: str | None = None
        self._check_each_job = False
        self._pause = 0.0

    async def import_issue(self, container: ApplicationContainer) -> str | None:
        """Share the account proof and pause with discovery, including after restart."""
        async with self._lock:
            refresh = container.settings.market_data.refresh
            if not refresh.held_eodhd_enabled:
                return "HELD_STOCK_DISCOVERY_DISABLED"
            if self._timer() < self._pause:
                return "EODHD_HELD_DISCOVERY_COOLDOWN"
            try:
                issue = await self._budget_issue(container)
            except MarketDataError as exc:
                self._pause_after(exc)
                raise
            if not refresh.held_eodhd_enabled:
                return "HELD_STOCK_DISCOVERY_DISABLED"
            return issue

    def _pause_after(self, exc: MarketDataError) -> None:
        delay = exc.retry_after.total_seconds() if exc.retry_after else 0
        self._pause = self._timer() + max(300, delay)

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
                with runtime.call_budget.restrict_calls(self.charge_check(container)):
                    result = await runtime.adapter.stock_catalog.discover_with_search(
                        isin=isin,
                        currency="EUR",
                        mic=mic,
                        current_venue_only=True,
                        allow_identifiers=True,
                    )
            except MarketDataError as exc:
                self._pause_after(exc)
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

    def charge_check(
        self, container: ApplicationContainer, *, reference: bool = False
    ) -> Callable[[], str | None]:
        """Bind requests and retries to the original check, even across a long wait."""
        runtime = container.eodhd
        assert runtime is not None
        budget = runtime.call_budget
        day, until = self._day, self._until
        refresh = container.settings.market_data.refresh

        def check() -> str | None:
            if not refresh.held_eodhd_enabled:
                return "HELD_STOCK_DISCOVERY_DISABLED"
            if reference and not refresh.held_references_enabled:
                return "EODHD_REFERENCE_DISABLED"
            if day != budget.clock.utcnow().date():
                return "EODHD_QUOTA_DAY_STALE"
            if self._timer() >= until:
                return "EODHD_QUOTA_CHECK_EXPIRED"
            return self._quota_issue

        return check

    async def _budget_issue(self, container: ApplicationContainer) -> str | None:
        runtime = container.eodhd
        assert runtime is not None
        budget = runtime.call_budget
        today = budget.clock.utcnow().date()
        settings = container.settings.market_data.eodhd
        if self._day != today or self._timer() >= self._until or self._check_each_job:
            # /user consumes no units. A positive fallback balance requires a
            # fresh account check per job. It never increases the spending cap.
            await runtime.rate_limiter.acquire()
            charged_before = budget.charged
            started = self._timer()
            payload = await runtime.client.get_json(
                "/user/", capability=MarketDataCapability.INSTRUMENT_MAPPING_VALIDATION
            )
            user = included_quota(payload, today)
            if isinstance(user, str):
                self._quota_issue = user
                self._check_each_job = False
            else:
                margin = max(1000, settings.daily_call_safety_reserve)
                await budget.synchronize_usage(
                    user.apiRequests,
                    usage_day=today,
                    ceiling=max(0, user.dailyRateLimit - margin),
                    charged_before=charged_before,
                )
                self._check_each_job = user.extraLimit > 0
                self._quota_issue = None
            self._day = today
            self._until = started + (60 if self._check_each_job else 300)
        if today != budget.clock.utcnow().date():
            return "EODHD_QUOTA_DAY_STALE"
        if self._quota_issue:
            return self._quota_issue
        # Primary: exchanges, catalog, search, ID mapping and EOD. Independent
        # reference: exchanges, up to two US catalogs, ID mapping and EOD.
        reserve = 5 * settings.retry_max_attempts * settings.historical_eod_call_cost
        used = await budget.usage()
        if today != budget.clock.utcnow().date():
            return "EODHD_QUOTA_DAY_STALE"
        if self._timer() >= self._until:
            return "EODHD_QUOTA_CHECK_EXPIRED"
        if used + reserve > budget.effective_budget:
            return "EODHD_INCLUDED_QUOTA_LOW"
        return None
