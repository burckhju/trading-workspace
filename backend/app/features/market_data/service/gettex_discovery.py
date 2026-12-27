"""Add an exact gettex route for a requested warrant without modifying existing master data."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.contracts import is_canonical_isin
from app.features.market.persistence.models import CurrencyModel, IssuerModel, TradingVenueModel
from app.features.market_data.domain.enums import MappingStatus, MarketDataProvider
from app.features.market_data.domain.gettex_sessions import (
    gettex_closed_day_last_session_close,
)
from app.features.market_data.persistence.models import WarrantProviderMappingModel
from app.features.market_data.persistence.quote_identity import read_quote_identity
from app.features.market_data.service.errors import MarketDataUnavailableError
from app.features.market_data.service.types import WarrantQuoteRequest
from app.features.product.domain.models import ProductFamily, WarrantLifecycle
from app.features.product.persistence.models import WarrantListingModel, WarrantModel
from app.features.product.service.application import WarrantService
from app.features.product.service.errors import DuplicateWarrantListing

if TYPE_CHECKING:
    from app.core.di import ApplicationContainer
    from app.providers.gettex_delayed.adapter import GettexRouteEvidence


def _skipped(reason: str) -> dict[str, object]:
    return {"status": "SKIPPED", "reason": reason}


async def _candidate(
    session: AsyncSession,
    workspace_id: UUID,
    warrant_id: UUID,
    expected_isin: str | None,
    *,
    lock: bool = False,
) -> WarrantModel | dict[str, object]:
    query = (
        select(WarrantModel)
        .join(IssuerModel, IssuerModel.id == WarrantModel.issuer_id)
        .where(
            WarrantModel.workspace_id == workspace_id,
            WarrantModel.id == warrant_id,
            WarrantModel.product_family == ProductFamily.WARRANT,
            WarrantModel.lifecycle_status == WarrantLifecycle.ACTIVE,
            IssuerModel.is_active.is_(True),
        )
    )
    warrant = await session.scalar(query.with_for_update() if lock else query)
    if warrant is None or not is_canonical_isin(warrant.isin):
        return _skipped("GETTEX_DISCOVERY_PRODUCT_NOT_ELIGIBLE")
    if expected_isin is not None and warrant.isin != expected_isin:
        return _skipped("GETTEX_DISCOVERY_IDENTITY_CHANGED")
    # Include disabled mappings and inactive listings. Never bypass a prior decision
    # or claim a provider symbol already assigned in another workspace.
    listing_ids = select(WarrantListingModel.id).where(WarrantListingModel.warrant_id == warrant.id)
    mappings = list(
        await session.scalars(
            select(WarrantProviderMappingModel).where(
                WarrantProviderMappingModel.provider == MarketDataProvider.GETTEX_DELAYED,
                or_(
                    WarrantProviderMappingModel.provider_symbol == warrant.isin,
                    WarrantProviderMappingModel.warrant_listing_id.in_(listing_ids),
                ),
            )
        )
    )
    if not mappings:
        return warrant
    if len(mappings) == 1:
        mapping = mappings[0]
        request = WarrantQuoteRequest(
            workspace_id, mapping.warrant_listing_id, uuid4(), datetime.now(UTC)
        )
        identity = await read_quote_identity(session, request, MarketDataProvider.GETTEX_DELAYED)
        if identity and identity.warrant_id == warrant_id and identity.isin == warrant.isin:
            return {
                "status": "EXISTING",
                "reason": "GETTEX_DISCOVERY_EXISTING_ROUTE",
                "mapping_id": str(mapping.id),
            }
    return _skipped("GETTEX_DISCOVERY_EXISTING_MAPPING_CONFLICT")


async def _apply(
    session: AsyncSession,
    warrant: WarrantModel,
    evidence: GettexRouteEvidence,
) -> dict[str, object]:
    venue = await session.scalar(
        select(TradingVenueModel)
        .where(TradingVenueModel.mic == evidence.mic, TradingVenueModel.is_active.is_(True))
        .with_for_update()
    )
    currency = await session.get(CurrencyModel, evidence.currency, with_for_update=True)
    if venue is None or currency is None or not currency.is_active:
        return _skipped("GETTEX_DISCOVERY_INACTIVE_OR_MISSING_REFERENCE")
    listings = list(
        await session.scalars(
            select(WarrantListingModel)
            .where(
                WarrantListingModel.workspace_id == warrant.workspace_id,
                WarrantListingModel.warrant_id == warrant.id,
                WarrantListingModel.trading_venue_id == venue.id,
            )
            .with_for_update()
        )
    )
    if listings:
        if (
            len(listings) != 1
            or listings[0].lifecycle_status != WarrantLifecycle.ACTIVE
            or listings[0].quotation_currency_code != evidence.currency
        ):
            return _skipped("GETTEX_DISCOVERY_EXISTING_LISTING_CONFLICT")
        listing = listings[0]
    else:
        listing = await WarrantService(session).prepare_listing(
            warrant.workspace_id,
            warrant.id,
            underlying_id=warrant.underlying_id,
            trading_venue_id=venue.id,
            symbol=None,
            quotation_currency_code=evidence.currency,
        )
        session.add(listing)
        await session.flush()
    now = datetime.now(UTC)
    mapping = WarrantProviderMappingModel(
        id=uuid4(),
        workspace_id=warrant.workspace_id,
        warrant_listing_id=listing.id,
        provider=MarketDataProvider.GETTEX_DELAYED,
        provider_symbol=evidence.isin,
        provider_exchange_code=evidence.mic,
        status=MappingStatus.ACTIVE,
        validated_at=now,
        validation_message="ISIN, MIC and currency verified in gettex delayed pre-trade files",
        identity_evidence=evidence.payload(),
        created_at=now,
        updated_at=now,
        version=1,
    )
    session.add(mapping)
    result: dict[str, object] = {
        "status": "CONFIGURED",
        "reason": "GETTEX_DISCOVERY_VERIFIED",
        "mapping_id": str(mapping.id),
        "warrant_listing_id": str(listing.id),
    }
    await session.commit()
    return result


async def discover_gettex_route(
    container: ApplicationContainer,
    workspace_id: UUID,
    warrant_id: UUID,
    *,
    discovery_isins: frozenset[str] = frozenset(),
    expected_isin: str | None = None,
) -> dict[str, object]:
    """Scan outside a transaction, then recheck product and existing routes under lock."""
    settings = container.settings.market_data.gettex_delayed
    if not settings.enabled or not settings.private_use_confirmed or container.gettex is None:
        return _skipped("GETTEX_DISCOVERY_DISABLED")
    async with container.database.session_context() as session:
        before = await _candidate(session, workspace_id, warrant_id, expected_isin)
        if isinstance(before, dict):
            return before
        isin = before.isin
    assert isin is not None
    as_of = datetime.now(UTC)
    closed = gettex_closed_day_last_session_close(as_of) is not None
    try:
        evidence = await container.gettex.discover_route(
            workspace_id,
            isin,
            as_of=as_of,
            discovery_isins=discovery_isins,
        )
    except MarketDataUnavailableError as exc:
        if closed and str(exc) == "GETTEX_DELAYED_LAST_SESSION_FILE_NOT_AVAILABLE":
            return {"status": "DEFERRED", "reason": str(exc)}
        raise
    if isinstance(evidence, str):
        if closed and evidence == "GETTEX_DISCOVERY_NO_MATCH":
            return {
                "status": "DEFERRED",
                "reason": "GETTEX_DISCOVERY_LAST_SESSION_NO_MATCH",
            }
        return _skipped(evidence)
    if evidence.isin != isin or evidence.mic not in {"MUND", "MUNC"}:
        return _skipped("GETTEX_DISCOVERY_EVIDENCE_MISMATCH")
    try:
        async with container.database.session_context() as session:
            current = await _candidate(session, workspace_id, warrant_id, isin, lock=True)
            if isinstance(current, dict):
                return current
            return await _apply(session, current, evidence)
    except (IntegrityError, DuplicateWarrantListing):
        return _skipped("GETTEX_DISCOVERY_CONCURRENT_CONFLICT")
