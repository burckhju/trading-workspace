// Entirely synthetic, reusable by component and browser qualification.
import type { PostTradeReviewContextResponse } from '../features/post_trade/types/reviewContext';
import type { RealizedGrossSource } from '../features/performance/public/reviewSources';
import type { TradePlanSnapshot } from '../features/trade_plan/public/reviewSources';
import { chartIdentity, chartSeries, comparison } from './chartFixtures';

const tradeId = 'c3000000-0000-4000-8000-000000000001';
const productId = 'c3000000-0000-4000-8000-000000000002';
const underlyingId = 'c3000000-0000-4000-8000-000000000003';
const listingId = 'c3000000-0000-4000-8000-000000000004';
const planId = 'c3000000-0000-4000-8000-000000000005';
const planVersionId = 'c3000000-0000-4000-8000-000000000006';
const readAt = '2026-02-05T12:00:00Z';

function execution(
  index: number,
  side: 'BUY' | 'SELL',
  quantity: number,
  price: string,
  day: string,
  timestamp: string | null = null,
): RealizedGrossSource {
  return {
    execution_id: `c3000000-0000-4000-8000-00000000001${index}`,
    trade_id: tradeId,
    product_id: productId,
    side,
    quantity,
    price_per_unit: price,
    time_precision: timestamp ? 'TIMESTAMP' : 'DATE_ONLY',
    executed_on: timestamp ? null : day,
    executed_at: timestamp,
    execution_timezone: 'Europe/Berlin',
    recorded_at: readAt,
    recorded_by: 'c3000000-0000-4000-8000-000000000090',
    possible_start_at: null,
    possible_end_at: null,
    supersedes_execution_id: null,
    superseded_by_execution_id: null,
    is_effective: true,
    currency_confirmation: null,
    currency_history: [],
    currency_resolution: {
      currency_code: 'EUR',
      source: 'USER_CONFIRMED',
      source_execution_ids: [],
      confirmation_ids: [],
      evidence_ids: [],
      evidence: [],
      reason: null,
      resolver_version: 'execution-currency-v1',
    },
  };
}

export function postTradeReviewContextFixture(
  overrides: Partial<PostTradeReviewContextResponse> = {},
): PostTradeReviewContextResponse {
  const days = ['2025-12-20', '2025-12-22', '2025-12-29', '2026-01-03', '2026-01-07'];
  const executions = [
    execution(1, 'BUY', 100, '2', days[0]),
    execution(2, 'BUY', 100, '4', days[1], '2025-12-22T09:30:00Z'),
    execution(3, 'SELL', 50, '4', days[2]),
    execution(4, 'SELL', 50, '5', days[3]),
    execution(5, 'SELL', 100, '2', days[4]),
  ];
  const original: TradePlanSnapshot = {
    id: planVersionId,
    trade_plan_id: planId,
    version: 1,
    direction: 'LONG',
    thesis: 'Ursprüngliche synthetische These: Ausbruch nach Konsolidierung.',
    entry: {
      type: 'PRICE',
      currency: 'USD',
      price: '100',
      price_from: null,
      price_to: null,
      trigger: null,
      reference_price: null,
      valid_until: null,
      rationale: 'Einstieg nach bestätigtem Ausbruch.',
    },
    invalidation: {
      stop_price: '95',
      invalidation_rule: null,
      rationale: 'Ausbruchsthese bei Unterschreitung verletzt.',
    },
    targets: [
      { sequence: 1, price: '110', rationale: 'Beim ersten Ziel 50 Stück verkaufen.' },
      { sequence: 2, price: '120', rationale: 'Restliche Position prüfen.' },
    ],
    risk_assumptions: {
      thesis_risk: 'Synthetischer Rückfall unter die Unterstützung.',
      max_loss_assumption: 'Dokumentierter Verlust kann durch Slippage höher ausfallen.',
      notes: 'Nach Ziel 1 den Stop prüfen; keine automatische Mengenentscheidung.',
    },
    status: 'APPROVED',
    created_at: '2025-12-19T10:00:00Z',
    created_by: 'c3000000-0000-4000-8000-000000000090',
    previous_version_id: null,
    change_reason: null,
  };
  const amendment: TradePlanSnapshot = {
    ...original,
    id: 'c3000000-0000-4000-8000-000000000007',
    version: 2,
    thesis: 'Spätere synthetische Anpassung nach neuer Information.',
    entry: { ...original.entry, price: '104' },
    invalidation: { ...original.invalidation, stop_price: '98' },
    targets: [
      { sequence: 1, price: '115', rationale: 'Geändertes erstes Ziel.' },
      { sequence: 2, price: '130', rationale: null },
    ],
    created_at: '2025-12-24T11:00:00Z',
    previous_version_id: original.id,
    change_reason: 'Neue Information wurde am Änderungstag dokumentiert.',
  };
  const identity = {
    ...chartIdentity(`listing:${listingId}`, 'Synthetischer Basiswert', 'STOCK'),
    listing_id: listingId,
    underlying_id: underlyingId,
    instrument_id: underlyingId,
    currency: 'USD',
  };
  const underlying = chartSeries(identity);
  underlying.points = ['2025-12-20', '2025-12-22', '2026-01-07', '2026-01-08', '2026-01-12'].map(
    (day, index) => ({
      ...underlying.points[0],
      trading_date: day,
      value: ['100', '105', '110', '115', '120'][index],
      normalized: ['100', '105', '110', '115', '120'][index],
      change_percent: ['0', '5', '10', '15', '20'][index],
      provider: 'Synthetische Testquelle',
      provider_symbol: 'SYNTH',
      received_at: readAt,
      gap_before: index === 2 || index === 4,
    }),
  );
  underlying.first_date = '2025-12-20';
  underlying.last_date = '2026-01-12';
  underlying.observation_count = 5;
  underlying.issues = ['UNOBSERVED_WEEKDAYS'];
  return {
    trade_id: tradeId,
    product_id: productId,
    product_name: 'Synthetischer Optionsschein',
    underlying_id: underlyingId,
    underlying_name: 'Synthetischer Basiswert',
    origin: 'WORKSPACE_SELECTION',
    read_at: readAt,
    chart_timezone: 'Europe/Berlin',
    range: { start_date: '2025-12-20', full_exit_date: '2026-01-07', end_date: '2026-01-12' },
    executions,
    result: {
      definition_version: 'closed-trade-gross-v1',
      basis: {
        id: 'synthetic-full-lifetime-basis',
        read_started_at: readAt,
        read_completed_at: readAt,
        calculated_at: readAt,
        knowledge: 'CURRENT_EFFECTIVE_FACTS',
      },
      status: 'QUALIFIED',
      reasons: [],
      currency_code: 'EUR',
      total_buy_costs: '600',
      total_buy_costs_display: '600.00',
      total_sale_proceeds: '650',
      total_sale_proceeds_display: '650.00',
      realized_gross_pnl: '50',
      realized_gross_pnl_display: '50.00',
      closing_execution_id: executions[4].execution_id,
      net_pnl: null,
      net_reason: 'FEES_NOT_RECORDED',
    },
    planning: {
      status: 'AVAILABLE',
      trade_plan_id: planId,
      bound_version_id: original.id,
      original,
      amendments: [amendment],
      instrument_id: underlyingId,
      price_basis: 'UNDERLYING',
      partial_sale_rules_status: 'TEXT_ONLY',
    },
    management_events: [],
    levels: [
      {
        id: 'original-stop',
        label: 'Ursprünglicher Stop',
        kind: 'STOP',
        price_basis: 'UNDERLYING',
        instrument_id: underlyingId,
        currency: 'USD',
        value: '95',
        effective_from: '2025-12-19',
        source: 'ORIGINAL_PLAN',
      },
      {
        id: 'original-target',
        label: 'Ursprüngliches Ziel 1',
        kind: 'TARGET',
        price_basis: 'UNDERLYING',
        instrument_id: underlyingId,
        currency: 'USD',
        value: '110',
        effective_from: '2025-12-19',
        source: 'ORIGINAL_PLAN',
      },
    ],
    booking_days: executions.map((item, index) => ({
      event_id: item.execution_id,
      chart_date: days[index],
      plottable: true,
      reason: null,
    })),
    warrant_history: null,
    underlying_history: {
      ...comparison([underlying]),
      requested_start: '2025-12-20',
      requested_end: '2026-01-12',
      common_start: '2025-12-20',
      common_end: '2026-01-12',
    },
    gaps: ['NO_WARRANT_HISTORY', 'FEES_NOT_RECORDED'],
    ...overrides,
  };
}
