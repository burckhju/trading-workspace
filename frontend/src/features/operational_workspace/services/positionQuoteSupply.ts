import { environment } from '../../../services/environment';
import { requestJson } from '../../market/services/http';

interface PositionQuote {
  trade_id: string;
  position_id: string;
  selected_provider: string | null;
  mic: string | null;
  currency: string | null;
  source_health: string;
  source_verified: boolean;
  bid: string | null;
  ask?: string | null;
  age_seconds?: number | null;
  observed_at: string | null;
  retrieved_at: string | null;
  max_quote_age_seconds: number | null;
  refresh_error: string | null;
}

export interface PositionQuoteSupply {
  assessed_at: string;
  item: PositionQuote | null;
}

export async function readPositionQuoteSupply(
  tradeId: string,
  positionId: string,
  signal: AbortSignal,
): Promise<PositionQuoteSupply> {
  const report = await requestJson<{
    assessed_at: string;
    assessment_scope: string;
    items: PositionQuote[];
  }>(
    `${environment.apiBaseUrl}/api/v1/market-data/positions/quote-coverage?position_id=${encodeURIComponent(positionId)}`,
    { signal },
  );
  const item = report.items?.[0] ?? null;
  if (
    report.assessment_scope !== 'STORED_OBSERVATIONS_NOT_LIVE_VALUATION' ||
    !Array.isArray(report.items) ||
    report.items.length > 1 ||
    !Number.isFinite(Date.parse(report.assessed_at)) ||
    (report.items.length === 1 &&
      (!item || item.trade_id !== tradeId || item.position_id !== positionId))
  ) {
    throw new Error('Der Kursversorgungsstand lässt sich dieser Position nicht zuordnen.');
  }
  return { assessed_at: report.assessed_at, item };
}
