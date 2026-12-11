import { FormEvent, useEffect, useLayoutEffect, useRef, useState } from 'react';
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
  type NavigateFunction,
} from 'react-router-dom';
import { ErrorNotice, LoadingNotice } from '../components/ApiFeedback';
import { marketApiClient } from '../services/client';
import {
  duplicateUnderlyingId,
  underlyingIdentityLabel,
  underlyingReferenceBlock,
} from '../services/underlyingReference';
import {
  underlyingListReturnTo,
  withUnderlyingListReturnTo,
} from '../services/underlyingListNavigation';
import type {
  CurrencyResponse,
  TradingVenueResponse,
  UnderlyingDetailResponse,
  UnderlyingSummaryResponse,
  UnderlyingType,
} from '../types/api';

export function UnderlyingFormPage() {
  const navigate = useNavigate();
  const { underlyingId } = useParams();
  const [searchParams] = useSearchParams();
  const proposalParams = new URLSearchParams(searchParams);
  proposalParams.delete('returnTo');
  const search = proposalParams.toString();
  const returnTo = underlyingListReturnTo(searchParams);
  // A different record or creation proposal must never inherit another form's state.
  return (
    <UnderlyingForm
      key={JSON.stringify([underlyingId, search])}
      underlyingId={underlyingId}
      search={search}
      returnTo={returnTo}
      navigate={navigate}
    />
  );
}

export interface UnderlyingFormGuard {
  dirty: boolean;
  busy: boolean;
}

/** Public inline creation slot. The owning workflow retains its own draft. */
export function UnderlyingCreateForm({
  onCreated,
  onCancel,
  onGuardChange,
}: {
  onCreated: (item: UnderlyingSummaryResponse) => void;
  onCancel: () => void;
  onGuardChange: (guard: UnderlyingFormGuard) => void;
}) {
  return (
    <UnderlyingForm
      underlyingId={undefined}
      search=""
      returnTo={undefined}
      onCreated={onCreated}
      onCancel={onCancel}
      onGuardChange={onGuardChange}
    />
  );
}

function UnderlyingForm({
  underlyingId,
  search,
  returnTo,
  navigate,
  onCreated,
  onCancel,
  onGuardChange,
}: {
  underlyingId: string | undefined;
  search: string;
  returnTo: string | undefined;
  navigate?: NavigateFunction;
  onCreated?: (item: UnderlyingSummaryResponse) => void;
  onCancel?: () => void;
  onGuardChange?: (guard: UnderlyingFormGuard) => void;
}) {
  // Keep the proposal snapshot stable for this keyed form, including equivalent URL encodings.
  const [searchParams] = useState(() => new URLSearchParams(search));
  const editing = Boolean(underlyingId);
  const backTo =
    returnTo ?? (editing && underlyingId ? `/underlyings/${underlyingId}` : '/underlyings');
  const [existing, setExisting] = useState<UnderlyingDetailResponse | null>(null);
  const [venues, setVenues] = useState<TradingVenueResponse[]>([]);
  const [currencies, setCurrencies] = useState<CurrencyResponse[]>([]);
  const [name, setName] = useState('');
  const [type, setType] = useState<UnderlyingType>('STOCK');
  const [isin, setIsin] = useState('');
  const [wkn, setWkn] = useState('');
  const [venueId, setVenueId] = useState('');
  const [ticker, setTicker] = useState('');
  const [currency, setCurrency] = useState('');
  const [formChanged, setFormChanged] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [duplicate, setDuplicate] = useState<UnderlyingDetailResponse | null>(null);
  const [duplicateReadError, setDuplicateReadError] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [ready, setReady] = useState(false);
  const active = useRef(false);
  const savePending = useRef(false);
  const currentReturnTo = useRef(returnTo);
  const dirty = formChanged || Boolean(name || isin || wkn || ticker);

  useEffect(() => {
    onGuardChange?.({ dirty, busy: saving });
  }, [dirty, saving, onGuardChange]);

  // A list-context change is navigation, not a new creation proposal. Keep the
  // form and pending write intact while its completion uses the current safe target.
  useLayoutEffect(() => {
    currentReturnTo.current = returnTo;
  }, [returnTo]);

  const providerSource = !editing ? searchParams.get('source') : null;
  const providerExchange = !editing ? searchParams.get('exchange')?.trim().toUpperCase() : null;
  const providerTicker = !editing ? searchParams.get('ticker')?.trim().toUpperCase() : null;
  const requiredMic = !editing ? searchParams.get('mic')?.trim().toUpperCase() : null;
  const requiredCurrency = requiredMic ? searchParams.get('currency')?.trim().toUpperCase() : null;
  const proposalMismatch = Boolean(
    requiredMic &&
      (venues.find((venue) => venue.id === venueId)?.mic !== requiredMic ||
        (requiredCurrency && currency !== requiredCurrency)),
  );

  // Invalidate old saves during commit, before passive cleanup can run after a response.
  useLayoutEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    void Promise.all([
      marketApiClient.listTradingVenues(),
      marketApiClient.listCurrencies(),
      editing && underlyingId ? marketApiClient.getUnderlying(underlyingId) : Promise.resolve(null),
    ])
      .then(([v, c, detail]) => {
        if (cancelled) return;
        if (editing && (!detail || detail.id !== underlyingId)) {
          throw new Error('The loaded underlying does not match the edit route.');
        }
        setReady(true);
        setVenues(v.items);
        setCurrencies(c.items);
        setVenueId(v.items[0]?.id ?? '');
        setCurrency(c.items[0]?.code ?? '');
        if (detail) {
          setExisting(detail);
          setName(detail.name);
          setType(detail.type);
          setIsin(detail.isin ?? '');
          setWkn(detail.wkn ?? '');
          const primary = detail.listings.find((l) => l.is_primary);
          if (primary) {
            setVenueId(primary.trading_venue_id);
            setTicker(primary.ticker);
            setCurrency(primary.currency_code);
          }
          return;
        }

        const suggestedName = searchParams.get('name')?.trim();
        if (searchParams.get('type') === 'ETF') setType('ETF');
        const suggestedIsin = searchParams.get('isin')?.trim().toUpperCase();
        const suggestedTicker = searchParams.get('ticker')?.trim().toUpperCase();
        const suggestedCurrency = searchParams.get('currency')?.trim().toUpperCase();
        const suggestedMic = searchParams.get('mic')?.trim().toUpperCase();
        if (suggestedName) setName(suggestedName);
        if (suggestedIsin) setIsin(suggestedIsin);
        if (suggestedTicker) setTicker(suggestedTicker);
        if (suggestedCurrency && c.items.some((item) => item.code === suggestedCurrency)) {
          setCurrency(suggestedCurrency);
        }
        if (suggestedMic) {
          const exactVenue = v.items.find((item) => item.mic.toUpperCase() === suggestedMic);
          if (exactVenue) setVenueId(exactVenue.id);
        }
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(reason);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [editing, underlyingId, searchParams]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!active.current || !ready || loading || savePending.current || proposalMismatch) return;
    if (editing && (!existing || existing.id !== underlyingId)) return;
    savePending.current = true;
    setSaving(true);
    onGuardChange?.({ dirty, busy: true });
    setError(null);
    setDuplicate(null);
    setDuplicateReadError('');
    try {
      if (editing && existing) {
        const updated = await marketApiClient.updateUnderlying(existing.id, {
          version: existing.version,
          name,
          isin: isin || null,
          wkn: wkn || null,
        });
        if (active.current)
          void navigate?.(currentReturnTo.current ?? `/underlyings/${updated.id}`, {
            replace: Boolean(currentReturnTo.current),
          });
      } else if (!editing) {
        const created = await marketApiClient.createUnderlying({
          name,
          type,
          isin: isin || null,
          wkn: wkn || null,
          primary_listing: {
            trading_venue_id: venueId,
            ticker,
            currency_code: currency,
            is_primary: true,
          },
        });
        if (active.current) {
          if (onCreated) onCreated(created);
          else
            void navigate?.(
              withUnderlyingListReturnTo(`/underlyings/${created.id}`, currentReturnTo.current),
            );
        }
      }
    } catch (reason) {
      if (active.current) setError(reason);
      const existingId = !editing ? duplicateUnderlyingId(reason) : null;
      if (existingId && active.current) {
        try {
          const item = await marketApiClient.getUnderlying(existingId);
          if (item.id !== existingId) throw new Error('Unpassende Basiswertidentität');
          if (active.current) setDuplicate(item);
        } catch {
          if (active.current)
            setDuplicateReadError(
              'Die vorhandene Aktie konnte nicht geprüft werden. Bitte ihre Stammdaten öffnen oder den Anlageversuch erneut prüfen.',
            );
        }
      }
    } finally {
      savePending.current = false;
      if (active.current) {
        setSaving(false);
        onGuardChange?.({ dirty, busy: false });
      }
    }
  }

  if (loading) return <LoadingNotice label="Formular wird vorbereitet …" />;
  return (
    <section className="w-full max-w-3xl space-y-6">
      <div>
        {!onCreated && (
          <Link to={backTo} className="text-sm text-sky-300">
            ← Zurück
          </Link>
        )}
        <h1 className="mt-3 text-3xl font-semibold">
          {editing ? 'Basiswert bearbeiten' : 'Basiswert anlegen'}
        </h1>
        <p className="mt-2 text-slate-400">
          {editing
            ? 'Stammdaten ändern. Eine bestehende Verifikation kann zurückgesetzt werden.'
            : 'Grunddaten und primäre Notierung werden gemeinsam gespeichert.'}
        </p>
      </div>
      {providerSource === 'EODHD' && (
        <div className="rounded-xl border border-amber-900 bg-amber-950/20 p-4 text-sm">
          <p className="font-medium text-amber-200">Vorschlag aus EODHD übernommen</p>
          <p className="mt-1 text-slate-400">
            Name, ISIN, Ticker und Währung wurden soweit verfügbar vorausgefüllt. Bitte Handelsplatz
            und Stammdaten vor dem Speichern prüfen. Der Provider-Treffer selbst ist noch keine
            Workspace-Wahrheit.
          </p>
          {(providerTicker || providerExchange) && (
            <p className="mt-2 font-mono text-xs text-slate-500">
              Provider: {providerTicker ?? '—'} · {providerExchange ?? '—'}
            </p>
          )}
        </div>
      )}
      {error !== null && <ErrorNotice error={error} />}
      {duplicateReadError && (
        <p role="alert" className="text-sm text-amber-200">
          {duplicateReadError}
        </p>
      )}
      {duplicate && (
        <section
          aria-label="Vorhandene Aktie"
          className="space-y-3 rounded border border-sky-800 p-4 text-sm"
        >
          <p>{underlyingIdentityLabel(duplicate)}</p>
          {underlyingReferenceBlock(duplicate) ? (
            <p role="alert">{underlyingReferenceBlock(duplicate)}</p>
          ) : onCreated ? (
            <button
              type="button"
              disabled={saving}
              onClick={() => onCreated(duplicate)}
              className="rounded bg-sky-700 px-4 py-2"
            >
              Vorhandene Aktie verwenden
            </button>
          ) : (
            <Link
              to={withUnderlyingListReturnTo(
                `/underlyings/${duplicate.id}`,
                currentReturnTo.current,
              )}
              className="text-sky-300 underline"
            >
              Vorhandene Aktie verwenden
            </Link>
          )}
        </section>
      )}
      {!ready && (
        <p className="text-sm text-slate-300">
          Speichern ist gesperrt, weil das Formular nicht vollständig geladen werden konnte. Bitte
          die Seite neu laden oder zurückgehen.
        </p>
      )}
      {requiredMic && (
        <p role={proposalMismatch ? 'alert' : undefined} className="text-sm text-amber-200">
          Dieser Listing-Vorschlag verlangt {requiredMic} / {requiredCurrency ?? 'geprüfte Währung'}
          .
          {proposalMismatch &&
            ' Der passende aktive Handelsplatz bzw. die Währung fehlt in der Auswahl. Bitte zuerst administrieren und die Seite neu laden oder die passende Auswahl treffen.'}{' '}
          <Link to="/trading-venues-admin" className="underline">
            Handelsplätze administrieren
          </Link>{' '}
          ·{' '}
          <Link to="/currencies-admin" className="underline">
            Währungen administrieren
          </Link>{' '}
          ·{' '}
          <Link to="/underlyings/new" className="underline">
            Neuen Basiswert ohne Listing-Vorschlag anlegen
          </Link>
        </p>
      )}
      <form
        aria-label={editing ? 'Basiswert bearbeiten' : 'Basiswert anlegen'}
        onChange={() => {
          setFormChanged(true);
          setDuplicate(null);
          setDuplicateReadError('');
        }}
        onSubmit={(event) => {
          void submit(event);
        }}
        className="space-y-6"
      >
        <fieldset
          disabled={!ready || saving}
          className="rounded-xl border border-slate-800 bg-slate-900/50 p-5"
        >
          <legend className="px-2 font-semibold">1. Grunddaten</legend>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="md:col-span-2">
              <span className="mb-1 block text-sm">Name *</span>
              <input
                required
                maxLength={200}
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              />
            </label>
            <label>
              <span className="mb-1 block text-sm">Basiswertart</span>
              <select
                disabled={editing}
                value={type}
                onChange={(event) => setType(event.target.value as UnderlyingType)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              >
                <option value="STOCK">Aktie</option>
                <option value="ETF">ETF</option>
              </select>
            </label>
            <span />
            <label>
              <span className="mb-1 block text-sm">ISIN</span>
              <input
                value={isin}
                onChange={(e) => setIsin(e.target.value.toUpperCase())}
                maxLength={12}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono"
              />
            </label>
            <label>
              <span className="mb-1 block text-sm">WKN</span>
              <input
                value={wkn}
                onChange={(e) => setWkn(e.target.value.toUpperCase())}
                maxLength={6}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono"
              />
            </label>
          </div>
        </fieldset>
        {!editing && (
          <fieldset
            disabled={!ready || saving}
            className="rounded-xl border border-slate-800 bg-slate-900/50 p-5"
          >
            <legend className="px-2 font-semibold">2. Primäre Notierung</legend>
            <div className="grid gap-4 md:grid-cols-3">
              {venues.length === 1 ? (
                <div>
                  <span className="mb-1 block text-sm">Markt</span>
                  <div
                    aria-label="Automatisch gewählter Markt"
                    className="rounded-lg border border-slate-800 bg-slate-950/70 px-3 py-2 text-slate-300"
                  >
                    {venues[0].name} · {venues[0].mic}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Automatisch übernommen, weil genau ein aktiver Handelsplatz verfügbar ist.
                  </p>
                </div>
              ) : (
                <label>
                  <span className="mb-1 block text-sm">Markt *</span>
                  <select
                    aria-label="Markt *"
                    required
                    value={venueId}
                    onChange={(e) => setVenueId(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
                  >
                    {venues.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.name} · {v.mic}
                      </option>
                    ))}
                  </select>
                  <p className="mt-1 text-xs text-slate-500">
                    Auswahl nur erforderlich, weil mehrere aktive Handelsplätze verfügbar sind.
                  </p>
                </label>
              )}
              <label>
                <span className="mb-1 block text-sm">Ticker *</span>
                <input
                  required
                  maxLength={32}
                  value={ticker}
                  onChange={(e) => setTicker(e.target.value.toUpperCase())}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono"
                />
              </label>
              <label>
                <span className="mb-1 block text-sm">Währung *</span>
                <select
                  required
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
                >
                  {currencies.map((c) => (
                    <option key={c.code} value={c.code}>
                      {c.code} · {c.name}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </fieldset>
        )}
        <div className="flex justify-end gap-3">
          {onCancel ? (
            <button
              type="button"
              disabled={saving}
              onClick={onCancel}
              className="rounded-lg border border-slate-700 px-4 py-2"
            >
              Abbrechen
            </button>
          ) : (
            <Link to={backTo} className="rounded-lg border border-slate-700 px-4 py-2">
              Abbrechen
            </Link>
          )}
          <button
            disabled={!ready || saving || proposalMismatch}
            className="rounded-lg bg-sky-500 px-5 py-2 font-semibold text-slate-950 disabled:opacity-50"
          >
            {saving ? 'Speichern …' : 'Speichern'}
          </button>
        </div>
      </form>
    </section>
  );
}
