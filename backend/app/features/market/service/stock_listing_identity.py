"""Exact active US equity identity read for workspace consumers and confirmed writes."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.domain.enums import LifecycleStatus, UnderlyingType
from app.features.market.persistence.models import ListingModel, TradingVenueModel, UnderlyingModel


@dataclass(frozen=True)
class RegisteredStockListing:
    underlying_id: UUID
    listing_id: UUID
    name: str
    ticker: str
    mic: str
    isin: str


async def match_active_us_stock_listing(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    isin: str | None,
    ticker: str,
    mic: str | None,
    lock: bool = False,
) -> list[RegisteredStockListing]:
    """Require matching ISIN, ticker, US MIC and USD currency on active stock and listing."""
    if not isin or not mic:
        return []
    query = (
        select(
            UnderlyingModel.id,
            ListingModel.id,
            UnderlyingModel.name,
            ListingModel.ticker,
            TradingVenueModel.mic,
            UnderlyingModel.isin,
        )
        .select_from(UnderlyingModel)
        .join(ListingModel, ListingModel.underlying_id == UnderlyingModel.id)
        .join(TradingVenueModel, TradingVenueModel.id == ListingModel.trading_venue_id)
        .where(
            UnderlyingModel.workspace_id == workspace_id,
            UnderlyingModel.type == UnderlyingType.STOCK,
            UnderlyingModel.lifecycle_status == LifecycleStatus.ACTIVE,
            UnderlyingModel.isin == isin,
            ListingModel.workspace_id == workspace_id,
            ListingModel.lifecycle_status == LifecycleStatus.ACTIVE,
            ListingModel.ticker == ticker,
            ListingModel.currency_code == "USD",
            TradingVenueModel.country_code == "US",
            TradingVenueModel.is_active.is_(True),
            TradingVenueModel.mic == mic,
        )
    )
    if lock:
        query = query.with_for_update(of=[UnderlyingModel, ListingModel, TradingVenueModel])
    rows = await session.execute(query)
    return [
        RegisteredStockListing(
            underlying_id=uid, listing_id=lid, name=name, ticker=ticker, mic=mic, isin=isin
        )
        for uid, lid, name, ticker, mic, isin in rows
        if isin
    ]
