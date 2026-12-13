import { useEffect, useRef, useState } from 'react';
import { marketApiClient } from '../services/client';
import { underlyingIdentityLabel, underlyingReferenceBlock } from '../services/underlyingReference';
import type { UnderlyingSearchResponse, UnderlyingSummaryResponse } from '../types/api';

const PAGE_SIZE = 100;

/** Public selection slot for existing references; search always runs in the current workspace. */
export function UnderlyingReferenceSelect({
  initialOptions,
  selected,
  fixed = false,
  onSelect,
  onCreate,
}: {
  initialOptions: UnderlyingSummaryResponse[];
  selected: UnderlyingSummaryResponse | null;
  fixed?: boolean;
  onSelect: (item: UnderlyingSummaryResponse | null) => void;
  onCreate: () => void;
}) {
  const [query, setQuery] = useState('');
  const [offset, setOffset] = useState(0);
  const [retry, setRetry] = useState(0);
  const [result, setResult] = useState<UnderlyingSearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const firstSearch = useRef(true);

  useEffect(() => {
    if (fixed) return;
    const controller = new AbortController();
    setLoading(true);
    setError('');
    const timer = window.setTimeout(
      () => {
        // Do not filter by lifecycle, listing or provider. Blocked matches need
        // an explanation, and the server applies the query before pagination.
        void marketApiClient
          .searchUnderlyings(
            { query: query.trim() || undefined, offset, limit: PAGE_SIZE },
            controller.signal,
          )
          .then((response) => {
            if (!controller.signal.aborted) setResult(response);
          })
          .catch(() => {
            if (!controller.signal.aborted)
              setError('Basiswerte konnten nicht geladen werden. Bitte Suche erneut versuchen.');
          })
          .finally(() => {
            if (!controller.signal.aborted) setLoading(false);
          });
      },
      firstSearch.current ? 0 : 200,
    );
    firstSearch.current = false;
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [fixed, query, offset, retry]);

  const page = result?.items ?? initialOptions;
  const options =
    selected && !page.some((item) => item.id === selected.id) ? [selected, ...page] : page;
  const blocked = options.filter((item) => underlyingReferenceBlock(item));

  return (
    <section aria-label="Basiswert auswählen" className="space-y-3">
      {!fixed && (
        <label className="block text-sm">
          Basiswert suchen
          <input
            type="search"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setOffset(0);
            }}
            onKeyDown={(event) => {
              if (event.key === 'Enter') event.preventDefault();
            }}
            placeholder="Name, ISIN, WKN oder Ticker"
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2"
          />
        </label>
      )}
      <label className="block text-sm">
        Basiswert *
        <select
          required
          disabled={fixed}
          value={selected?.id ?? ''}
          onChange={(event) => {
            const item = options.find((option) => option.id === event.target.value) ?? null;
            if (!item || !underlyingReferenceBlock(item)) onSelect(item);
          }}
          className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2"
        >
          <option value="">Bitte wählen</option>
          {options.map((item) => (
            <option
              key={item.id}
              value={item.id}
              disabled={Boolean(underlyingReferenceBlock(item))}
            >
              {fixed ? item.name : underlyingIdentityLabel(item)}
              {underlyingReferenceBlock(item) ? ' · Nicht verwendbar' : ''}
            </option>
          ))}
        </select>
      </label>
      {loading && (
        <p role="status" className="text-sm text-slate-400">
          Basiswerte werden gesucht …
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-amber-200">
          {error}{' '}
          <button
            type="button"
            className="underline"
            onClick={() => setRetry((value) => value + 1)}
          >
            Suche wiederholen
          </button>
        </p>
      )}
      {!fixed && result && !loading && !error && (
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <p>
            {result.total
              ? `${result.offset + 1}–${result.offset + result.items.length} von ${result.total} Basiswerten`
              : 'Keine passenden Basiswerte gefunden.'}
          </p>
          {result.offset > 0 && (
            <button
              type="button"
              className="text-sky-300 underline"
              onClick={() => setOffset(Math.max(0, result.offset - result.limit))}
            >
              Vorherige Basiswerte
            </button>
          )}
          {result.offset + result.items.length < result.total && (
            <button
              type="button"
              className="text-sky-300 underline"
              onClick={() => setOffset(result.offset + result.limit)}
            >
              Weitere Basiswerte
            </button>
          )}
        </div>
      )}
      {blocked.map((item) => (
        <p key={item.id} className="rounded border border-amber-800 p-3 text-sm text-amber-200">
          <strong>{underlyingIdentityLabel(item)}</strong>: {underlyingReferenceBlock(item)}
        </p>
      ))}
      {!fixed && (
        <button type="button" onClick={onCreate} className="text-sm text-sky-300 underline">
          Aktie anlegen
        </button>
      )}
    </section>
  );
}
