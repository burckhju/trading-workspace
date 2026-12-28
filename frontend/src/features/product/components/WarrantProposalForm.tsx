import { describeFormError } from '../../../shared/notices/formError';
import { ActionFeedback } from '../../../shared/notices/ActionFeedback';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { MarketApiError, MarketTransportError } from '../../market/services/http';
import type { ProductFormGuard } from '../hooks/useProductNavigationGuard';
import { PendingNavigationGuard } from '../../../components/PendingNavigationGuard';
import { warrantApiClient } from '../services/client';
import { warrantOnboardingClient } from '../services/onboarding';
import type {
  ConfirmedWarrant,
  OnboardingCheck,
  OnboardingField,
  OnboardingPreview,
  OnboardingSource,
} from '../types/onboarding';

const buttonClass = 'rounded border border-slate-700 px-3 py-2 text-sm disabled:opacity-50';
const inputClass = 'mt-1 w-full min-w-0 rounded border border-slate-700 bg-slate-950 p-2';
const fieldStatus = {
  FOUND: 'Aus Quelle belegt',
  UNCHANGED: 'Unverändert',
  CONFLICT: 'Widerspruch – Entscheidung offen',
  MISSING: 'Beleg fehlt',
  DECIDED: 'Entscheidung geprüft',
};
const checkStatus = { CONFIRMED: 'Bestätigt', OPEN: 'Offen', BLOCKED: 'Noch nicht auswertbar' };

function sourceUrl(reference: string): string | undefined {
  try {
    const url = new URL(reference);
    return ['https:', 'http:'].includes(url.protocol) ? url.href : undefined;
  } catch {
    return undefined;
  }
}

function Source({ source }: { source: OnboardingSource }) {
  const url = sourceUrl(source.reference);
  return (
    <div className="break-words text-xs text-slate-400">
      {url ? (
        <a href={url} target="_blank" rel="noreferrer" className="text-sky-300 underline">
          {source.label}
        </a>
      ) : (
        source.label
      )}
      {' · '}Belegstand: {source.observed_at}
      <details className="mt-1">
        <summary className="cursor-pointer">Quellennachweis</summary>
        <span className="mt-1 block break-all">{source.reference}</span>
        {source.sha256 && <span className="block break-all">SHA-256: {source.sha256}</span>}
      </details>
    </div>
  );
}

function Check({ label, check }: { label: string; check: OnboardingCheck }) {
  return (
    <div className="rounded border border-slate-700 p-3">
      <dt className="font-medium">{label}</dt>
      <dd className="mt-1 text-sm">
        <span>{checkStatus[check.state]}</span>
        <span className="mt-1 block text-slate-400">{check.message}</span>
      </dd>
    </div>
  );
}

function needsDecision(field: OnboardingField): boolean {
  return field.required && (field.status === 'CONFLICT' || field.status === 'MISSING');
}

function missingReference(field: OnboardingField): boolean {
  return (
    needsDecision(field) &&
    ['issuer_id', 'underlying_id'].includes(field.key) &&
    field.options.length === 0
  );
}

function underlyingManagementUrl(preview: OnboardingPreview | null): string {
  const fallback = '/underlyings';
  const fields = preview?.fields.filter((field) => field.key === 'underlying_isin') ?? [];
  if (fields.length !== 1 || preview?.conflicts.includes('underlying_isin')) return fallback;
  const field = fields[0];
  const isin = field.proposed_value;
  if (
    !['FOUND', 'UNCHANGED'].includes(field.status) ||
    !isin ||
    !/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(isin) ||
    (field.current_value !== null && field.current_value !== isin) ||
    field.sources.length === 0 ||
    field.sources.some((fact) => fact.key !== 'underlying_isin' || fact.value !== isin)
  ) {
    return fallback;
  }
  // Carry only the exact, checksum-valid identity from the saved evidence, not a name guess.
  const digits = isin.replace(/[A-Z]/g, (letter) => String(letter.charCodeAt(0) - 55));
  let sum = 0;
  for (let index = digits.length - 1; index >= 0; index -= 1) {
    const digit = Number(digits[index]) * ((digits.length - 1 - index) % 2 === 1 ? 2 : 1);
    sum += Math.floor(digit / 10) + (digit % 10);
  }
  return sum % 10 === 0 ? `${fallback}?${new URLSearchParams({ query: isin })}` : fallback;
}

function displayValue(field: OnboardingField, value: string | null): string {
  if (value === null) return 'Offen';
  return field.options.find((option) => option.value === value)?.label ?? value;
}

/** Shared product-owned review flow. Import consumers hand in a row identity, never copied facts. */
export function WarrantProposalForm({
  intent,
  initialIsin = '',
  importRowId,
  expectedUnderlyingId,
  onConfirmed,
  onCancel,
  onGuardChange,
}: {
  intent?: { mode: 'plan' | 'purchase'; onProduct: (id: string) => void };
  initialIsin?: string;
  importRowId?: string;
  expectedUnderlyingId?: string;
  onConfirmed?: (product: ConfirmedWarrant) => void;
  onCancel?: () => void;
  onGuardChange?: (guard: ProductFormGuard) => void;
}) {
  const continuing = useRef(false);
  const [isin, setIsin] = useState(initialIsin);
  const identifier = isin.trim().toUpperCase();
  const useWkn = !importRowId && !initialIsin && /^[0-9A-Z]{6}$/.test(identifier);
  function openProduct(id: string) {
    continuing.current = true;
    intent?.onProduct(id);
  }
  const [needsIsin, setNeedsIsin] = useState(!initialIsin && !importRowId);
  const [preview, setPreview] = useState<OnboardingPreview | null>(null);
  const [decisions, setDecisions] = useState<Record<string, string>>({});
  const [confirmed, setConfirmed] = useState<ConfirmedWarrant | null>(null);
  const [pending, setPending] = useState<'prepare' | 'review' | 'confirm' | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const submitting = useRef(false);
  const mounted = useRef(true);
  const controller = useRef<AbortController | null>(null);
  const guardCallback = useRef(onGuardChange);
  guardCallback.current = onGuardChange;
  const busy = pending !== null;
  const dirty = !confirmed && (Boolean(preview) || isin !== initialIsin);

  useEffect(() => {
    guardCallback.current?.({ dirty, busy });
  }, [dirty, busy]);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      controller.current?.abort();
    };
  }, []);

  function begin(action: 'prepare' | 'review' | 'confirm'): AbortSignal | undefined {
    if (submitting.current || confirmed) return undefined;
    submitting.current = true;
    setPending(action);
    guardCallback.current?.({ dirty, busy: true });
    setError('');
    setNotice('');
    controller.current = new AbortController();
    return controller.current.signal;
  }

  function finish() {
    submitting.current = false;
    if (mounted.current) setPending(null);
  }

  function reportFailure(cause: unknown, confirming = false) {
    if (!mounted.current || controller.current?.signal.aborted) return;
    if (cause instanceof MarketApiError && cause.response.code === 'IMPORT_ISIN_REQUIRED') {
      setNeedsIsin(true);
      setError(
        'Im Import fehlt die eindeutige ISIN. Bitte die ISIN dieses Optionsscheins einmal angeben.',
      );
      return;
    }
    setError(
      cause instanceof MarketTransportError
        ? confirming
          ? 'Die Bestätigungsantwort fehlt. Sie können dieselbe Übernahme erneut prüfen; der Vorschlag wird nur einmal übernommen. Ihre Eingaben bleiben erhalten.'
          : 'Die Vorschau konnte nicht geladen werden. Bitte erneut versuchen; Ihre Eingaben bleiben erhalten.'
        : cause instanceof Error
          ? describeFormError(cause)
          : 'Der Vorschlag konnte nicht verarbeitet werden.',
    );
  }

  async function prepare(event: FormEvent) {
    event.preventDefault();
    const signal = begin('prepare');
    if (!signal) return;
    try {
      if (intent) {
        if (!useWkn && !/^[A-Z]{2}[A-Z0-9]{9}[0-9]$/.test(identifier)) {
          throw new Error('Bitte die sechsstellige WKN oder die zwölfstellige ISIN eingeben.');
        }
        // Existing products need neither provider acquisition nor a new confirmation.
        const items = await warrantApiClient.list(signal);
        if (!mounted.current || signal.aborted) return;
        const matches = items.filter((item) => (useWkn ? item.wkn : item.isin) === identifier);
        if (matches.length > 1 || (matches.length === 1 && !matches[0].id))
          throw new Error('Die Kennung ist nicht eindeutig. Bitte die Produktdaten prüfen.');
        if (matches.length === 1) {
          openProduct(matches[0].id);
          return;
        }
      }
      const next = await warrantOnboardingClient.prepare(
        {
          ...(useWkn ? { wkn: identifier } : identifier ? { isin: identifier } : {}),
          ...(importRowId ? { import_row_id: importRowId } : {}),
        },
        signal,
      );
      if (!mounted.current || signal.aborted) return;
      if (
        useWkn &&
        !next.fields.some(
          (field) =>
            field.key === 'wkn' &&
            field.proposed_value === identifier &&
            field.status !== 'CONFLICT',
        )
      )
        throw new Error(
          'Die WKN konnte nicht eindeutig zugeordnet werden. Bitte die ISIN vom Beleg verwenden.',
        );
      setPreview(next);
      setDecisions({});
    } catch (cause) {
      reportFailure(cause);
    } finally {
      finish();
    }
  }

  async function review(event?: FormEvent, referencesOnly = false) {
    event?.preventDefault();
    if (!preview) return;
    const signal = begin('review');
    if (!signal) return;
    try {
      const next = await warrantOnboardingClient.review(
        preview.proposal_id,
        preview.fingerprint,
        referencesOnly ? {} : decisions,
        signal,
      );
      if (!mounted.current || signal.aborted) return;
      setPreview(next);
      setDecisions(
        Object.fromEntries(
          Object.entries(decisions).filter(([key, value]) => {
            const field = next.fields.find((item) => item.key === key);
            return (
              field &&
              needsDecision(field) &&
              (field.options.length === 0 || field.options.some((option) => option.value === value))
            );
          }),
        ),
      );
      setNotice(
        'Die Vorschau wurde aktualisiert. Bitte die geprüften Werte vor der Übernahme ansehen.',
      );
    } catch (cause) {
      reportFailure(cause);
    } finally {
      finish();
    }
  }

  async function confirm() {
    if (!preview || !preview.can_confirm || Object.keys(decisions).length > 0) return;
    const signal = begin('confirm');
    if (!signal) return;
    try {
      const result = await warrantOnboardingClient.confirm(
        preview.proposal_id,
        preview.fingerprint,
      );
      if (!mounted.current) return;
      if (result.outcome === 'REFRESHED' && result.proposal) {
        setPreview(result.proposal);
        setDecisions({});
        setNotice(
          'Die Grundlage hat sich geändert. Bitte die aktualisierte Vorschau prüfen und erneut bestätigen.',
        );
      } else if (result.outcome === 'CONFIRMED' && result.product_id && result.underlying_id) {
        const product = { product_id: result.product_id, underlying_id: result.underlying_id };
        setConfirmed(product);
        guardCallback.current?.({ dirty: false, busy: false });
        onConfirmed?.(product);
        if (intent) openProduct(product.product_id);
      } else {
        setError(
          'Die Übernahme konnte nicht eindeutig bestätigt werden. Bitte denselben Vorschlag erneut prüfen.',
        );
      }
    } catch (cause) {
      reportFailure(cause, true);
    } finally {
      finish();
    }
  }

  const fields =
    preview?.fields.filter(
      (field) =>
        !preview.existing_product_id ||
        (field.status !== 'UNCHANGED' && (field.status !== 'MISSING' || field.required)),
    ) ?? [];
  const decisionFields = fields.filter(needsDecision);
  const missingReferences = decisionFields.filter(missingReference);
  const editableDecisionFields = decisionFields.filter((field) => !missingReference(field));
  const contextConflict = Boolean(
    preview &&
      expectedUnderlyingId &&
      preview.fields.find((field) => field.key === 'underlying_id')?.proposed_value !==
        expectedUnderlyingId,
  );

  return (
    <section
      aria-label="Optionsschein vorbereiten"
      className="min-w-0 space-y-4 rounded-xl border border-slate-800 p-5"
    >
      {intent && (
        <PendingNavigationGuard
          busy={busy}
          shouldBlock={() => !continuing.current && (busy || Boolean(preview && !confirmed))}
        />
      )}
      <header>
        <h2 className="text-lg font-medium">
          {intent?.mode === 'purchase'
            ? 'Kauf ohne Tradeplan erfassen'
            : intent?.mode === 'plan'
              ? 'Mit Optionsschein planen'
              : 'Optionsschein vorbereiten'}
        </h2>
        <p className="mt-1 text-sm text-slate-400">
          {intent
            ? 'Bekannte Produkte öffnen sich direkt. Neue Produktdaten vor der Übernahme prüfen.'
            : importRowId
              ? 'Die ISIN wird aus der Importzeile übernommen. Gefundene Daten gemeinsam bestätigen.'
              : 'ISIN oder WKN einmal eingeben. Gefundene Daten und Quellen vor der Übernahme prüfen.'}
        </p>
      </header>
      {confirmed ? (
        <div className="space-y-3">
          <p role="status">
            Optionsschein bestätigt. Das Produkt steht für Tradeplan und Kauferfassung bereit.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              className={buttonClass}
              to={`/trade-plans?${new URLSearchParams({ warrant_id: confirmed.product_id })}`}
            >
              Tradeplan für diesen Optionsschein anlegen
            </Link>
            <Link
              className={buttonClass}
              to={`/executions?${new URLSearchParams({ product_id: confirmed.product_id })}`}
            >
              Tatsächlichen externen Kauf erfassen
            </Link>
            <Link
              className={buttonClass}
              to={`/warrants-admin?${new URLSearchParams({ product_id: confirmed.product_id })}`}
            >
              Produktdetails öffnen
            </Link>
          </div>
          <p className="text-sm text-slate-400">
            Menge, Kaufpreis, Ausführungszeit und tatsächliche Buchungswährung werden bei der
            Kauferfassung aus dem Beleg oder Ihrer bestätigten Buchung übernommen.
          </p>
        </div>
      ) : !preview ? (
        <form onSubmit={(event) => void prepare(event)} className="space-y-3">
          <fieldset disabled={busy} className="min-w-0 space-y-3">
            {needsIsin ? (
              <label className="block text-sm">
                {importRowId ? 'ISIN des Optionsscheins' : 'ISIN oder WKN des Optionsscheins'}
                <input
                  required
                  autoFocus={!intent}
                  aria-invalid={Boolean(error)}
                  aria-describedby={error ? 'warrant-identifier-issue' : undefined}
                  value={isin}
                  onChange={(event) => {
                    setError('');
                    setIsin(event.target.value.toUpperCase());
                  }}
                  className={inputClass}
                  autoComplete="off"
                />
              </label>
            ) : initialIsin ? (
              <p className="font-mono text-sm">ISIN {initialIsin}</p>
            ) : null}
            {needsIsin && error && (
              <p id="warrant-identifier-issue" className="text-sm font-semibold text-rose-300">
                Kennung prüfen – die Produktdaten konnten nicht übernommen werden.
              </p>
            )}
            <button
              disabled={busy}
              className="rounded bg-sky-800 px-4 py-2 text-sm disabled:opacity-50"
            >
              {pending === 'prepare'
                ? 'Daten werden vorbereitet …'
                : importRowId
                  ? 'Daten aus Import vorbereiten'
                  : intent
                    ? 'Optionsschein öffnen'
                    : useWkn
                      ? 'Daten zur WKN vorbereiten'
                      : 'Daten zur ISIN vorbereiten'}
            </button>
          </fieldset>
        </form>
      ) : (
        <div className="space-y-5">
          <div>
            <h3 className="font-semibold">
              {preview.existing_product_id
                ? 'Vorgeschlagene Änderungen'
                : 'Vorschau der Produktdaten'}
            </h3>
            <p className="mt-1 font-mono text-sm">ISIN {preview.isin}</p>
          </div>
          <div className="space-y-3">
            {fields.map((field) => (
              <section
                key={field.key}
                aria-label={field.label}
                className="rounded border border-slate-800 p-3"
              >
                <h4 className="font-medium">{field.label}</h4>
                <p className="mt-1 text-sm">
                  {displayValue(field, field.proposed_value)}{' '}
                  <span className="text-xs text-slate-400">
                    ·{' '}
                    {field.status === 'CONFLICT' && !field.required
                      ? 'Widersprüchliche Belege – bleibt offen'
                      : fieldStatus[field.status]}
                  </span>
                </p>
                {preview.existing_product_id && field.current_value !== null && (
                  <p className="mt-1 text-sm text-slate-400">
                    Bisher: {displayValue(field, field.current_value)}
                  </p>
                )}
                {field.sources.length > 0 && (
                  <ul className="mt-2 space-y-2">
                    {field.sources.map((fact, index) => (
                      <li key={`${fact.source.reference}:${index}`}>
                        <span className="text-sm">{displayValue(field, fact.value)}</span>
                        <Source source={fact.source} />
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            ))}
            {fields.length === 0 && (
              <p className="text-sm text-slate-400">
                Keine Änderungen an den vorhandenen Stammdaten vorgeschlagen.
              </p>
            )}
          </div>
          {Boolean(preview.listings?.length) && (
            <section aria-label="Belegte Notierungen" className="space-y-3">
              <h3 className="font-semibold">Belegte Notierungen (keine Ausstiegswahl)</h3>
              <p className="text-sm text-slate-400">
                Notierungen können unterschiedliche Währungen haben. Den tatsächlichen
                Ausführungsplatz belegt erst die Buchung.
              </p>
              <div className="overflow-x-auto">
                <table className="w-full table-fixed text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-700">
                      <th className="w-1/4 py-2 pr-2">MIC</th>
                      <th className="w-1/4 py-2 pr-2">Währung</th>
                      <th className="py-2">Quelle</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.listings?.map((listing, index) => (
                      <tr
                        key={`${listing.venue_mic}:${listing.quotation_currency}:${index}`}
                        className="border-b border-slate-800 align-top"
                      >
                        <td className="py-3 pr-3">
                          {listing.venue_mic}
                          {listing.symbol && (
                            <span className="block text-xs text-slate-400">{listing.symbol}</span>
                          )}
                        </td>
                        <td className="py-3 pr-3">{listing.quotation_currency}</td>
                        <td className="py-3">
                          <Source source={listing.source} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
          <dl aria-label="Kurs- und Prüfbereitschaft" className="grid gap-3 sm:grid-cols-3">
            <Check label="Kursweg bestätigt" check={preview.readiness.route} />
            <Check label="Geeigneter Geldkurs vorhanden" check={preview.readiness.bid} />
            <Check
              label="Einstandsvergleich auswertbar"
              check={preview.readiness.cost_comparison}
            />
          </dl>
          {preview.open_evidence.length > 0 && (
            <details
              aria-label="Offene Belege"
              className="rounded border border-amber-900 p-3 text-sm"
            >
              <summary className="cursor-pointer font-medium">
                Offene Belege ({preview.open_evidence.length})
              </summary>
              <ul className="mt-2 list-inside list-disc space-y-1">
                {preview.open_evidence.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
              <p className="mt-2 text-slate-400">
                Offene optionale Belege können später über die vorhandenen erlaubten Datenwege
                ergänzt werden. Nur die jeweils betroffene Prüfung bleibt offen.
              </p>
            </details>
          )}
          {decisionFields.length > 0 && (
            <form
              onSubmit={(event) => void review(event)}
              className="space-y-3 rounded border border-amber-800 p-4"
            >
              <h3 className="font-semibold">Noch zu klären</h3>
              <p className="text-sm text-slate-400">
                Bitte diese Entscheidungen und fehlenden Pflichtangaben gemeinsam ergänzen.
              </p>
              <fieldset disabled={busy} className="grid min-w-0 gap-3 sm:grid-cols-2">
                {editableDecisionFields.map((field) => (
                  <label key={field.key} className="block text-sm">
                    {field.label}
                    {field.options.length > 0 ? (
                      <select
                        required
                        value={decisions[field.key] ?? ''}
                        className={inputClass}
                        onChange={(event) =>
                          setDecisions({ ...decisions, [field.key]: event.target.value })
                        }
                      >
                        <option value="">Bitte entscheiden</option>
                        {field.options.map((option) => (
                          <option key={option.value} value={option.value}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <input
                        required
                        value={decisions[field.key] ?? ''}
                        className={inputClass}
                        type={field.input_kind === 'date' ? 'date' : 'text'}
                        inputMode={field.input_kind === 'decimal' ? 'decimal' : undefined}
                        onChange={(event) =>
                          setDecisions({ ...decisions, [field.key]: event.target.value })
                        }
                      />
                    )}
                  </label>
                ))}
              </fieldset>
              {missingReferences.map((field) => (
                <div key={field.key} className="space-y-2 text-sm">
                  <h4 className="font-medium">{field.label}: passende Referenz fehlt</h4>
                  <p className="text-slate-400">
                    Keine passende Auswahl vorhanden. Bitte die vorhandenen Referenzdaten ergänzen
                    und diesen Vorschlag anschließend erneut prüfen. Die ISIN und Ihre Angaben
                    bleiben erhalten.
                  </p>
                  <Link
                    to={
                      field.key === 'underlying_id'
                        ? underlyingManagementUrl(preview)
                        : '/issuers-admin'
                    }
                    target="_blank"
                    rel="noreferrer"
                    className="text-sky-300 underline"
                  >
                    {field.key === 'underlying_id' ? 'Basiswerte' : 'Emittenten'} verwalten (neuer
                    Tab)
                  </Link>
                </div>
              ))}
              <div className="flex flex-wrap gap-3">
                {editableDecisionFields.length > 0 && (
                  <button disabled={busy} className={buttonClass}>
                    {pending === 'review' ? 'Wird geprüft …' : 'Angaben gemeinsam prüfen'}
                  </button>
                )}
                {missingReferences.length > 0 && (
                  <button
                    type="button"
                    disabled={busy}
                    className={buttonClass}
                    onClick={() => void review(undefined, true)}
                  >
                    {pending === 'review' ? 'Wird geprüft …' : 'Referenzdaten erneut prüfen'}
                  </button>
                )}
              </div>
            </form>
          )}
          {contextConflict && (
            <p role="alert" className="text-sm text-amber-300">
              Der vorgeschlagene Basiswert passt nicht zum geöffneten Auswahlkontext. Bitte den
              Optionsschein im Produktkatalog prüfen.
            </p>
          )}
          <button
            type="button"
            disabled={
              busy || !preview.can_confirm || Object.keys(decisions).length > 0 || contextConflict
            }
            onClick={() => void confirm()}
            className="rounded bg-emerald-800 px-4 py-2 text-sm disabled:opacity-50"
          >
            {pending === 'confirm' ? 'Wird übernommen …' : 'Geprüften Vorschlag übernehmen'}
          </button>
        </div>
      )}
      {notice && <ActionFeedback message={notice} />}
      {error && <ActionFeedback message={error} kind="error" />}
      {onCancel && (
        <button type="button" disabled={busy} onClick={onCancel} className={buttonClass}>
          {confirmed ? 'Fertig' : 'Vorbereitung abbrechen'}
        </button>
      )}
    </section>
  );
}
