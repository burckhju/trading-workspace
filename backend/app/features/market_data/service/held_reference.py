"""Read-only, separately authorized EOD references, isolated from trading rules."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import select

from app.features.market.persistence.models import ListingModel, TradingVenueModel, UnderlyingModel
from app.features.market_data.domain.enums import MarketDataProvider
from app.features.market_data.persistence.models import ProviderInstrumentMappingModel
from app.features.market_data.service.errors import MarketDataInvalidResponseError
from app.features.market_data.service.held_stocks import HeldStockDiscovery, held_stock_issue
from app.features.market_data.service.refresh_catalog import RefreshInstrument
from app.providers.eodhd.stock_catalog import StockCatalogIdentity

if TYPE_CHECKING:
    from app.core.di import ApplicationContainer


async def _primary(
    container: ApplicationContainer,
    workspace_id: UUID,
    item: RefreshInstrument,
    proof: StockCatalogIdentity | None = None,
) -> tuple[str, str] | None:
    """A closed position or even a disabled assignment vetoes the fallback."""
    async with container.database.session_context() as session:
        record = (
            await session.execute(
                select(ListingModel, UnderlyingModel, TradingVenueModel.mic)
                .join(UnderlyingModel, UnderlyingModel.id == ListingModel.underlying_id)
                .join(TradingVenueModel, TradingVenueModel.id == ListingModel.trading_venue_id)
                .where(
                    ListingModel.id == item.listing_id,
                    ListingModel.workspace_id == workspace_id,
                    UnderlyingModel.id == item.id,
                    UnderlyingModel.workspace_id == workspace_id,
                    UnderlyingModel.isin == item.isin,
                )
            )
        ).one_or_none()
        if record is None:
            return None
        listing, stock, mic = record
        if await held_stock_issue(session, workspace_id, listing, stock, mic, display_only=True):
            return None
        mapping = ProviderInstrumentMappingModel
        conflict = mapping.listing_id == listing.id
        if proof is not None:
            conflict = conflict | (
                (mapping.provider_symbol == proof.item.provider_symbol)
                & (mapping.provider_exchange_code == proof.item.provider_exchange_code)
            )
        if await session.scalar(
            select(mapping.id)
            .where(
                mapping.workspace_id == workspace_id,
                mapping.provider == MarketDataProvider.EODHD,
                conflict,
            )
            .limit(1)
        ):
            return None
        return mic, listing.currency_code


def _consistent(proof: StockCatalogIdentity, isin: str, now: datetime) -> bool:
    item = proof.item
    return (
        item.provider == MarketDataProvider.EODHD
        and item.isin == isin
        and (isin[:2], proof.mic, item.provider_exchange_code, item.currency)
        in {
            ("US", "XNAS", "US", "USD"),
            ("US", "XNYS", "US", "USD"),
            ("DE", "XETR", "XETRA", "EUR"),
            ("CH", "XSWX", "SW", "CHF"),
        }
        and all(
            timedelta() <= now - stamp < timedelta(hours=24)
            for stamp in (
                proof.exchanges_retrieved_at,
                proof.catalog_retrieved_at,
                proof.search_retrieved_at,
            )
            if stamp is not None
        )
    )


async def read_held_reference(
    container: ApplicationContainer,
    workspace_id: UUID,
    item: RefreshInstrument,
    guard: HeldStockDiscovery,
) -> dict[str, Any]:
    """Publish only a display snapshot. This service owns no mapping or price writes."""
    runtime = container.eodhd
    settings = container.settings.market_data.refresh
    disabled = {"status": "BLOCKED", "reason": "EODHD_REFERENCE_DISABLED"}
    blocked = {"status": "BLOCKED", "reason": "EODHD_REFERENCE_IDENTITY_REQUIRED"}
    if (
        runtime is None
        or not settings.held_eodhd_enabled
        or not settings.held_references_enabled
        or not item.held
        or not item.listing_id
        or not item.isin
    ):
        return disabled
    primary = await _primary(container, workspace_id, item)
    if primary is None or item.isin[:2] not in {"US", "DE", "CH"}:
        return blocked
    issue = await guard.import_issue(container)
    if issue:
        return {"status": "BLOCKED", "reason": issue}
    check = guard.charge_check(container, reference=True)
    clock = runtime.call_budget.clock
    with runtime.call_budget.restrict_calls(check):
        if check():
            return disabled
        proof = await runtime.adapter.stock_catalog.display_identity(item.isin)
        if (
            proof is None
            or proof.mic == primary[0]
            or not _consistent(proof, item.isin, clock.utcnow())
            or await _primary(container, workspace_id, item, proof) != primary
        ):
            return blocked
        if check():
            return disabled
        try:
            observation = await runtime.adapter.display_close(proof)
        except MarketDataInvalidResponseError:
            return {"status": "BLOCKED", "reason": "EODHD_REFERENCE_CLOSE_INVALID"}
    if observation is None:
        return {"status": "MISSING", "reason": "EODHD_REFERENCE_CLOSE_MISSING"}
    day, close, retrieved = observation
    if (
        await _primary(container, workspace_id, item, proof) != primary
        or not _consistent(proof, item.isin, clock.utcnow())
        or day >= retrieved.date()
        or retrieved > clock.utcnow()
        or check()
    ):
        return blocked
    return {
        "status": "AVAILABLE",
        "reason": "EODHD_REFERENCE_CLOSE",
        "listing_mic": primary[0],
        "listing_currency": primary[1],
        "stock_reference": {
            "provider": "EODHD",
            "isin": item.isin,
            "mic": proof.mic,
            "exchange": proof.item.provider_exchange_code,
            "symbol": proof.item.provider_symbol,
            "currency": proof.item.currency,
            "price_type": "EOD",
            "close": format(close, "f"),
            "trading_date": day.isoformat(),
            "retrieved_at": retrieved.isoformat(),
            "execution_usable": False,
        },
    }
