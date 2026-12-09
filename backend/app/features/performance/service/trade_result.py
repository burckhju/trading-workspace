"""One full trade's existing closed-report result for passive review consumers."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from app.features.performance.domain.closed_models import ClosedTradeReport
from app.features.performance.domain.closed_report import build_closed_report
from app.features.performance.domain.models import ReportBasis, ReportFilters, ReportSnapshot
from app.features.performance.domain.report import decimal_string, displayed


@dataclass(frozen=True, slots=True)
class LifetimeTradeResult:
    definition_version: str
    basis: ReportBasis
    status: str
    reasons: tuple[str, ...]
    currency_code: str | None
    total_buy_costs: str | None
    total_buy_costs_display: str | None
    total_sale_proceeds: str | None
    total_sale_proceeds_display: str | None
    realized_gross_pnl: str | None
    realized_gross_pnl_display: str | None
    closing_execution_id: UUID | None
    net_pnl: None = None
    net_reason: str = "FEES_NOT_RECORDED"


def lifetime_report(snapshot: ReportSnapshot) -> ClosedTradeReport:
    """Use the existing lifetime cohort, without a calendar-year selection.

    The wide supported UTC interval only selects the complete trade. The owner
    still decides closure, effective corrections, currency and monetary quality.
    It is not a historical as-of replay or a currency conversion.
    """
    return build_closed_report(
        snapshot,
        ReportFilters(date(1900, 1, 1), date(9998, 12, 31), snapshot.currency.code, "UTC"),
    )


def lifetime_result(snapshot: ReportSnapshot, report: ClosedTradeReport) -> LifetimeTradeResult:
    if len(report.items) != 1 or len(snapshot.trades) != 1:
        raise ValueError("A review result requires exactly one scoped trade")
    item = report.items[0]
    if item.trade_id != snapshot.trades[0].trade.id:
        raise ValueError("Review result trade identity mismatch")
    buys: Decimal | None = None
    proceeds: Decimal | None = None
    if item.group == "QUALIFIED":
        effective = set(item.effective_execution_ids)
        # Gross amounts belong to ExecutionRecord, not a second P&L algorithm.
        records = [fact.to_domain() for fact in snapshot.executions if fact.id in effective]
        buys = sum((fact.gross_amount for fact in records if fact.side.value == "BUY"), Decimal(0))
        proceeds = sum(
            (fact.gross_amount for fact in records if fact.side.value == "SELL"), Decimal(0)
        )
    return LifetimeTradeResult(
        definition_version=report.definition_version,
        basis=report.basis,
        status=item.group,
        reasons=item.reasons,
        currency_code=item.currency_code,
        total_buy_costs=decimal_string(buys),
        total_buy_costs_display=(
            displayed(buys, snapshot.currency.minor_unit) if buys is not None else None
        ),
        total_sale_proceeds=decimal_string(proceeds),
        total_sale_proceeds_display=(
            displayed(proceeds, snapshot.currency.minor_unit) if proceeds is not None else None
        ),
        realized_gross_pnl=item.realized_gross_pnl,
        realized_gross_pnl_display=item.realized_gross_pnl_display,
        closing_execution_id=item.closing_execution_id,
    )
