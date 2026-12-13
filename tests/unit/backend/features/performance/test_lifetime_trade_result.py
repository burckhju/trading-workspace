"""Independent cross-year amounts for the review's existing closed-report owner."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from tests.unit.backend.features.performance.fixtures import (
    confirmed,
    execution,
    snapshot,
    trade_fact,
)

from app.features.performance.domain.closed_report import build_closed_report
from app.features.performance.domain.models import ReportFilters
from app.features.performance.domain.report import build_report
from app.features.performance.service.trade_result import (
    lifetime_report,
    lifetime_result,
)


def year_boundary_facts():
    return (
        execution(101, "BUY", 100, "2", "2025-12-20"),
        execution(102, "BUY", 100, "4", "2025-12-22", zone=None),
        execution(103, "SELL", 50, "4", "2025-12-29"),
        execution(104, "SELL", 50, "5", "2026-01-03"),
        execution(105, "SELL", 100, "2", "2026-01-07"),
    )


def test_complete_lifetime_amounts_include_preceding_year_partial_sale():
    facts = year_boundary_facts()
    basis = snapshot(facts)
    report = lifetime_report(basis)
    result = lifetime_result(basis, report)
    assert result.status == "QUALIFIED"
    assert Decimal(result.total_buy_costs) == 600
    assert Decimal(result.total_sale_proceeds) == 650
    assert Decimal(result.realized_gross_pnl) == 50
    assert result.currency_code == "EUR"
    assert result.total_buy_costs_display == "600.00"
    assert result.total_sale_proceeds_display == "650.00"
    assert result.realized_gross_pnl_display == "50.00"
    assert result.net_pnl is None and result.net_reason == "FEES_NOT_RECORDED"
    january = ReportFilters(date(2026, 1, 1), date(2026, 1, 31), "EUR", "Europe/Berlin")
    closed = build_closed_report(basis, january)
    assert result.realized_gross_pnl == closed.items[0].realized_gross_pnl
    assert Decimal(build_report(basis, january).summary.total) == 0
    assert result.closing_execution_id == facts[-1].id
    assert result.basis == report.basis


@pytest.mark.parametrize("currencies", [(), ("EUR", "USD"), ("USD", "EUR")])
def test_unqualified_currency_never_becomes_a_partial_or_eur_result(currencies):
    facts = year_boundary_facts()
    declarations = tuple(confirmed(facts[index], code) for index, code in enumerate(currencies))
    basis = snapshot(facts, confirmations=declarations)
    result = lifetime_result(basis, lifetime_report(basis))
    assert result.status == "MONETARY_UNRESOLVED"
    assert result.currency_code is None
    assert result.reasons
    assert result.total_buy_costs is result.total_sale_proceeds is result.realized_gross_pnl is None
    assert result.net_pnl is None


def test_usd_stays_usd_without_conversion_and_missing_fees_stay_missing():
    basis = snapshot(year_boundary_facts(), currency="USD")
    result = lifetime_result(basis, lifetime_report(basis))
    assert result.currency_code == "USD"
    assert result.realized_gross_pnl_display == "50.00"
    assert result.net_pnl is None


def test_correction_is_counted_once_and_cancelled_trade_never_has_a_result():
    facts = year_boundary_facts()
    correction = replace(
        facts[2],
        id=UUID(int=106),
        price_per_unit=Decimal("3"),
        supersedes_execution_id=facts[2].id,
    )
    basis = snapshot((*facts, correction), confirmations=(confirmed(facts[0]),))
    report = lifetime_report(basis)
    result = lifetime_result(basis, report)
    assert Decimal(result.total_buy_costs) == 600
    assert Decimal(result.total_sale_proceeds) == 600
    assert Decimal(result.realized_gross_pnl) == 0
    assert (
        next(item for item in report.sources if item.execution_id == facts[2].id).is_effective
        is False
    )
    cancelled = replace(
        basis.trades[0],
        trade=replace(basis.trades[0].trade, cancelled_at=basis.read_started_at),
    )
    basis = replace(basis, trades=(cancelled,))
    result = lifetime_result(basis, lifetime_report(basis))
    assert result.status == "CANCELLED"
    assert result.total_buy_costs is result.total_sale_proceeds is result.realized_gross_pnl is None


def test_review_result_rejects_mismatched_or_multi_trade_identity():
    basis = snapshot(year_boundary_facts())
    report = lifetime_report(basis)
    with pytest.raises(ValueError, match="exactly one"):
        lifetime_result(replace(basis, trades=(trade_fact(), trade_fact(2))), report)
    with pytest.raises(ValueError, match="identity"):
        lifetime_result(replace(basis, trades=(trade_fact(2),)), report)
