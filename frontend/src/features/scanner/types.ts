export type DecimalValue = string | null;
export type Trend = 'POSITIVE' | 'NEUTRAL' | 'NEGATIVE' | 'NOT_EVALUABLE';
export type StockStatus = 'PLANNING_SCENARIO' | 'WATCH' | 'EXCLUDED' | 'NOT_EVALUABLE';

interface Coverage {
  data_kind: 'SYNTHETIC' | 'MARKET';
  universe_scope: 'COMPLETE' | 'PARTIAL';
  expected_member_count: number;
  member_count: number;
}

export interface DatasetSummary extends Coverage {
  id: string;
  as_of: string;
  known_at: string;
  source: string;
  created_at: string;
  sha256: string;
}

export interface RunSummary extends DatasetSummary {
  dataset_id: string;
  method_version: string;
}

export interface Sector {
  sector: string;
  etf: string;
  rank: number | null;
  selected: boolean;
  flow_20d_usd: DecimalValue;
  flow_5d_usd: DecimalValue;
  flow_20d_pct_aum: DecimalValue;
  flow_sources: string[];
  relative_strength_pct_points: DecimalValue;
  long_trend: Trend | null;
  reasons: string[];
}

export interface ScannerStock {
  symbol: string;
  name: string;
  sector: string;
  status: StockStatus;
  technical_qualification: 'QUALIFIED' | 'NOT_QUALIFIED' | 'NOT_EVALUABLE' | null;
  relative_strength_pct_points: DecimalValue;
  medium_trend: Trend | null;
  long_trend: Trend | null;
  close: DecimalValue;
  currency: string;
  quality: 'GOOD' | 'LIMITED' | 'INSUFFICIENT';
  price_source: string | null;
  sma_50: DecimalValue;
  sma_200: DecimalValue;
  high_52w: DecimalValue;
  distance_high_52w_pct: DecimalValue;
  revenue_growth_pct: DecimalValue;
  eps_growth_pct: DecimalValue;
  outlook: string | null;
  forward_pe: DecimalValue;
  peers: { symbol: string; forward_pe: DecimalValue }[];
  fundamentals_source: string | null;
  fundamentals_period_end: string | null;
  fundamentals_known_at: string | null;
  entry: DecimalValue;
  stop: DecimalValue;
  target1: DecimalValue;
  target2: DecimalValue;
  crv: DecimalValue;
  setup_source: string | null;
  setup_known_at: string | null;
  setup_as_of: string | null;
  reasons: string[];
}

export interface RunDetail extends RunSummary {
  sector_comparison?: SectorComparison | null;
  result: {
    model_version: string;
    study?: {
      denominator: number;
      evaluated_count: number;
      not_evaluable: string[];
      excluded: string[];
      without_flow: string[];
      with_flow: string[] | null;
      gaps: string[];
    };
    as_of: string;
    known_at: string;
    benchmark_symbol: string;
    market_context: 'FAVORABLE' | 'CAUTIOUS' | 'NEUTRAL' | 'UNFAVORABLE' | 'NOT_EVALUABLE';
    candidate_model_version: string | null;
    sectors: Sector[];
    stocks: ScannerStock[];
    reasons: string[];
    gd50?: GD50Result;
  };
}

export interface ListingChoice {
  underlying_id: string;
  listing_id: string;
  name: string;
  ticker: string;
  mic: string;
  isin: string | null;
}

export interface HandoffMatches {
  choices: ListingChoice[];
  candidate_id: string | null;
}
export interface HandoffResult {
  candidate_id: string;
  underlying_id: string;
  listing_id: string;
}

export interface GD50Sector {
  sector: string;
  etf: string;
  return_5: DecimalValue;
  return_20: DecimalValue;
  return_60: DecimalValue;
  distance_gd50: DecimalValue;
  relative_20: DecimalValue;
  selected: boolean;
  evaluability: 'VALID' | 'MISSING';
  expected: number | null;
  members: number;
  checked: number;
  signals: number;
  membership_complete: boolean;
  membership_source: string | null;
  source: string | null;
  reason: string | null;
}
export interface GD50Point {
  date: string;
  close: DecimalValue;
  gd50: DecimalValue;
}
export interface GD50Stock {
  symbol: string;
  name: string;
  sector: string;
  status: 'RECOVERY' | 'CROSS_ONLY' | 'NO_SIGNAL' | 'NOT_EVALUABLE';
  reason: string;
  source: string | null;
  close: DecimalValue;
  gd50: DecimalValue;
  distance: DecimalValue;
  signal_date: string | null;
  signal_close: DecimalValue;
  signal_gd50: DecimalValue;
  low_date: string | null;
  low: DecimalValue;
  recovery: DecimalValue;
  drawdown: DecimalValue;
  below_sessions: number | null;
  gd50_change_5: DecimalValue;
  volume_ratio: DecimalValue;
  chart: GD50Point[];
}
export interface GD50Result {
  sectors: GD50Sector[];
  stocks: GD50Stock[];
  benchmark_return_20: DecimalValue;
  complete: boolean;
}
export interface GD50Job {
  state: 'IDLE' | 'RUNNING' | 'COMPLETE' | 'FAILED';
  phase?: string;
  as_of?: string;
  processed?: number;
  expected?: number;
  call_units?: number;
  selected_sectors?: string[];
  run_id?: string;
}

export interface SectorComparisonSeries {
  sector: string | null;
  symbol: string;
  source: string | null;
  valid_sessions: number;
  return_pct: DecimalValue;
  relative_pp: DecimalValue;
  points: DecimalValue[];
}
export interface SectorComparisonPeriod {
  sessions: number;
  dates: string[];
  series: SectorComparisonSeries[];
}
export interface SectorComparison {
  version: string;
  periods: SectorComparisonPeriod[];
}
