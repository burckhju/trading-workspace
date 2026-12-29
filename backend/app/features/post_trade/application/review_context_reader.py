"""One read-only database snapshot joining existing owner views for review."""

from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.features.analysis.domain.time_series import ChartComparison
from app.features.analysis.service.charts import ChartService
from app.features.market.persistence.chart_context import SqlAlchemyChartContextReader
from app.features.market.persistence.models import CurrencyModel, UnderlyingModel
from app.features.market_data.persistence.time_series import SqlAlchemyTimeSeriesReader
from app.features.market_data.service.quote_history import QuoteHistoryReader
from app.features.market_data.service.time_series import MAX_SERIES_POINTS
from app.features.performance.domain.closed_models import ClosedTradeReport
from app.features.performance.domain.models import (
    CurrencyReference,
    ExecutionSource,
    ReportSnapshot,
)
from app.features.performance.domain.report import ReportLimitExceeded
from app.features.performance.service.reader import RealizedGrossSnapshotReader
from app.features.performance.service.trade_result import (
    lifetime_report,
    lifetime_result,
)
from app.features.post_trade.application.read_adapters import (
    SqlAlchemyObservationMarketDataReader,
)
from app.features.post_trade.application.review_context_models import (
    PostTradeReviewContext,
    ReviewPlanContext,
    ReviewPlanStatus,
    ReviewRange,
)
from app.features.post_trade.application.review_context_projection import (
    CHART_TIMEZONE,
    booking_days,
    chart_day,
    known_plan_currency,
    price_levels,
)
from app.features.post_trade.domain.observation_metrics import select_observation_points
from app.features.post_trade.persistence.repositories import (
    SqlAlchemyPostTradeObservationRepository,
)
from app.features.product.persistence.models import WarrantModel
from app.features.trade_plan.domain.models import TradePlanVersion
from app.features.trade_plan.domain.purchase_time import ApprovalWindow
from app.features.trade_plan.persistence.approval_windows import approval_windows
from app.features.trade_plan.persistence.repositories import (
    SqlAlchemyTradePlanRepository,
    SqlAlchemyTradePlanVersionRepository,
)
from app.features.trade_position.domain.models import Trade
from app.features.trade_position.persistence.repositories import (
    SqlAlchemyPositionRepository,
    SqlAlchemyTradeManagementEventRepository,
)
from app.features.trade_position.service.price_history import (
    PositionPriceHistory,
    compose_price_history,
)


class SqlAlchemyPostTradeReviewContextReader:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def read(self, workspace_id: UUID, trade_id: UUID) -> PostTradeReviewContext | None:
        started = datetime.now(UTC)
        async with (
            AsyncSession(self._engine, expire_on_commit=False, autoflush=False) as session,
            session.begin(),
        ):
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
            await session.execute(text("SET LOCAL statement_timeout = '10000ms'"))
            # EUR only bootstraps the existing qualifier. A proved different
            # currency is selected below from these exact same facts, never FX.
            snapshot = await RealizedGrossSnapshotReader(
                self._engine, trade_id=trade_id
            ).read_in_session(session, workspace_id, "EUR", started_at=started)
            if not snapshot.trades:
                return None
            report = lifetime_report(snapshot)
            snapshot, report = await _native_currency(session, snapshot, report)
            trade = snapshot.trades[0].trade
            warrant = await session.scalar(
                select(WarrantModel).where(
                    WarrantModel.workspace_id == workspace_id,
                    WarrantModel.id == trade.product_id,
                )
            )
            underlying = (
                await session.scalar(
                    select(UnderlyingModel).where(
                        UnderlyingModel.workspace_id == workspace_id,
                        UnderlyingModel.id == warrant.underlying_id,
                    )
                )
                if warrant is not None
                else None
            )
            underlying_id = underlying.id if underlying else None
            planning = await _planning(session, trade, underlying_id)
            if planning.original is not None:
                planning = await _qualify_purchases(session, workspace_id, planning, report.sources)
            management = tuple(
                await SqlAlchemyTradeManagementEventRepository(session).list_for_trade(trade_id)
            )
            days = booking_days(report.sources)
            purchases = [
                chart_day(source)
                for source in report.sources
                if source.is_effective and source.side == "BUY"
            ]
            first = min((day for day in purchases if day is not None), default=None)
            item = report.items[0]
            full_exit = chart_day(item.closing_time) if item.closing_time else None
            end, underlying_history, gaps = await _underlying_history(
                session, trade, underlying_id, first, full_exit, started
            )
            if planning.original is not None:
                if not known_plan_currency(planning):
                    gaps.append("PLAN_CURRENCY_UNKNOWN")
                if first is not None and (
                    planning.original.created_at.astimezone(ZoneInfo(CHART_TIMEZONE)).date() > first
                ):
                    gaps.append("PLAN_RECORDED_AFTER_ENTRY")
            price_history = await _warrant_history(session, snapshot, report, started, first, end)
            if price_history is None or not price_history.series:
                gaps.append("WARRANT_HISTORY_MISSING")
            elif price_history.truncated:
                gaps.append("WARRANT_HISTORY_TRUNCATED")
            if any(
                source.is_effective and source.currency_resolution.currency_code is None
                for source in report.sources
            ):
                gaps.append("EXECUTION_CURRENCY_UNRESOLVED")
            if any(
                event.numeric_value is not None and event.price_binding is None
                for event in management
            ):
                gaps.append("MANAGEMENT_PRICE_BASIS_UNKNOWN")
            return PostTradeReviewContext(
                trade_id=trade.id,
                product_id=trade.product_id,
                product_name=snapshot.trades[0].product_name,
                underlying_id=underlying_id,
                underlying_name=underlying.name if underlying else None,
                origin=trade.origin.value,
                read_at=datetime.now(UTC),
                chart_timezone=CHART_TIMEZONE,
                range=ReviewRange(first, full_exit, end),
                executions=report.sources,
                result=lifetime_result(snapshot, report),
                planning=planning,
                management_events=management,
                levels=price_levels(
                    planning,
                    management,
                    product_id=trade.product_id,
                    underlying_id=underlying_id,
                ),
                booking_days=days,
                warrant_history=price_history,
                underlying_history=underlying_history,
                gaps=tuple(gaps),
            )


async def _native_currency(
    session: AsyncSession, snapshot: ReportSnapshot, report: ClosedTradeReport
) -> tuple[ReportSnapshot, ClosedTradeReport]:
    item = report.items[0]
    if item.currency_code is not None and item.currency_code != snapshot.currency.code:
        currency = await session.get(CurrencyModel, item.currency_code)
        if currency is None:
            raise ValueError("Confirmed execution currency has no reference")
        snapshot = replace(
            snapshot,
            currency=CurrencyReference(
                currency.code, currency.minor_unit, currency.reference_version
            ),
        )
        report = lifetime_report(snapshot)
    return snapshot, report


async def _planning(
    session: AsyncSession, trade: Trade, underlying_id: UUID | None
) -> ReviewPlanContext:
    original = None
    amendments: tuple[TradePlanVersion, ...] = ()
    plans = SqlAlchemyTradePlanRepository(session)
    status: ReviewPlanStatus = "AVAILABLE"
    instrument_id = None
    if trade.origin.value == "EXTERNAL":
        status = "EXTERNAL"
    elif trade.trade_plan_id is None:
        status = "MISSING_PLAN"
    else:
        plan = await plans.get(trade.workspace_id, trade.trade_plan_id)
        if plan is None:
            status = "MISSING_PLAN"
        elif plan.underlying_id != underlying_id or (
            plan.warrant_id is not None and plan.warrant_id != trade.product_id
        ):
            status = "IDENTITY_MISMATCH"
        else:
            instrument_id = plan.underlying_id
            versions = SqlAlchemyTradePlanVersionRepository(session, plans)
            original = (
                await versions.get(plan.id, trade.trade_plan_version_id)
                if trade.trade_plan_version_id is not None
                else None
            )
            if original is None:
                status = "MISSING_VERSION"
            else:
                amendments = tuple(
                    sorted(
                        (
                            version
                            for version in await versions.list(plan.id)
                            if version.version > original.version
                        ),
                        key=lambda version: version.version,
                    )
                )
    return ReviewPlanContext(
        status,
        trade.trade_plan_id,
        trade.trade_plan_version_id,
        original,
        amendments,
        instrument_id,
    )


async def _qualify_purchases(
    session: AsyncSession,
    workspace_id: UUID,
    planning: ReviewPlanContext,
    sources: tuple[ExecutionSource, ...],
) -> ReviewPlanContext:
    """Keep provenance even when time precision or historical validity is insufficient."""
    windows = approval_windows()
    row = (
        await session.execute(
            select(windows).where(
                windows.c.workspace_id == workspace_id,
                windows.c.id == planning.bound_version_id,
                windows.c.trade_plan_id == planning.trade_plan_id,
            )
        )
    ).one_or_none()
    window = (
        ApprovalWindow(
            row.status, row.created_at, row.approved_at, row.superseded_at, row.entry_valid_until
        )
        if row is not None
        else ApprovalWindow(None, None, None, None, None)
    )
    return replace(
        planning,
        approved_at=window.approved_at,
        superseded_at=window.superseded_at,
        purchase_timings={
            source.execution_id: window.assess(
                source.executed_at if source.time_precision == "TIMESTAMP" else None,
                source.executed_on,
                source.execution_timezone if source.time_precision == "DATE_ONLY" else None,
            )
            for source in sources
            if source.is_effective and source.side == "BUY"
        },
    )


async def _underlying_history(
    session: AsyncSession,
    trade: Trade,
    underlying_id: UUID | None,
    first: date | None,
    full_exit: date | None,
    now: datetime,
) -> tuple[date | None, ChartComparison | None, list[str]]:
    observation = await SqlAlchemyPostTradeObservationRepository(session).get_for_trade(
        trade.workspace_id, trade.id
    )
    if first is None or full_exit is None:
        return full_exit or first, None, ["TRADE_RANGE_UNRESOLVED"]
    if observation is None:
        return full_exit, None, ["OBSERVATION_NOT_STARTED"]
    context = SqlAlchemyChartContextReader(session)
    try:
        identity = await context.resolve(
            trade.workspace_id, f"listing:{observation.underlying_listing_id}"
        )
    except ValueError:
        return full_exit, None, ["UNDERLYING_LISTING_UNRESOLVED"]
    if identity.underlying_id != underlying_id:
        return full_exit, None, ["UNDERLYING_LISTING_MISMATCH"]
    rows = await SqlAlchemyObservationMarketDataReader(session).list_range(
        workspace_id=trade.workspace_id,
        listing_id=observation.underlying_listing_id,
        start_date=full_exit,
        end_date=now.date(),
    )
    if len(rows) > MAX_SERIES_POINTS:
        raise ReportLimitExceeded("Observation history exceeds the complete series limit")
    # Reuse FT-011's exact twenty-observation policy. The temporary midnight is
    # only a calendar selector input, never returned as an execution timestamp.
    points = select_observation_points(
        rows,
        full_exit_at=datetime.combine(full_exit, time.min),
        target_count=observation.target_observation_count,
    )
    end = points[-1].trading_date if points else full_exit
    history = await ChartService(
        context, SqlAlchemyTimeSeriesReader(session), today=lambda: now.date()
    ).historical_listing(trade.workspace_id, observation.underlying_listing_id, first, end)
    gaps = []
    if len(points) < observation.target_observation_count:
        gaps.append("OBSERVATION_INCOMPLETE")
    if not any(point.value is not None for series in history.series for point in series.points):
        gaps.append("UNDERLYING_HISTORY_MISSING")
    return end, history, gaps


async def _warrant_history(
    session: AsyncSession,
    snapshot: ReportSnapshot,
    report: ClosedTradeReport,
    now: datetime,
    first: date | None,
    end: date | None,
) -> PositionPriceHistory | None:
    trade = snapshot.trades[0].trade
    position = await SqlAlchemyPositionRepository(session).get_for_trade(
        trade.workspace_id, trade.id
    )
    if position is None:
        return None
    history = await QuoteHistoryReader(session).prices(
        trade.workspace_id, trade.product_id, now=now
    )
    if history is None:
        return None
    sources = {source.execution_id: source for source in report.sources}
    executions = tuple(
        replace(fact.to_domain(), currency_resolution=sources[fact.id].currency_resolution)
        for fact in snapshot.executions
        if sources[fact.id].is_effective
    )
    composed = compose_price_history(position, executions, history, include_all_executions=True)
    zone = ZoneInfo(CHART_TIMEZONE)
    # A missing course stays missing. Only existing quote observations enter a
    # series; actual executions remain separate events, including date-only buys.
    series = tuple(
        replace(
            item,
            points=tuple(
                point
                for point in item.points
                if (first is None or point.observed_at.astimezone(zone).date() >= first)
                and (end is None or point.observed_at.astimezone(zone).date() <= end)
            ),
        )
        for item in composed.series
    )
    return replace(
        composed,
        window_start=datetime.combine(first, time.min, tzinfo=zone) if first else None,
        window_end=(
            min(
                now,
                datetime.combine(end + timedelta(days=1), time.min, tzinfo=zone)
                - timedelta(microseconds=1),
            )
            if end
            else now
        ),
        series=tuple(item for item in series if item.points),
    )
