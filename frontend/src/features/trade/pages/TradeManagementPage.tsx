import { useCaptureValidation } from '../services/useCaptureValidation';
import { describeFormError } from '../../../shared/notices/formError';
import { ActionFeedback } from '../../../shared/notices/ActionFeedback';
import { FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';

import { TradeSourcesView } from '../components/TradeSourcesView';
import {
  TradeWorkspaceNavigation,
  tradeLookupQuery,
  tradeManagementArea,
  tradeProductLink,
  tradeWorkspaceLink,
} from '../../../shared/trade-workspace-navigation';

import { PositionRiskPanel, type PositionRiskPending } from '../../alert';
import { TradeAlertsPanel } from '../../alert/components/TradeAlertsPanel';
import {
  PositionMonitoring,
  PositionPriceHistory,
  type PositionMonitoringPending,
} from '../../operational_workspace';
import { postTradeApiClient } from '../../post_trade/services/client';
import { postTradeErrorMessage } from '../../post_trade/services/errors';
import { useWarrantCurrency } from '../../product/public/useWarrantCurrency';
import { warrantApiClient } from '../../product/services/client';
import type { WarrantResponse } from '../../product/types/api';
import { tradeManagementApiClient, tradeTimelineChangedEvent } from '../services/client';
import { ProductValuationPanel } from '../components/ProductValuationPanel';
import { useProductValuationRead, type PositionReadState } from '../services/productValuationRead';
import { PriceBindingInput } from '../components/PriceBindingInput';
import type { PriceBinding } from '../types/api';
import { ExecutionDatesPanel } from '../components/ExecutionDatesPanel';
import { TradeCancellationPanel } from '../components/TradeCancellationPanel';
import { AdditionalPurchasePanel } from '../components/AdditionalPurchasePanel';
import {
  TradePendingChangesProvider,
  useTradePendingChanges,
} from '../components/TradePendingChanges';
import { ExecutionDateInput } from '../components/ExecutionDateInput';
import { ExecutionCurrencyPreview } from '../components/ExecutionCurrencyPreview';
import {
  emptyExecutionCurrency,
  executionCurrencyDeclaration,
} from '../services/executionCurrency';
import { captureRequest, executionTime, finishCapture, localToday } from '../services/capture';
import { readPurchaseDraftToken, consumePurchaseDraft } from '../services/purchaseDraftHandoff';
import type { PositionResponse, TradeManagementStateResponse, TradeResponse } from '../types/api';

function formatDateTime(value: string | null): string {
  return value ? new Date(value).toLocaleString('de-DE') : '—';
}

function tradeReference(id: string): string {
  return `TR-${id.slice(0, 8).toUpperCase()}`;
}

function tradePlanReference(id: string): string {
  return `TP-${id.slice(0, 8).toUpperCase()}`;
}

/** Input and navigation handlers share the same value before React renders again. */
function useDraft<T>(initial: T | (() => T)) {
  const [value, setValue] = useState(initial);
  const current = useRef(value);
  const update = useCallback((next: T) => {
    current.current = next;
    setValue(next);
  }, []);
  return [value, update, current] as const;
}

function sameBinding(left: PriceBinding | null, right: PriceBinding | null) {
  return JSON.stringify(left) === JSON.stringify(right);
}

class SupersededTradeReadError extends Error {
  constructor() {
    super(
      'Ein neuerer Trade-Leseversuch hat diesen Readback ersetzt. Bitte den Buchungsstand erneut prüfen.',
    );
  }
}

export function TradeManagementPage() {
  const [searchParams] = useSearchParams();
  const tradeId = searchParams.get('trade_id') ?? '';
  const location = useLocation();
  if (searchParams.get('view') === 'sources') {
    return <TradeSourcesView key={location.search} query={searchParams} />;
  }

  // URL identity owns the entire transaction context, including child forms.
  // Reset synchronously on trade changes, not after a render of stale holdings.
  return (
    <TradePendingChangesProvider key={tradeId}>
      <TradeManagementContext tradeId={tradeId} />
    </TradePendingChangesProvider>
  );
}

function TradeManagementContext({ tradeId }: { tradeId: string }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { search, hash } = location;
  const purchaseDraftToken = readPurchaseDraftToken(location.state);
  const area = tradeManagementArea(hash);
  const [searchParams, setSearchParams] = useSearchParams();
  const [lookupId, setLookupId] = useState(tradeId);
  const active = useRef(false);
  const [trade, setTrade] = useState<TradeResponse | null>(null);
  const [warrant, setWarrant] = useState<WarrantResponse | null>(null);
  const [position, setPosition] = useState<PositionResponse | null>(null);
  const [management, setManagement] = useState<TradeManagementStateResponse | null>(null);
  const [saleQuantity, setSaleQuantity, saleQuantityRef] = useDraft('');
  const [salePrice, setSalePrice, salePriceRef] = useDraft('');
  const [saleDate, setSaleDate, saleDateRef] = useDraft(localToday);
  const initialSaleDate = useRef(saleDate);
  const [saleTime, setSaleTime, saleTimeRef] = useDraft('');
  const [saleCurrency, setSaleCurrency, saleCurrencyRef] = useDraft(emptyExecutionCurrency);
  const saleIssues = useCaptureValidation(() => setMessage(null));
  const saleLock = useRef(false);
  const writeLock = useRef(false);
  const readGeneration = useRef(0);
  const readController = useRef<AbortController | null>(null);
  const [positionRead, setPositionRead] = useState<PositionReadState>({
    status: 'loading',
    revision: 0,
  });
  const productValuation = {
    tradeId: trade?.id ?? tradeId,
    productId: trade?.product_id ?? '',
    position,
    cancelled: Boolean(trade?.cancelled_at),
    positionRead,
  };
  const valuationRead = useProductValuationRead(productValuation);
  const [reloadToken, setReloadToken] = useState(0);
  const [historyReloadToken, setHistoryReloadToken] = useState(0);
  // A plan may supply inherited thresholds even when management has no events.
  // Never infer a new basis for those or for a stored price with a missing binding.
  const suggestNewRule =
    trade?.origin === 'EXTERNAL' && !trade.trade_plan_id && !trade.trade_plan_version_id;
  const { currency: ruleCurrency } = useWarrantCurrency(
    warrant?.id ?? '',
    area === 'management' &&
      Boolean(suggestNewRule && (!management?.stop_price || !management?.target_price)),
  );
  const newRule: PriceBinding | null =
    suggestNewRule && warrant
      ? { basis: 'WARRANT', instrument_id: warrant.id, currency: ruleCurrency ?? '' }
      : null;
  const [stopPrice, setStopPrice, stopPriceRef] = useDraft('');
  const [stopBinding, setStopBinding, stopBindingRef] = useDraft<PriceBinding | null>(null);
  const [targetBinding, setTargetBinding, targetBindingRef] = useDraft<PriceBinding | null>(null);
  const [targetPrice, setTargetPrice, targetPriceRef] = useDraft('');
  const visibleStop = stopBinding ?? (!management?.stop_price ? newRule : null);
  const visibleTarget = targetBinding ?? (!management?.target_price ? newRule : null);
  const [thesis, setThesis, thesisRef] = useDraft('');
  const [note, setNote, noteRef] = useDraft('');
  const managementBasis = useRef<TradeManagementStateResponse | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [pageBusy, setBusy] = useState(false);
  const [bookingBlocked, setBookingBlocked] = useState(false);
  useEffect(() => {
    if (purchaseDraftToken && (trade?.cancelled_at || position?.is_closed))
      consumePurchaseDraft(purchaseDraftToken);
  }, [purchaseDraftToken, trade?.cancelled_at, position?.is_closed]);
  const monitoringParticipant = useRef<PositionMonitoringPending | null>(null);
  const { notify: notifyMonitoring, isBusyExceptSelf: isOtherOwnerBusy } = useTradePendingChanges(
    'position-monitoring',
    {
      isBusy: () => monitoringParticipant.current?.isBusy() ?? false,
      isDirty: () => monitoringParticipant.current?.isDirty() ?? false,
      onDiscard: () => monitoringParticipant.current?.discard(),
    },
  );
  const onMonitoringPendingChange = useCallback(
    (participant: PositionMonitoringPending | null) => {
      monitoringParticipant.current = participant;
      notifyMonitoring();
    },
    [notifyMonitoring],
  );
  const bookingBlockedRef = useRef(false);
  const riskParticipant = useRef<PositionRiskPending | null>(null);
  const { notify: notifyRisk, isBusyExceptSelf: isOtherRiskOwnerBusy } = useTradePendingChanges(
    'position-risk',
    {
      isBusy: () => riskParticipant.current?.isBusy() ?? false,
      isDirty: () => riskParticipant.current?.isDirty() ?? false,
      onDiscard: () => riskParticipant.current?.discard(),
    },
  );
  const onRiskPendingChange = useCallback(
    (participant: PositionRiskPending | null) => {
      riskParticipant.current = participant;
      notifyRisk();
    },
    [notifyRisk],
  );
  const isRiskWriteBlocked = useCallback(
    () => bookingBlockedRef.current || isOtherRiskOwnerBusy(),
    [isOtherRiskOwnerBusy],
  );
  const isBookingWriteBlocked = useCallback(() => bookingBlockedRef.current, []);
  const isMonitoringWriteBlocked = useCallback(
    () => bookingBlockedRef.current || isOtherOwnerBusy(),
    [isOtherOwnerBusy],
  );
  const onWriteBlockedChange = useCallback((blocked: boolean) => {
    bookingBlockedRef.current = blocked;
    setBookingBlocked(blocked);
  }, []);
  const { notify, isBusy: isContextBusy } = useTradePendingChanges('trade-management', {
    isBusy: () => writeLock.current || saleLock.current,
    isDirty: () => {
      const basis = managementBasis.current;
      return Boolean(
        saleQuantityRef.current ||
          salePriceRef.current ||
          saleDateRef.current !== initialSaleDate.current ||
          saleTimeRef.current ||
          saleCurrencyRef.current.code ||
          saleCurrencyRef.current.note ||
          noteRef.current ||
          (basis &&
            (stopPriceRef.current !== (basis.stop_price ?? '') ||
              !sameBinding(stopBindingRef.current, basis.stop_price_binding ?? null) ||
              targetPriceRef.current !== (basis.target_price ?? '') ||
              !sameBinding(targetBindingRef.current, basis.target_price_binding ?? null) ||
              thesisRef.current !== (basis.thesis ?? ''))),
      );
    },
    onDiscard: () => {
      setSaleQuantity('');
      setSalePrice('');
      setSaleDate(initialSaleDate.current);
      setSaleTime('');
      setSaleCurrency(emptyExecutionCurrency());
      setNote('');
      const basis = managementBasis.current;
      setStopPrice(basis?.stop_price ?? '');
      setStopBinding(basis?.stop_price_binding ?? null);
      setTargetPrice(basis?.target_price ?? '');
      setTargetBinding(basis?.target_price_binding ?? null);
      setThesis(basis?.thesis ?? '');
    },
  });
  const busy = pageBusy || bookingBlocked || isContextBusy();

  useEffect(() => {
    active.current = true;
    function onTimelineChanged(event: Event) {
      if ((event as CustomEvent<{ tradeId?: string }>).detail?.tradeId !== tradeId) return;
      // A confirmed write invalidates even a completed valuation. It does not
      // prove that the caller's subsequent host readback has succeeded.
      const revision = ++readGeneration.current;
      readController.current?.abort();
      setPositionRead({ status: 'invalidated', revision });
    }
    window.addEventListener(tradeTimelineChangedEvent, onTimelineChanged);
    return () => {
      active.current = false;
      readGeneration.current += 1;
      readController.current?.abort();
      window.removeEventListener(tradeTimelineChangedEvent, onTimelineChanged);
    };
  }, [tradeId]);

  const refresh = useCallback(
    async (id: string, signal?: AbortSignal) => {
      if (!active.current) return;
      if (signal?.aborted) throw new SupersededTradeReadError();
      const generation = ++readGeneration.current;
      readController.current?.abort();
      const controller = new AbortController();
      readController.current = controller;
      setPositionRead({ status: 'loading', revision: generation });
      const abort = () => controller.abort();
      signal?.addEventListener('abort', abort, { once: true });
      const assertCurrent = () => {
        if (controller.signal.aborted || generation !== readGeneration.current)
          throw new SupersededTradeReadError();
      };
      try {
        const [nextTrade, nextPosition, nextManagement] = await Promise.all([
          tradeManagementApiClient.trade(id, controller.signal),
          tradeManagementApiClient.position(id, controller.signal),
          tradeManagementApiClient.managementState(id, controller.signal),
        ]);
        if (!active.current) return;
        assertCurrent();
        if (
          nextTrade.id !== id ||
          nextPosition.trade_id !== id ||
          nextManagement.trade_id !== id ||
          nextPosition.product_id !== nextTrade.product_id
        )
          throw new Error('Der gelesene Stand gehört nicht zu diesem Trade. Bitte erneut laden.');
        const nextWarrant = await warrantApiClient.get(nextTrade.product_id, controller.signal);
        if (!active.current) return;
        assertCurrent();
        if (nextWarrant.id !== nextTrade.product_id)
          throw new Error('Das gelesene Produkt gehört nicht zu diesem Trade. Bitte erneut laden.');
        setTrade(nextTrade);
        setWarrant(nextWarrant);
        setPosition(nextPosition);
        setManagement(nextManagement);
        setPositionRead({ status: 'ready', revision: generation });
        const basis = managementBasis.current;
        // A booking refresh must not reset another form's unfinished management input.
        // Treat price and its binding as one draft so their instrument context stays together.
        if (
          !basis ||
          (stopPriceRef.current === (basis.stop_price ?? '') &&
            sameBinding(stopBindingRef.current, basis.stop_price_binding ?? null))
        ) {
          setStopPrice(nextManagement.stop_price ?? '');
          setStopBinding(nextManagement.stop_price_binding ?? null);
        }
        if (
          !basis ||
          (targetPriceRef.current === (basis.target_price ?? '') &&
            sameBinding(targetBindingRef.current, basis.target_price_binding ?? null))
        ) {
          setTargetPrice(nextManagement.target_price ?? '');
          setTargetBinding(nextManagement.target_price_binding ?? null);
        }
        if (!basis || thesisRef.current === (basis.thesis ?? ''))
          setThesis(nextManagement.thesis ?? '');
        managementBasis.current = nextManagement;
        // History and unsaved currency previews share the successful readback
        // revision, including reviewed source changes. The booking editor owns
        // its concurrent timeline read and recovery state.
        if (basis) setHistoryReloadToken((token) => token + 1);
      } catch (error) {
        if (active.current) {
          // A booking readback must not count an aborted/superseded projection
          // as success, even if a newer attempt subsequently fails.
          assertCurrent();
          setPositionRead({ status: 'error', revision: generation });
          throw error;
        }
      } finally {
        signal?.removeEventListener('abort', abort);
      }
    },
    [
      setStopPrice,
      setStopBinding,
      setTargetPrice,
      setTargetBinding,
      setThesis,
      stopPriceRef,
      stopBindingRef,
      targetPriceRef,
      targetBindingRef,
      thesisRef,
    ],
  );

  useEffect(() => {
    if (!tradeId) return undefined;
    const controller = new AbortController();
    setBusy(true);
    setMessage(null);
    refresh(tradeId, controller.signal)
      .catch((error: unknown) => {
        if (!controller.signal.aborted && !(error instanceof SupersededTradeReadError)) {
          setMessage(error instanceof Error ? error.message : 'Trade konnte nicht geladen werden.');
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false);
      });
    return () => controller.abort();
  }, [tradeId, refresh]);

  function lookupTrade(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const id = lookupId.trim();
    if (!id) return;
    if (pageBusy || isContextBusy()) return;
    if (id === tradeId) reloadTrade();
    else setSearchParams(tradeLookupQuery(id, searchParams));
  }

  function reloadTrade() {
    if (tradeId && !pageBusy && !isContextBusy()) {
      setReloadToken((token) => token + 1);
      saleIssues.clear();
      setBusy(true);
      setMessage(null);
      void refresh(tradeId)
        .catch((error: unknown) => {
          if (active.current && !(error instanceof SupersededTradeReadError))
            setMessage(
              error instanceof Error ? error.message : 'Trade konnte nicht geladen werden.',
            );
        })
        .finally(() => {
          if (active.current) setBusy(false);
        });
    }
  }

  async function mutate(
    action: () => Promise<unknown>,
    successMessage: string,
    field: 'stop' | 'target' | 'thesis' | 'note',
  ) {
    if (
      !tradeId ||
      trade?.cancelled_at ||
      busy ||
      bookingBlockedRef.current ||
      isContextBusy() ||
      writeLock.current ||
      saleLock.current
    )
      return;
    writeLock.current = true;
    notify();
    saleIssues.clear();
    setBusy(true);
    setMessage(null);
    const submitted = {
      stop_price: stopPriceRef.current,
      stop_price_binding: stopBindingRef.current,
      target_price: targetPriceRef.current,
      target_price_binding: targetBindingRef.current,
      thesis: thesisRef.current,
      note: noteRef.current,
    };
    let saved = false;
    try {
      await action();
      saved = true;
      if (!active.current) return;
      const basis = managementBasis.current;
      if (basis) {
        if (field === 'stop')
          managementBasis.current = {
            ...basis,
            stop_price: submitted.stop_price,
            stop_price_binding: submitted.stop_price_binding,
          };
        if (field === 'target')
          managementBasis.current = {
            ...basis,
            target_price: submitted.target_price,
            target_price_binding: submitted.target_price_binding,
          };
        if (field === 'thesis') managementBasis.current = { ...basis, thesis: submitted.thesis };
      }
      if (field === 'note' && noteRef.current === submitted.note) setNote('');
      await refresh(tradeId);
      if (active.current) setMessage(successMessage);
    } catch (error: unknown) {
      if (active.current) {
        const detail = error instanceof Error ? describeFormError(error) : 'Ansicht bitte prüfen.';
        setMessage(
          saved ? `Änderung gespeichert, Ansicht noch nicht aktualisiert. ${detail}` : detail,
        );
      }
    } finally {
      writeLock.current = false;
      if (active.current) {
        setBusy(false);
        notify();
      }
    }
  }

  async function startPostTradeObservation() {
    if (
      !tradeId ||
      !position?.is_closed ||
      trade?.cancelled_at ||
      bookingBlockedRef.current ||
      isContextBusy() ||
      writeLock.current
    )
      return;

    writeLock.current = true;
    notify();
    saleIssues.clear();
    setBusy(true);
    setMessage(null);

    try {
      await postTradeApiClient.startObservation(tradeId);
      if (active.current) {
        writeLock.current = false;
        notify();
        void navigate(tradeWorkspaceLink('journal', tradeId, searchParams, '#trade-journal'));
      }
    } catch (error: unknown) {
      if (active.current) setMessage(postTradeErrorMessage(error));
    } finally {
      writeLock.current = false;
      if (active.current) {
        setBusy(false);
        notify();
      }
    }
  }

  async function submitSale(quantity: string, successMessage: string) {
    if (
      !tradeId ||
      saleLock.current ||
      writeLock.current ||
      isContextBusy() ||
      bookingBlockedRef.current ||
      trade?.cancelled_at
    )
      return;
    const problem = saleIssues.validate({
      quantity,
      price: salePrice,
      date: saleDate,
      time: saleTime,
      currency: saleCurrency,
      maximum: position?.open_quantity,
    });
    if (problem) {
      setMessage(problem);
      return;
    }
    saleLock.current = true;
    notify();
    setBusy(true);
    setMessage(null);
    const scope = `sale:${tradeId}`;
    let saved = false;
    try {
      const payload = {
        quantity: Number(quantity),
        price_per_unit: salePrice.trim().replace(',', '.'),
        ...executionTime(saleDate, saleTime),
        ...executionCurrencyDeclaration(saleCurrency),
      };
      await tradeManagementApiClient.sell(tradeId, {
        ...payload,
        request_id: captureRequest(scope, payload),
      });
      saved = true;
      if (!active.current) return;
      finishCapture(scope);
      setSaleQuantity('');
      setSalePrice('');
      setSaleTime('');
      setSaleCurrency(emptyExecutionCurrency());
      initialSaleDate.current = saleDateRef.current;
      await refresh(tradeId);
      if (active.current) setMessage(successMessage);
    } catch (error) {
      if (active.current) {
        if (!saved) saleIssues.report(error);
        const detail = error instanceof Error ? describeFormError(error) : 'Verkauf bitte prüfen.';
        setMessage(
          saved ? `Verkauf gespeichert, Ansicht noch nicht aktualisiert. ${detail}` : detail,
        );
      }
    } finally {
      saleLock.current = false;
      if (active.current) {
        setBusy(false);
        notify();
      }
    }
  }

  async function recordSale(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await submitSale(saleQuantity, 'Teilverkauf wurde erfasst und die Position neu projiziert.');
  }

  async function closePosition() {
    if (!position || position.is_closed || position.open_quantity <= 0) return;

    await submitSale(
      String(position.open_quantity),
      'Vollständiger Verkauf wurde erfasst und die Position neu projiziert.',
    );
  }

  return (
    <section className="min-w-0 w-full space-y-6 [overflow-wrap:anywhere]">
      <header>
        <h1 className="mt-1 text-2xl font-semibold">Trade und Position</h1>
        <p className="mt-2 text-sm text-slate-400">
          Überblick, Überwachung und Bearbeitung derselben Position. Die Bereichslinks erhalten
          deine Eingaben.
        </p>
        {tradeId && (
          <button
            type="button"
            disabled={pageBusy || isContextBusy()}
            onClick={reloadTrade}
            className="mt-3 min-h-11 rounded-lg border border-slate-700 px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-sky-300 disabled:opacity-50"
          >
            Stand neu laden
          </button>
        )}
        {!tradeId && (
          <Link className="mt-3 inline-block text-sky-400 underline" to="/workspace">
            Trade in der Positionsübersicht auswählen
          </Link>
        )}
      </header>

      {trade && (
        <TradeWorkspaceNavigation
          tradeId={trade.id}
          view="management"
          cancelled={Boolean(trade.cancelled_at)}
        />
      )}

      <details className="rounded-xl border border-slate-800 p-4" open={!tradeId}>
        <summary className="cursor-pointer rounded text-sm text-slate-300 focus-visible:outline-2 focus-visible:outline-sky-300">
          Trade über Kennung öffnen oder Stand neu laden
        </summary>
        <form onSubmit={lookupTrade} className="mt-3">
          <label className="block text-sm font-medium" htmlFor="trade-id">
            Trade-ID
          </label>
          <div className="mt-2 flex flex-col gap-2 sm:flex-row">
            <input
              id="trade-id"
              value={lookupId}
              onChange={(event) => setLookupId(event.target.value)}
              className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              placeholder="Vorhandene Trade-Kennung"
            />
            <button
              type="submit"
              disabled={pageBusy || isContextBusy() || lookupId.trim() === ''}
              className="rounded-lg border border-slate-600 px-4 py-2 disabled:opacity-50"
            >
              Laden
            </button>
          </div>
        </form>
      </details>

      {message && <ActionFeedback message={message} {...saleIssues.feedback} />}

      {trade && warrant && position && (
        <section
          id="trade-overview"
          tabIndex={-1}
          aria-label="Trade und Position"
          className="rounded-xl border border-sky-900 bg-sky-950/20 p-5"
        >
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-wide text-sky-400">Trade und Position</p>
              <h2 className="mt-1 text-xl font-semibold">
                {tradeReference(trade.id)} · {warrant.display_name}
              </h2>
              <p className="mt-1 text-sm text-slate-400">
                {warrant.isin ? `ISIN ${warrant.isin}` : 'Keine ISIN'}
                {warrant.wkn ? ` · WKN ${warrant.wkn}` : ''}
              </p>
            </div>
            <h3 className="rounded-full border border-sky-800 px-3 py-1 text-xs">
              {trade.cancelled_at ? 'Storniert' : position.is_closed ? 'Geschlossen' : 'Offen'}
            </h3>
          </div>
          {purchaseDraftToken && (trade.cancelled_at || position.is_closed) && (
            <p
              role="status"
              className="mt-3 rounded border border-amber-800 p-3 text-sm text-amber-300"
            >
              Der Trade ist nicht mehr offen. Prüfe bereits gespeicherte Käufe im Buchungsverlauf.
              Eine noch ungebuchte Eingabe kann hier nicht übernommen werden.
            </p>
          )}
          {positionRead.status !== 'ready' && (
            <p className="mt-4 rounded-lg border border-amber-800 p-3 text-sm text-amber-200">
              {positionRead.status === 'error'
                ? 'Position konnte nicht aktualisiert werden.'
                : positionRead.status === 'invalidated'
                  ? 'Eine Änderung wurde bestätigt. Der aktualisierte Positionsstand ist noch nicht geprüft.'
                  : 'Position wird erneut geprüft.'}{' '}
              Der letzte erfolgreich gelesene Positionsstand bleibt zur Orientierung sichtbar. Die
              bisherige Produktbewertung wird nicht mehr angezeigt.
            </p>
          )}
          <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <dt className="text-slate-500">Offene Menge</dt>
              <dd className="mt-1 font-medium">
                {trade.cancelled_at
                  ? 'Storniert – kein Bestand'
                  : position.open_quantity == null
                    ? 'Nicht verfügbar'
                    : `${position.open_quantity.toLocaleString('de-DE')} Stück`}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Kaufdatum / eröffnet</dt>
              <dd className="mt-1 font-medium">
                {position.opened_on
                  ? `${position.opened_on} (Uhrzeit unbekannt)`
                  : formatDateTime(position.opened_at)}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Letzte Ausführung</dt>
              <dd className="mt-1 font-medium">
                {position.last_execution_on
                  ? `${position.last_execution_on} (Uhrzeit unbekannt)`
                  : formatDateTime(position.last_execution_at)}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Verkaufsdatum / geschlossen</dt>
              <dd className="mt-1 font-medium">
                {position.closed_on
                  ? `${position.closed_on} (Uhrzeit unbekannt)`
                  : formatDateTime(position.closed_at)}
              </dd>
            </div>
          </dl>
          <nav
            aria-label="Mögliche Aktionen im Überblick"
            className="mt-4 flex flex-wrap gap-3 text-sm"
          >
            <Link className="text-sky-400 underline" to={{ search, hash: '#execution-dates' }}>
              Buchungen prüfen
            </Link>
            {!trade.cancelled_at && !position.is_closed && (
              <>
                <Link className="text-sky-400 underline" to={{ search, hash: '#sale-capture' }}>
                  Verkauf erfassen
                </Link>
                <Link className="text-sky-400 underline" to={{ search, hash: '#trade-risk' }}>
                  Überwachung und Datenlage prüfen
                </Link>
              </>
            )}
            {!trade.cancelled_at && position.is_closed && (
              <Link
                className="text-sky-400 underline"
                to={tradeWorkspaceLink('journal', tradeId, searchParams, '#post-trade-review')}
              >
                Nachbereitung öffnen
              </Link>
            )}
            <Link
              className="text-sky-400 underline"
              to={tradeWorkspaceLink('sources', tradeId, searchParams)}
            >
              Ergebnis und Belege öffnen
            </Link>
            <Link
              className="text-sky-400 underline"
              to={`/market-charts?underlying=${encodeURIComponent(warrant.underlying_id)}`}
            >
              Basiswertdiagramm
            </Link>
          </nav>
          <div hidden={area !== 'overview'}>
            <p className="mt-4 text-xs text-slate-400">
              Kostenbasis, durchschnittlicher Einstieg und realisierter Brutto-G/V beruhen auf den
              wirksamen Buchungen. Der Einstand in der Produktbewertung bezieht sich auf deren
              Lesestand. Währungsnachweise und Ergebnisse können Sie in den Quellen prüfen.
            </p>
            <div className="-mx-4 mt-5 min-w-0">
              <ProductValuationPanel {...productValuation} read={valuationRead} />
            </div>
          </div>
          <details className="mt-4 text-xs text-slate-500">
            <summary className="cursor-pointer">Herkunft und technische Kennungen</summary>
            <div className="mt-2 space-y-1 break-all">
              <p>
                Ursprung:{' '}
                {trade.origin === 'WORKSPACE_SELECTION'
                  ? 'Workspace-Produktauswahl'
                  : trade.origin === 'WORKSPACE_PLAN'
                    ? 'Gebundener Tradeplan'
                    : 'Extern'}
              </p>
              <p>
                TradePlan:{' '}
                {trade.trade_plan_id ? tradePlanReference(trade.trade_plan_id) : 'Kein TradePlan'}
              </p>
              <p>Trade-ID {trade.id}</p>
              <p>Positions-ID {position.id}</p>
              <p>Produkt-ID {trade.product_id}</p>
              {trade.trade_plan_id && <p>TradePlan-ID {trade.trade_plan_id}</p>}
              {trade.trade_plan_version_id && (
                <p>TradePlanVersion-ID {trade.trade_plan_version_id}</p>
              )}
              {trade.product_selection_id && (
                <p>ProductSelection-ID {trade.product_selection_id}</p>
              )}
            </div>
          </details>
          {!trade.cancelled_at && (
            <div
              id="position-price-history"
              tabIndex={-1}
              hidden={area !== 'history'}
              className="mt-5 min-w-0"
            >
              <PositionPriceHistory
                tradeId={trade.id}
                positionId={position.id}
                reloadToken={historyReloadToken}
              />
            </div>
          )}
        </section>
      )}

      {position && trade && (
        <div hidden={area !== 'bookings'}>
          <ExecutionDatesPanel
            key={`dates-${trade.id}`}
            tradeId={trade.id}
            productId={trade.product_id}
            cancelled={Boolean(trade.cancelled_at)}
            reloadToken={reloadToken}
            onWriteBlockedChange={onWriteBlockedChange}
            onChanged={() => refresh(trade.id)}
          />
        </div>
      )}

      {position && trade && !trade.cancelled_at && (
        <>
          <section
            id="trade-risk"
            tabIndex={-1}
            aria-label="Überwachung und Datenlage"
            hidden={area !== 'monitoring'}
            className="space-y-6"
          >
            <h2 className="text-xl font-semibold">Überwachung und Datenlage</h2>
            <TradeAlertsPanel
              tradeId={tradeId}
              warrantQuote={
                area === 'monitoring' && (
                  <ProductValuationPanel
                    {...productValuation}
                    read={valuationRead}
                    mode="quote-health"
                  />
                )
              }
            />
            <PositionMonitoring
              tradeId={trade.id}
              positionId={position.id}
              reloadToken={historyReloadToken}
              productDetailsHref={tradeProductLink(trade.product_id, trade.id, searchParams)}
              onPendingChange={onMonitoringPendingChange}
              isContextPending={isMonitoringWriteBlocked}
            />
            <details className="rounded-xl border border-slate-700 p-4">
              <summary className="cursor-pointer rounded font-semibold focus-visible:outline-2 focus-visible:outline-sky-300">
                Risiko- und Trendsignale sowie Warnregeln
              </summary>
              <div className="mt-4">
                <PositionRiskPanel
                  tradeId={tradeId}
                  onPendingChange={onRiskPendingChange}
                  isContextPending={isRiskWriteBlocked}
                />
              </div>
            </details>
            <Link
              className="text-sky-400 underline"
              to={{ search, hash: '#trade-management-state' }}
            >
              Stop, Ziel und These bearbeiten
            </Link>
          </section>
          {!position.is_closed && (
            <fieldset
              id="additional-purchase"
              tabIndex={-1}
              hidden={area !== 'bookings'}
              disabled={bookingBlocked}
              className="min-w-0"
            >
              <AdditionalPurchasePanel
                key={trade.id}
                tradeId={tradeId}
                productId={trade.product_id}
                purchaseDraftToken={hash === '#additional-purchase' ? purchaseDraftToken : null}
                reloadToken={historyReloadToken}
                isWriteBlocked={isBookingWriteBlocked}
                onChanged={() => refresh(tradeId)}
              />
            </fieldset>
          )}

          <form
            id="sale-capture"
            tabIndex={-1}
            noValidate
            onInput={saleIssues.onInput}
            aria-label="Verkauf erfassen"
            hidden={area !== 'bookings'}
            onSubmit={(event) => void recordSale(event)}
            className="rounded-xl border border-slate-800 p-5"
          >
            <h2 className="text-lg font-semibold">Verkauf erfassen</h2>
            <p className="mt-1 text-xs text-slate-500">
              Hier wird eine bereits erfolgte Ausführung dokumentiert. Es wird keine Broker-Order
              gesendet. Wenn dein Verkaufsbeleg einen Handelsplatz nennt, kannst du ihn nach dem
              Speichern bei der Buchung über „Ausführungsbeleg zuordnen“ ergänzen.
            </p>
            {position.is_closed ? (
              <div className="mt-4 space-y-3">
                <p className="text-sm text-slate-400">
                  Die Position ist geschlossen. Weitere Verkäufe können nicht erfasst werden.
                </p>

                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void startPostTradeObservation()}
                  className="rounded-lg border border-emerald-700 px-4 py-2 disabled:opacity-50"
                >
                  Nachbeobachtung starten
                </button>
              </div>
            ) : (
              <fieldset disabled={busy} className="mt-4 min-w-0 space-y-4">
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  <label className="text-sm">
                    <span className="text-slate-400">Verkaufte Stückzahl</span>
                    <input
                      aria-label="Verkaufsmenge"
                      {...saleIssues.field('quantity').input}
                      type="number"
                      min="1"
                      max={position.open_quantity}
                      step="1"
                      value={saleQuantity}
                      onChange={(event) => setSaleQuantity(event.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
                    />
                    {saleIssues.field('quantity').message}
                    <span className="mt-1 block text-xs text-slate-500">
                      Maximal {position.open_quantity} Stück offen.
                    </span>
                  </label>
                  <label className="text-sm">
                    <span className="text-slate-400">Verkaufspreis je Einheit</span>
                    <input
                      aria-label="Verkaufspreis"
                      {...saleIssues.field('price_per_unit').input}
                      type="number"
                      min="0"
                      step="any"
                      value={salePrice}
                      onChange={(event) => setSalePrice(event.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
                    />
                    {saleIssues.field('price_per_unit').message}
                  </label>
                  <ExecutionDateInput
                    validation={saleIssues}
                    label="Verkaufsdatum"
                    date={saleDate}
                    time={saleTime}
                    onDate={setSaleDate}
                    onTime={setSaleTime}
                  />
                </div>

                <ExecutionCurrencyPreview
                  validation={saleIssues}
                  reloadToken={historyReloadToken}
                  context={{ tradeId, side: 'SELL' }}
                  date={saleDate}
                  time={saleTime}
                  value={saleCurrency}
                  onChange={setSaleCurrency}
                  disabled={busy}
                />

                <div className="grid gap-3 sm:grid-cols-2">
                  <button
                    type="submit"
                    disabled={busy}
                    className="rounded-lg border border-slate-600 px-4 py-2 disabled:opacity-50"
                  >
                    Teilverkauf erfassen
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void closePosition()}
                    className="rounded-lg border border-amber-700 px-4 py-2 disabled:opacity-50"
                  >
                    Position vollständig schließen
                  </button>
                </div>
                <p className="text-xs text-slate-500">
                  „Position vollständig schließen“ erfasst einen Verkauf über alle aktuell{' '}
                  {position.open_quantity} offenen Stück. Die Reststückzahl muss nicht manuell
                  eingegeben werden.
                </p>
              </fieldset>
            )}
          </form>
        </>
      )}

      {management && position && !trade?.cancelled_at && (
        <section
          id="trade-management-state"
          tabIndex={-1}
          hidden={area !== 'management'}
          className="rounded-xl border border-slate-800 p-5"
        >
          <h2 className="text-lg font-semibold">Position bearbeiten</h2>
          <p className="mt-1 text-xs text-slate-500">
            Stop, Ziel, These und Notizen gelten für diese Position. Der ursprüngliche Tradeplan
            bleibt als Quelle erhalten.
          </p>

          <div className="mt-5 grid gap-5 lg:grid-cols-2">
            <form
              onSubmit={(event) => {
                event.preventDefault();
                if (!visibleStop || !/^[A-Z]{3}$/.test(visibleStop.currency)) return;
                setStopBinding(visibleStop);
                void mutate(
                  () =>
                    tradeManagementApiClient.changeStop(tradeId, {
                      price: stopPrice,
                      price_binding: visibleStop,
                    }),
                  'Stop wurde aktualisiert.',
                  'stop',
                );
              }}
              className="space-y-2"
            >
              {warrant && (
                <PriceBindingInput
                  label="Stop"
                  value={visibleStop}
                  suggestedCurrencies={{ WARRANT: ruleCurrency }}
                  warrantId={warrant.id}
                  underlyingId={warrant.underlying_id}
                  onChange={setStopBinding}
                />
              )}
              <label className="block text-sm" htmlFor="stop-price">
                Stop
              </label>
              <input
                id="stop-price"
                type="number"
                min="0"
                step="any"
                required
                value={stopPrice}
                onChange={(event) => setStopPrice(event.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              />
              <button
                disabled={busy || !visibleStop || !/^[A-Z]{3}$/.test(visibleStop.currency)}
                className="rounded-lg border border-slate-600 px-3 py-2"
              >
                Stop speichern
              </button>
            </form>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                if (!visibleTarget || !/^[A-Z]{3}$/.test(visibleTarget.currency)) return;
                setTargetBinding(visibleTarget);
                void mutate(
                  () =>
                    tradeManagementApiClient.changeTarget(tradeId, {
                      price: targetPrice,
                      price_binding: visibleTarget,
                    }),
                  'Ziel wurde aktualisiert.',
                  'target',
                );
              }}
              className="space-y-2"
            >
              {warrant && (
                <PriceBindingInput
                  label="Ziel"
                  value={visibleTarget}
                  suggestedCurrencies={{ WARRANT: ruleCurrency }}
                  warrantId={warrant.id}
                  underlyingId={warrant.underlying_id}
                  onChange={setTargetBinding}
                />
              )}
              <label className="block text-sm" htmlFor="target-price">
                Ziel
              </label>
              <input
                id="target-price"
                type="number"
                min="0"
                step="any"
                required
                value={targetPrice}
                onChange={(event) => setTargetPrice(event.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              />
              <button
                disabled={busy || !visibleTarget || !/^[A-Z]{3}$/.test(visibleTarget.currency)}
                className="rounded-lg border border-slate-600 px-3 py-2"
              >
                Ziel speichern
              </button>
            </form>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                void mutate(
                  () => tradeManagementApiClient.updateThesis(tradeId, { text: thesis }),
                  'These wurde aktualisiert.',
                  'thesis',
                );
              }}
              className="space-y-2 lg:col-span-2"
            >
              <label className="block text-sm" htmlFor="thesis">
                Aktuelle These
              </label>
              <textarea
                id="thesis"
                required
                maxLength={4000}
                value={thesis}
                onChange={(event) => setThesis(event.target.value)}
                className="min-h-28 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              />
              <button disabled={busy} className="rounded-lg border border-slate-600 px-3 py-2">
                These speichern
              </button>
            </form>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                const text = note.trim();
                if (!text) return;
                void mutate(
                  () => tradeManagementApiClient.addNote(tradeId, { text }),
                  'Management-Notiz wurde hinzugefügt.',
                  'note',
                );
              }}
              className="space-y-2 lg:col-span-2"
            >
              <label className="block text-sm" htmlFor="management-note">
                Neue Management-Notiz
              </label>
              <textarea
                id="management-note"
                required
                maxLength={4000}
                value={note}
                onChange={(event) => setNote(event.target.value)}
                className="min-h-24 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              />
              <button disabled={busy} className="rounded-lg border border-slate-600 px-3 py-2">
                Notiz hinzufügen
              </button>
            </form>
          </div>

          <div className="mt-6">
            <h3 className="font-medium">Management-Notizen</h3>
            {management.notes.length === 0 ? (
              <p className="mt-2 text-sm text-slate-400">Noch keine Management-Notizen.</p>
            ) : (
              <ol className="mt-3 space-y-2">
                {management.notes.map((item, index) => (
                  <li
                    key={`${index}-${item}`}
                    className="rounded-lg border border-slate-800 p-3 text-sm"
                  >
                    {item}
                  </li>
                ))}
              </ol>
            )}
          </div>
        </section>
      )}
      {trade && warrant && (
        <div
          id="trade-cancellation"
          tabIndex={-1}
          hidden={area !== 'management'}
          className="min-w-0"
        >
          <TradeCancellationPanel
            key={trade.id}
            trade={trade}
            productName={warrant.display_name}
            isWriteBlocked={isBookingWriteBlocked}
            onChanged={() => refresh(tradeId)}
          />
        </div>
      )}
    </section>
  );
}
