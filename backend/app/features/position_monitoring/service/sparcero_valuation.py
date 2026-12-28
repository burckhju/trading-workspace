"""Optional display-only reference; acquisition and rule services never call this."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from app.database import DatabaseManager
from app.features.market_data.persistence.models import SparceroObservationModel
from app.features.position_monitoring.service.product_valuation import (
    ProductPositionValuation,
    ProductPositionValuationService,
    ProductValuationStatus,
)
from app.features.product.domain.models import WarrantLifecycle
from app.features.product.persistence.models import WarrantListingModel, WarrantModel
from app.features.trade_position.persistence.models import PositionModel, TradeModel


def reference_value(
    value: ProductPositionValuation, observation: SparceroObservationModel, now: datetime
) -> ProductPositionValuation:
    basis = value.position_basis
    assert basis is not None
    age = int((now - observation.observed_at).total_seconds())
    if (
        age < 0
        or observation.retrieved_at > now
        or observation.observed_at > observation.retrieved_at
    ):
        return value
    # Do NOT reuse a listing id to describe an unbound external venue. The
    # observation is a trade-price reference, not a quoted sellable price.
    result = replace(
        value,
        status=ProductValuationStatus.INDICATIVE,
        reason="SPARCERO_POST_TRADE_REFERENCE_ONLY",
        quote_listing_id=None,
        bid=None,
        ask=None,
        bid_volume=None,
        ask_volume=None,
        spread_absolute=None,
        spread_percent=None,
        currency=observation.currency,
        reference_price=observation.price,
        reference_price_type=observation.price_kind,
        selected_source="SPARCERO",
        quote_provider=None,
        provider_identity=observation.isin,
        isin=observation.isin,
        provider_exchange_code=observation.venue_mic,
        quote_venue_mic=observation.venue_mic,
        quote_observed_at=observation.observed_at,
        quote_original_bid_at=None,
        quote_retrieved_at=observation.retrieved_at,
        quote_assessed_at=now,
        quote_time_basis="ORIGINAL_TRADE_TIME",
        quote_time_text=None,
        quote_age_seconds=age,
        max_quote_age_seconds=3600,
        quote_age_limit_exceeded=age > 3600,
        quote_delay_seconds=900,
        source_mode="POST_TRADE_REFERENCE_ONLY",
        trading_status=None,
        quote_refresh_error=None,
        quote_retained=True,
        freshness_policy="SPARCERO_POST_TRADE_REFERENCE_ONLY_V1",
        valuation_usable=False,
        execution_usable=False,
        monitoring_usable=False,
        market_value=None,
        unrealized_gross_pnl=None,
        unrealized_pnl_usable=False,
        analysis_usable=True,
        analysis_market_value=observation.price * basis.position.open_quantity,
        analysis_warning=(
            "OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY"
            if age > 3600
            else "REFERENCE_PRICE_INDICATIVE_ANALYSIS_ONLY"
        ),
    )
    return ProductPositionValuationService._qualify_pnl(result, basis)


async def with_sparcero_reference(
    database: DatabaseManager, value: ProductPositionValuation | None
) -> ProductPositionValuation | None:
    if (
        value is None
        or value.position_basis is None
        or value.valuation_usable
        or value.analysis_usable
    ):
        return value
    if value.status not in {
        ProductValuationStatus.MISSING,
        ProductValuationStatus.UNAVAILABLE,
        ProductValuationStatus.STALE,
    }:
        return value
    basis = value.position_basis
    now = datetime.now(UTC)
    async with database.session_context() as session:
        row = (
            await session.execute(
                select(WarrantModel, PositionModel)
                .join(PositionModel, PositionModel.product_id == WarrantModel.id)
                .join(
                    TradeModel,
                    (TradeModel.id == PositionModel.trade_id)
                    & (TradeModel.workspace_id == WarrantModel.workspace_id),
                )
                .where(
                    TradeModel.id == value.trade_id,
                    TradeModel.cancelled_at.is_(None),
                    PositionModel.id == value.position_id,
                    PositionModel.closed_at.is_(None),
                    PositionModel.open_quantity == basis.position.open_quantity,
                    WarrantModel.id == basis.position.product_id,
                    WarrantModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                )
            )
        ).one_or_none()
        if row is None:
            return value
        warrant, _ = row
        if warrant.isin is None:
            return value
        candidates = SparceroObservationModel
        query = select(candidates).where(
            candidates.workspace_id == warrant.workspace_id,
            candidates.warrant_id == warrant.id,
            candidates.isin == warrant.isin,
            candidates.retrieved_at <= now,
        )
        if basis.currency_status == "KNOWN" and basis.cost_basis_currency:
            query = query.where(candidates.currency == basis.cost_basis_currency)
        else:
            currencies = set(
                (
                    await session.scalars(
                        select(WarrantListingModel.quotation_currency_code)
                        .where(
                            WarrantListingModel.workspace_id == warrant.workspace_id,
                            WarrantListingModel.warrant_id == warrant.id,
                            WarrantListingModel.lifecycle_status == WarrantLifecycle.ACTIVE,
                        )
                        .distinct()
                    )
                ).all()
            )
            if len(currencies) > 1:
                return value  # no guessing of currency between listings
            if currencies:
                query = query.where(candidates.currency == next(iter(currencies)))
            else:
                seen = set(
                    (
                        await session.scalars(
                            select(candidates.currency)
                            .where(
                                candidates.workspace_id == warrant.workspace_id,
                                candidates.warrant_id == warrant.id,
                                candidates.isin == warrant.isin,
                                candidates.retrieved_at <= now,
                            )
                            .distinct()
                        )
                    ).all()
                )
                if len(seen) != 1:
                    return value
                query = query.where(candidates.currency == next(iter(seen)))
        observation = await session.scalar(
            query.order_by(
                candidates.observed_at.desc(), candidates.price_kind, candidates.venue_mic
            ).limit(1)
        )
        if observation is None:
            return value
        return reference_value(value, observation, now)


class DisplayProductValuations:
    """Explicitly UI-only facade, never used in the monitoring runtime."""

    def __init__(
        self, base: ProductPositionValuationService, database: DatabaseManager, *, enabled: bool
    ) -> None:
        self._base = base
        self._database = database
        self._enabled = enabled

    async def for_trade(self, trade_id: UUID) -> ProductPositionValuation | None:
        value = await self._base.for_trade(trade_id)
        return await with_sparcero_reference(self._database, value) if self._enabled else value
