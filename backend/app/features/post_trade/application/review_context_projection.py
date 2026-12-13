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
from app.features.trade_position.domain.models import TradeManagementEvent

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
    if (
        planning.status == "AVAILABLE"
        and plan is not None
        and planning.instrument_id is not None
        and known_plan_currency(planning)
    ):
        # FT-007 explicitly defines every plan price in underlying/entry currency.
        day = plan.created_at.astimezone(ZoneInfo(CHART_TIMEZONE)).date()
        levels: list[tuple[str, str, Literal["ENTRY", "STOP", "TARGET"], Decimal | None]] = [
            ("entry", "Geplanter Einstieg", "ENTRY", plan.entry.price),
            ("entry-from", "Geplanter Einstieg von", "ENTRY", plan.entry.price_from),
            ("entry-to", "Geplanter Einstieg bis", "ENTRY", plan.entry.price_to),
            ("stop", "Ursprünglicher Stop", "STOP", plan.invalidation.stop_price),
        ]
        # Values originate in the typed plan; no range midpoint or target quota.
        for key, label, kind, value in levels:
            if value is not None:
                result.append(
                    ReviewPriceLevel(
                        f"{plan.id}:{key}",
                        label,
                        kind,
                        "UNDERLYING",
                        planning.instrument_id,
                        plan.entry.currency,
                        value,
                        day,
                        "ORIGINAL_PLAN",
                    )
                )
        for target in plan.targets:
            result.append(
                ReviewPriceLevel(
                    f"{plan.id}:target:{target.sequence}",
                    f"Ursprüngliches Ziel {target.sequence}",
                    "TARGET",
                    "UNDERLYING",
                    planning.instrument_id,
                    plan.entry.currency,
                    target.price,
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
