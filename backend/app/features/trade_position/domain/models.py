"""Immutable FT-009 Trade, ExecutionRecord and Position domain snapshots."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.trade_position.domain.currency import (
    ExecutionCurrencyConfirmation,
    ExecutionCurrencyResolution,
)
from app.features.trade_position.domain.enums import (
    ExecutionSide,
    TradeManagementEventType,
    TradeOrigin,
)
from app.features.trade_position.domain.price_binding import PriceBinding


@dataclass(frozen=True, slots=True)
class Trade:
    id: UUID
    workspace_id: UUID
    product_id: UUID
    origin: TradeOrigin
    created_at: datetime
    created_by: UUID
    trade_plan_id: UUID | None = None
    trade_plan_version_id: UUID | None = None
    product_selection_id: UUID | None = None
    product_evaluation_id: UUID | None = None
    cancelled_at: datetime | None = None
    cancelled_by: UUID | None = None
    cancellation_reason: str | None = None
    duplicate_of_trade_id: UUID | None = None

    def __post_init__(self) -> None:
        provenance = (
            self.trade_plan_id,
            self.trade_plan_version_id,
            self.product_selection_id,
            self.product_evaluation_id,
        )

        if self.origin is TradeOrigin.WORKSPACE_SELECTION and any(
            value is None for value in provenance
        ):
            raise ValueError("workspace trade requires product selection provenance")

        if self.origin is TradeOrigin.EXTERNAL and any(value is not None for value in provenance):
            raise ValueError("external trade must not carry product selection provenance")

        if self.origin is TradeOrigin.WORKSPACE_PLAN and (
            self.trade_plan_id is None
            or self.trade_plan_version_id is None
            or self.product_selection_id is not None
            or self.product_evaluation_id is not None
        ):
            raise ValueError("plan trade requires exact plan provenance without product selection")


@dataclass(frozen=True, slots=True)
class ExecutionRecord:
    id: UUID
    trade_id: UUID
    product_id: UUID
    quantity: int
    price_per_unit: Decimal
    executed_at: datetime
    recorded_at: datetime
    recorded_by: UUID
    side: ExecutionSide = ExecutionSide.BUY
    supersedes_execution_id: UUID | None = None
    request_key: str | None = None
    request_fingerprint: str | None = None
    executed_on: date | None = None
    execution_timezone: str | None = None
    # Read enrichment only; the separate append-only owner relation stores this provenance.
    currency_confirmation: ExecutionCurrencyConfirmation | None = None
    currency_resolution: ExecutionCurrencyResolution = field(
        default_factory=ExecutionCurrencyResolution
    )

    def __post_init__(self) -> None:
        if self.executed_at.tzinfo is None or self.recorded_at.tzinfo is None:
            raise ValueError("execution and recording timestamps must be timezone-aware")
        if self.currency_confirmation is not None and (
            self.currency_confirmation.execution_id != self.id
            or self.currency_confirmation.trade_id != self.trade_id
        ):
            raise ValueError("currency confirmation does not belong to execution")
        if (self.request_key is None) != (self.request_fingerprint is None):
            raise ValueError("request identity must be complete")
        if (self.executed_on is None) != (self.execution_timezone is None):
            raise ValueError("calendar execution date requires its timezone")
        if self.executed_on is not None and self.execution_timezone is not None:
            anchor = datetime.combine(
                self.executed_on, time.min, tzinfo=ZoneInfo(self.execution_timezone)
            )
            if anchor.astimezone(UTC) != self.executed_at.astimezone(UTC):
                raise ValueError("calendar date does not match internal ordering anchor")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if self.price_per_unit <= 0:
            raise ValueError("price_per_unit must be positive")
        if self.recorded_at < self.executed_at:
            raise ValueError("recorded_at must not precede executed_at")
        if self.supersedes_execution_id == self.id:
            raise ValueError("execution must not supersede itself")

    @property
    def gross_amount(self) -> Decimal:
        return Decimal(self.quantity) * self.price_per_unit


@dataclass(frozen=True, slots=True)
class Position:
    id: UUID
    trade_id: UUID
    product_id: UUID
    open_quantity: int
    cost_basis: Decimal
    average_entry_price: Decimal
    opened_at: datetime
    last_execution_at: datetime
    realized_gross_pnl: Decimal = Decimal("0")
    closed_at: datetime | None = None
    is_cancelled: bool = False
    opened_on: date | None = None
    last_execution_on: date | None = None
    closed_on: date | None = None

    def __post_init__(self) -> None:
        if self.open_quantity < 0:
            raise ValueError("open_quantity must not be negative")
        if self.cost_basis < 0:
            raise ValueError("cost_basis must not be negative")
        if self.average_entry_price <= 0:
            raise ValueError("average_entry_price must be positive")
        if self.last_execution_at < self.opened_at:
            raise ValueError("last_execution_at must not precede opened_at")
        if self.open_quantity == 0 and self.cost_basis != 0:
            raise ValueError("closed position must have zero cost_basis")
        if self.open_quantity > 0 and self.cost_basis <= 0:
            raise ValueError("open position requires positive cost_basis")
        if self.closed_at is not None:
            if self.open_quantity != 0:
                raise ValueError("closed_at requires zero open_quantity")
            if self.closed_at < self.opened_at:
                raise ValueError("closed_at must not precede opened_at")

    @property
    def is_closed(self) -> bool:
        return self.open_quantity == 0

    @classmethod
    def from_execution(
        cls,
        *,
        id: UUID,
        trade: Trade,
        execution: ExecutionRecord,
    ) -> Position:
        if execution.side is not ExecutionSide.BUY:
            raise ValueError("initial position requires BUY execution")
        if execution.trade_id != trade.id:
            raise ValueError("execution does not belong to trade")
        if execution.product_id != trade.product_id:
            raise ValueError("execution product does not match trade")

        return cls(
            id=id,
            trade_id=trade.id,
            product_id=trade.product_id,
            open_quantity=execution.quantity,
            cost_basis=execution.gross_amount,
            average_entry_price=execution.price_per_unit,
            opened_at=execution.executed_at,
            last_execution_at=execution.executed_at,
            opened_on=execution.executed_on,
            last_execution_on=execution.executed_on,
        )

    def apply_purchase(self, execution: ExecutionRecord) -> Position:
        if execution.side is not ExecutionSide.BUY:
            raise ValueError("additional purchase requires BUY execution")
        if execution.trade_id != self.trade_id:
            raise ValueError("execution does not belong to position trade")
        if execution.product_id != self.product_id:
            raise ValueError("execution product does not match position")
        if execution.executed_at < self.last_execution_at:
            raise ValueError("execution time must not precede position execution history")

        new_quantity = self.open_quantity + execution.quantity
        new_cost_basis = self.cost_basis + execution.gross_amount
        new_average_entry_price = new_cost_basis / Decimal(new_quantity)

        return replace(
            self,
            open_quantity=new_quantity,
            cost_basis=new_cost_basis,
            average_entry_price=new_average_entry_price,
            last_execution_at=execution.executed_at,
            last_execution_on=execution.executed_on,
        )


@dataclass(frozen=True, slots=True)
class TradeManagementEvent:
    id: UUID
    trade_id: UUID
    event_type: TradeManagementEventType
    effective_at: datetime
    recorded_at: datetime
    recorded_by: UUID
    numeric_value: Decimal | None = None
    text_value: str | None = None
    supersedes_event_id: UUID | None = None
    price_binding: PriceBinding | None = None

    def __post_init__(self) -> None:
        if self.recorded_at < self.effective_at:
            raise ValueError("recorded_at must not precede effective_at")
        if self.supersedes_event_id == self.id:
            raise ValueError("management event must not supersede itself")

        if self.event_type in {
            TradeManagementEventType.STOP_CHANGED,
            TradeManagementEventType.TARGET_CHANGED,
        }:
            if self.numeric_value is None or self.numeric_value <= 0:
                raise ValueError("price management event requires positive numeric_value")
            if self.text_value is not None:
                raise ValueError("price management event must not carry text_value")
        else:
            if self.price_binding is not None:
                raise ValueError("Only price events may carry a price binding")
            if self.text_value is None or not self.text_value.strip():
                raise ValueError("text management event requires non-empty text_value")
            if self.numeric_value is not None:
                raise ValueError("text management event must not carry numeric_value")
