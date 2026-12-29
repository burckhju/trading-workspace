"""Display qualifications over exact owner facts, without financial recalculation."""

from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.performance.domain.models import ExecutionSource, ExecutionTime
from app.features.post_trade.application.review_context_models import (
    ReviewBookingDay,
    ReviewPlanContext,
    ReviewPriceLevel,
)
from app.features.trade_plan.domain.purchase_time import PurchaseTiming
from app.features.trade_position.domain.models import TradeManagementEvent
from app.features.trade_position.domain.price_binding import PriceBinding

CHART_TIMEZONE = "Europe/Berlin"


def known_plan_currency(planning: ReviewPlanContext) -> bool:
    code = planning.original.entry.currency if planning.original else ""
    return len(code) == 3 and code.isascii() and code.isalpha() and code == code.upper()


def chart_day(source: ExecutionTime) -> date | None:
    if source.time_precision == "DATE_ONLY":
        return source.executed_on
    if source.time_precision == "TIMESTAMP" and source.executed_at is not None:
        return source.executed_at.astimezone(ZoneInfo(CHART_TIMEZONE)).date()
    return None


def booking_days(sources: tuple[ExecutionSource, ...]) -> tuple[ReviewBookingDay, ...]:
    values = []
    for source in sources:
        day = chart_day(source)
        currency = source.currency_resolution
        reason = (
            "SUPERSEDED_EXECUTION"
            if not source.is_effective
            else (
                "DATE_UNKNOWN"
                if day is None
                else (
                    "CURRENCY_UNKNOWN"
                    if currency.currency_code is None
                    or currency.source in {"UNKNOWN", "MIXED", "CONFLICT"}
                    else None
                )
            )
        )
        values.append(ReviewBookingDay(source.execution_id, day, reason is None, reason))
    return tuple(values)


def price_levels(
    planning: ReviewPlanContext,
    management: tuple[TradeManagementEvent, ...],
    *,
    product_id: UUID,
    underlying_id: UUID | None,
) -> tuple[ReviewPriceLevel, ...]:
    result: list[ReviewPriceLevel] = []
    plan = planning.original
    # A single trade-wide overlay cannot express different windows for
    # individual purchases. Keep the document and all management facts separate.
    if (
        planning.status == "AVAILABLE"
        and plan is not None
        and planning.approved_at is not None
        and set(planning.purchase_timings.values()) == {PurchaseTiming.VALID_AT_EXECUTION}
    ):
        day = planning.approved_at.astimezone(ZoneInfo(CHART_TIMEZONE)).date()
        if planning.instrument_id is not None and known_plan_currency(planning):
            for key, label, value in (
                ("entry", "Geplanter Einstieg", plan.entry.price),
                ("entry-from", "Geplanter Einstieg von", plan.entry.price_from),
                ("entry-to", "Geplanter Einstieg bis", plan.entry.price_to),
            ):
                if value is not None:
                    result.append(
                        ReviewPriceLevel(
                            f"{plan.id}:{key}",
                            label,
                            "ENTRY",
                            "UNDERLYING",
                            planning.instrument_id,
                            plan.entry.currency,
                            value,
                            day,
                            "ORIGINAL_PLAN",
                        )
                    )
        # Explicit axes take precedence over the historical legacy projection.
        planned_levels: tuple[
            tuple[str, str, Literal["STOP", "TARGET"], Decimal | None, PriceBinding | None], ...
        ] = (
            (
                "stop",
                "Ursprünglicher Stop",
                "STOP",
                plan.invalidation.stop_price,
                plan.invalidation.price_binding,
            ),
            *(
                (
                    f"target:{target.sequence}",
                    f"Ursprüngliches Ziel {target.sequence}",
                    "TARGET",
                    target.price,
                    target.price_binding,
                )
                for target in plan.targets
            ),
        )
        for key, label, kind, value, binding in planned_levels:
            if value is None:
                continue
            basis: Literal["WARRANT", "UNDERLYING"]
            if binding is not None:
                basis = "WARRANT" if binding.basis.value == "WARRANT" else "UNDERLYING"
                expected = product_id if basis == "WARRANT" else underlying_id
                if binding.instrument_id != expected:
                    continue
                instrument_id, currency = binding.instrument_id, binding.currency
            elif planning.instrument_id is not None and known_plan_currency(planning):
                basis, instrument_id, currency = (
                    "UNDERLYING",
                    planning.instrument_id,
                    plan.entry.currency,
                )
            else:
                continue
            result.append(
                ReviewPriceLevel(
                    f"{plan.id}:{key}",
                    label,
                    kind,
                    basis,
                    instrument_id,
                    currency,
                    value,
                    day,
                    "ORIGINAL_PLAN",
                )
            )
    superseded = {event.supersedes_event_id for event in management}
    for event in management:
        binding = event.price_binding
        if event.id in superseded or binding is None or event.numeric_value is None:
            continue
        expected = product_id if binding.basis.value == "WARRANT" else underlying_id
        if binding.instrument_id != expected:
            continue
        kind = "STOP" if event.event_type.value == "STOP_CHANGED" else "TARGET"
        result.append(
            ReviewPriceLevel(
                str(event.id),
                "Geänderter Stop" if kind == "STOP" else "Geändertes Ziel",
                kind,
                "WARRANT" if binding.basis.value == "WARRANT" else "UNDERLYING",
                binding.instrument_id,
                binding.currency,
                event.numeric_value,
                event.effective_at.astimezone(ZoneInfo(CHART_TIMEZONE)).date(),
                "MANAGEMENT",
            )
        )
    return tuple(result)
