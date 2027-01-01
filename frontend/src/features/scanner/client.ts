import { environment } from '../../services/environment';
import { MarketApiError, requestJson } from '../market';
import type {
  DatasetSummary,
  GD50Job,
  HandoffMatches,
  HandoffResult,
  ListingChoice,
  RunDetail,
  RunSummary,
} from './types';

const base = `${environment.apiBaseUrl}/api/v1/scanner`;

function stockUrl(runId: string, symbol: string) {
  return `${base}/runs/${encodeURIComponent(runId)}/stocks/${encodeURIComponent(symbol)}`;
}

// Archive summaries are small. Results and source datasets stay on the server until selected.
async function summaries<T extends { id: string }>(
  path: string,
  signal: AbortSignal,
): Promise<T[]> {
  const items = new Map<string, T>();
  const limit = 200;
  for (let offset = 0; ; offset += limit) {
    const page = await requestJson<T[]>(`${base}/${path}?limit=${limit}&offset=${offset}`, {
      signal,
    });
    for (const item of page) items.set(item.id, item);
    if (page.length < limit) return [...items.values()];
  }
}

export const scannerClient = {
  datasets: (signal: AbortSignal) => summaries<DatasetSummary>('imports', signal),
  runs: (signal: AbortSignal) => summaries<RunSummary>('runs', signal),
  run: (id: string, signal: AbortSignal) =>
    requestJson<RunDetail>(`${base}/runs/${encodeURIComponent(id)}`, { signal }),
  matches: (runId: string, symbol: string, signal: AbortSignal) =>
    requestJson<HandoffMatches>(`${stockUrl(runId, symbol)}/matches`, { signal }),
  handoff: (runId: string, symbol: string, choice: ListingChoice) =>
    requestJson<HandoffResult>(`${stockUrl(runId, symbol)}/handoff`, {
      method: 'POST',
      body: { listing_id: choice.listing_id, underlying_id: choice.underlying_id, confirmed: true },
    }),
  template: () => requestJson<unknown>(`${base}/template`),
  import: (body: unknown) =>
    requestJson<DatasetSummary>(`${base}/imports`, { method: 'POST', body }),
  start: (datasetId: string, method?: 'GD50') =>
    requestJson<RunDetail>(`${base}/runs`, {
      method: 'POST',
      body: { dataset_id: datasetId, ...(method ? { method } : {}) },
    }),
  telegramPreview: () =>
    requestJson<{
      enabled: boolean;
      preview: string;
      last: {
        local_date: string;
        status: string;
        chunks_accepted: number;
        chunks_total: number;
      } | null;
    }>(`${base}/gd50/telegram-preview`),
  collection: (signal: AbortSignal) => requestJson<GD50Job>(`${base}/gd50/collection`, { signal }),
  collect: async (files: File[], sectorOnly = false) => {
    const body = new FormData();
    files.forEach((file) => body.append('originals', file));
    body.append('confirmed', 'true');
    if (sectorOnly) body.append('sector_only', 'true');
    const response = await fetch(`${base}/gd50/collection`, { method: 'POST', body });
    const data = (await response.json()) as GD50Job & { message?: string; detail?: string };
    if (!response.ok)
      throw new Error(
        data.message ??
          (typeof data.detail === 'string' ? data.detail : 'Abrufstart fehlgeschlagen.'),
      );
    return data;
  },
};

export function scannerError(error: unknown, fallback: string) {
  if (error instanceof MarketApiError) {
    const fields = error.response.details
      .map((item) => [item.field, item.message].filter(Boolean).join(' · '))
      .join(' / ');
    return [error.message, fields].filter(Boolean).join(' — ');
  }
  return fallback;
}
