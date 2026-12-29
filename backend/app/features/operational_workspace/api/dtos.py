"""REST contracts for the operational workspace read model."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.features.operational_workspace.service.read_model import ActionIssue
from app.features.operational_workspace.service.rule_summary import RuleSummary
from app.features.product.domain.review_evidence import VenueTradingDay
from app.features.trade_position.service.valuation_basis import PositionValuationBasis


class OperationalActionResponse(BaseModel):
    id: str
    source_feature: str
    action_type: str
    priority: str
    state: str
    title: str
    detail: str
    resource_type: str
    resource_id: UUID
    next_action: str
    target: str
    occurred_at: datetime | None
    product_id: UUID | None = None
    product_name: str | None = None
    product_isin: str | None = None
    product_wkn: str | None = None
    trade_id: UUID | None = None
    alert_type: str | None = None
    issues: tuple[ActionIssue, ...] = ()
    rule_checks: tuple[RuleSummary, ...] = ()


class OperationalWorkspaceResponse(BaseModel):
    generated_at: datetime
    actions: list[OperationalActionResponse]


class ProductDates(BaseModel):
    warrant_id: UUID
    product_end_on: date | None
    payment_on: date | None
    payment_qualifier: str | None
    product_document_source_reference: str | None
    product_document_revision_id: UUID | None
    trading_days: tuple[VenueTradingDay, ...]
    reasons: tuple[str, ...]


class OperationalPositionResponse(BaseModel):
    product_dates: ProductDates | None = None
    trade_id: UUID
    position_id: UUID
    product_id: UUID | None = None
    product_name: str
    opened_at: datetime
    open_quantity: int
    average_entry_price: Decimal
    cost_basis: Decimal
    realized_gross_pnl: Decimal
    stop_price: Decimal | None
    target_price: Decimal | None
    rule_checks: tuple[RuleSummary, ...] = ()
    monitoring_status: str
    underlying_symbol: str | None
    valuation_status: str
    product_symbol: str | None
    valuation_currency: str | None
    market_value: Decimal | None
    unrealized_gross_pnl: Decimal | None
    unrealized_pnl_usable: bool = False
    unrealized_pnl_reason: str = "VALUATION_UNAVAILABLE"
    position_basis: PositionValuationBasis | None = None
    open_alert_count: int
    open_alert_types: tuple[str, ...]
    attention_state: str
    target: str

    product_isin: str | None = None
    product_wkn: str | None = None
    underlying_name: str | None = None
    underlying_id: UUID | None = None
    opened_on: date | None = None
    analysis_warning: str | None = None
    valuation_price: Decimal | None = None
    quote_retrieved_at: datetime | None = None
    quote_valid_until: datetime | None = None
    quote_age_limit_exceeded: bool | None = None
    quote_source: str | None = None
    quote_reference_price_type: str | None = None
    quote_venue_mic: str | None = None
    quote_observed_at: datetime | None = None
    quote_age_seconds: int | None = None
    quote_delay_seconds: int | None = None


class OperationalPositionsResponse(BaseModel):
    generated_at: datetime
    positions: list[OperationalPositionResponse]
