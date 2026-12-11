import { environment } from '../../../services/environment';
import { requestJson } from '../../market/services/http';

export type QuotePurpose =
  | 'INDICATIVE_DISPLAY'
  | 'INDICATIVE_RULE'
  | 'INDICATIVE_ENTRY_V1'
  | 'INDICATIVE_ENTRY_V2'
  | 'ORIGINAL_BID';

export type QuoteAcquisitionStatus =
  | 'USABLE'
  | 'NO_CONFIRMED_ROUTE'
  | 'RUNNING'
  | 'UNSUITABLE'
  | 'PROVIDER_ERROR'
  | 'BLOCKED';

interface QuoteAcquisitionAttempt {
  source: string;
  listing_id: string;
  phase: string;
  status: string;
  reasons: string[];
  observed_at: string | null;
  retrieved_at: string | null;
  time_basis: string | null;
  bid: string | null;
  currency: string | null;
  reference_price?: string | null;
  reference_price_type?: string | null;
  next_retry_at?: string | null;
}

export interface QuoteAcquisitionReport {
  trade_id: string;
  position_id: string;
  warrant_id: string;
  purpose: QuotePurpose;
  status: QuoteAcquisitionStatus;
  reason: string;
  assessed_at: string;
  route_count: number;
  selected_source: string | null;
  listing_id: string | null;
  observed_at: string | null;
  retrieved_at: string | null;
  time_basis: string | null;
  from_store: boolean;
  attempts: QuoteAcquisitionAttempt[];
  prerequisite_reasons: string[];
  attempted_route_count: number;
  budget_exhausted: boolean;
  execution_usable: boolean;
  bid: string | null;
  currency: string | null;
  reference_price?: string | null;
  reference_price_type?: string | null;
  stored_bid_suitable: boolean;
  selection_status: string | null;
  selection_reason: string | null;
  next_retry_at?: string | null;
}

const purposes: readonly string[] = [
  'INDICATIVE_DISPLAY',
  'INDICATIVE_RULE',
  'INDICATIVE_ENTRY_V1',
  'INDICATIVE_ENTRY_V2',
  'ORIGINAL_BID',
];
const statuses: readonly string[] = [
  'USABLE',
  'NO_CONFIRMED_ROUTE',
  'RUNNING',
  'UNSUITABLE',
  'PROVIDER_ERROR',
  'BLOCKED',
];
const nullableString = (value: unknown) => value === null || typeof value === 'string';
const timestamp = (value: unknown) =>
  typeof value === 'string' &&
  /(?:Z|[+-]\d{2}:\d{2})$/.test(value) &&
  Number.isFinite(Date.parse(value));
const optionalTimestamp = (value: unknown) => value === null || timestamp(value);
const strings = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item: unknown) => typeof item === 'string');

function validReport(value: unknown): value is QuoteAcquisitionReport {
  if (typeof value !== 'object' || value === null) return false;
  const report = value as Partial<QuoteAcquisitionReport>;
  return (
    typeof report.trade_id === 'string' &&
    typeof report.position_id === 'string' &&
    typeof report.warrant_id === 'string' &&
    typeof report.purpose === 'string' &&
    purposes.includes(report.purpose) &&
    typeof report.status === 'string' &&
    statuses.includes(report.status) &&
    typeof report.reason === 'string' &&
    timestamp(report.assessed_at) &&
    typeof report.route_count === 'number' &&
    Number.isInteger(report.route_count) &&
    report.route_count >= 0 &&
    nullableString(report.selected_source) &&
    nullableString(report.listing_id) &&
    optionalTimestamp(report.observed_at) &&
    optionalTimestamp(report.retrieved_at) &&
    (report.next_retry_at === undefined || optionalTimestamp(report.next_retry_at)) &&
    nullableString(report.time_basis) &&
    typeof report.from_store === 'boolean' &&
    Array.isArray(report.attempts) &&
    report.attempts.every(
      (attempt: unknown) =>
        typeof attempt === 'object' &&
        attempt !== null &&
        'source' in attempt &&
        typeof attempt.source === 'string' &&
        'listing_id' in attempt &&
        typeof attempt.listing_id === 'string' &&
        'status' in attempt &&
        typeof attempt.status === 'string' &&
        'reasons' in attempt &&
        strings(attempt.reasons) &&
        (!('reference_price' in attempt) || nullableString(attempt.reference_price)) &&
        (!('reference_price_type' in attempt) || nullableString(attempt.reference_price_type)),
    ) &&
    strings(report.prerequisite_reasons) &&
    typeof report.attempted_route_count === 'number' &&
    Number.isInteger(report.attempted_route_count) &&
    report.attempted_route_count >= 0 &&
    typeof report.budget_exhausted === 'boolean' &&
    report.execution_usable === false &&
    nullableString(report.bid) &&
    nullableString(report.currency) &&
    (report.reference_price === undefined || nullableString(report.reference_price)) &&
    (report.reference_price_type === undefined || nullableString(report.reference_price_type)) &&
    typeof report.stored_bid_suitable === 'boolean' &&
    nullableString(report.selection_status) &&
    nullableString(report.selection_reason) &&
    (report.status !== 'USABLE' || (report.selected_source !== null && report.listing_id !== null))
  );
}

async function acquisition(
  method: 'GET' | 'POST',
  tradeId: string,
  positionId: string,
  signal: AbortSignal,
  purpose?: QuotePurpose,
): Promise<QuoteAcquisitionReport> {
  const query = purpose ? `?purpose=${encodeURIComponent(purpose)}` : '';
  const report = await requestJson<unknown>(
    `${environment.apiBaseUrl}/api/v1/position-monitoring/trades/${encodeURIComponent(tradeId)}/quote-acquisition${query}`,
    { method, signal },
  );
  if (
    !validReport(report) ||
    report.trade_id !== tradeId ||
    report.position_id !== positionId ||
    (purpose !== undefined && report.purpose !== purpose)
  ) {
    throw new Error('Der Kursprüfstand lässt sich dieser Position nicht sicher zuordnen.');
  }
  return report;
}

export function readQuoteAcquisition(
  tradeId: string,
  positionId: string,
  signal: AbortSignal,
  purpose?: QuotePurpose,
): Promise<QuoteAcquisitionReport> {
  return acquisition('GET', tradeId, positionId, signal, purpose);
}

export function requestQuoteAcquisition(
  tradeId: string,
  positionId: string,
  signal: AbortSignal,
  purpose?: QuotePurpose,
): Promise<QuoteAcquisitionReport> {
  return acquisition('POST', tradeId, positionId, signal, purpose);
}
