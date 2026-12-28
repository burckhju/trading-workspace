import { describeFormError } from '../../../shared/notices/formError';
import { ActionFeedback } from '../../../shared/notices/ActionFeedback';
import { FormEvent, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { Link, UNSAFE_DataRouterContext, useNavigate, useSearchParams } from 'react-router-dom';

import { MarketApiError } from '../../market/services/http';
import { PendingNavigationGuard } from '../../../components/PendingNavigationGuard';
import { TradePlanContentForm } from '../forms/TradePlanContentForm';
import { primaryCurrency, useRulePriceAxes } from '../forms/useRulePriceAxes';
import { applySharedRuleBinding, createEmptyTradePlanContent } from '../forms/content';
import type { PriceBinding } from '../../trade/types/api';
import { tradePlanApiClient } from '../services/client';
import { loadTradePlanOrigin, type TradePlanCreationContext } from '../services/originContext';
import { loadCandidatePlanCurrencySuggestion } from '../services/planCurrencySuggestion';
import { isTradePlanDetailResponse } from '../services/responseContext';
import type { CreateTradePlanRequest, TradePlanContentRequest } from '../types/api';
import { ExistingTradePlanPage } from './ExistingTradePlanPage';

function CreateTradePlanForm() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const dataRouter = useContext(UNSAFE_DataRouterContext);
  const contextKey = searchParams.toString();
  const [origin, setOrigin] = useState<TradePlanCreationContext | null>(null);
  const [warrantId, setWarrantId] = useState('');
  const [ruleBasis, setRuleBasis] = useState<PriceBinding['basis'] | 'SEPARATE'>('WARRANT');
  const [ruleCurrencyOverride, setRuleCurrencyOverride] = useState<string | null>(null);
  const priceAxes = useRulePriceAxes(
    warrantId,
    origin?.underlying ?? null,
    ruleBasis === 'WARRANT',
  );
  const ruleCurrency =
    ruleBasis === 'SEPARATE'
      ? ''
      : (ruleCurrencyOverride ?? priceAxes.suggestedCurrencies[ruleBasis] ?? '');
  const sharedBinding: PriceBinding | null =
    ruleBasis !== 'SEPARATE' &&
    /^[A-Z]{3}$/.test(ruleCurrency) &&
    (ruleBasis === 'WARRANT' ? warrantId : priceAxes.underlyingId)
      ? {
          basis: ruleBasis,
          instrument_id: ruleBasis === 'WARRANT' ? warrantId : priceAxes.underlyingId,
          currency: ruleCurrency,
        }
      : null;
  const [content, setContent] = useState<TradePlanContentRequest>(createEmptyTradePlanContent);
  const [loading, setLoading] = useState(true);
  const [contextError, setContextError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [currencyHint, setCurrencyHint] = useState<string>();
  const dirty = useRef(false);
  const humanEdited = useRef(false);
  const initializedCurrency = useRef<string | null>(null);
  const currencyRequest = useRef(0);
  const mutation = useRef(false);
  const active = useRef(true);
  const shouldBlock = useCallback(() => dirty.current || mutation.current, []);

  useEffect(() => {
    active.current = true;
    const controller = new AbortController();
    setLoading(true);
    setContextError(null);
    setOrigin(null);
    void loadTradePlanOrigin(new URLSearchParams(contextKey), controller.signal)
      .then((resolved) => {
        if (controller.signal.aborted) return;
        if (resolved?.type === 'MANUAL') {
          const currency = primaryCurrency(resolved.underlying);
          if (currency && !humanEdited.current) {
            initializedCurrency.current = currency;
            setContent((current) => ({ ...current, entry: { ...current.entry, currency } }));
            setCurrencyHint(
              'Einstiegswährung aus der aktiven Hauptnotierung des Basiswerts. Bei Bedarf ändern.',
            );
          }
        }
        setOrigin(resolved);
        setWarrantId(resolved?.warrants.length === 1 ? resolved.warrants[0].id : '');
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setContextError(
            error instanceof Error ? error.message : 'Der Ursprung konnte nicht geladen werden.',
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => {
      active.current = false;
      controller.abort();
    };
  }, [contextKey]);

  useEffect(() => {
    const generation = ++currencyRequest.current;
    if (origin?.type !== 'CANDIDATE_EVALUATION') return;
    const controller = new AbortController();
    const isCurrent = () =>
      active.current && !controller.signal.aborted && currencyRequest.current === generation;

    // This optional read cannot change the validity or loading state of the origin.
    void loadCandidatePlanCurrencySuggestion(origin, controller.signal)
      .then((suggestion) => {
        if (
          !isCurrent() ||
          !suggestion ||
          humanEdited.current ||
          initializedCurrency.current !== null ||
          mutation.current
        )
          return;
        initializedCurrency.current = suggestion.currency;
        setContent((current) => ({
          ...current,
          entry: { ...current.entry, currency: suggestion.currency },
        }));
        setCurrencyHint(
          `Initialvorschlag aus Analyse ${suggestion.analysisId}, Version ${suggestion.version}. Die Planwährung bleibt editierbar.`,
        );
      })
      .catch(() => {
        if (!isCurrent() || humanEdited.current || initializedCurrency.current !== null) return;
        setCurrencyHint(
          'Kein Währungsvorschlag verfügbar. Die Planwährung kann manuell eingegeben werden.',
        );
      });
    return () => {
      currencyRequest.current += 1;
      controller.abort();
    };
  }, [origin]);

  function changeOrigin() {
    if (mutation.current) return;
    if (
      !dataRouter &&
      dirty.current &&
      !window.confirm(
        'Ungespeicherte Planänderungen verwerfen und einen anderen Ursprung auswählen?',
      )
    )
      return;
    setSearchParams(new URLSearchParams());
  }

  async function createPlan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (
      !origin ||
      !origin.warrants.some((warrant) => warrant.id === warrantId) ||
      loading ||
      mutation.current ||
      uncertain ||
      (ruleBasis !== 'SEPARATE' && !sharedBinding)
    )
      return;
    mutation.current = true;
    setBusy(true);
    setMessage(null);
    const boundContent = sharedBinding ? applySharedRuleBinding(content, sharedBinding) : content;
    const request: CreateTradePlanRequest =
      origin.type === 'MANUAL'
        ? {
            ...boundContent,
            origin_type: 'MANUAL',
            underlying_id: origin.underlying.id,
            warrant_id: warrantId,
          }
        : {
            ...boundContent,
            warrant_id: warrantId,
            origin_type: 'CANDIDATE_EVALUATION',
            candidate_id: origin.candidateId,
            candidate_evaluation_id: origin.evaluation.id,
          };
    try {
      const created = await tradePlanApiClient.create(request);
      if (!active.current) return;
      if (
        !isTradePlanDetailResponse(created) ||
        !created.plan.id ||
        !created.latest_version.id ||
        created.latest_version.status !== 'DRAFT' ||
        created.plan.warrant_id !== warrantId ||
        created.plan.underlying_id !== origin.underlying.id ||
        created.plan.origin_type !== origin.type ||
        created.latest_version.trade_plan_id !== created.plan.id ||
        (origin.type === 'CANDIDATE_EVALUATION' &&
          (created.plan.candidate_id !== origin.candidateId ||
            created.plan.candidate_evaluation_id !== origin.evaluation.id)) ||
        (origin.type === 'MANUAL' &&
          (created.plan.candidate_id !== null || created.plan.candidate_evaluation_id !== null))
      ) {
        setUncertain(true);
        setMessage(
          'Die Speicherung wurde beantwortet, aber die zurückgegebenen Referenzen passen nicht zum gewählten Ursprung. Bitte den Plan in der Übersicht prüfen; die Anlage wird nicht wiederholt.',
        );
        return;
      }
      dirty.current = false;
      mutation.current = false;
      void navigate(
        {
          pathname: '/trade-plans',
          search: new URLSearchParams({
            trade_plan_id: created.plan.id,
            trade_plan_version_id: created.latest_version.id,
          }).toString(),
        },
        {
          replace: true,
          state: {
            confirmedTradePlan: created,
            confirmationMessage: 'Tradeplan wurde als Entwurf gespeichert.',
          },
        },
      );
    } catch (error: unknown) {
      if (!active.current) return;
      const unknownResult = !(error instanceof MarketApiError && error.status < 500);
      setUncertain(unknownResult);
      setMessage(
        unknownResult
          ? 'Der Abschluss der Speicherung ist unklar. Die Eingaben bleiben erhalten. Bitte zuerst in der Tradeplanübersicht prüfen; es erfolgt keine automatische Wiederholung.'
          : error instanceof Error
            ? describeFormError(error)
            : 'Tradeplan konnte nicht gespeichert werden. Die Eingaben bleiben erhalten.',
      );
    } finally {
      mutation.current = false;
      if (active.current) setBusy(false);
    }
  }

  return (
    <div className="min-w-0 space-y-5">
      <PendingNavigationGuard shouldBlock={shouldBlock} busy={busy} />
      {loading && <p role="status">Planungsursprung wird geladen …</p>}
      {contextError && (
        <section className="space-y-3 rounded-xl border border-rose-800 p-5">
          <p role="alert">{contextError}</p>
          <button type="button" onClick={changeOrigin} className="rounded-lg border px-3 py-2">
            Ursprung neu auswählen
          </button>
          <Link to="/candidates" className="ml-3 underline">
            Zu den Kandidaten
          </Link>
        </section>
      )}
      {!loading && !contextError && origin && (
        <>
          <section
            className="rounded-xl border border-sky-900 bg-sky-950/20 p-5"
            aria-label="Gebundener Planungsursprung"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs uppercase tracking-wide text-slate-400">
                  Basiswert ·{' '}
                  {origin.type === 'MANUAL' ? 'Manueller Ursprung' : 'Kandidatenursprung'}
                </p>
                <h2 className="mt-1 break-words text-xl font-semibold">{origin.underlying.name}</h2>
                <p className="mt-1 text-sm text-slate-400">
                  {[
                    origin.underlying.primary_listing?.ticker,
                    origin.underlying.isin,
                    origin.underlying.wkn,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
                {origin.type === 'CANDIDATE_EVALUATION' && (
                  <p className="mt-3 text-sm">
                    CandidateEvaluation · Version {origin.evaluation.version} ·{' '}
                    {origin.evaluation.qualification} ·{' '}
                    {new Date(origin.evaluation.evaluated_at).toLocaleString('de-DE')}
                  </p>
                )}
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={changeOrigin}
                className="rounded-lg border border-slate-600 px-3 py-2 text-sm disabled:opacity-40"
              >
                Ursprung wechseln
              </button>
            </div>
            <details className="mt-4 text-xs text-slate-500">
              <summary className="cursor-pointer">Technische Referenzen anzeigen</summary>
              <div className="mt-2 space-y-1 break-all">
                <p>Underlying-ID: {origin.underlying.id}</p>
                {origin.type === 'CANDIDATE_EVALUATION' && (
                  <>
                    <p>Candidate-ID: {origin.candidateId}</p>
                    <p>CandidateEvaluation-ID: {origin.evaluation.id}</p>
                  </>
                )}
              </div>
            </details>
          </section>
          <form
            onInvalid={(event) => {
              event.preventDefault();
              if (event.target instanceof HTMLElement) {
                const details = event.target.closest('details');
                if (details) details.open = true;
              }
              setMessage('Bitte die markierten Planangaben prüfen. Der Entwurf bleibt erhalten.');
            }}
            onSubmit={(event) => void createPlan(event)}
            className="space-y-5 rounded-xl border border-slate-800 p-5"
          >
            <div>
              <h2 className="text-lg font-semibold">Planinhalt erfassen</h2>
              <p className="mt-1 text-sm text-slate-400">
                LONG-Planung für den gewählten Ursprung. Freigabe erfolgt nach der Anlage
                ausdrücklich für diese Version.
              </p>
            </div>
            <label className="block text-sm">
              <span className="mb-1 block">Optionsschein für diesen Tradeplan</span>
              <select
                required
                disabled={busy || origin.warrants.length < 2}
                value={warrantId}
                onChange={(event) => {
                  dirty.current = true;
                  // A new instrument must not silently inherit entered warrant thresholds.
                  if (
                    content.invalidation.stop_price ||
                    content.targets.some((target) => target.price)
                  ) {
                    setRuleBasis('SEPARATE');
                    setMessage(
                      'Optionsschein gewechselt. Prüfe den Kursbezug der eingegebenen Schwellen erneut.',
                    );
                  }
                  setRuleCurrencyOverride(null);
                  setWarrantId(event.target.value);
                  setContent((raw) => {
                    const current = sharedBinding
                      ? applySharedRuleBinding(raw, sharedBinding)
                      : raw;
                    return {
                      ...current,
                      invalidation:
                        current.invalidation.price_binding?.basis === 'WARRANT'
                          ? { ...current.invalidation, price_binding: null }
                          : current.invalidation,
                      targets: current.targets.map((target) =>
                        target.price_binding?.basis === 'WARRANT'
                          ? { ...target, price_binding: null }
                          : target,
                      ),
                    };
                  });
                }}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              >
                {origin.warrants.length !== 1 && (
                  <option value="">
                    {origin.warrants.length
                      ? 'Bitte Optionsschein wählen'
                      : 'Kein Optionsschein für diesen Basiswert'}
                  </option>
                )}
                {origin.warrants.map((warrant) => (
                  <option key={warrant.id} value={warrant.id}>
                    {warrant.display_name} · ISIN {warrant.isin ?? 'nicht hinterlegt'}
                    {warrant.wkn ? ` · WKN ${warrant.wkn}` : ''}
                    {warrant.lifecycle_status === 'INACTIVE' ? ' · Inaktiv' : ''}
                  </option>
                ))}
              </select>
            </label>
            <TradePlanContentForm
              value={content}
              priceAxes={ruleBasis === 'SEPARATE' ? priceAxes : undefined}
              sharedRuleControls={
                <fieldset className="space-y-2 rounded border border-slate-700 p-3">
                  <legend>Kursbezug für Stop und Ziele</legend>
                  <label className="block text-sm">
                    Instrument für Stop und Ziele
                    <select
                      aria-label="Instrument für Stop und Ziele"
                      className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2"
                      value={ruleBasis}
                      onChange={(event) => {
                        const next = event.target.value as typeof ruleBasis;
                        humanEdited.current = true;
                        dirty.current = true;
                        setMessage(null);
                        if (next === 'SEPARATE' && sharedBinding) {
                          setContent((current) => applySharedRuleBinding(current, sharedBinding));
                        }
                        setRuleCurrencyOverride(null);
                        setRuleBasis(next);
                      }}
                    >
                      <option value="WARRANT">Optionsschein (Standard)</option>
                      <option value="UNDERLYING">Basiswert (Aktie)</option>
                      <option value="SEPARATE">Stop und Ziele einzeln festlegen</option>
                    </select>
                  </label>
                  {ruleBasis !== 'SEPARATE' && (
                    <>
                      <label className="block text-sm">
                        Währung für Stop und Ziele
                        <input
                          className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2"
                          maxLength={3}
                          pattern="[A-Z]{3}"
                          required
                          placeholder="z. B. EUR"
                          value={ruleCurrency}
                          onChange={(event) => {
                            humanEdited.current = true;
                            dirty.current = true;
                            setRuleCurrencyOverride(event.target.value.toUpperCase());
                          }}
                        />
                      </label>
                      {ruleCurrencyOverride === null && priceAxes.suggestedCurrencies[ruleBasis] ? (
                        <p className="text-xs text-slate-400">
                          Währung aus der hinterlegten Notierung übernommen.
                        </p>
                      ) : (
                        !ruleCurrency && (
                          <p className="text-xs text-amber-300">
                            Ist keine eindeutige Währung hinterlegt, bitte einmal für beide
                            Schwellen eingeben.
                          </p>
                        )
                      )}
                      <p className="text-xs text-slate-400">
                        Stop und alle Kursziele beziehen sich auf{' '}
                        {ruleBasis === 'WARRANT'
                          ? 'den ausgewählten Optionsschein'
                          : 'den Basiswert'}
                        {ruleCurrency ? ` in ${ruleCurrency}` : ''}. Beim Wechsel des Instruments
                        werden Preise nicht umgerechnet.
                      </p>
                    </>
                  )}
                </fieldset>
              }
              disabled={busy}
              currencyHint={
                initializedCurrency.current === null ||
                content.entry.currency === initializedCurrency.current
                  ? currencyHint
                  : undefined
              }
              onChange={(value) => {
                if (mutation.current) return;
                humanEdited.current = true;
                dirty.current = true;
                // An edit may beat a queued initialization before React renders its currency.
                if (
                  value.entry.currency !== content.entry.currency ||
                  (initializedCurrency.current !== null &&
                    value.entry.currency !== initializedCurrency.current)
                )
                  setCurrencyHint(undefined);
                setContent(value);
              }}
            />
            {message && <ActionFeedback message={message} kind="error" />}
            {!busy &&
              !uncertain &&
              (!warrantId || (ruleBasis !== 'SEPARATE' && !sharedBinding)) && (
                <p
                  id="plan-save-blocked"
                  className="rounded-lg border border-amber-400 bg-amber-950 p-3 text-sm text-amber-100"
                >
                  <strong>Speichern noch nicht möglich:</strong>{' '}
                  {!warrantId
                    ? 'Bitte einen Optionsschein auswählen.'
                    : 'Bitte die dreistellige Währung für Stop und Ziele angeben (z. B. EUR).'}
                </p>
              )}
            <div className="flex flex-wrap gap-3">
              <button
                aria-describedby={
                  !busy &&
                  !uncertain &&
                  (!warrantId || (ruleBasis !== 'SEPARATE' && !sharedBinding))
                    ? 'plan-save-blocked'
                    : undefined
                }
                disabled={
                  busy || uncertain || !warrantId || (ruleBasis !== 'SEPARATE' && !sharedBinding)
                }
                type="submit"
                className="rounded-lg border border-sky-700 px-4 py-2 text-sm disabled:opacity-40"
              >
                {busy ? 'Tradeplan wird gespeichert …' : 'Tradeplan als Entwurf speichern'}
              </button>
              {uncertain && (
                <Link
                  to="/trade-plans/overview"
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-lg border px-3 py-2 text-sm"
                >
                  Tradeplanübersicht prüfen
                </Link>
              )}
            </div>
          </form>
        </>
      )}
    </div>
  );
}

/** Creation delegates every stored plan to the same central view used by the workflow route. */
export function TradePlanPage() {
  const [params] = useSearchParams();
  const planId = params.get('trade_plan_id');
  if (planId) return <ExistingTradePlanPage tradePlanId={planId} />;
  return <CreateTradePlanForm key={params.toString()} />;
}
