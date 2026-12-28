export type Uuid = string;
export type IsoDateTime = string;

export type ExecutionSide = 'BUY' | 'SELL';
export type TradeOrigin = 'WORKSPACE_SELECTION' | 'WORKSPACE_PLAN' | 'EXTERNAL';
export interface ExecutionCurrencyEvidenceSource {
  id: Uuid;
  kind: string;
  source_reference: string;
  recorded_at: IsoDateTime;
  valid_from?: IsoDateTime | null;
  valid_to?: IsoDateTime | null;
  supersedes_evidence_id?: Uuid | null;
  source_fingerprint?: string;
  verification?: string;
}
export interface ExecutionCurrencyResolution {
  currency_code: string | null;
  source:
    | 'USER_CONFIRMED'
    | 'PRIOR_BUYS'
    | 'REPLACED_EXECUTION'
    | 'EXECUTION_DOCUMENT'
    | 'HISTORICAL_LISTING'
    | 'HISTORICAL_LISTINGS'
    | 'UNKNOWN'
    | 'MIXED'
    | 'CONFLICT';
  source_execution_ids: Uuid[];
  confirmation_ids: Uuid[];
  evidence_ids?: Uuid[];
  evidence?: ExecutionCurrencyEvidenceSource[];
  reason?: string | null;
  resolver_version?: string;
}

/** Read-only context for an unsaved execution; contains no economic facts. */
export type ExecutionCurrencyPreviewContext =
  | { tradeId: Uuid; side: ExecutionSide }
  | { productId: Uuid; side: 'BUY' };

export type ExecutionCurrencyPreviewTime =
  | { executed_at: IsoDateTime }
  | { executed_on: string; execution_timezone: string };

export interface ExecutionCurrencyDeclaration {
  currency_code: string;
  source: 'USER_CONFIRMED';
  note?: string | null;
}

export interface ExecutionCurrencyConfirmation extends ExecutionCurrencyDeclaration {
  id: Uuid;
  execution_id: Uuid;
  note: string | null;
  confirmed_at: IsoDateTime;
  confirmed_by: Uuid;
  supersedes_confirmation_id: Uuid | null;
}

export interface ExecutionCurrencyHistory {
  current: ExecutionCurrencyConfirmation | null;
  history: ExecutionCurrencyConfirmation[];
  currency_resolution?: ExecutionCurrencyResolution;
}

export interface ConfirmExecutionCurrencyRequest extends ExecutionCurrencyDeclaration {
  request_id: Uuid;
  supersedes_confirmation_id: Uuid | null;
}
export type TradeManagementEventType =
  | 'STOP_CHANGED'
  | 'TARGET_CHANGED'
  | 'THESIS_UPDATED'
  | 'MANAGEMENT_NOTE';
export type TradeTimelineEntryKind = 'EXECUTION' | 'MANAGEMENT_EVENT' | 'CANCELLATION';
export type ProductValuationStatus =
  | 'AVAILABLE'
  | 'INDICATIVE'
  | 'LAST_AVAILABLE'
  | 'STALE'
  | 'MISSING'
  | 'UNAVAILABLE'
  | 'ERROR';
export type QuoteSourceAttemptStatus =
  | 'AVAILABLE'
  | 'MISSING'
  | 'INSUFFICIENT'
  | 'UNAVAILABLE'
  | 'ERROR';

export interface TradeResponse {
  id: Uuid;
  product_id: Uuid;
  origin: TradeOrigin;
  trade_plan_id: Uuid | null;
  trade_plan_version_id: Uuid | null;
  product_selection_id: Uuid | null;
  product_evaluation_id: Uuid | null;
  created_at: IsoDateTime;
  cancelled_at?: IsoDateTime | null;
  cancelled_by?: Uuid | null;
  cancellation_reason?: string | null;
  duplicate_of_trade_id?: Uuid | null;
}

export interface ExecutionResponse {
  currency_confirmation?: ExecutionCurrencyConfirmation | null;
  currency_resolution?: ExecutionCurrencyResolution;
  id: Uuid;
  trade_id: Uuid;
  product_id: Uuid;
  side: ExecutionSide;
  quantity: number;
  price_per_unit: string;
  gross_amount: string;
  executed_at: IsoDateTime;
  recorded_at: IsoDateTime;
  executed_on?: string | null;
  execution_timezone?: string | null;
}

export interface PositionResponse {
  id: Uuid;
  trade_id: Uuid;
  product_id: Uuid;
  open_quantity: number;
  cost_basis: string;
  average_entry_price: string;
  realized_gross_pnl: string;
  opened_at: IsoDateTime;
  last_execution_at: IsoDateTime;
  closed_at: IsoDateTime | null;
  is_closed: boolean;
  is_cancelled?: boolean;
  opened_on?: string | null;
  closed_on?: string | null;
  last_execution_on?: string | null;
}

export interface QuoteSourceAttemptResponse {
  source: string;
  status: QuoteSourceAttemptStatus;
  reason: string;
  delayed: boolean;
  observed_at: IsoDateTime | null;
  bid_available: boolean;
  ask_available: boolean;
  warrant_listing_id?: Uuid | null;
  reference_price?: string | null;
  reference_price_type?: string | null;
  currency?: string | null;
  refresh_error?: string | null;
  retained?: boolean;
  provider_reason?: string | null;
  quote_time_basis?: string | null;
}

export interface PositionValuationBasis {
  definition_version: string;
  basis_id: string;
  position: Omit<PositionResponse, 'is_closed' | 'is_cancelled'>;
  cost_basis_currency: string | null;
  currency_status: 'KNOWN' | 'UNKNOWN' | 'MIXED';
  effective_execution_ids: Uuid[];
  buy_currency_evidence: (ExecutionCurrencyResolution & { execution_id: Uuid })[];
}

export interface ProductPositionValuationResponse {
  trade_id: Uuid;
  position_id: Uuid;
  status: ProductValuationStatus;
  reason: string;
  warrant_listing_id: Uuid | null;
  symbol: string | null;
  bid: string | null;
  ask: string | null;
  currency: string | null;
  quote_observed_at: IsoDateTime | null;
  quote_age_seconds: number | null;
  max_quote_age_seconds: number | null;
  market_value: string | null;
  unrealized_gross_pnl: string | null;
  unrealized_pnl_usable: boolean;
  unrealized_pnl_reason: string;
  selected_source: string | null;
  valuation_usable: boolean;
  execution_usable: boolean;
  analysis_usable: boolean;
  analysis_warning: string | null;
  analysis_market_value: string | null;
  analysis_unrealized_gross_pnl: string | null;
  analysis_unrealized_pnl_usable: boolean;
  analysis_unrealized_pnl_reason: string;
  position_basis?: PositionValuationBasis | null;
  freshness_policy: string | null;
  source_attempts: QuoteSourceAttemptResponse[];
  monitoring_usable?: boolean;
  reference_price?: string | null;
  reference_price_type?: 'BID' | 'LAST_TRADE' | 'PREVIOUS_CLOSE' | null;
  quote_provider?: string | null;
  provider_identity?: string | null;
  provider_exchange_code?: string | null;
  isin?: string | null;
  wkn?: string | null;
  source_mode?: string | null;
  trading_status?: string | null;
  quote_retrieved_at?: IsoDateTime | null;
  quote_time_text?: string | null;
  quote_time_basis?: string | null;
  bid_volume?: number | null;
  ask_volume?: number | null;
  quote_refresh_error?: string | null;
  quote_retained?: boolean;
  quote_assessed_at?: IsoDateTime | null;
  quote_delay_seconds?: number | null;
  quote_venue_mic?: string | null;
  quote_age_limit_exceeded?: boolean | null;
  spread_absolute?: string | null;
  spread_percent?: string | null;
  provenance_listing_id?: Uuid | null;
  quote_listing_id?: Uuid | null;
}

export interface InitialPurchaseRequest {
  currency_confirmation?: ExecutionCurrencyDeclaration;
  product_selection_id: Uuid;
  quantity: number;
  price_per_unit: string;
  executed_at?: IsoDateTime | null;
  executed_on?: string | null;
  execution_timezone?: string | null;
  request_id?: Uuid;
}

export interface PlanPurchaseRequest extends Omit<InitialPurchaseRequest, 'product_selection_id'> {
  trade_plan_id: Uuid;
  trade_plan_version_id: Uuid;
  /** Expected binding; the execution owner resolves and checks the actual product. */
  product_id: Uuid;
}

/** An actual external purchase carries a confirmed product identity, never invented plan provenance. */
export interface ExternalPurchaseRequest
  extends Omit<InitialPurchaseRequest, 'product_selection_id'> {
  product_id: Uuid;
}

export interface InitialPurchaseResponse {
  trade: TradeResponse;
  execution: ExecutionResponse;
  position: PositionResponse;
}

export interface SaleResponse {
  execution: ExecutionResponse;
  position: PositionResponse;
}

export interface TradeManagementEventResponse {
  price_binding?: PriceBinding | null;
  id: Uuid;
  trade_id: Uuid;
  event_type: TradeManagementEventType;
  effective_at: IsoDateTime;
  recorded_at: IsoDateTime;
  executed_on?: string | null;
  execution_timezone?: string | null;
  numeric_value: string | null;
  text_value: string | null;
  supersedes_event_id: Uuid | null;
}

export interface TradeManagementStateResponse {
  stop_price_binding?: PriceBinding | null;
  target_price_binding?: PriceBinding | null;
  trade_id: Uuid;
  stop_price: string | null;
  target_price: string | null;
  thesis: string | null;
  notes: string[];
  last_event_at: IsoDateTime | null;
}

export interface TradeTimelineEntryResponse {
  execution_venue_mic?: string | null;
  currency_confirmation?: ExecutionCurrencyConfirmation | null;
  currency_resolution?: ExecutionCurrencyResolution | null;
  price_binding?: PriceBinding | null;
  id: Uuid;
  trade_id: Uuid;
  occurred_at: IsoDateTime;
  recorded_at: IsoDateTime;
  executed_on?: string | null;
  execution_timezone?: string | null;
  kind: TradeTimelineEntryKind;
  execution_side: ExecutionSide | null;
  management_event_type: TradeManagementEventType | null;
  quantity: number | null;
  price_per_unit: string | null;
  numeric_value: string | null;
  text_value: string | null;
  supersedes_id: Uuid | null;
}

export interface SaleRequest {
  currency_confirmation?: ExecutionCurrencyDeclaration;
  quantity: number;
  price_per_unit: string;
  executed_at?: IsoDateTime | null;
  executed_on?: string | null;
  execution_timezone?: string | null;
  request_id?: Uuid;
}

export interface PriceManagementRequest {
  price_binding?: PriceBinding | null;
  price: string;
  effective_at?: IsoDateTime | null;
}

export interface TextManagementRequest {
  text: string;
  effective_at?: IsoDateTime | null;
}

export interface CancellationPreview {
  executions?: {
    id: string;
    side: string;
    quantity: number;
    price_per_unit: string;
    executed_at: string;
    executed_on: string | null;
    execution_timezone: string | null;
    recorded_at: string;
  }[];
  trade_id: Uuid;
  product_id: Uuid;
  created_at: string;
  cancelled_at: string | null;
  reason: string | null;
  duplicate_of_trade_id: Uuid | null;
  open_quantity: number | null;
  cost_basis: string | null;
  opened_at: string | null;
  other_open_trade_ids: Uuid[];
  blockers: string[];
  can_cancel: boolean;
  state_token: string;
}
export interface CancellationRequest {
  expected_product_id: Uuid;
  expected_state_token: string;
  reason: string;
  confirmed: true;
  duplicate_of_trade_id: Uuid | null;
}

/** Date corrections reference an existing execution, not a new capture request. */
export type ExecutionCorrectionRequest = {
  currency_confirmation?: ExecutionCurrencyDeclaration;
  side: ExecutionSide;
  quantity: number;
  price_per_unit: string;
} & ({ executed_at: IsoDateTime } | { executed_on: string; execution_timezone: string });

export interface PriceBinding {
  basis: 'UNDERLYING' | 'WARRANT';
  instrument_id: string;
  currency: string;
}
