import type { ProductDateReport } from '../product/deadlineExitListing';
export type OperationalPriority = 'ACTION' | 'REVIEW' | 'BLOCKED';
export type OperationalState = 'ACTIONABLE' | 'BLOCKED';
export type PositionAttentionState = 'ALERT' | 'DATA_HEALTH' | 'OK';
export type PositionSignalLevel = 'NORMAL' | 'ATTENTION' | 'CRITICAL';
export type PositionSignalQuality = 'AVAILABLE' | 'INSUFFICIENT' | 'MISSING' | 'STALE' | 'ERROR';

export interface PositionAlertProjection {
  trade_id: string;
  position_id: string;
  alert_level: PositionSignalLevel | null;
  attention_required: boolean;
  quality_status: PositionSignalQuality;
  reason: string;
  candidate_stop: string | null;
  latest_price: string | null;
  phase: 'BUILDING' | 'CONFIRMED' | 'TREND' | 'PEAK_PROTECTION' | null;
  policy_version: string;
  dynamic_stop_policy_version: string;
  analysis_run_id: string | null;
}

export interface OperationalAction {
  id: string;
  trade_id?: string | null;
  alert_type?: string | null;
  issues?: { kind: string; reason: string | null }[];
  rule_checks?: RuleSummary[];
  source_feature: string;
  action_type: string;
  priority: OperationalPriority;
  state: OperationalState;
  title: string;
  detail: string;
  resource_type: string;
  resource_id: string;
  next_action: string;
  target: string;
  occurred_at: string | null;
  product_id?: string | null;
  product_name?: string | null;
  product_isin?: string | null;
  product_wkn?: string | null;
}

export interface OperationalWorkspaceResponse {
  generated_at: string;
  actions: OperationalAction[];
}

export interface RuleSummary {
  kind: 'STOP' | 'TARGET';
  threshold: string;
  basis: 'WARRANT' | 'UNDERLYING' | null;
  currency: string | null;
  status: 'CHECKED' | 'TRIGGERED' | 'UNCONFIRMED' | 'UNCHECKED';
  reason: string;
  checked_at: string | null;
  observed_at?: string | null;
  valid_until?: string | null;
  source?: string | null;
}

export interface OperationalPosition {
  product_dates?: ProductDateReport | null;
  rule_checks?: RuleSummary[];
  valuation_price?: string | null;
  quote_retrieved_at?: string | null;
  quote_valid_until?: string | null;
  quote_age_limit_exceeded?: boolean | null;
  trade_id: string;
  position_id: string;
  product_id?: string | null;
  product_name: string;
  product_isin?: string | null;
  product_wkn?: string | null;
  underlying_name?: string | null;
  underlying_id?: string | null;
  opened_at: string;
  opened_on?: string | null;
  open_quantity: number;
  average_entry_price: string;
  cost_basis: string;
  realized_gross_pnl: string;
  stop_price: string | null;
  target_price: string | null;
  monitoring_status: string;
  underlying_symbol: string | null;
  valuation_status: string;
  analysis_warning?: string | null;
  quote_source?: string | null;
  quote_reference_price_type?: string | null;
  quote_venue_mic?: string | null;
  quote_observed_at?: string | null;
  quote_age_seconds?: number | null;
  quote_delay_seconds?: number | null;
  product_symbol: string | null;
  valuation_currency: string | null;
  market_value: string | null;
  unrealized_gross_pnl: string | null;
  unrealized_pnl_usable: boolean;
  unrealized_pnl_reason: string;
  position_basis?: PositionValuationBasis | null;
  open_alert_count: number;
  open_alert_types: string[];
  attention_state: PositionAttentionState;
  target: string;
  position_signal?: PositionAlertProjection | null;
}

export interface OperationalPositionsResponse {
  generated_at: string;
  positions: OperationalPosition[];
}
import type { PositionValuationBasis } from '../trade/types/api';
