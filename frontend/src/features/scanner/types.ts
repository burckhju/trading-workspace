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
