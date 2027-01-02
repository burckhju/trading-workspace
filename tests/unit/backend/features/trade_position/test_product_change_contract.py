"""PB-017 decision examples against existing owners, with no switch write path."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest

from app.features.post_trade.application.ports import DailyObservation
from app.features.post_trade.domain.observation_metrics import select_observation_points
from app.features.trade_position.domain.currency import (
    ExecutionCurrencyConfirmation,
    ExecutionCurrencySource,
)
from app.features.trade_position.domain.currency_resolution import resolve_execution_currencies
from app.features.trade_position.domain.enums import ExecutionSide, TradeOrigin
from app.features.trade_position.domain.models import ExecutionRecord, Trade
from app.features.trade_position.domain.projector import PositionProjector
from app.features.trade_position.domain.timeline import compose_trade_timeline, ft011_eligibility

T0 = datetime(2026, 8, 17, 10, tzinfo=UTC)
ACTOR = UUID(int=1)
SOURCE = Trade(
    id=UUID(int=2),
    workspace_id=UUID(int=3),
    product_id=UUID(int=4),
    origin=TradeOrigin.WORKSPACE_PLAN,
    trade_plan_id=UUID(int=5),
    trade_plan_version_id=UUID(int=6),
    created_at=T0,
    created_by=ACTOR,
)
DESTINATION = replace(
    SOURCE,
    id=UUID(int=7),
    product_id=UUID(int=8),
    trade_plan_id=UUID(int=9),
    trade_plan_version_id=UUID(int=10),
    created_at=T0 + timedelta(days=2),
)


def execution(trade, day, quantity, price, side=ExecutionSide.BUY):
    at = T0 + timedelta(days=day)
    return ExecutionRecord(
        id=UUID(int=20 + day),
        trade_id=trade.id,
        product_id=trade.product_id,
        side=side,
        quantity=quantity,
        price_per_unit=Decimal(price),
        executed_at=at,
        recorded_at=at,
        recorded_by=ACTOR,
    )


INITIAL = execution(SOURCE, 0, 10, "2.00")
SALE = execution(SOURCE, 1, 10, "2.50", ExecutionSide.SELL)
PURCHASE = execution(DESTINATION, 2, 7, "3.00")


def project(trade, *facts):
    return PositionProjector.project_with_trace(
        id=UUID(int=100 + trade.id.int), trade=trade, executions=list(facts)
    )


def test_partial_switch_preserves_source_pool_and_independent_new_cost():
    partial = replace(SALE, quantity=4)
    source = project(SOURCE, INITIAL, partial)
    target = project(DESTINATION, PURCHASE)
    assert source.ordered_executions == (INITIAL, partial)
    assert target.ordered_executions == (PURCHASE,)
    assert source.position.open_quantity == 6
    assert source.position.cost_basis == Decimal("12.00")
    assert source.position.realized_gross_pnl == Decimal("2.00")
    assert target.position.open_quantity == 7
    assert target.position.cost_basis == Decimal("21.00")
    assert target.position.realized_gross_pnl == 0
    assert not ft011_eligibility(source.position).eligible
    assert not ft011_eligibility(target.position).eligible


def test_full_exit_controls_observation_even_without_a_target_purchase():
    source = project(SOURCE, INITIAL, SALE)
    assert source.position.open_quantity == 0
    assert source.position.closed_at == SALE.executed_at
    assert ft011_eligibility(source.position).eligible
    # A missing receipt never supplies the second leg.
    with pytest.raises(ValueError, match="requires execution history"):
        project(DESTINATION)
    exit_day = DailyObservation(
        UUID(int=60),
        SALE.executed_at.date(),
        Decimal(10),
        Decimal(10),
        Decimal(10),
        Decimal(10),
        None,
        "GOOD",
    )
    next_day = replace(exit_day, trading_date=PURCHASE.executed_at.date())
    assert select_observation_points(
        [exit_day, next_day], full_exit_at=source.position.closed_at, target_count=20
    ) == (next_day,)


def test_purchase_alone_leaves_original_risk_open_and_cannot_mutate_the_source_product():
    source = project(SOURCE, INITIAL)
    assert source.position.open_quantity == 10
    assert not ft011_eligibility(source.position).eligible
    assert project(DESTINATION, PURCHASE).position.open_quantity == 7
    with pytest.raises(ValueError, match="does not belong to trade"):
        project(SOURCE, INITIAL, PURCHASE)
    with pytest.raises(ValueError, match="product does not match trade"):
        project(SOURCE, INITIAL, replace(PURCHASE, trade_id=SOURCE.id))


def test_corrected_sale_reopens_source_without_rewriting_the_original_or_destination():
    corrected = replace(
        SALE,
        id=UUID(int=31),
        quantity=8,
        supersedes_execution_id=SALE.id,
        recorded_at=T0 + timedelta(days=3),
    )
    # The projector consumes already effective facts. The audit timeline retains both.
    timeline = compose_trade_timeline(
        trade_id=SOURCE.id, executions=[INITIAL, SALE, corrected], management_events=[]
    )
    assert [(row.id, row.quantity, row.supersedes_id) for row in timeline[1:]] == [
        (SALE.id, 10, None),
        (corrected.id, 8, SALE.id),
    ]
    assert ft011_eligibility(project(SOURCE, INITIAL, SALE).position).eligible
    reopened = project(SOURCE, INITIAL, corrected).position
    assert reopened.open_quantity == 2
    assert reopened.cost_basis == Decimal("4.00")
    assert not ft011_eligibility(reopened).eligible
    assert project(DESTINATION, PURCHASE).position.cost_basis == Decimal("21.00")


def test_cancelled_purchase_is_not_a_sale_and_does_not_reverse_the_other_leg():
    target = replace(project(DESTINATION, PURCHASE).position, is_cancelled=True)
    assert not ft011_eligibility(target).eligible
    assert target.closed_at is None
    assert ft011_eligibility(project(SOURCE, INITIAL, SALE).position).eligible


def confirmation(fact, currency):
    return ExecutionCurrencyConfirmation(
        id=UUID(int=1000 + fact.id.int),
        workspace_id=SOURCE.workspace_id,
        trade_id=fact.trade_id,
        execution_id=fact.id,
        currency_code=currency,
        source=ExecutionCurrencySource.USER_CONFIRMED,
        note=None,
        confirmed_at=fact.recorded_at,
        confirmed_by=ACTOR,
        supersedes_confirmation_id=None,
        request_id=UUID(int=2000 + fact.id.int),
        request_fingerprint="synthetic",
    )


def test_fees_remain_external_and_currencies_do_not_cross_the_link():
    # Synthetic statement fees are outside the approved gross-only owner contract.
    fees = {SALE.id: Decimal("1.20"), PURCHASE.id: Decimal("0.50")}
    current = {INITIAL.id: confirmation(INITIAL, "EUR")}
    unknown = resolve_execution_currencies(
        trade=DESTINATION, executions=[PURCHASE], current=current
    )
    assert unknown[PURCHASE.id].currency_code is None
    current[PURCHASE.id] = confirmation(PURCHASE, "USD")
    old = resolve_execution_currencies(trade=SOURCE, executions=[INITIAL, SALE], current=current)
    new = resolve_execution_currencies(trade=DESTINATION, executions=[PURCHASE], current=current)
    assert old[SALE.id].currency_code == "EUR"
    assert new[PURCHASE.id].currency_code == "USD"
    proceeds = project(SOURCE, INITIAL, SALE).position.realized_gross_pnl
    assert proceeds == Decimal("5.00")
    assert proceeds != SALE.gross_amount - INITIAL.gross_amount - fees[SALE.id]
    new_cost = project(DESTINATION, PURCHASE).position.cost_basis
    assert new_cost == Decimal("21.00")
    assert new_cost != PURCHASE.gross_amount + fees[PURCHASE.id]
