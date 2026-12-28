"""Review source boundaries: exact versions, date precision and separate axes."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from tests.unit.backend.features.performance.fixtures import (
    confirmed,
    snapshot,
    trade_fact,
)
from tests.unit.backend.features.performance.test_lifetime_trade_result import (
    year_boundary_facts,
)
from tests.unit.backend.features.trade_plan.test_application_service import version

from app.features.market_data.service.warrant_price_history import WarrantPriceHistory
from app.features.performance.service.trade_result import lifetime_report
from app.features.post_trade.application.review_context_models import ReviewPlanContext
from app.features.post_trade.application.review_context_projection import (
    booking_days,
    price_levels,
)
from app.features.post_trade.application.review_context_reader import (
    _native_currency,
    _planning,
)
from app.features.trade_plan.domain.enums import TradePlanStatus
from app.features.trade_position.domain.enums import (
    TradeManagementEventType,
    TradeOrigin,
)
from app.features.trade_position.domain.models import TradeManagementEvent
from app.features.trade_position.domain.price_binding import PriceBasis, PriceBinding
from app.features.trade_position.domain.projector import PositionProjector
from app.features.trade_position.service.price_history import compose_price_history

NOW = datetime(2026, 2, 1, 12, tzinfo=UTC)
MODULE = "app.features.post_trade.application.review_context_reader"


def test_calendar_bookings_keep_known_date_and_timestamp_never_appears_for_date_only():
    facts = year_boundary_facts()
    report = lifetime_report(snapshot(facts))
    days = booking_days(report.sources)
    assert all(day.plottable for day in days)
    assert [day.chart_date for day in days] == [
        date(2025, 12, 20),
        date(2025, 12, 22),
        date(2025, 12, 29),
        date(2026, 1, 3),
        date(2026, 1, 7),
    ]
    assert report.sources[0].executed_at is None
    assert report.sources[0].time_precision == "DATE_ONLY"
    assert report.sources[1].executed_at is not None
    assert report.sources[1].time_precision == "TIMESTAMP"
    unknown = lifetime_report(snapshot(facts, confirmations=()))
    unknown_days = booking_days(unknown.sources)
    assert all(not day.plottable and day.reason == "CURRENCY_UNKNOWN" for day in unknown_days)
    assert unknown_days[0].chart_date == date(2025, 12, 20)


def test_superseded_bookings_keep_sources_but_never_become_actual_markers():
    facts = year_boundary_facts()
    changed = replace(facts[2], id=UUID(int=106), supersedes_execution_id=facts[2].id)
    report = lifetime_report(snapshot((*facts, changed), confirmations=(confirmed(facts[0]),)))
    days = {day.event_id: day for day in booking_days(report.sources)}
    assert days[facts[2].id].plottable is False
    assert days[facts[2].id].reason == "SUPERSEDED_EXECUTION"
    assert days[changed.id].plottable is True


def test_lifetime_bookings_survive_empty_quote_history_and_later_collection_window():
    basis = snapshot(year_boundary_facts())
    report = lifetime_report(basis)
    sources = {source.execution_id: source for source in report.sources}
    facts = tuple(
        replace(fact.to_domain(), currency_resolution=sources[fact.id].currency_resolution)
        for fact in basis.executions
    )
    position = PositionProjector.project(
        id=uuid4(), trade=basis.trades[0].trade, executions=list(facts)
    )
    history = WarrantPriceHistory(
        position.product_id,
        None,
        NOW - timedelta(days=1),
        NOW,
        NOW,
        0,
        0,
        False,
        {},
        (),
    )
    result = compose_price_history(position, facts, history, include_all_executions=True)
    assert result.series == ()
    assert [event.id for event in result.events] == [fact.id for fact in facts]
    assert result.events[0].occurred_at is None
    assert result.events[0].executed_on == date(2025, 12, 20)
    assert result.events[1].occurred_at is not None
    # Existing operational-chart default stays restricted to its selected window.
    assert compose_price_history(position, facts, history).events == ()


def _planned_trade(origin):
    trade = trade_fact().trade
    return replace(
        trade,
        origin=origin,
        trade_plan_id=uuid4(),
        trade_plan_version_id=uuid4(),
        product_selection_id=uuid4() if origin is TradeOrigin.WORKSPACE_SELECTION else None,
        product_evaluation_id=uuid4() if origin is TradeOrigin.WORKSPACE_SELECTION else None,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("origin", [TradeOrigin.WORKSPACE_SELECTION, TradeOrigin.WORKSPACE_PLAN])
async def test_bound_plan_version_is_preserved_and_amendment_never_replaces_it(origin):
    trade = _planned_trade(origin)
    underlying_id = uuid4()
    original = replace(
        version(trade.trade_plan_id, trade.created_by),
        id=trade.trade_plan_version_id,
        created_at=datetime(2025, 12, 19, 12, tzinfo=UTC),
        status=TradePlanStatus.SUPERSEDED,
    )
    later = replace(
        version(trade.trade_plan_id, trade.created_by, number=2, previous=original.id),
        thesis="Spätere Änderung",
        created_at=NOW,
    )
    plans = MagicMock()
    plans.get = AsyncMock(
        return_value=SimpleNamespace(
            id=trade.trade_plan_id,
            underlying_id=underlying_id,
            warrant_id=trade.product_id,
        )
    )
    versions = MagicMock()
    versions.get = AsyncMock(return_value=original)
    versions.list = AsyncMock(return_value=[later, original])
    with (
        patch(f"{MODULE}.SqlAlchemyTradePlanRepository", return_value=plans),
        patch(f"{MODULE}.SqlAlchemyTradePlanVersionRepository", return_value=versions),
    ):
        result = await _planning(MagicMock(), trade, underlying_id)
    assert result.status == "AVAILABLE"
    assert result.original == original
    assert result.amendments == (later,)
    versions.get.assert_awaited_once_with(trade.trade_plan_id, trade.trade_plan_version_id)
    versions.latest.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "problem", ["missing_version", "missing_plan", "wrong_product", "wrong_underlying"]
)
@pytest.mark.parametrize("origin", [TradeOrigin.WORKSPACE_SELECTION, TradeOrigin.WORKSPACE_PLAN])
async def test_missing_or_misbound_plan_never_falls_back_to_latest(problem, origin):
    trade, underlying_id = _planned_trade(origin), uuid4()
    plan = SimpleNamespace(
        id=trade.trade_plan_id, underlying_id=underlying_id, warrant_id=trade.product_id
    )
    if problem == "wrong_product":
        plan.warrant_id = uuid4()
    if problem == "wrong_underlying":
        plan.underlying_id = uuid4()
    plans = MagicMock()
    plans.get = AsyncMock(return_value=None if problem == "missing_plan" else plan)
    versions = MagicMock()
    versions.get = AsyncMock(return_value=None)
    with (
        patch(f"{MODULE}.SqlAlchemyTradePlanRepository", return_value=plans),
        patch(f"{MODULE}.SqlAlchemyTradePlanVersionRepository", return_value=versions),
    ):
        result = await _planning(MagicMock(), trade, underlying_id)
    assert result.original is None and result.amendments == ()
    assert result.status == {
        "missing_version": "MISSING_VERSION",
        "missing_plan": "MISSING_PLAN",
    }.get(problem, "IDENTITY_MISMATCH")
    versions.latest.assert_not_called()
    versions.list.assert_not_called()


@pytest.mark.asyncio
async def test_external_trade_has_usable_explicit_no_plan_state():
    result = await _planning(MagicMock(), trade_fact().trade, uuid4())
    assert result.status == "EXTERNAL"
    assert result.original is None and result.bound_version_id is None


def test_plan_levels_belong_to_underlying_and_management_requires_matching_binding():
    underlying, product = uuid4(), uuid4()
    original = replace(version(uuid4(), uuid4()), created_at=NOW - timedelta(days=40))
    planning = ReviewPlanContext(
        "AVAILABLE", original.trade_plan_id, original.id, original, (), underlying
    )

    def event(value, binding=None):
        return TradeManagementEvent(
            id=uuid4(),
            trade_id=uuid4(),
            event_type=TradeManagementEventType.STOP_CHANGED,
            effective_at=NOW,
            recorded_at=NOW,
            recorded_by=uuid4(),
            numeric_value=Decimal(value),
            price_binding=binding,
        )

    warrant_stop = event("1.50", PriceBinding(PriceBasis.WARRANT, product, "EUR"))
    unknown_stop = event("90")
    wrong_stop = event("91", PriceBinding(PriceBasis.UNDERLYING, uuid4(), "EUR"))
    levels = price_levels(
        planning,
        (warrant_stop, unknown_stop, wrong_stop),
        product_id=product,
        underlying_id=underlying,
    )
    plan_levels = [level for level in levels if level.source == "ORIGINAL_PLAN"]
    assert len(plan_levels) == 3
    assert all(
        level.price_basis == "UNDERLYING"
        and level.instrument_id == underlying
        and level.currency == "EUR"
        for level in plan_levels
    )
    changes = [level for level in levels if level.source == "MANAGEMENT"]
    assert len(changes) == 1
    assert changes[0].value == Decimal("1.50")
    assert changes[0].price_basis == "WARRANT" and changes[0].instrument_id == product
    assert changes[0].effective_until == NOW.date()
    assert (
        next(level for level in plan_levels if level.kind == "STOP").effective_until == NOW.date()
    )
    assert next(level for level in plan_levels if level.kind == "TARGET").effective_until is None

    closing_time = lifetime_report(snapshot(year_boundary_facts())).items[0].closing_time
    assert closing_time.time_precision == "DATE_ONLY"
    same_day = replace(
        warrant_stop, effective_at=closing_time.possible_start_at + timedelta(hours=4)
    )
    clipped = price_levels(
        planning,
        (same_day,),
        product_id=product,
        underlying_id=underlying,
        closing_time=closing_time,
    )
    assert [level.effective_until for level in clipped if level.kind == "STOP"] == [
        closing_time.executed_on
    ]
    precise = replace(
        closing_time,
        time_precision="TIMESTAMP",
        executed_at=same_day.effective_at - timedelta(seconds=1),
    )
    unchanged = price_levels(
        planning, (same_day,), product_id=product, underlying_id=underlying, closing_time=precise
    )
    assert [level.effective_until for level in unchanged if level.kind == "STOP"] == [None]

    ambiguous_plan = replace(original, entry=replace(original.entry, currency="€"))
    ambiguous = replace(planning, original=ambiguous_plan)
    assert price_levels(ambiguous, (), product_id=product, underlying_id=underlying) == ()


@pytest.mark.asyncio
async def test_native_currency_selection_reuses_exact_snapshot_without_conversion():
    facts = year_boundary_facts()
    basis = snapshot(facts, confirmations=(confirmed(facts[0], "USD"),))
    report = lifetime_report(basis)
    assert report.items[0].group == "OTHER_CURRENCY"
    session = MagicMock()
    session.get = AsyncMock(
        return_value=SimpleNamespace(code="USD", minor_unit=2, reference_version="synthetic")
    )
    native, qualified = await _native_currency(session, basis, report)
    assert native.executions is basis.executions and native.confirmations is basis.confirmations
    assert native.currency.code == "USD"
    assert qualified.items[0].group == "QUALIFIED"
    assert Decimal(qualified.items[0].realized_gross_pnl) == 50


@pytest.mark.parametrize("warrant_currency", ["CHF", "EUR"])
def test_explicit_mixed_plan_axes_preserve_warrant_currency_and_reject_wrong_product(
    warrant_currency,
):
    underlying, product = uuid4(), uuid4()
    v = version(uuid4(), uuid4())
    bound = replace(
        v,
        invalidation=replace(
            v.invalidation,
            stop_price=Decimal("1.5"),
            price_binding=PriceBinding(PriceBasis.WARRANT, product, warrant_currency),
        ),
        targets=(
            replace(
                v.targets[0],
                price_binding=PriceBinding(PriceBasis.UNDERLYING, underlying, "EUR"),
            ),
        ),
    )
    plan = ReviewPlanContext("AVAILABLE", bound.trade_plan_id, bound.id, bound, (), underlying)
    levels = price_levels(plan, (), product_id=product, underlying_id=underlying)
    assert [(level.price_basis, level.currency) for level in levels] == [
        ("UNDERLYING", "EUR"),
        ("WARRANT", warrant_currency),
        ("UNDERLYING", "EUR"),
    ]
    assert len(price_levels(plan, (), product_id=uuid4(), underlying_id=underlying)) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        ("approved", None),
        ("after", "PLAN_RECORDED_AFTER_ENTRY"),
        ("same_day", "PLAN_TIME_UNRESOLVED"),
        ("same_day_precise", None),
        ("late_approval", "PLAN_TIME_UNRESOLVED"),
        ("superseded_before", "PLAN_TIME_UNRESOLVED"),
        ("superseded_later", None),
        ("no_approval", "PLAN_TIME_UNRESOLVED"),
    ],
)
async def test_approval_window_at_purchase_keeps_exact_historical_version(scenario, expected):
    from app.features.post_trade.application import plan_timing
    from app.features.trade_position.domain.enums import ExecutionSide

    original = replace(
        version(uuid4(), uuid4()),
        created_at=NOW - timedelta(days=2),
        status=(
            TradePlanStatus.SUPERSEDED
            if scenario.startswith("superseded")
            else TradePlanStatus.APPROVED
        ),
    )
    if scenario == "after":
        original = replace(original, created_at=NOW + timedelta(days=1))
    precise = scenario == "same_day_precise"
    buy = SimpleNamespace(
        side=ExecutionSide.BUY,
        executed_at=NOW,
        executed_on=None if precise else NOW.date(),
        execution_timezone=None if precise else "Europe/Berlin",
    )
    approved = NOW - timedelta(days=1)
    if scenario in ("same_day", "same_day_precise"):
        approved = NOW - timedelta(hours=1)
    if scenario == "late_approval":
        approved = NOW + timedelta(days=1)
    approval = SimpleNamespace(
        approved_at=approved,
        trade_plan_id=original.trade_plan_id,
        trade_plan_version_id=original.id,
        version=original.version,
    )
    event = SimpleNamespace(
        trade_plan_id=original.trade_plan_id,
        event_type="TRADE_PLAN_SUPERSEDED",
        occurred_at=(
            NOW + timedelta(days=1) if scenario == "superseded_later" else NOW - timedelta(days=1)
        ),
    )
    with (
        patch.object(
            plan_timing.SqlAlchemyExecutionRecordRepository,
            "list_effective_for_trade",
            return_value=[buy],
        ),
        patch.object(
            plan_timing.SqlAlchemyTradePlanApprovalRepository,
            "get_for_version",
            return_value=None if scenario == "no_approval" else approval,
        ),
        patch.object(
            plan_timing.SqlAlchemyTradePlanEventRepository, "list_for_version", return_value=[event]
        ),
    ):
        assert await plan_timing.plan_time_gap(MagicMock(), uuid4(), original) == expected
