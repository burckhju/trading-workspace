"""Additive passive review context; existing review/learning contracts stay intact."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from app.features.analysis.domain.time_series import ChartComparison
from app.features.performance.domain.models import ExecutionSource
from app.features.performance.service.trade_result import LifetimeTradeResult
from app.features.trade_plan.domain.models import TradePlanVersion
from app.features.trade_plan.domain.purchase_time import PurchaseTiming
from app.features.trade_position.domain.models import TradeManagementEvent
from app.features.trade_position.service.price_history import PositionPriceHistory

ReviewPlanStatus = Literal[
    "AVAILABLE", "EXTERNAL", "MISSING_VERSION", "MISSING_PLAN", "IDENTITY_MISMATCH"
]


@dataclass(frozen=True, slots=True)
class ReviewRange:
    start_date: date | None
    full_exit_date: date | None
    end_date: date | None


@dataclass(frozen=True, slots=True)
class ReviewBookingDay:
    event_id: UUID
    chart_date: date | None
    plottable: bool
    reason: str | None


@dataclass(frozen=True, slots=True)
class ReviewPlanContext:
    status: ReviewPlanStatus
    trade_plan_id: UUID | None
    bound_version_id: UUID | None
    original: TradePlanVersion | None
    amendments: tuple[TradePlanVersion, ...]
    instrument_id: UUID | None
    price_basis: Literal["UNDERLYING"] = "UNDERLYING"
    partial_sale_rules_status: Literal["TEXT_ONLY"] = "TEXT_ONLY"
    approved_at: datetime | None = None
    superseded_at: datetime | None = None
    purchase_timings: dict[UUID, PurchaseTiming] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ReviewPriceLevel:
    id: str
    label: str
    kind: Literal["ENTRY", "STOP", "TARGET"]
    price_basis: Literal["UNDERLYING", "WARRANT"]
    instrument_id: UUID
    currency: str
    value: Decimal
    effective_from: date
    source: Literal["ORIGINAL_PLAN", "MANAGEMENT"]
    effective_until: date | None = None  # Exclusive day of the next effective change.


@dataclass(frozen=True, slots=True)
class PostTradeReviewContext:
    trade_id: UUID
    product_id: UUID
    product_name: str | None
    underlying_id: UUID | None
    underlying_name: str | None
    origin: str
    read_at: datetime
    chart_timezone: str
    range: ReviewRange
    executions: tuple[ExecutionSource, ...]
    result: LifetimeTradeResult
    planning: ReviewPlanContext
    management_events: tuple[TradeManagementEvent, ...]
    levels: tuple[ReviewPriceLevel, ...]
    booking_days: tuple[ReviewBookingDay, ...]
    warrant_history: PositionPriceHistory | None
    underlying_history: ChartComparison | None
    gaps: tuple[str, ...]
