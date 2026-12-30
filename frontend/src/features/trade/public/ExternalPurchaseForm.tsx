import { useCaptureValidation } from '../services/useCaptureValidation';
import { describeFormError } from '../../../shared/notices/formError';
import { ActionFeedback } from '../../../shared/notices/ActionFeedback';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { PendingNavigationGuard } from '../../../components/PendingNavigationGuard';
import { marketApiClient, MarketApiError } from '../../market';
import {
  warrantReadClient,
  type WarrantResponse,
  type WarrantTermsResponse,
  type WarrantListingResponse,
} from '../../product';
import { InitialPurchaseCurrencyField } from '../components/InitialPurchaseCurrencyField';
import { useInitialPurchaseCurrency } from '../services/useInitialPurchaseCurrency';
import { ExecutionDateInput } from '../components/ExecutionDateInput';
import { captureRequest, executionTime, finishCapture } from '../services/capture';
import { executionQuantity } from '../services/executionAmountCorrection';
import { stagePurchaseDraft, consumePurchaseDraft } from '../services/purchaseDraftHandoff';
import { tradeManagementApiClient } from '../services/client';
import type { ExternalPurchaseRequest, InitialPurchaseResponse } from '../types/api';

interface ProductRead {
  product: WarrantResponse;
  terms: WarrantTermsResponse | null;
  underlying: string | null;
  issuer: string | null;
  quotationCurrencies: string[];
  listings: PromiseSettledResult<WarrantListingResponse[]>;
  revision: number;
  detailsIncomplete: boolean;
}

/** This capture uses FT-009's existing EXTERNAL origin; it does not pretend to execute a plan. */
export function ExternalPurchaseForm({ productId }: { productId: string }) {
  return <PurchaseContext key={productId} productId={productId} />;
}

function PurchaseContext({ productId }: { productId: string }) {
  const navigate = useNavigate();
  const [read, setRead] = useState<ProductRead | null>(null);
  const [readError, setReadError] = useState('');
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [quantity, setQuantity] = useState('');
  const [price, setPrice] = useState('');
  const [date, setDate] = useState('');
  const [time, setTime] = useState('');
  const currency = useInitialPurchaseCurrency({
    productId: read ? productId : null,
    date,
    time,
    listingsSnapshot: read?.listings,
    catalogueRevision: read?.revision,
  });
  const validation = useCaptureValidation(() => {
    setMessage('');
    setExistingTradeId(null);
  });
  const [busy, setBusy] = useState(false);
  const [checkingHandoff, setCheckingHandoff] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [message, setMessage] = useState('');
  const [existingTradeId, setExistingTradeId] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<InitialPurchaseResponse | null>(null);
  const active = useRef(true);
  const lock = useRef(false);
  const pending = useRef<ExternalPurchaseRequest | null>(null);
  const dirty = useRef(false);
  const handingOff = useRef(false);
  dirty.current = !receipt && Boolean(quantity || price || date || time || currency.hasUserEdits);
  const shouldBlock = useCallback(() => !handingOff.current && (dirty.current || lock.current), []);

  useEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setReadError('');
    async function load() {
      try {
        const product = await warrantReadClient.get(productId, controller.signal);
        if (product.id !== productId)
          throw new Error('Die geladene Produkt-ID passt nicht zum gewählten Optionsschein.');
        const [terms, listings, underlying, issuers] = await Promise.allSettled([
          warrantReadClient.terms(productId, controller.signal),
          warrantReadClient.listings(productId, controller.signal),
          marketApiClient.getUnderlying(product.underlying_id, controller.signal),
          marketApiClient.listIssuers(controller.signal),
        ]);
        if (controller.signal.aborted) return;
        const currentTerms =
          terms.status === 'fulfilled'
            ? terms.value.filter(
                (item) => item.warrant_id === productId && item.effective_to === null,
              )
            : [];
        setRead({
          product,
          terms: currentTerms.length === 1 ? currentTerms[0] : null,
          underlying:
            underlying.status === 'fulfilled' && underlying.value.id === product.underlying_id
              ? [underlying.value.name, underlying.value.isin].filter(Boolean).join(' · ')
              : null,
          issuer:
            issuers.status === 'fulfilled'
              ? (issuers.value.items.find((item) => item.id === product.issuer_id)?.display_name ??
                null)
              : null,
          quotationCurrencies:
            listings.status === 'fulfilled'
              ? [
                  ...new Set(
                    listings.value
                      .filter((item) => item.warrant_id === productId)
                      .map((item) => item.quotation_currency_code),
                  ),
                ]
              : [],
          listings,
          revision,
          detailsIncomplete: [terms, listings, underlying, issuers].some(
            (item) => item.status === 'rejected',
          ),
        });
      } catch (error) {
        if (!controller.signal.aborted)
          setReadError(error instanceof Error ? error.message : 'Produktdaten nicht lesbar.');
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [productId, revision]);

  async function book(request: ExternalPurchaseRequest) {
    if (lock.current || receipt || !read || loading || readError) return;
    lock.current = true;
    setBusy(true);
    setMessage('');
    setExistingTradeId(null);
    pending.current = request;
    try {
      const result = await tradeManagementApiClient.purchaseExternal(request);
      if (!active.current) return;
      if (
        result.trade.product_id !== productId ||
        result.trade.origin !== 'EXTERNAL' ||
        result.trade.trade_plan_id !== null ||
        result.trade.trade_plan_version_id !== null ||
        result.execution.product_id !== productId ||
        result.position.product_id !== productId ||
        result.execution.trade_id !== result.trade.id ||
        result.position.trade_id !== result.trade.id
      ) {
        throw new Error(
          'Die gespeicherten Referenzen sind nicht eindeutig. Bitte die Buchung prüfen.',
        );
      }
      finishCapture(`external:${productId}`);
      pending.current = null;
      dirty.current = false;
      setReceipt(result);
      setUncertain(false);
    } catch (error) {
      if (active.current) {
        const unclear = !(error instanceof MarketApiError && error.status < 500);
        setExistingTradeId(validation.report(error));
        setUncertain(unclear);
        setMessage(
          unclear
            ? 'Der Speicherstand ist unklar. Die eingegebenen Fakten bleiben erhalten. Die gleiche Buchung kann mit derselben Vorgangskennung erneut geprüft werden.'
            : describeFormError(error),
        );
      }
    } finally {
      lock.current = false;
      if (active.current) setBusy(false);
    }
  }

  async function handOffToAdditionalPurchase() {
    const request = pending.current;
    if (
      !existingTradeId ||
      !request ||
      request.product_id !== productId ||
      lock.current ||
      uncertain
    )
      return;
    // The conflict is not permission to book another BUY. First read the owner
    // again, retain the form on failure, then open the existing trade with an
    // explicitly transferable, still unbooked draft.
    lock.current = true;
    setCheckingHandoff(true);
    let token: string | null = null;
    try {
      const [trade, position] = await Promise.all([
        tradeManagementApiClient.trade(encodeURIComponent(existingTradeId)),
        tradeManagementApiClient.position(encodeURIComponent(existingTradeId)),
      ]);
      if (!active.current) return;
      if (
        trade.id !== existingTradeId ||
        trade.product_id !== productId ||
        trade.cancelled_at ||
        position.trade_id !== existingTradeId ||
        position.product_id !== productId ||
        position.is_closed !== false ||
        !Number.isInteger(position.open_quantity) ||
        position.open_quantity <= 0
      )
        throw new Error(
          'Der bestätigte Trade ist nicht mehr offen oder gehört nicht zum Optionsschein.',
        );
      const submittedTime = executionTime(date, time);
      if (
        (submittedTime.executed_at ?? null) !== (request.executed_at ?? null) ||
        (submittedTime.executed_on ?? null) !== (request.executed_on ?? null) ||
        (submittedTime.execution_timezone ?? null) !== (request.execution_timezone ?? null) ||
        executionQuantity(quantity) !== request.quantity ||
        price.trim().replace(',', '.') !== request.price_per_unit ||
        JSON.stringify(currency.declaration().currency_confirmation ?? null) !==
          JSON.stringify(request.currency_confirmation ?? null)
      )
        throw new Error('Die Ausführungsdaten wurden geändert. Bitte den Kauf erneut prüfen.');
      // A document-derived currency was not a manual declaration. Keep that
      // distinction: the existing trade reads its own currency evidence afresh.
      token = stagePurchaseDraft(existingTradeId, productId, {
        quantity: String(request.quantity),
        price: request.price_per_unit,
        date,
        time,
        currency: {
          code: request.currency_confirmation?.currency_code ?? '',
          note: request.currency_confirmation?.note ?? '',
        },
      });
      handingOff.current = true;
      await navigate(
        `/trade-management?trade_id=${encodeURIComponent(existingTradeId)}#additional-purchase`,
        {
          state: { purchaseDraftToken: token },
        },
      );
    } catch (error) {
      consumePurchaseDraft(token);
      if (active.current) {
        setMessage(
          `Nachkauf nicht übernommen. Die Eingaben bleiben erhalten. ${describeFormError(error instanceof Error ? error : new Error('Trade nicht lesbar.'))}`,
        );
      }
    } finally {
      lock.current = false;
      handingOff.current = false;
      if (active.current) setCheckingHandoff(false);
    }
  }

  async function submit() {
    if (uncertain || lock.current || receipt) return;
    const problem = validation.validate({
      quantity,
      price,
      date,
      time,
      currency: currency.draft,
      requireCurrency: true,
    });
    if (problem) {
      setMessage(problem);
      return;
    }
    try {
      const payload = {
        product_id: productId,
        quantity: Number(quantity),
        price_per_unit: price.trim().replace(',', '.'),
        ...executionTime(date, time),
        ...currency.declaration(),
      };
      await book({ ...payload, request_id: captureRequest(`external:${productId}`, payload) });
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Bitte die tatsächlichen Ausführungsdaten prüfen.',
      );
    }
  }

  return (
    <section
      aria-label="Produktgebundener externer Kauf"
      className="space-y-4 rounded-xl border border-sky-900 p-5"
    >
      <PendingNavigationGuard shouldBlock={shouldBlock} busy={busy} />
      <h2 className="text-xl font-semibold">Tatsächlichen externen Kauf erfassen</h2>
      <p className="text-sm text-slate-400">
        Hier dokumentierst du eine bereits erfolgte Ausführung. Die Buchung erhält die Herkunft
        „Externer Kauf“. Für einen Kauf aus einer vorhandenen Produktauswahl öffne deren
        Kauferfassung.
      </p>
      {loading && <p role="status">Produktdaten werden geladen …</p>}
      {readError && <p role="alert">{readError}</p>}
      <button
        type="button"
        disabled={loading || busy || checkingHandoff}
        onClick={() => setRevision((value) => value + 1)}
        className="rounded border px-3 py-2 text-sm"
      >
        Produktdaten aktualisieren
      </button>
      {read && (
        <>
          <div className="space-y-2 rounded-lg border border-slate-700 p-3">
            <h3 className="font-semibold">{read.product.display_name}</h3>
            <p>
              ISIN {read.product.isin ?? 'nicht hinterlegt'} · WKN{' '}
              {read.product.wkn ?? 'nicht hinterlegt'}
            </p>
            <p>{read.underlying ?? 'Basiswert derzeit unbekannt'}</p>
            {read.product.lifecycle_status !== 'ACTIVE' && (
              <p className="text-amber-300">Inaktiv; vorhandene Produktidentität bleibt erhalten</p>
            )}
            <details>
              <summary className="cursor-pointer text-sm">Produktangaben und Notierungen</summary>
              <dl className="grid gap-1 text-sm sm:grid-cols-[auto_1fr] sm:gap-x-4">
                <dt>Emittent</dt>
                <dd>{read.issuer ?? 'nicht verfügbar'}</dd>
                <dt>Notierungswährung</dt>
                <dd>{read.quotationCurrencies.join(' / ') || 'nicht belegt'}</dd>
                {read.terms && (
                  <>
                    <dt>Bedingungen</dt>
                    <dd>
                      {read.terms.option_direction} · Basispreis {read.terms.strike}{' '}
                      {read.terms.strike_currency_code ?? '(Währung offen)'} · Bezugsverhältnis{' '}
                      {read.terms.ratio} · Produktende {read.terms.maturity_date}
                    </dd>
                  </>
                )}
              </dl>
              <p className="text-xs text-slate-400">
                Die Produktnotierung ist nur ein Währungsvorschlag. Preis, Menge, Zeitpunkt und
                tatsächliche Ausführungswährung werden mit der Buchung bestätigt.
              </p>
            </details>
            {read.detailsIncomplete && (
              <p className="text-sm text-amber-300">
                Einzelne Stammdaten sind derzeit nicht lesbar. Produkt-ID und bereits eingegebene
                Ausführungsdaten bleiben erhalten.
              </p>
            )}
            <Link
              to={`/warrants-admin?product_id=${encodeURIComponent(productId)}`}
              className="text-sm underline"
            >
              Produktdaten ansehen
            </Link>
          </div>
          {receipt ? (
            <div role="status" className="space-y-3 rounded border border-emerald-800 p-4">
              <p>Kauf gespeichert. Der bestätigte Optionsschein ist mit der Buchung verbunden.</p>
              <Link
                to={`/trade-management?trade_id=${encodeURIComponent(receipt.trade.id)}`}
                className="underline"
              >
                Gespeicherte Buchung öffnen
              </Link>
              {!receipt.position.is_closed && (
                <Link
                  to={`/trade-management?trade_id=${encodeURIComponent(receipt.trade.id)}#trade-management-state`}
                  className="block text-sky-200 underline"
                >
                  Stop und Ziel festlegen (optional)
                </Link>
              )}
            </div>
          ) : (
            <form
              noValidate
              onInput={validation.onInput}
              aria-label="Externen Kauf buchen"
              onSubmit={(event) => {
                event.preventDefault();
                void submit();
              }}
            >
              <fieldset
                disabled={busy || checkingHandoff || uncertain || loading || Boolean(readError)}
                className="space-y-4"
              >
                <ExecutionDateInput
                  validation={validation}
                  label="Kaufdatum"
                  date={date}
                  time={time}
                  onDate={setDate}
                  onTime={setTime}
                />
                <label className="block text-sm">
                  Kaufmenge
                  <input
                    aria-label="Kaufmenge"
                    {...validation.field('quantity').input}
                    type="number"
                    min="1"
                    step="1"
                    required
                    value={quantity}
                    onChange={(event) => setQuantity(event.target.value)}
                    className="mt-1 block w-full rounded border border-slate-700 bg-slate-950 p-2"
                  />
                  {validation.field('quantity').message}
                </label>
                <label className="block text-sm">
                  Tatsächlicher Kaufpreis je Einheit
                  <input
                    aria-label="Kaufpreis"
                    {...validation.field('price_per_unit').input}
                    required
                    inputMode="decimal"
                    value={price}
                    onChange={(event) => setPrice(event.target.value)}
                    className="mt-1 block w-full rounded border border-slate-700 bg-slate-950 p-2"
                  />
                  {validation.field('price_per_unit').message}
                </label>
                <InitialPurchaseCurrencyField
                  validation={validation}
                  currency={currency}
                  disabled={busy || checkingHandoff || uncertain}
                />
                <button disabled={busy || checkingHandoff} className="rounded bg-sky-800 px-4 py-2">
                  {busy ? 'Kauf wird gespeichert …' : 'Externen Kauf bestätigen und buchen'}
                </button>
              </fieldset>
            </form>
          )}
          {message && <ActionFeedback message={message} kind="error" {...validation.feedback} />}
          {existingTradeId && (
            <div className="space-y-2">
              <button
                type="button"
                disabled={busy || checkingHandoff || uncertain || loading || Boolean(readError)}
                onClick={() => void handOffToAdditionalPurchase()}
                className="rounded border border-sky-700 px-3 py-2"
              >
                {checkingHandoff ? 'Vorhandenen Trade prüfen …' : 'Eingaben zum Nachkauf mitnehmen'}
              </button>
              <p className="text-sm text-slate-400">
                Prüfe bereits vorhandene Buchungen und bestätige den Nachkauf nur, wenn er
                tatsächlich neu ist. Beim Wechsel wird noch nichts gespeichert.
              </p>
              <Link
                to={`/trade-management?trade_id=${encodeURIComponent(existingTradeId)}#execution-dates`}
                className="block text-sky-200 underline"
              >
                Bestehende Buchungen prüfen und bei Bedarf Nachkauf erfassen
              </Link>
            </div>
          )}
          {uncertain && pending.current && (
            <button
              type="button"
              disabled={busy || loading || Boolean(readError)}
              onClick={() => {
                if (pending.current) void book(pending.current);
              }}
              className="rounded border border-amber-700 px-3 py-2"
            >
              Gleiche Buchung erneut prüfen
            </button>
          )}
        </>
      )}
    </section>
  );
}
