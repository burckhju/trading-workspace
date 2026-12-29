"""Idempotent issuer mapping from verified product evidence and existing listings."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.persistence.models import CurrencyModel, IssuerModel, TradingVenueModel
from app.features.market_data.domain.enums import MappingStatus, MarketDataProvider
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantListingModel, WarrantModel
from app.providers.vontobel_markets.adapter import (
    VontobelIdentity,
    VontobelMarketsWarrantQuoteAdapter,
)
from app.providers.vontobel_markets.issuer import supports_issuer_probe


class VontobelSetupBlocked(ValueError):
    """Local identity or listing conflict established before any issuer request."""


async def configure_warrant(
    session: AsyncSession,
    adapter: VontobelMarketsWarrantQuoteAdapter,
    *,
    workspace_id: UUID,
    warrant_id: UUID,
) -> UUID:
    """Issuer name selects a probe; only matching ISIN/WKN/currency validates it."""
    warrant = await session.scalar(
        select(WarrantModel)
        .where(WarrantModel.id == warrant_id, WarrantModel.workspace_id == workspace_id)
        .with_for_update()
    )
    if warrant is None or warrant.lifecycle_status != WarrantLifecycle.ACTIVE or not warrant.isin:
        raise VontobelSetupBlocked("ACTIVE_WARRANT_ISIN_REQUIRED")
    issuer = await session.get(IssuerModel, warrant.issuer_id)
    if issuer is None or not issuer.is_active or not supports_issuer_probe(issuer.legal_name):
        raise VontobelSetupBlocked("ISSUER_NOT_SUPPORTED_BY_VONTOBEL")
    listings = list(
        await session.scalars(
            select(WarrantListingModel)
            .join(TradingVenueModel, TradingVenueModel.id == WarrantListingModel.trading_venue_id)
            .join(CurrencyModel, CurrencyModel.code == WarrantListingModel.quotation_currency_code)
            .where(
                WarrantListingModel.workspace_id == workspace_id,
                WarrantListingModel.warrant_id == warrant_id,
                WarrantListingModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                TradingVenueModel.is_active.is_(True),
                CurrencyModel.is_active.is_(True),
            )
            .order_by(WarrantListingModel.id)
        )
    )
    if not listings:
        raise VontobelSetupBlocked("VONTOBEL_ACTIVE_LISTING_REQUIRED")
    all_listing_ids = select(WarrantListingModel.id).where(
        WarrantListingModel.warrant_id == warrant_id
    )
    mappings = list(
        await session.scalars(
            select(WarrantProviderMappingModel).where(
                WarrantProviderMappingModel.provider == MarketDataProvider.VONTOBEL_MARKETS,
                or_(
                    WarrantProviderMappingModel.warrant_listing_id.in_(all_listing_ids),
                    WarrantProviderMappingModel.provider_symbol == warrant.isin,
                ),
            )
        )
    )
    if mappings:
        if len(mappings) != 1:
            raise VontobelSetupBlocked("VONTOBEL_MAPPING_CONFLICT")
        existing = mappings[0]
        if (
            existing.workspace_id != workspace_id
            or existing.warrant_listing_id not in {row.id for row in listings}
            or existing.provider_symbol != warrant.isin
            or existing.provider_exchange_code != "ISSUER"
            or existing.status != MappingStatus.ACTIVE
            or existing.validated_at is None
        ):
            raise VontobelSetupBlocked("VONTOBEL_MAPPING_CONFLICT")
        return existing.warrant_listing_id
    if len({row.quotation_currency_code for row in listings}) != len(listings):
        raise VontobelSetupBlocked("VONTOBEL_AMBIGUOUS_LISTING")
    candidates = tuple(
        VontobelIdentity(
            listing.id,
            warrant.isin,
            warrant.wkn,
            listing.quotation_currency_code,
            warrant.isin,
            "ISSUER",
        )
        for listing in listings
    )
    if len(candidates) == 1:
        quote, retrieved_at, _ = await adapter.probe(candidates[0])
    else:
        quote, retrieved_at, _ = await adapter.probe_candidates(candidates)
    # A partial quote may be retained by the adapter, but cannot prove a new route.
    if (
        quote is None
        or quote.bid is None
        or not quote.bid.is_finite()
        or quote.bid <= 0
        or quote.observed_at is None
        or quote.observed_at.utcoffset() is None
        or retrieved_at.utcoffset() is None
        or quote.observed_at > retrieved_at
        or retrieved_at > datetime.now(UTC)
    ):
        raise ValueError("VONTOBEL_VERIFIED_BID_REQUIRED")
    if quote.ask is None or not quote.ask.is_finite() or quote.ask < quote.bid:
        raise ValueError("VONTOBEL_VERIFIED_SPREAD_REQUIRED")
    verified = [
        row
        for row in listings
        if row.id == quote.warrant_listing_id and row.quotation_currency_code == quote.currency
    ]
    if (
        len(verified) != 1
        or quote.isin != warrant.isin
        or quote.provider_symbol != warrant.isin
        or quote.provider_exchange_code != "ISSUER"
        or quote.wkn != warrant.wkn
    ):
        raise ValueError("VONTOBEL_IDENTITY_CONFLICT")
    listing = verified[0]
    session.add(
        WarrantProviderMappingModel(
            id=uuid4(),
            workspace_id=workspace_id,
            warrant_listing_id=listing.id,
            provider=MarketDataProvider.VONTOBEL_MARKETS,
            provider_symbol=warrant.isin,
            provider_exchange_code="ISSUER",
            status=MappingStatus.ACTIVE,
            validated_at=retrieved_at,
            validation_message=(
                "Automatic exact ISIN/WKN/currency verification against "
                "official issuer payload; indicative only"
            ),
            version=1,
            created_at=retrieved_at,
            updated_at=retrieved_at,
        )
    )
    await session.flush()
    await session.commit()
    return listing.id
