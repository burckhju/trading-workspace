"""Public, passive reference snapshot for an exact product onboarding decision."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.persistence.models import (
    CurrencyModel,
    IssuerModel,
    TradingVenueModel,
    UnderlyingModel,
)


@dataclass(frozen=True, slots=True)
class ProductReference:
    id: str
    name: str
    active: bool
    version: str
    isin: str | None = None
    currency: str | None = None
    observed_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ProductReferences:
    issuers: tuple[ProductReference, ...]
    underlyings: tuple[ProductReference, ...]
    venues: tuple[ProductReference, ...]
    currencies: tuple[ProductReference, ...]


class ProductReferenceReader:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_selected(
        self,
        workspace_id: UUID,
        *,
        issuer_id: UUID,
        underlying_id: UUID,
        currency_codes: tuple[str, ...],
        venue_ids: tuple[UUID, ...],
    ) -> None:
        """Keep the chosen references stable until the caller's short confirmation commits."""
        await self._session.scalar(
            select(IssuerModel.id).where(IssuerModel.id == issuer_id).with_for_update()
        )
        await self._session.scalar(
            select(UnderlyingModel.id)
            .where(
                UnderlyingModel.id == underlying_id, UnderlyingModel.workspace_id == workspace_id
            )
            .with_for_update()
        )
        await self._session.scalars(
            select(CurrencyModel.code)
            .where(CurrencyModel.code.in_(currency_codes))
            .order_by(CurrencyModel.code)
            .with_for_update()
        )
        await self._session.scalars(
            select(TradingVenueModel.id)
            .where(TradingVenueModel.id.in_(venue_ids))
            .order_by(TradingVenueModel.id)
            .with_for_update()
        )

    async def read(self, workspace_id: UUID) -> ProductReferences:
        issuers = await self._session.scalars(select(IssuerModel).order_by(IssuerModel.id))
        underlyings = await self._session.scalars(
            select(UnderlyingModel)
            .where(UnderlyingModel.workspace_id == workspace_id)
            .order_by(UnderlyingModel.id)
        )
        venues = await self._session.scalars(
            select(TradingVenueModel).order_by(TradingVenueModel.id)
        )
        currencies = await self._session.scalars(select(CurrencyModel).order_by(CurrencyModel.code))
        return ProductReferences(
            issuers=tuple(
                ProductReference(str(row.id), row.legal_name, row.is_active, str(row.version))
                for row in issuers
            ),
            underlyings=tuple(
                ProductReference(
                    str(row.id),
                    row.name,
                    row.lifecycle_status.value == "ACTIVE",
                    str(row.version),
                    isin=row.isin,
                    observed_at=row.updated_at,
                )
                for row in underlyings
            ),
            venues=tuple(
                ProductReference(str(row.id), row.mic, row.is_active, str(row.version))
                for row in venues
            ),
            currencies=tuple(
                ProductReference(row.code, row.name, row.is_active, row.reference_version)
                for row in currencies
            ),
        )
