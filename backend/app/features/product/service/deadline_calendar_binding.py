"""Resolve a calendar only for the venue named in the listing original."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.persistence.models import TradingVenueModel
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantListingModel, WarrantModel


async def calendar_listing_id(
    session: AsyncSession, *, workspace_id: UUID, warrant_id: UUID, mic: str, known_at: datetime
) -> UUID | None:
    """Never use quote provenance, an execution or a personal preference as a fallback."""
    with session.no_autoflush:
        listings = (
            await session.scalars(
                select(WarrantListingModel.id)
                .join(WarrantModel, WarrantModel.id == WarrantListingModel.warrant_id)
                .join(
                    TradingVenueModel, TradingVenueModel.id == WarrantListingModel.trading_venue_id
                )
                .where(
                    WarrantModel.workspace_id == workspace_id,
                    WarrantModel.id == warrant_id,
                    WarrantModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                    WarrantListingModel.workspace_id == workspace_id,
                    WarrantListingModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                    WarrantListingModel.updated_at <= known_at,
                    TradingVenueModel.mic == mic,
                    TradingVenueModel.is_active.is_(True),
                    TradingVenueModel.updated_at <= known_at,
                )
                .limit(2)
            )
        ).all()
    return listings[0] if len(listings) == 1 else None
