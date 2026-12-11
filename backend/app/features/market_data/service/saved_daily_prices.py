"""Bounded persisted EOD reads for passive position and monitoring views."""

from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import and_, or_, select

from app.database import DatabaseManager
from app.features.market.persistence.enums import LifecycleStatus
from app.features.market.persistence.models import ListingModel
from app.features.market_data.domain.enums import (
    CacheStatus,
    MappingStatus,
    MarketDataCapability,
    MarketDataProvider,
    PriceType,
    QualityStatus,
)
from app.features.market_data.domain.models import DailyPrice
from app.features.market_data.persistence.mapping import daily_price_to_domain
from app.features.market_data.persistence.models import (
    DailyPriceModel,
    ProviderInstrumentMappingModel,
)
from app.features.market_data.service.types import LatestDailyPriceRequest, MarketDataResult


class SavedDailyPriceReader:
    """Read one current mapping's saved EOD price without an active provider.

    Mapping, listing and stored-price identity are checked in one SQL statement.
    The saved rows have no mapping revision or exchange field: a price received
    before the current mapping revision cannot establish its route provenance.
    Missing data remains missing; this reader cannot schedule or perform I/O to
    a provider, import prices, or alter either owner.
    """

    def __init__(
        self,
        database: DatabaseManager,
        *,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._database = database
        self._now = now

    async def get_latest_completed_daily_price(
        self, request: LatestDailyPriceRequest
    ) -> MarketDataResult[DailyPrice | None]:
        now = self._now()
        if now.utcoffset() is None:
            raise ValueError("SAVED_DAILY_PRICE_CLOCK_INVALID")
        now = now.astimezone(UTC)
        on_or_before = min(request.as_of_date or now.date(), now.date())
        mapping = ProviderInstrumentMappingModel
        price = DailyPriceModel
        statement = (
            select(price)
            .join(
                mapping,
                and_(
                    mapping.workspace_id == price.workspace_id,
                    mapping.listing_id == price.listing_id,
                    mapping.provider == price.provider,
                    mapping.provider_symbol == price.provider_symbol,
                ),
            )
            .join(
                ListingModel,
                and_(
                    ListingModel.workspace_id == mapping.workspace_id,
                    ListingModel.id == mapping.listing_id,
                    ListingModel.currency_code == price.currency,
                ),
            )
            .where(
                mapping.workspace_id == request.workspace_id,
                mapping.id == request.mapping_id,
                mapping.listing_id == request.listing_id,
                mapping.provider == MarketDataProvider.EODHD,
                mapping.status == MappingStatus.ACTIVE,
                ListingModel.lifecycle_status == LifecycleStatus.ACTIVE,
                price.price_type == PriceType.EOD,
                price.trading_date <= on_or_before,
                price.retrieved_at >= mapping.updated_at,
                price.retrieved_at >= mapping.validated_at,
                price.retrieved_at <= now,
                or_(
                    price.source_updated_at.is_(None),
                    price.source_updated_at <= price.retrieved_at,
                ),
                # Legacy rows are listing-owned. A recorded additional owner
                # must still agree with the mapping's current instrument.
                or_(
                    price.market_data_instrument_id.is_(None),
                    price.market_data_instrument_id == mapping.market_data_instrument_id,
                ),
            )
            .order_by(price.trading_date.desc())
            .limit(1)
        )
        async with self._database.session_context() as session:
            with session.no_autoflush:
                row = await session.scalar(statement)
                value = daily_price_to_domain(row) if row is not None else None
        return MarketDataResult(
            data=value,
            provider=MarketDataProvider.EODHD,
            capability=MarketDataCapability.LATEST_COMPLETED_DAILY_PRICE,
            correlation_id=request.correlation_id,
            retrieved_at=value.retrieved_at if value is not None else now,
            cache_status=CacheStatus.HIT if value is not None else CacheStatus.MISS,
            quality_status=value.quality_status if value is not None else QualityStatus.INCOMPLETE,
            warnings=value.warnings if value is not None else (),
            retry_count=0,
            provider_call_cost=0,
            reason_code=None if value is not None else "NO_SAVED_COMPLETED_DAILY_PRICE_FOR_MAPPING",
        )
