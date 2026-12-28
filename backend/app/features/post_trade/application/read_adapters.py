"""SQLAlchemy read adapters for FT-011 cross-feature facts."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.market.persistence.enums import LifecycleStatus
from app.features.market.persistence.models import TradingVenueModel
from app.features.market.persistence.repositories import (
    SqlAlchemyListingRepository,
)
from app.features.market_data.domain.enums import PriceType
from app.features.market_data.persistence.mapping import daily_price_to_domain
from app.features.market_data.persistence.repositories import (
    SqlAlchemyDailyPriceRepository,
)
from app.features.market_data.service.session_evidence import SessionEvidenceReader
from app.features.post_trade.application.ports import (
    DailyObservation,
    ExitExecutionFact,
    ManagementLevelFact,
    PlanningContext,
    ProductContext,
    TradeExitContext,
)
from app.features.post_trade.domain import FT011_V1_OBSERVATION_COUNT
from app.features.product.persistence.models import (
    WarrantModel,
    WarrantTermsVersionModel,
)
from app.features.product.service.review_evidence import ProductReviewEvidenceReader
from app.features.product_selection.persistence.models import (
    ProductEvaluationModel,
)
from app.features.trade_plan.domain.purchase_time import ApprovalWindow, PurchaseTiming
from app.features.trade_plan.persistence.approval_windows import approval_windows
from app.features.trade_plan.persistence.repositories import (
    SqlAlchemyTradePlanRepository,
    SqlAlchemyTradePlanVersionRepository,
)
from app.features.trade_position.domain.enums import ExecutionSide
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyExecutionRecordRepository,
    SqlAlchemyPositionRepository,
    SqlAlchemyTradeManagementEventRepository,
    SqlAlchemyTradeRepository,
    TradeReader,
)


class SqlAlchemyTradeExitContextReader:
    def __init__(self, session: AsyncSession, *, trades: TradeReader | None = None) -> None:
        self._trades = trades if trades is not None else SqlAlchemyTradeRepository(session)
        self._executions = SqlAlchemyExecutionRecordRepository(session)
        self._positions = SqlAlchemyPositionRepository(session)
        self._management_events = SqlAlchemyTradeManagementEventRepository(session)

    async def get(
        self,
        *,
        workspace_id: UUID,
        trade_id: UUID,
    ) -> TradeExitContext | None:
        trade = await self._trades.get(workspace_id, trade_id)
        if trade is None or trade.cancelled_at is not None:
            return None

        position = await self._positions.get_for_trade(
            workspace_id,
            trade_id,
        )
        if position is None:
            return None

        executions = await self._executions.list_effective_for_trade(trade_id)
        management = await self._management_events.list_effective_for_trade(trade_id)

        exit_executions = tuple(
            ExitExecutionFact(
                execution_id=value.id,
                quantity=Decimal(value.quantity),
                price_per_unit=value.price_per_unit,
                executed_at=(
                    value.executed_at.astimezone(ZoneInfo(value.execution_timezone))
                    if value.execution_timezone
                    else value.executed_at
                ),
                executed_on=value.executed_on,
            )
            for value in executions
            if value.side is ExecutionSide.SELL
        )

        management_events = tuple(
            ManagementLevelFact(
                event_id=value.id,
                kind=value.event_type.value,
                effective_at=value.effective_at,
                numeric_value=value.numeric_value,
            )
            for value in management
        )

        final_exit_at = position.closed_at
        if position.closed_on is not None and exit_executions:
            final_exit_at = max(exit_executions, key=lambda value: value.executed_at).executed_at
        return TradeExitContext(
            workspace_id=workspace_id,
            trade_id=trade.id,
            product_id=trade.product_id,
            is_fully_closed=position.is_closed,
            full_exit_at=final_exit_at,
            full_exit_on=position.closed_on,
            realized_gross_pnl=position.realized_gross_pnl,
            executions=exit_executions,
            management_events=management_events,
        )


async def read_approval_window(
    session: AsyncSession,
    workspace_id: UUID,
    trade_plan_id: UUID | None,
    bound_version_id: UUID | None,
) -> ApprovalWindow:
    """One passive FT-007 window for both charts and historical crossings."""
    windows = approval_windows()
    row = (
        await session.execute(
            select(windows).where(
                windows.c.workspace_id == workspace_id,
                windows.c.id == bound_version_id,
                windows.c.trade_plan_id == trade_plan_id,
            )
        )
    ).one_or_none()
    return (
        ApprovalWindow(
            row.status, row.created_at, row.approved_at, row.superseded_at, row.entry_valid_until
        )
        if row is not None
        else ApprovalWindow(None, None, None, None, None)
    )


class SqlAlchemyHistoricalPlanningContextReader:
    def __init__(self, session: AsyncSession, *, trades: TradeReader | None = None) -> None:
        self._trades = trades if trades is not None else SqlAlchemyTradeRepository(session)
        self._session = session
        self._executions = SqlAlchemyExecutionRecordRepository(session)
        self._plans = SqlAlchemyTradePlanRepository(session)
        self._versions = SqlAlchemyTradePlanVersionRepository(
            session,
            self._plans,
        )

    async def get(
        self,
        *,
        workspace_id: UUID,
        trade_id: UUID,
    ) -> PlanningContext:
        trade = await self._trades.get(workspace_id, trade_id)

        if trade is None or trade.trade_plan_id is None or trade.trade_plan_version_id is None:
            return PlanningContext(
                trade_plan_id=None,
                trade_plan_version_id=None,
                original_stop=None,
                original_targets=(),
            )

        version = await self._versions.get(
            trade.trade_plan_id,
            trade.trade_plan_version_id,
        )
        window = await read_approval_window(
            self._session, workspace_id, trade.trade_plan_id, trade.trade_plan_version_id
        )
        timings = {
            window.assess(buy.executed_at, buy.executed_on, buy.execution_timezone)
            for buy in await self._executions.list_effective_for_trade(trade_id)
            if buy.side is ExecutionSide.BUY
        }
        if version is None or timings != {PurchaseTiming.VALID_AT_EXECUTION}:
            # Preserve the pin, but do not attribute an unproved level to the purchase.
            return PlanningContext(
                trade_plan_id=trade.trade_plan_id,
                trade_plan_version_id=trade.trade_plan_version_id,
                original_stop=None,
                original_targets=(),
            )

        return PlanningContext(
            trade_plan_id=trade.trade_plan_id,
            trade_plan_version_id=version.id,
            # This legacy aggregate receives stock OHLC without instrument and
            # currency provenance in its plan-threshold payload. Never feed an
            # explicitly bound price into that untyped comparison. The detailed
            # review/chart renders these exact price axes independently.
            original_stop=(
                version.invalidation.stop_price
                if version.invalidation.price_binding is None
                else None
            ),
            original_targets=tuple(
                target.price for target in version.targets if target.price_binding is None
            ),
        )


class SqlAlchemyHistoricalProductContextReader:
    def __init__(self, session: AsyncSession, *, trades: TradeReader | None = None) -> None:
        self._session = session
        self._trades = trades if trades is not None else SqlAlchemyTradeRepository(session)

    async def get(
        self,
        *,
        workspace_id: UUID,
        trade_id: UUID,
    ) -> ProductContext | None:
        trade = await self._trades.get(workspace_id, trade_id)
        if trade is None:
            return None

        if trade.product_evaluation_id is None:
            return await self._external_trade_context(
                workspace_id=workspace_id,
                warrant_id=trade.product_id,
            )

        evaluation = await self._session.scalar(
            select(ProductEvaluationModel).where(
                ProductEvaluationModel.id == trade.product_evaluation_id,
            )
        )
        if evaluation is None:
            return None

        warrant = await self._session.scalar(
            select(WarrantModel).where(
                WarrantModel.id == evaluation.warrant_id,
                WarrantModel.workspace_id == workspace_id,
            )
        )
        if warrant is None:
            return None

        terms = await self._session.scalar(
            select(WarrantTermsVersionModel).where(
                WarrantTermsVersionModel.id == evaluation.warrant_terms_version_id,
                WarrantTermsVersionModel.warrant_id == evaluation.warrant_id,
            )
        )
        if terms is None:
            return None

        return ProductContext(
            warrant_id=warrant.id,
            underlying_id=warrant.underlying_id,
            historical_warrant_terms_version_id=terms.id,
            maturity_date=terms.maturity_date,
            historical_underlying_listing_id=None,
        )

    async def _external_trade_context(
        self,
        *,
        workspace_id: UUID,
        warrant_id: UUID,
    ) -> ProductContext | None:
        warrant = await self._session.scalar(
            select(WarrantModel).where(
                WarrantModel.id == warrant_id,
                WarrantModel.workspace_id == workspace_id,
            )
        )
        if warrant is None:
            return None

        return ProductContext(
            warrant_id=warrant.id,
            underlying_id=warrant.underlying_id,
            historical_warrant_terms_version_id=None,
            maturity_date=None,
            historical_underlying_listing_id=None,
        )


class SqlAlchemyUnderlyingListingResolver:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._listings = SqlAlchemyListingRepository(session)
        self._documents = ProductReviewEvidenceReader(session)
        self._sessions = SessionEvidenceReader(session)

    async def resolve(
        self,
        *,
        workspace_id: UUID,
        product_context: ProductContext,
        observation_started_at: datetime,
        full_exit_date: date,
    ) -> UUID:
        if product_context.historical_underlying_listing_id is not None:
            listing = await self._listings.get(
                workspace_id,
                product_context.historical_underlying_listing_id,
            )
            if listing is None or listing.underlying_id != product_context.underlying_id:
                raise LookupError("historical underlying listing is not resolvable")
            return listing.id

        listings = await self._listings.list_for_underlying(
            workspace_id,
            product_context.underlying_id,
        )

        active_primary = [
            listing
            for listing in listings
            if listing.lifecycle_status is LifecycleStatus.ACTIVE and listing.is_primary
        ]

        if len(active_primary) > 1:
            raise ValueError("multiple active primary underlying listings")
        if not listings:
            raise LookupError("underlying primary listing is not resolvable")

        # ADR-S11-002: retain the primary path when there is no contradictory
        # document. A regional listing does not override an explicit reference.
        _, binding, facts, problems = await self._documents.reference_market_for_review(
            workspace_id=workspace_id,
            warrant_id=product_context.warrant_id,
            known_at=observation_started_at,
        )
        if binding is not None and (
            binding.underlying_id != product_context.underlying_id
            or (
                product_context.historical_warrant_terms_version_id is not None
                and product_context.historical_warrant_terms_version_id != binding.current_terms_id
            )
        ):
            raise LookupError("underlying or historical product terms mismatch")
        if problems and problems != ("PRODUCT_REVIEW_DOCUMENT_MISSING",):
            raise LookupError("underlying reference evidence is contradictory")
        if active_primary:
            primary = active_primary[0]
            if facts is None:
                return primary.id
            venue = await self._session.get(TradingVenueModel, primary.trading_venue_id)
            if (
                not facts.reference_venue_mic or (venue and venue.mic == facts.reference_venue_mic)
            ) and (
                not facts.underlying_currency or facts.underlying_currency == primary.currency_code
            ):
                return primary.id

        # The third path is only usable when one specific active listing is
        # independently pinned by the underlying's documented session history.
        if (
            binding is None
            or facts is None
            or not facts.underlying_isin
            or not facts.underlying_currency
            or not facts.reference_venue_mic
            or full_exit_date >= observation_started_at.date()
        ):
            raise LookupError("underlying alternative lacks reference evidence")
        current = await self._sessions.current(
            workspace_id=workspace_id,
            instrument_kind="UNDERLYING",
            instrument_id=product_context.underlying_id,
            known_at=observation_started_at,
        )
        pin = current.binding
        if (
            current.status != "AVAILABLE"
            or pin is None
            or pin.venue_mic != facts.reference_venue_mic
        ):
            raise LookupError("underlying alternative lacks a matching session binding")
        candidates = [
            value
            for value in listings
            if value.lifecycle_status is LifecycleStatus.ACTIVE
            and value.id == pin.listing_id
            and value.trading_venue_id == pin.trading_venue_id
            and value.underlying_id == product_context.underlying_id
            and value.currency_code == facts.underlying_currency
        ]
        if len(candidates) != 1:
            raise LookupError("underlying alternative is not uniquely bound")

        start = full_exit_date + timedelta(days=1)
        rows = await SqlAlchemyObservationMarketDataReader(self._session).list_range(
            workspace_id=workspace_id,
            listing_id=pin.listing_id,
            start_date=start,
            end_date=observation_started_at.date(),
        )
        dates = [row.trading_date for row in rows if row.quality_status == "VALID"][
            :FT011_V1_OBSERVATION_COUNT
        ]
        if len(dates) < FT011_V1_OBSERVATION_COUNT:
            raise LookupError("underlying alternative lacks valid post-exit observations")
        chain = await self._sessions.read(
            workspace_id=workspace_id,
            instrument_kind="UNDERLYING",
            instrument_id=product_context.underlying_id,
            expected_listing_id=pin.listing_id,
            known_at=observation_started_at,
            start_date=start,
            end_date=dates[-1],
        )
        if (
            chain.status != "COMPLETE"
            or chain.revision_id != current.revision_id
            or [day.session_date for day in chain.days if day.status == "SESSION"] != dates
            or any(
                interval.closes_at > observation_started_at
                for day in chain.days
                for interval in day.intervals
            )
        ):
            raise LookupError("underlying alternative has an incomplete session chain")
        return pin.listing_id


class SqlAlchemyObservationMarketDataReader:
    def __init__(self, session: AsyncSession) -> None:
        self._prices = SqlAlchemyDailyPriceRepository(session)
        self._listings = SqlAlchemyListingRepository(session)

    async def list_range(
        self,
        *,
        workspace_id: UUID,
        listing_id: UUID,
        start_date: date,
        end_date: date,
    ) -> tuple[DailyObservation, ...]:
        listing = await self._listings.get(workspace_id, listing_id)
        if listing is None:
            return ()
        rows = await self._prices.list_range(
            workspace_id,
            listing_id,
            start_date,
            end_date,
        )

        values = []
        for row in rows:
            if (
                row.listing_id != listing_id
                or row.price_type != PriceType.EOD
                or row.currency != listing.currency_code
            ):
                continue
            price = daily_price_to_domain(row)
            values.append(
                DailyObservation(
                    listing_id=price.listing_id,
                    trading_date=price.trading_date,
                    open=price.open,
                    high=price.high,
                    low=price.low,
                    close=price.close,
                    adjusted_close=price.adjusted_close,
                    quality_status=price.quality_status.value,
                )
            )

        return tuple(values)
