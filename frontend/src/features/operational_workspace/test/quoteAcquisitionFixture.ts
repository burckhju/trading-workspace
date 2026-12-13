import type { QuoteAcquisitionReport } from '../services/quoteAcquisition';

export function quoteAcquisition(
  overrides: Partial<QuoteAcquisitionReport> = {},
): QuoteAcquisitionReport {
  return {
    trade_id: 'synthetic-trade',
    position_id: 'synthetic-position',
    warrant_id: 'synthetic-warrant',
    purpose: 'INDICATIVE_ENTRY_V2',
    status: 'USABLE',
    reason: 'STORED_QUOTE_SUITABLE',
    assessed_at: '2026-12-11T12:00:00Z',
    route_count: 2,
    selected_source: 'GETTEX_DELAYED',
    listing_id: 'synthetic-listing',
    observed_at: '2026-12-11T11:45:00Z',
    retrieved_at: '2026-12-11T11:59:00Z',
    time_basis: 'SOURCE_TIMESTAMP',
    from_store: true,
    attempts: [],
    prerequisite_reasons: [],
    attempted_route_count: 0,
    budget_exhausted: false,
    execution_usable: false,
    bid: '1.2345678901',
    currency: 'EUR',
    stored_bid_suitable: true,
    selection_status: 'SELECTED',
    selection_reason: 'SAVED_SOURCE_RETAINED',
    ...overrides,
  };
}
