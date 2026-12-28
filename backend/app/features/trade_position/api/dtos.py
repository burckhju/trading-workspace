"""REST DTOs for FT-009 purchase execution capture."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Self
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.features.trade_position.domain.currency import (
    RESOLVER_VERSION,
    CurrencyResolutionSource,
    ExecutionCurrencyDeclaration,
    ExecutionCurrencySource,
)
from app.features.trade_position.domain.enums import (
    ExecutionSide,
    TradeManagementEventType,
    TradeOrigin,
)
from app.features.trade_position.domain.price_binding import PriceBinding


class ExecutionCurrencyDeclarationRequest(BaseModel):
    currency_code: str = Field(min_length=3, max_length=3)
    source: ExecutionCurrencySource
    note: str | None = Field(default=None, min_length=1, max_length=1000)

    @field_validator("currency_code", mode="before")
    @classmethod
    def normalize_code(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_declaration(self) -> Self:
        self.to_domain()
        return self

    def to_domain(self) -> ExecutionCurrencyDeclaration:
        return ExecutionCurrencyDeclaration(
            currency_code=self.currency_code, source=self.source, note=self.note
        )


class ExecutionCurrencyConfirmationRequest(ExecutionCurrencyDeclarationRequest):
    request_id: UUID
    supersedes_confirmation_id: UUID | None = None


class ExecutionCurrencyConfirmationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    execution_id: UUID
    currency_code: str
    source: ExecutionCurrencySource
    note: str | None
    confirmed_at: datetime
    confirmed_by: UUID
    supersedes_confirmation_id: UUID | None


class CurrencyEvidenceReferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    kind: Literal["EXECUTION_DOCUMENT", "HISTORICAL_LISTINGS"]
    source_reference: str
    recorded_at: datetime
    valid_from: datetime | None
    valid_to: datetime | None
    source_fingerprint: str
    verification: Literal["USER_VERIFIED_SOURCE"]


class ExecutionCurrencyResolutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    currency_code: str | None = None
    source: CurrencyResolutionSource = "UNKNOWN"
    source_execution_ids: tuple[UUID, ...] = ()
    confirmation_ids: tuple[UUID, ...] = ()
    evidence_ids: tuple[UUID, ...] = ()
    evidence: tuple[CurrencyEvidenceReferenceResponse, ...] = ()
    reason: str | None = None
    resolver_version: str = RESOLVER_VERSION


class ExecutionCurrencyHistoryResponse(BaseModel):
    current: ExecutionCurrencyConfirmationResponse | None
    history: list[ExecutionCurrencyConfirmationResponse]
    currency_resolution: ExecutionCurrencyResolutionResponse


class ExecutionTimeRequest(BaseModel):
    executed_at: AwareDatetime | None = None
    executed_on: date | None = None
    execution_timezone: str | None = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def validate_time(self) -> Self:
        if self.executed_on is not None:
            if self.executed_at is not None or not self.execution_timezone:
                raise ValueError("Supply either an exact timestamp OR a calendar date and timezone")
            try:
                ZoneInfo(self.execution_timezone)
            except (ZoneInfoNotFoundError, ValueError) as error:
                raise ValueError("Unknown execution timezone") from error
        elif self.execution_timezone is not None:
            raise ValueError("A timezone requires a calendar execution date")
        return self


class CaptureTimeRequest(ExecutionTimeRequest):
    currency_confirmation: ExecutionCurrencyDeclarationRequest | None = None
    request_id: UUID | None = None

    @model_validator(mode="after")
    def validate_capture_identity(self) -> Self:
        if self.request_id is not None and self.executed_at is None and self.executed_on is None:
            raise ValueError("Idempotent capture requires an explicit execution date or time")
        return self


class ExecutionCurrencyPreviewRequest(ExecutionTimeRequest):
    model_config = ConfigDict(extra="forbid")
    side: ExecutionSide

    @model_validator(mode="after")
    def require_explicit_time(self) -> Self:
        if self.executed_at is None and self.executed_on is None:
            raise ValueError("Currency preview requires an explicit execution date or time")
        return self


class WorkspacePurchaseRequest(CaptureTimeRequest):
    model_config = ConfigDict(extra="forbid")
    product_selection_id: UUID
    quantity: int = Field(gt=0)
    price_per_unit: Decimal = Field(gt=0)


class PlanPurchaseRequest(CaptureTimeRequest):
    model_config = ConfigDict(extra="forbid")
    trade_plan_id: UUID
    trade_plan_version_id: UUID
    # Expected identity displayed by the form; the owner checks the current binding.
    product_id: UUID
    quantity: int = Field(gt=0)
    price_per_unit: Decimal = Field(gt=0)


class ExternalPurchaseRequest(CaptureTimeRequest):
    product_id: UUID
    quantity: int = Field(gt=0)
    price_per_unit: Decimal = Field(gt=0)


class AdditionalPurchaseRequest(CaptureTimeRequest):
    quantity: int = Field(gt=0)
    price_per_unit: Decimal = Field(gt=0)


class SaleRequest(CaptureTimeRequest):
    quantity: int = Field(gt=0)
    price_per_unit: Decimal = Field(gt=0)


class PriceManagementRequest(BaseModel):
    price_binding: PriceBinding | None = None
    price: Decimal = Field(gt=0)
    effective_at: datetime | None = None


class TextManagementRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    effective_at: datetime | None = None


class ExecutionCorrectionRequest(CaptureTimeRequest):
    side: ExecutionSide
    quantity: int = Field(gt=0)
    price_per_unit: Decimal = Field(gt=0)

    @model_validator(mode="after")
    def correction_requires_time(self) -> Self:
        if self.executed_at is None and self.executed_on is None:
            raise ValueError("A correction requires an explicit execution date or time")
        if self.request_id is not None:
            raise ValueError(
                "Corrections use the existing supersession identity, not a capture key"
            )
        return self


class ManagementEventCorrectionRequest(BaseModel):
    price_binding: PriceBinding | None = None
    effective_at: datetime
    numeric_value: Decimal | None = Field(default=None, gt=0)
    text_value: str | None = Field(default=None, min_length=1, max_length=4000)


class TradeResponse(BaseModel):
    id: UUID
    product_id: UUID
    origin: TradeOrigin
    trade_plan_id: UUID | None
    trade_plan_version_id: UUID | None
    product_selection_id: UUID | None
    product_evaluation_id: UUID | None
    created_at: datetime
    cancelled_at: datetime | None = None
    cancelled_by: UUID | None = None
    cancellation_reason: str | None = None
    duplicate_of_trade_id: UUID | None = None


class ExecutionResponse(BaseModel):
    currency_confirmation: ExecutionCurrencyConfirmationResponse | None = None
    currency_resolution: ExecutionCurrencyResolutionResponse = Field(
        default_factory=ExecutionCurrencyResolutionResponse
    )
    id: UUID
    trade_id: UUID
    product_id: UUID
    side: ExecutionSide
    quantity: int
    price_per_unit: Decimal
    gross_amount: Decimal
    executed_at: datetime
    recorded_at: datetime
    executed_on: date | None = None
    execution_timezone: str | None = None


class PositionResponse(BaseModel):
    id: UUID
    trade_id: UUID
    product_id: UUID
    open_quantity: int
    cost_basis: Decimal
    average_entry_price: Decimal
    realized_gross_pnl: Decimal
    opened_at: datetime
    last_execution_at: datetime
    closed_at: datetime | None
    is_closed: bool
    is_cancelled: bool = False
    opened_on: date | None = None
    last_execution_on: date | None = None
    closed_on: date | None = None


class InitialPurchaseResponse(BaseModel):
    trade: TradeResponse
    execution: ExecutionResponse
    position: PositionResponse


class AdditionalPurchaseResponse(BaseModel):
    execution: ExecutionResponse
    position: PositionResponse


class TradeManagementEventResponse(BaseModel):
    price_binding: PriceBinding | None = None
    id: UUID
    trade_id: UUID
    event_type: TradeManagementEventType
    effective_at: datetime
    recorded_at: datetime
    numeric_value: Decimal | None
    text_value: str | None
    supersedes_event_id: UUID | None


class TradeManagementStateResponse(BaseModel):
    stop_price_binding: PriceBinding | None = None
    target_price_binding: PriceBinding | None = None
    trade_id: UUID
    stop_price: Decimal | None
    target_price: Decimal | None
    thesis: str | None
    notes: tuple[str, ...]
    last_event_at: datetime | None


class TradeTimelineEntryResponse(BaseModel):
    execution_venue_mic: str | None = None
    currency_confirmation: ExecutionCurrencyConfirmationResponse | None = None
    currency_resolution: ExecutionCurrencyResolutionResponse | None = None
    price_binding: PriceBinding | None = None
    id: UUID
    trade_id: UUID
    occurred_at: datetime
    recorded_at: datetime
    kind: str
    execution_side: ExecutionSide | None
    management_event_type: TradeManagementEventType | None
    quantity: int | None
    price_per_unit: Decimal | None
    numeric_value: Decimal | None
    text_value: str | None
    supersedes_id: UUID | None
    executed_on: date | None = None
    execution_timezone: str | None = None


class Ft011EligibilityResponse(BaseModel):
    trade_id: UUID
    eligible: bool
    reason: str
