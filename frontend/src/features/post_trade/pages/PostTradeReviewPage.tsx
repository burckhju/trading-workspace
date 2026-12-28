import { FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import { tradeLookupQuery } from '../../../shared/trade-workspace-navigation';
import { ft011MaterializationClient } from '../../learning/services/materializationClient';
import type { Ft011MaterializationStatus } from '../../learning/types/materialization';
import { ErrorNotice, LoadingNotice } from '../../market/components/ApiFeedback';
import { MarketApiError } from '../../market/services/http';
import { postTradeApiClient } from '../services/client';
import { PostTradeReviewOverview } from '../components/PostTradeReviewOverview';
import { postTradeErrorMessage } from '../services/errors';
import {
  assessmentLabels,
  currentnessLabels,
  handoffReasonText,
  observationStatusLabels,
  reviewStatusLabels,
} from '../services/presentation';
import type {
  ExitReviewAssessment,
  ExitReviewResponse,
  HandoffResponse,
  ObservationEvidenceResponse,
  ObservationResponse,
} from '../types/api';

function formatDateTime(value: string | null): string {
  return value ? new Date(value).toLocaleString('de-DE') : '—';
}

interface PostTradeReviewPageProps {
  onLearningStateChanged?: () => void;
  externalRefreshVersion?: number;
  showMaterializationAction?: boolean;
  onNavigationStateChange?: (state: { dirty: boolean; pending: boolean }) => void;
  discardVersion?: number;
  isContextPending?: () => boolean;
}

export function PostTradeReviewPage(props: PostTradeReviewPageProps) {
  const [searchParams] = useSearchParams();
  return <PostTradeReviewContent key={searchParams.get('trade_id') ?? ''} {...props} />;
}

function PostTradeReviewContent({
  onLearningStateChanged,
  externalRefreshVersion = 0,
  showMaterializationAction = true,
  onNavigationStateChange,
  discardVersion = 0,
  isContextPending,
}: PostTradeReviewPageProps) {
  const [searchParams, setSearchParams] = useSearchParams();
  const [lookupId, setLookupId] = useState(searchParams.get('trade_id') ?? '');
  const tradeId = searchParams.get('trade_id') ?? '';
  const mounted = useRef(false);
  const refreshSequence = useRef(0);
  const mutationPending = useRef(false);
  const formEdited = useRef(false);
  const formBase = useRef<ExitReviewResponse | null>(null);
  const latestReview = useRef<ExitReviewResponse | null>(null);
  const [reviewConflict, setReviewConflict] = useState(false);
  const [reviewReadValid, setReviewReadValid] = useState(false);
  const reviewReadCurrent = useRef(false);
  const reporter = useRef(onNavigationStateChange);
  reporter.current = onNavigationStateChange;
  const discardSeen = useRef(discardVersion);
  const reportNavigation = useCallback(() => {
    reporter.current?.({ dirty: formEdited.current, pending: mutationPending.current });
  }, []);

  const [observation, setObservation] = useState<ObservationResponse | null>(null);
  const [evidence, setEvidence] = useState<ObservationEvidenceResponse | null>(null);
  const [handoff, setHandoff] = useState<HandoffResponse | null>(null);
  const [materializationStatus, setMaterializationStatus] =
    useState<Ft011MaterializationStatus | null>(null);

  const [review, setReview] = useState<ExitReviewResponse | null>(null);
  const [history, setHistory] = useState<ExitReviewResponse[]>([]);

  const [timing, setTiming] = useState<ExitReviewAssessment>('GOOD');
  const [processAdherence, setProcessAdherence] = useState<ExitReviewAssessment>('GOOD');
  const [riskDecision, setRiskDecision] = useState<ExitReviewAssessment>('GOOD');
  const [overallExitDecision, setOverallExitDecision] = useState<ExitReviewAssessment>('GOOD');
  const [rationale, setRationale] = useState('');

  const [loading, setLoading] = useState(false);
  const [contextRefreshVersion, setContextRefreshVersion] = useState(0);
  const [completedExternalRefreshVersion, setCompletedExternalRefreshVersion] = useState<
    number | null
  >(null);
  const [error, setError] = useState<unknown>(null);
  const [message, setMessage] = useState<string | null>(null);
  // A parent's new refresh is pending already in this render, before its effect
  // runs. Its completion must not release an independently pending command.
  const contextPending = isContextPending?.() ?? false;
  const busy =
    loading || (tradeId !== '' && completedExternalRefreshVersion !== externalRefreshVersion);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      refreshSequence.current += 1;
      reporter.current?.({ dirty: false, pending: false });
    };
  }, []);

  const hydrateReviewForm = useCallback(
    (nextReview: ExitReviewResponse | null, saved = false) => {
      if (!nextReview) return;
      latestReview.current = nextReview;
      if (!saved && formEdited.current) {
        const base = formBase.current;
        if (
          base &&
          (base.current_version_id !== nextReview.current_version_id ||
            base.status !== nextReview.status ||
            base.currentness !== nextReview.currentness ||
            base.timing !== nextReview.timing ||
            base.process_adherence !== nextReview.process_adherence ||
            base.risk_decision !== nextReview.risk_decision ||
            base.overall_exit_decision !== nextReview.overall_exit_decision ||
            base.rationale !== nextReview.rationale)
        ) {
          setReviewConflict(true);
        }
        return;
      }
      setReview(nextReview);
      formBase.current = nextReview;
      formEdited.current = false;
      setReviewConflict(false);
      reportNavigation();

      setTiming(nextReview.timing ?? 'GOOD');
      setProcessAdherence(nextReview.process_adherence ?? 'GOOD');
      setRiskDecision(nextReview.risk_decision ?? 'GOOD');
      setOverallExitDecision(nextReview.overall_exit_decision ?? 'GOOD');
      setRationale(nextReview.rationale ?? '');
    },
    [reportNavigation],
  );

  useEffect(() => {
    if (discardSeen.current === discardVersion || mutationPending.current || isContextPending?.())
      return;
    discardSeen.current = discardVersion;
    hydrateReviewForm(latestReview.current, true);
    // Only an explicitly confirmed navigation discards this form's edits.
  }, [discardVersion, hydrateReviewForm, isContextPending]);

  const refresh = useCallback(
    async (id: string, signal?: AbortSignal) => {
      if (!mounted.current) return;
      const sequence = ++refreshSequence.current;
      setContextRefreshVersion(sequence);
      const isCurrentRead = () =>
        mounted.current && !signal?.aborted && sequence === refreshSequence.current;
      setMaterializationStatus(null);
      reviewReadCurrent.current = false;
      setReviewReadValid(false);
      const nextObservation = await postTradeApiClient.observation(id, signal);
      if (!isCurrentRead()) return;

      setObservation(nextObservation);

      const [nextEvidence, nextHandoff, nextHistory, nextMaterializationStatus] = await Promise.all(
        [
          postTradeApiClient.evidence(id, signal),
          postTradeApiClient.handoff(id, signal),
          postTradeApiClient.reviewHistory(id, signal),
          ft011MaterializationClient.status(id, signal),
        ],
      );

      if (!isCurrentRead()) return;
      setEvidence(nextEvidence);
      setHandoff(nextHandoff);
      setHistory(nextHistory);
      setMaterializationStatus(nextMaterializationStatus);

      try {
        const nextReview = await postTradeApiClient.review(id, signal);
        if (!isCurrentRead()) return;
        hydrateReviewForm(nextReview);
        reviewReadCurrent.current = true;
        setReviewReadValid(true);
      } catch (nextError) {
        if (!isCurrentRead()) return;
        if (nextError instanceof MarketApiError && nextError.status === 404 && !formBase.current) {
          reviewReadCurrent.current = true;
          setReviewReadValid(true);
        } else {
          if (formBase.current) setReviewConflict(true);
          throw nextError;
        }
      }
    },
    [hydrateReviewForm],
  );

  useEffect(() => {
    if (!tradeId) return undefined;

    const controller = new AbortController();
    setError(null);

    refresh(tradeId, controller.signal)
      .catch((nextError: unknown) => {
        if (!controller.signal.aborted) setError(new Error(postTradeErrorMessage(nextError)));
      })
      .finally(() => {
        if (!controller.signal.aborted) setCompletedExternalRefreshVersion(externalRefreshVersion);
      });

    return () => controller.abort();
  }, [refresh, tradeId, externalRefreshVersion]);

  function lookupTrade(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const id = lookupId.trim();
    if (!id) return;

    if (id === tradeId) {
      setLoading(true);
      setError(null);
      void refresh(id)
        .catch((nextError: unknown) => {
          if (mounted.current) setError(new Error(postTradeErrorMessage(nextError)));
        })
        .finally(() => {
          if (mounted.current) {
            setLoading(false);
            onLearningStateChanged?.();
          }
        });
    } else {
      setSearchParams((previous) => tradeLookupQuery(id, previous));
    }
  }

  async function startObservation() {
    if (!tradeId || mutationPending.current) return;

    mutationPending.current = true;
    reportNavigation();
    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      await postTradeApiClient.startObservation(tradeId);
      if (!mounted.current) return;
      await refresh(tradeId);
      if (!mounted.current) return;
      setMessage('Nachbeobachtung wurde gestartet.');
    } catch (nextError: unknown) {
      setError(new Error(postTradeErrorMessage(nextError)));
    } finally {
      mutationPending.current = false;
      if (mounted.current) {
        reportNavigation();
        setLoading(false);
        onLearningStateChanged?.();
      }
    }
  }

  async function createDraft() {
    if (!tradeId || !reviewReadCurrent.current || busy || reviewConflict || mutationPending.current)
      return;

    mutationPending.current = true;
    reportNavigation();
    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      const nextReview = await postTradeApiClient.createReviewDraft(tradeId);
      if (!mounted.current) return;
      setReview(nextReview);
      hydrateReviewForm(nextReview, true);
      await refresh(tradeId);
      if (!mounted.current) return;
      setMessage('Der Bewertungsentwurf wurde angelegt.');
    } catch (nextError: unknown) {
      setError(new Error(postTradeErrorMessage(nextError)));
    } finally {
      mutationPending.current = false;
      if (mounted.current) {
        reportNavigation();
        setLoading(false);
        onLearningStateChanged?.();
      }
    }
  }

  async function saveDraft() {
    if (
      !tradeId ||
      !review ||
      !reviewReadCurrent.current ||
      busy ||
      reviewConflict ||
      mutationPending.current
    )
      return;

    mutationPending.current = true;
    reportNavigation();
    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      const nextReview = await postTradeApiClient.updateReviewDraft(tradeId, {
        timing,
        process_adherence: processAdherence,
        risk_decision: riskDecision,
        overall_exit_decision: overallExitDecision,
        rationale,
      });
      if (!mounted.current) return;
      reviewReadCurrent.current = true;
      setReviewReadValid(true);
      setReview(nextReview);
      hydrateReviewForm(nextReview, true);
      setMessage('Der Bewertungsentwurf wurde gespeichert.');
    } catch (nextError: unknown) {
      setError(new Error(postTradeErrorMessage(nextError)));
    } finally {
      mutationPending.current = false;
      if (mounted.current) {
        reportNavigation();
        setLoading(false);
        onLearningStateChanged?.();
      }
    }
  }

  async function finalizeReview() {
    if (
      !tradeId ||
      !review ||
      !reviewReadCurrent.current ||
      busy ||
      reviewConflict ||
      rationale.trim() === '' ||
      mutationPending.current
    )
      return;

    mutationPending.current = true;
    reportNavigation();
    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      await postTradeApiClient.updateReviewDraft(tradeId, {
        timing,
        process_adherence: processAdherence,
        risk_decision: riskDecision,
        overall_exit_decision: overallExitDecision,
        rationale,
      });
      if (!mounted.current) return;

      const nextReview = await postTradeApiClient.finalizeReview(tradeId);
      if (!mounted.current) return;
      setReview(nextReview);
      hydrateReviewForm(nextReview, true);
      await refresh(tradeId);
      if (!mounted.current) return;
      setMessage('Die Ausstiegsbewertung wurde finalisiert.');
    } catch (nextError: unknown) {
      setError(new Error(postTradeErrorMessage(nextError)));
    } finally {
      mutationPending.current = false;
      if (mounted.current) {
        reportNavigation();
        setLoading(false);
        onLearningStateChanged?.();
      }
    }
  }

  async function revalidateReview() {
    if (!tradeId || !reviewReadCurrent.current || busy || reviewConflict || mutationPending.current)
      return;

    mutationPending.current = true;
    reportNavigation();
    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      const nextReview = await postTradeApiClient.revalidateReview(tradeId);
      if (!mounted.current) return;
      setReview(nextReview);
      hydrateReviewForm(nextReview, true);
      await refresh(tradeId);
      if (!mounted.current) return;
      setMessage('Die Bewertung wurde erneut geprüft.');
    } catch (nextError: unknown) {
      setError(new Error(postTradeErrorMessage(nextError)));
    } finally {
      mutationPending.current = false;
      if (mounted.current) {
        reportNavigation();
        setLoading(false);
        onLearningStateChanged?.();
      }
    }
  }

  async function materializeLearningEvidence() {
    if (
      !tradeId ||
      !handoff?.ready ||
      !materializationStatus?.ready ||
      materializationStatus.materialized ||
      !materializationStatus.exit_review_version_id ||
      mutationPending.current
    ) {
      return;
    }

    mutationPending.current = true;
    reportNavigation();
    setLoading(true);
    setError(null);
    setMessage(null);

    try {
      const versionId = materializationStatus.exit_review_version_id;
      await ft011MaterializationClient.materialize(
        tradeId,
        `ft011-to-ft012:v2:${tradeId}:${versionId}`,
        versionId,
      );
      if (!mounted.current) return;
      await refresh(tradeId);
      if (!mounted.current) return;
      setMessage('Die Bewertung wurde als Lernbeleg übernommen.');
    } catch (nextError: unknown) {
      setError(new Error(postTradeErrorMessage(nextError)));
    } finally {
      mutationPending.current = false;
      if (mounted.current) {
        reportNavigation();
        setLoading(false);
        onLearningStateChanged?.();
      }
    }
  }

  const reviewReadOnly = review?.status === 'FINALIZED';

  return (
    <section className="space-y-6">
      <header>
        <p className="text-xs uppercase tracking-wide text-slate-500">Trade-Nachbereitung</p>
        <h2 className="mt-1 text-2xl font-semibold">Nachbeobachtung &amp; Ausstiegsbewertung</h2>
        <p className="mt-2 text-sm text-slate-400">
          Prüfen Sie den ursprünglichen Plan, die tatsächlichen Buchungen und die Kursentwicklung.
        </p>
      </header>

      <form onSubmit={lookupTrade} className="rounded-xl border border-slate-800 p-5">
        <label htmlFor="post-trade-id" className="block text-sm font-medium">
          Trade-ID
        </label>

        <div className="mt-2 flex flex-col gap-2 sm:flex-row">
          <input
            id="post-trade-id"
            value={lookupId}
            onChange={(event) => setLookupId(event.target.value)}
            placeholder="Kennung des geschlossenen Trades"
            className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
          />

          <button
            type="submit"
            disabled={busy || lookupId.trim() === ''}
            className="rounded-lg border border-slate-600 px-4 py-2 disabled:opacity-50"
          >
            Laden
          </button>
        </div>
      </form>

      {busy && <LoadingNotice label="Daten zur Nachbereitung werden geladen …" />}
      {error !== null && <ErrorNotice error={error} />}

      {message && (
        <div role="status" className="rounded-xl border border-slate-700 bg-slate-900 p-4 text-sm">
          {message}
        </div>
      )}

      {tradeId && observation === null && !busy && error !== null && (
        <section className="rounded-xl border border-slate-800 p-5">
          <h2 className="text-lg font-semibold">Nachbeobachtung</h2>
          <p className="mt-2 text-sm text-slate-400">
            Für einen vollständig geschlossenen Trade kann die Nachbeobachtung explizit gestartet
            werden.
          </p>
          <button
            type="button"
            onClick={() => void startObservation()}
            className="mt-4 rounded-lg border border-slate-600 px-4 py-2"
          >
            Nachbeobachtung starten
          </button>
        </section>
      )}

      {observation && (
        <section className="rounded-xl border border-slate-800 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-wide text-slate-500">Nachbeobachtung</p>
              <h2 className="mt-1 text-lg font-semibold">
                {observation.status === 'COMPLETED' && !observation.is_complete
                  ? 'Früher abgeschlossen, aktuell fehlen gültige Tageskurse'
                  : observationStatusLabels[observation.status]}
              </h2>
            </div>

            <span className="rounded-full border border-slate-700 px-3 py-1 text-sm">
              {observation.available_observation_count}/{observation.target_observation_count}
            </span>
          </div>

          <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <dt className="text-slate-500">Vorhanden</dt>
              <dd className="mt-1 font-medium">{observation.available_observation_count}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Fehlend</dt>
              <dd className="mt-1 font-medium">{observation.missing_observation_count}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Gestartet</dt>
              <dd className="mt-1 font-medium">{formatDateTime(observation.started_at)}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Abgeschlossen am</dt>
              <dd className="mt-1 font-medium">{formatDateTime(observation.completed_at)}</dd>
            </div>
          </dl>
          {evidence?.product_context?.maturity_date && (
            <p className="mt-4 text-sm text-slate-400">
              Die Laufzeit des Optionsscheins begrenzt nicht die 20 Tagesbeobachtungen des
              Basiswerts. Aus dessen späterer Entwicklung wird kein hypothetischer
              Optionsscheingewinn berechnet.
            </p>
          )}
        </section>
      )}

      {tradeId && (
        <PostTradeReviewOverview tradeId={tradeId} refreshVersion={contextRefreshVersion} />
      )}

      {(observation?.is_complete || review) && (
        <section className="rounded-xl border border-slate-800 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-wide text-slate-500">Ausstiegsbewertung</p>
              <h2 className="mt-1 text-lg font-semibold">
                {review ? `Version ${review.version}` : 'Noch keine Bewertung'}
              </h2>
            </div>

            {review && (
              <div className="flex gap-2">
                <span className="rounded-full border border-slate-700 px-3 py-1 text-xs">
                  {reviewStatusLabels[review.status]}
                </span>
                <span className="rounded-full border border-slate-700 px-3 py-1 text-xs">
                  {currentnessLabels[review.currentness]}
                </span>
              </div>
            )}
          </div>

          <p className="mt-4 text-sm text-slate-400">
            Bewerten Sie die Entscheidung anhand des damaligen Plans und der damals verfügbaren
            Informationen. Die spätere Kursentwicklung dient dem Lernen; sie verändert keine
            Bewertung automatisch. Ohne ausreichende Grundlage wählen Sie „Nicht beurteilbar“.
          </p>

          {reviewConflict && (
            <div role="alert" className="mt-4 space-y-2 text-sm text-amber-200">
              <p>
                Der Bewertungsstand hat sich geändert oder konnte nicht bestätigt werden. Die
                lokalen Eingaben bleiben erhalten; vor einem Schreibbefehl ist ein bewusster
                Abgleich nötig.
              </p>
              <button
                type="button"
                disabled={busy || !reviewReadValid || mutationPending.current || contextPending}
                onClick={() => {
                  if (
                    mutationPending.current ||
                    isContextPending?.() ||
                    !reviewReadCurrent.current ||
                    busy
                  )
                    return;
                  hydrateReviewForm(latestReview.current, true);
                }}
                className="rounded-lg border border-amber-700 px-3 py-2 disabled:opacity-50"
              >
                Bewertungseingaben verwerfen und gespeicherten Stand laden
              </button>
            </div>
          )}

          {!review ? (
            <button
              type="button"
              onClick={() => void createDraft()}
              disabled={busy || !reviewReadValid || reviewConflict}
              className="mt-4 rounded-lg border border-slate-600 px-4 py-2 disabled:opacity-50"
            >
              Ausstiegsbewertung anlegen
            </button>
          ) : (
            <>
              {review.currentness === 'STALE' && (
                <div className="mt-4 rounded-lg border border-amber-800 bg-amber-950/40 p-4 text-sm text-amber-200">
                  <p>
                    Die Quellen dieser Bewertung sind veraltet und müssen erneut geprüft werden.
                  </p>
                  <button
                    type="button"
                    onClick={() => void revalidateReview()}
                    disabled={busy || !reviewReadValid || reviewConflict}
                    className="mt-3 rounded-lg border border-amber-700 px-3 py-2 disabled:opacity-50"
                  >
                    Bewertung erneut prüfen
                  </button>
                </div>
              )}

              <div className="mt-5 grid gap-4 sm:grid-cols-2">
                {[
                  ['Zeitpunkt des Ausstiegs', timing, setTiming],
                  ['Planbefolgung', processAdherence, setProcessAdherence],
                  ['Risikoentscheidung', riskDecision, setRiskDecision],
                  ['Gesamtbewertung', overallExitDecision, setOverallExitDecision],
                ].map(([label, value, setter]) => (
                  <label key={label as string} className="text-sm">
                    <span className="text-slate-400">{label as string}</span>
                    <select
                      value={value as ExitReviewAssessment}
                      disabled={
                        reviewReadOnly || busy || !reviewReadValid || mutationPending.current
                      }
                      onChange={(event) => {
                        formEdited.current = true;
                        reportNavigation();
                        (setter as (value: ExitReviewAssessment) => void)(
                          event.target.value as ExitReviewAssessment,
                        );
                      }}
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
                    >
                      {Object.entries(assessmentLabels).map(([assessment, label]) => (
                        <option key={assessment} value={assessment}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>

              <label className="mt-4 block text-sm">
                <span className="text-slate-400">Begründung</span>
                <textarea
                  aria-label="Begründung der Ausstiegsbewertung"
                  value={rationale}
                  disabled={reviewReadOnly || busy || !reviewReadValid || mutationPending.current}
                  onChange={(event) => {
                    formEdited.current = true;
                    reportNavigation();
                    setRationale(event.target.value);
                  }}
                  className="mt-1 min-h-32 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
                />
              </label>

              {reviewReadOnly ? (
                <div className="mt-4 space-y-3">
                  <p className="text-sm text-slate-400">
                    Finalisierte Bewertungen sind schreibgeschützt.
                  </p>
                  <p className="text-sm text-slate-400">
                    Ein neuer Entwurf erhält eine eigene Version; bisherige Bewertungen bleiben
                    bestehen.
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {review.currentness === 'CURRENT' && (
                      <button
                        type="button"
                        onClick={() => void revalidateReview()}
                        disabled={busy || !reviewReadValid || reviewConflict}
                        className="rounded-lg border border-slate-600 px-3 py-2 disabled:opacity-50"
                      >
                        Bewertungsquellen prüfen
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => void createDraft()}
                      disabled={busy || !reviewReadValid || reviewConflict}
                      className="rounded-lg border border-slate-600 px-3 py-2 disabled:opacity-50"
                    >
                      Neue Bewertungsversion vorbereiten
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => void saveDraft()}
                    disabled={busy || !reviewReadValid || reviewConflict}
                    className="rounded-lg border border-slate-600 px-4 py-2 disabled:opacity-50"
                  >
                    Entwurf speichern
                  </button>

                  <button
                    type="button"
                    onClick={() => void finalizeReview()}
                    disabled={busy || !reviewReadValid || reviewConflict || rationale.trim() === ''}
                    className="rounded-lg border border-emerald-700 px-4 py-2 disabled:opacity-50"
                  >
                    Bewertung finalisieren
                  </button>
                </div>
              )}
            </>
          )}
        </section>
      )}

      {history.length > 0 && (
        <section className="rounded-xl border border-slate-800 p-5">
          <h2 className="text-lg font-semibold">Bewertungshistorie</h2>

          <ol className="mt-4 space-y-3">
            {history.map((item) => (
              <li
                key={item.current_version_id}
                className="rounded-lg border border-slate-800 p-4 text-sm"
              >
                <div className="flex flex-wrap justify-between gap-2">
                  <span>Version {item.version}</span>
                  <span>
                    {reviewStatusLabels[item.status]} · {currentnessLabels[item.currentness]}
                  </span>
                </div>
                <p className="mt-2 text-slate-400">{item.rationale || 'Keine Begründung.'}</p>
              </li>
            ))}
          </ol>
        </section>
      )}

      {handoff && (
        <section className="rounded-xl border border-slate-800 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Übergabe an Erkenntnisse</h2>
              <p className="mt-2 text-sm">
                {handoff.ready
                  ? 'Bereit für die Übergabe an Erkenntnisse.'
                  : handoffReasonText(handoff.reason)}
              </p>
            </div>

            {materializationStatus?.materialized && (
              <span className="rounded-full border border-emerald-700 px-3 py-1 text-xs text-emerald-300">
                Als Lernbeleg übernommen
              </span>
            )}
          </div>

          {!materializationStatus?.materialized && showMaterializationAction && (
            <p className="mt-3 break-all text-xs text-slate-400">
              Bewertungsversion:{' '}
              {materializationStatus?.exit_review_version_id ?? 'Nicht verfügbar'}
            </p>
          )}

          {materializationStatus?.materialized ? (
            <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-slate-500">Lernbeleg</dt>
                <dd className="mt-1 break-all font-medium">
                  {materializationStatus.learning_evidence_id}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Bewertungsversion</dt>
                <dd className="mt-1 break-all font-medium">
                  {materializationStatus.exit_review_version_id}
                </dd>
              </div>
            </dl>
          ) : showMaterializationAction ? (
            <button
              type="button"
              onClick={() => void materializeLearningEvidence()}
              disabled={
                busy ||
                !handoff.ready ||
                materializationStatus?.ready !== true ||
                !materializationStatus.exit_review_version_id
              }
              className="mt-4 rounded-lg border border-emerald-700 px-4 py-2 disabled:opacity-50"
            >
              Als Lernbeleg übernehmen
            </button>
          ) : null}
        </section>
      )}
    </section>
  );
}
