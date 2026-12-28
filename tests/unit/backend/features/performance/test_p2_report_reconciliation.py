"""Reconcile both existing readers on one materialization. No new report arithmetic."""

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from tests.unit.backend.features.performance.fixtures import (
    RECORDED,
    SEPTEMBER,
    confirmed,
    execution,
    reference,
    snapshot,
    trade_fact,
)

from app.features.performance.domain.closed_report import build_closed_report
from app.features.performance.domain.models import SellItem
from app.features.performance.domain.report import build_report

OCTOBER = replace(SEPTEMBER, from_date=date(2026, 10, 1), to_date=date(2026, 10, 31))
LIFETIME = replace(OCTOBER, from_date=date(2026, 8, 1))


@pytest.mark.parametrize("corrected", [False, True])
def test_one_snapshot_reconciles_every_lifetime_sell_once_across_months(corrected: bool) -> None:
    facts = reference()
    old = facts[4]
    correction = replace(
        old,
        id=UUID(int=107),
        recorded_at=RECORDED + timedelta(hours=1),
        supersedes_execution_id=old.id,
        price_per_unit=Decimal("3.00"),
    )
    # A second trade has a partial October sale but no full exit.
    other = trade_fact(2)
    buy = execution(201, "BUY", 5, "1.00", "2026-09-10", trade=other)
    partial = execution(202, "SELL", 2, "2.00", "2026-10-05", trade=other)
    inputs = snapshot(
        (*facts, buy, partial),
        confirmations=(confirmed(facts[0]), confirmed(buy)),
        trades=(trade_fact(), other),
    )
    before = build_closed_report(inputs, OCTOBER)
    if corrected:
        inputs = replace(
            inputs,
            executions=(*inputs.executions, correction),
            read_started_at=RECORDED + timedelta(hours=2),
            read_completed_at=RECORDED + timedelta(hours=2),
        )
    sales = build_report(inputs, LIFETIME)
    month = build_report(inputs, OCTOBER)
    cohort = build_closed_report(inputs, OCTOBER)
    assert sales.sources == month.sources == cohort.sources
    assert (before.basis.id != cohort.basis.id) is corrected
    assert before.summary.total == "50.00"
    assert cohort.summary.total == ("70.00" if corrected else "50.00")
    assert cohort.counts.qualified == cohort.counts.open == 1
    assert month.counts.usable == 2
    assert month.summary.total == "32.00"
    assert sales.summary.total == ("72.00" if corrected else "52.00")

    closed = next(item for item in cohort.items if item.group == "QUALIFIED")
    rows = [item for item in sales.items if item.trade_id == closed.trade_id]
    contributions = closed.sell_contributions
    expected = [102, 103, 107 if corrected else 105, 106]
    assert [row.execution_id.int for row in rows] == expected
    assert [part.execution_id.int for part in contributions] == expected
    for row, part in zip(rows, contributions, strict=True):
        assert row.status == part.status == "USABLE"
        assert row.product_id == closed.product_id
        assert row.quantity == part.quantity
        assert row.time_precision == part.time_precision
        assert row.executed_on == part.executed_on
        assert row.execution_timezone == part.execution_timezone
        assert row.price_per_unit == part.price_per_unit
        assert row.average_cost_per_unit == part.average_cost_per_unit
        assert row.realized_gross_pnl_delta == part.realized_gross_pnl_delta
        assert row.cost_basis_execution_ids == part.cost_basis_execution_ids
        assert row.currency_confirmation_ids == part.currency_confirmation_ids
        assert row.currency_code == part.currency_code == "EUR"
        assert row.open_quantity_after == part.open_quantity_after
    original = next(source for source in sales.sources if source.execution_id == old.id)
    assert original.price_per_unit == "2.50"
    assert original.is_effective is not corrected
    assert original.superseded_by_execution_id == (correction.id if corrected else None)


def test_equal_amounts_are_distinct_receipts_even_on_the_same_day() -> None:
    buy = execution(1, "BUY", 4, "3", "2026-09-01")
    first = execution(2, "SELL", 2, "3", "2026-09-02")
    last = replace(first, id=UUID(int=3), recorded_at=RECORDED + timedelta(seconds=1))
    inputs = replace(
        snapshot((buy, first, last), confirmations=(confirmed(buy),)),
        read_started_at=last.recorded_at,
        read_completed_at=last.recorded_at,
    )
    sales = build_report(inputs, SEPTEMBER)
    closed = build_closed_report(inputs, SEPTEMBER)
    assert [row.execution_id for row in sales.items] == [first.id, last.id]
    assert sales.summary.status == closed.summary.status == "COMPLETE"
    assert sales.summary.total == closed.summary.total == "0"
    assert closed.counts.neutral == closed.statistics.population == 1
    assert closed.statistics.win_rate.raw == "0"
    assert closed.statistics.gross_profit_factor.raw is None


def test_foreign_currency_missing_basis_and_empty_do_not_become_a_neutral_trade() -> None:
    facts = reference()
    usd = snapshot(facts, confirmations=(confirmed(facts[0], "USD"),))
    # EUR report currency filters, even though no EUR execution exists.
    for view in (build_report, build_closed_report):
        excluded = view(usd, OCTOBER)
        assert excluded.summary.status == "EMPTY" and excluded.summary.total == "0"
        missing = view(snapshot(facts, confirmations=()), OCTOBER)
        assert missing.summary.status == "NOT_COMPUTABLE"
        assert missing.summary.total is missing.summary.subtotal is None
    mixed = snapshot(facts, confirmations=(confirmed(facts[0]), confirmed(facts[1], "USD")))
    assert build_report(mixed, OCTOBER).summary.total == "30.00"
    blocked = build_closed_report(mixed, OCTOBER)
    assert blocked.summary.status == "NOT_COMPUTABLE"
    assert blocked.items[0].reasons == ("CURRENCY_MIXED",)
    assert blocked.statistics.population is blocked.statistics.win_rate.raw is None


def test_missing_purchase_history_with_explicit_sell_currency_has_no_cost_basis() -> None:
    orphan = execution(101, "SELL", 1, "7", "2026-09-11")
    inputs = snapshot((orphan,))
    sales = build_report(inputs, SEPTEMBER)
    closed = build_closed_report(inputs, SEPTEMBER)
    assert sales.summary.status == closed.summary.status == "NOT_COMPUTABLE"
    assert sales.items[0].reasons == ("HISTORY_INVALID",)
    assert sales.items[0].average_cost_per_unit is None
    assert closed.counts.history_unresolved == 1
    assert closed.statistics.population is None


# A proposed, intentionally test-only scenario. All market facts below are synthetic.
AT = datetime(2026, 9, 15, 11, tzinfo=UTC)


@dataclass(frozen=True)
class BidAtHorizon:
    product_id: UUID
    bid: Decimal | None
    units: int | None
    original_at: datetime = AT
    known_at: datetime = AT
    currency: str = "EUR"
    source: str = "synthetic-original-bid"
    open_session: bool = True
    same_terms_and_scale: bool = True


def _hypothetical_difference(sale: SellItem, quote: BidAtHorizon) -> Decimal | None:
    """Gross proceeds difference at one predeclared instant, never a new fill or P&L."""
    if (
        sale.status != "USABLE"
        or sale.open_quantity_after != 0
        or sale.executed_at is None
        or sale.executed_at >= AT
        or sale.price_per_unit is None
        or quote.product_id != sale.product_id
        or not quote.source
        or not quote.open_session
        or not quote.same_terms_and_scale
        or quote.currency != sale.currency_code
        or quote.original_at != AT
        or quote.known_at != AT
        or quote.bid is None
        or not quote.bid.is_finite()
        or quote.bid <= 0
        or quote.units is None
        or quote.units < sale.quantity
    ):
        return None
    return (quote.bid - Decimal(sale.price_per_unit)) * sale.quantity


def test_hypothetical_bid_requires_the_whole_exit_size_and_leaves_actual_sale_unchanged() -> None:
    buy = execution(1, "BUY", 8, "2", "2026-09-10", zone=None)
    partial = execution(2, "SELL", 3, "4", "2026-09-11", zone=None)
    exit_sale = execution(3, "SELL", 5, "3", "2026-09-14", zone=None)
    inputs = snapshot((buy, partial, exit_sale))
    report = build_report(inputs, SEPTEMBER)
    early, last = report.items
    quote = BidAtHorizon(last.product_id, Decimal("3.25"), 5)
    assert _hypothetical_difference(early, quote) is None
    assert _hypothetical_difference(last, quote) == Decimal("1.25")
    assert _hypothetical_difference(last, replace(quote, bid=Decimal("3"))) == 0
    assert _hypothetical_difference(last, replace(quote, bid=Decimal("2.50"))) == Decimal("-2.5")
    for gap in (
        replace(quote, units=4),
        replace(quote, units=None),
        replace(quote, bid=None),
        replace(quote, bid=Decimal("NaN")),
        replace(quote, currency="USD"),
        replace(quote, product_id=UUID(int=99)),
        replace(quote, original_at=AT - timedelta(days=1)),
        replace(quote, known_at=AT + timedelta(days=1)),
        replace(quote, source=""),
        replace(quote, open_session=False),
        replace(quote, same_terms_and_scale=False),
    ):
        assert _hypothetical_difference(last, gap) is None
    assert report.summary.total == build_closed_report(inputs, SEPTEMBER).summary.total == "11"
    assert report.basis.id == build_report(inputs, SEPTEMBER).basis.id
