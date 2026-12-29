import type { PriceChartBookingDay } from '../../../shared/price-chart-context';
import type { ChartComparison } from '../../analysis/public/priceChart';
import type { PositionPriceHistoryReport } from '../../operational_workspace/public/priceChart';
import type {
  ClosedTradeGroup,
  RealizedGrossReport,
  RealizedGrossSource,
} from '../../performance/public/reviewSources';
import type { TradeManagementEventResponse } from '../../trade/public/reviewSources';
import type { PurchaseTiming, TradePlanSnapshot } from '../../trade_plan/public/reviewSources';

export interface ReviewPlanContext {
  status: 'AVAILABLE' | 'EXTERNAL' | 'MISSING_VERSION' | 'MISSING_PLAN' | 'IDENTITY_MISMATCH';
  trade_plan_id: string | null;
  bound_version_id: string | null;
  original: TradePlanSnapshot | null;
  approved_at?: string | null;
  superseded_at?: string | null;
  purchase_timings?: Record<string, PurchaseTiming>;
  amendments: TradePlanSnapshot[];
  instrument_id: string | null;
  price_basis: 'UNDERLYING';
  partial_sale_rules_status: 'TEXT_ONLY';
}

export interface ReviewPriceLevel {
  id: string;
  label: string;
  kind: 'ENTRY' | 'STOP' | 'TARGET';
  price_basis: 'UNDERLYING' | 'WARRANT';
  instrument_id: string;
  currency: string;
  value: string;
  effective_from: string;
  effective_until?: string | null;
  source: 'ORIGINAL_PLAN' | 'MANAGEMENT';
}

export interface PostTradeReviewContextResponse {
  trade_id: string;
  product_id: string;
  product_name: string | null;
  underlying_id: string | null;
  underlying_name: string | null;
  origin: string;
  read_at: string;
  chart_timezone: string;
  range: {
    start_date: string | null;
    full_exit_date: string | null;
    end_date: string | null;
  };
  executions: RealizedGrossSource[];
  result: {
    definition_version: string;
    basis: RealizedGrossReport['basis'];
    status: ClosedTradeGroup;
    reasons: string[];
    currency_code: string | null;
    total_buy_costs: string | null;
    total_buy_costs_display: string | null;
    total_sale_proceeds: string | null;
    total_sale_proceeds_display: string | null;
    realized_gross_pnl: string | null;
    realized_gross_pnl_display: string | null;
    closing_execution_id: string | null;
    net_pnl: null;
    net_reason: 'FEES_NOT_RECORDED';
  };
  planning: ReviewPlanContext;
  management_events: TradeManagementEventResponse[];
  levels: ReviewPriceLevel[];
  booking_days: PriceChartBookingDay[];
  warrant_history: PositionPriceHistoryReport | null;
  underlying_history: ChartComparison | null;
  gaps: string[];
}
