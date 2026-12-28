import { Component, lazy, Suspense, useRef, useState, type ReactNode } from 'react';
import {
  priceChartDate,
  type PriceChartLevel,
  type PriceChartWindow,
} from '../../../shared/price-chart-context';
import {
  historyPrice,
  historyTime,
  priceHistoryLabel,
  priceKindLabel,
  type PositionPriceEvent,
  type PriceHistoryEvidenceTarget,
} from '../../operational_workspace/public/priceHistory';
import { executionCurrencyText } from '../../trade/public/reviewSources';
import { reviewExecutionLabels, reviewExecutionRowId } from '../services/reviewPresentation';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';
import { ReviewExecutionTable } from './ReviewExecutionTable';

const PositionPricePlot = lazy(async () => {
  const module = await import('../../operational_workspace/public/priceChart');
  return { default: module.PositionPricePlot };
});
const TimeSeriesChart = lazy(async () => {
  const module = await import('../../analysis/public/priceChart');
  return { default: module.TimeSeriesChart };
});

class ReviewChartBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <p role="alert" className="rounded border border-amber-700 p-3 text-sm text-amber-200">
        Das Diagramm konnte nicht dargestellt werden. Die gespeicherten Buchungen, Kurswerte und
        Quellen bleiben in den Tabellen verfügbar.
      </p>
    ) : (
      this.props.children
    );
  }
}

/** Monetary eligibility and dates are supplied by the backend; this only adapts rendering props. */
function bookingEvents(context: PostTradeReviewContextResponse): PositionPriceEvent[] {
  return context.executions.flatMap((source): PositionPriceEvent[] =>
    source.is_effective && source.price_per_unit !== null
      ? [
          {
            id: source.execution_id,
            side: source.side,
            quantity: source.quantity,
            price: source.price_per_unit,
            occurred_at: source.time_precision === 'TIMESTAMP' ? source.executed_at : null,
            executed_on: source.executed_on,
            execution_timezone: source.execution_timezone,
            currency: source.currency_resolution?.currency_code ?? null,
            currency_source: source.currency_resolution?.source ?? 'UNKNOWN',
            // The existing intraday qualification is never overwritten. The explicit
            // day view below consumes its separate owner-supplied booking_days contract.
            plottable: false,
            reason: null,
          },
        ]
      : [],
  );
}

function levelsForAxis(
  context: PostTradeReviewContextResponse,
  basis: 'WARRANT' | 'UNDERLYING',
  currency: string,
): PriceChartLevel[] {
  return context.levels
    .filter(
      (level) =>
        level.price_basis === basis &&
        level.currency === currency &&
        level.instrument_id ===
          (basis === 'WARRANT' ? context.product_id : context.underlying_id) &&
        context.range.full_exit_date !== null &&
        level.effective_from <= context.range.full_exit_date &&
        (!level.effective_until ||
          (level.effective_until > level.effective_from &&
            level.effective_until > (context.range.start_date ?? ''))),
    )
    .map((level) => ({
      id: level.id,
      label: level.label,
      value: level.value,
      effectiveFrom: level.effective_from,
      effectiveUntil: level.effective_until,
    }));
}

export function ReviewPriceCharts({ context }: { context: PostTradeReviewContextResponse }) {
  const [hiddenSeriesIds, setHiddenSeriesIds] = useState<string[]>([]);
  const prices = useRef<HTMLDetailsElement>(null);
  const events = bookingEvents(context);
  const series = context.warrant_history?.series ?? [];
  const currencies = [
    ...new Set([
      ...series.map((item) => item.currency),
      ...events.flatMap((event) => (event.currency ? [event.currency] : [])),
    ]),
  ];
  const range = context.range;
  const window: PriceChartWindow | null =
    range.start_date && range.full_exit_date && range.end_date
      ? {
          startDate: range.start_date,
          fullExitDate: range.full_exit_date,
          endDate: range.end_date,
          timeZone: context.chart_timezone,
        }
      : null;
  const labels = reviewExecutionLabels(context);
  const currencyTexts = Object.fromEntries(
    context.executions.map((source) => [
      source.execution_id,
      executionCurrencyText(source.currency_resolution),
    ]),
  );
  const pointCount = series.reduce((count, item) => count + item.points.length, 0);
  function inspectEvidence(target: PriceHistoryEvidenceTarget) {
    if (target.kind === 'event') {
      document.getElementById(reviewExecutionRowId(context.trade_id, target.eventId))?.focus();
    } else {
      if (prices.current) prices.current.open = true;
      document
        .getElementById(`review-${context.trade_id}-price-${target.seriesId}-${target.pointId}`)
        ?.focus();
    }
  }
  return (
    <section
      aria-label="Kursverlauf und Buchungen"
      className="min-w-0 space-y-4 rounded-lg border border-slate-700 bg-slate-900/40 p-4"
    >
      <h3 className="text-lg font-semibold text-white">Kursverlauf und Buchungen</h3>
      <dl className="grid gap-3 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-slate-400">Erster Kauf</dt>
          <dd>{range.start_date ? priceChartDate(range.start_date) : 'Datum nicht belegt'}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Tatsächlicher Vollausstieg</dt>
          <dd>{range.full_exit_date ? priceChartDate(range.full_exit_date) : 'Nicht belegt'}</dd>
        </div>
        <div>
          <dt className="text-slate-400">Vorhandene Nachbeobachtung bis</dt>
          <dd>
            {range.end_date && range.full_exit_date && range.end_date > range.full_exit_date
              ? priceChartDate(range.end_date)
              : 'Noch keine späteren Kurse belegt'}
          </dd>
        </div>
      </dl>
      <p className="text-sm text-slate-300">
        Zwei getrennte Preisgrößen auf derselben Tagesachse: Optionsschein und Basiswert. Kurse nach
        dem Vollausstieg sind violett abgesetzt und dienen dem Lernen. Sie bestimmen nicht
        rückwirkend die Qualität der damaligen Entscheidung.
      </p>
      <p className="text-xs text-slate-400">
        Nachbeobachtung: bis zu 20 vorhandene Tagesbeobachtungen nach dem Vollausstieg. Die Anzeige
        nutzt den bestehenden Beobachtungshorizont und ergänzt keine fehlenden Kurstage.
      </p>
      {pointCount === 0 && (
        <p className="rounded border border-slate-600 p-3 text-sm text-slate-300">
          Historische Optionsscheinkurse fehlen. Tatsächliche Buchungsmarker bleiben sichtbar;
          daraus wird keine Kurslinie erzeugt.
        </p>
      )}
      {context.warrant_history?.truncated && (
        <p className="text-sm text-amber-200">
          Die Optionsscheinhistorie ist begrenzt: {context.warrant_history.samples_considered} von{' '}
          {context.warrant_history.samples_available} gespeicherten Stichproben wurden geprüft.
          Ältere Kurse können fehlen.
        </p>
      )}
      {!window && (
        <p className="text-sm text-amber-200">
          Der vollständige Zeitraum ist nicht ausreichend belegt. Die gespeicherten Buchungen und
          Quellen bleiben unten sichtbar.
        </p>
      )}
      {window && (
        <>
          <div
            className="flex flex-wrap gap-4 text-xs text-slate-300"
            aria-label="Zeiträume im Diagramm"
          >
            <p>
              <span className="mr-2 inline-block h-3 w-4 rounded border border-sky-500 bg-sky-900" />
              Haltedauer: erster Kauf bis Vollausstieg
            </p>
            <p>
              <span className="mr-2 inline-block h-3 w-4 rounded border border-violet-400 bg-violet-900" />
              Nachbeobachtung: vorhandene Kurse nach dem Vollausstieg
            </p>
          </div>
          <ReviewChartBoundary key={`${context.trade_id}:${context.read_at}:warrant`}>
            <Suspense fallback={<p role="status">Optionsscheindiagramm wird geladen …</p>}>
              {currencies.map((currency) => (
                <PositionPricePlot
                  key={currency}
                  currency={currency}
                  series={series.filter((item) => item.currency === currency)}
                  events={events}
                  hiddenSeriesIds={hiddenSeriesIds}
                  onToggleSeries={(id) =>
                    setHiddenSeriesIds((previous) =>
                      previous.includes(id)
                        ? previous.filter((item) => item !== id)
                        : [...previous, id],
                    )
                  }
                  onInspectEvidence={inspectEvidence}
                  dayView={{
                    window,
                    bookingDays: context.booking_days,
                    eventLabels: labels,
                    eventCurrencyTexts: currencyTexts,
                    levels: levelsForAxis(context, 'WARRANT', currency),
                  }}
                />
              ))}
            </Suspense>
          </ReviewChartBoundary>
          {currencies.length === 0 && (
            <p className="text-sm text-amber-200">
              Kein Optionsschein-Preisachsenmarker möglich: Die Buchungswährungen sind ungeklärt.
              Datum, Stückzahl und gespeicherter Preis bleiben in der Buchungstabelle sichtbar.
            </p>
          )}
          {context.underlying_history ? (
            <ReviewChartBoundary key={`${context.trade_id}:${context.read_at}:underlying`}>
              <Suspense fallback={<p role="status">Basiswertdiagramm wird geladen …</p>}>
                <TimeSeriesChart
                  result={context.underlying_history}
                  reviewView={{
                    window,
                    levels: levelsForAxis(
                      context,
                      'UNDERLYING',
                      context.underlying_history.series[0]?.currency ?? '',
                    ),
                  }}
                />
              </Suspense>
            </ReviewChartBoundary>
          ) : (
            <p className="rounded border border-slate-600 p-3 text-sm">
              Keine belegte Basiswerthistorie für diesen Zeitraum verfügbar.
            </p>
          )}
        </>
      )}
      <ReviewExecutionTable context={context} />
      <details ref={prices} className="rounded border border-slate-700 p-3 text-sm">
        <summary className="cursor-pointer font-semibold">
          Gespeicherte Kurswerte und Quellen
        </summary>
        <p className="my-3 text-xs text-slate-400">
          Einzelbelege ohne angenommene Zwischenkurse. Kurszeit, Empfangszeit und Speicherdatum sind
          unterschiedliche Angaben. Ausführungen erhöhen nicht die Zahl der Marktkurspunkte.
        </p>
        <div
          role="region"
          aria-label="Optionsscheinkurswerte"
          tabIndex={0}
          className="overflow-x-auto"
        >
          <table className="w-full text-left text-xs">
            <caption className="mb-2 text-left font-semibold">
              Optionsschein · {pointCount} gespeicherte Marktkurspunkte
            </caption>
            <thead>
              <tr>
                {[
                  'Originalkurszeit',
                  'Preisart',
                  'Preis',
                  'Quelle und Notierung',
                  'Qualität bei Erfassung',
                  'Empfangszeit',
                ].map((heading) => (
                  <th key={heading} scope="col" className="p-2">
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {series.flatMap((item) =>
                item.points.map((point) => (
                  <tr
                    key={`${item.id}:${point.id}`}
                    id={`review-${context.trade_id}-price-${item.id}-${point.id}`}
                    tabIndex={-1}
                    className="border-t border-slate-700 align-top focus:outline focus:outline-2 focus:outline-sky-400"
                  >
                    <th scope="row" className="p-2 font-normal">
                      {historyTime(point.observed_at)}
                    </th>
                    <td className="p-2">{priceKindLabel[item.price_kind]}</td>
                    <td className="p-2">
                      {historyPrice(point.price)} {item.currency}
                    </td>
                    <td className="p-2">
                      {item.provider} · {item.venue_mic ?? 'Handelsplatz nicht belegt'}
                      <span className="block break-all">{item.warrant_listing_id}</span>
                    </td>
                    <td className="p-2">{priceHistoryLabel(point.status)}</td>
                    <td className="p-2">{historyTime(point.retrieved_at)}</td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
        {context.underlying_history && (
          <div
            role="region"
            aria-label="Basiswertkurswerte"
            tabIndex={0}
            className="mt-4 overflow-x-auto"
          >
            <table className="w-full text-left text-xs">
              <caption className="mb-2 text-left font-semibold">
                Basiswert · belegte Tagesschlusskurse
              </caption>
              <thead>
                <tr>
                  {['Handelstag', 'Tagesschlusskurs', 'Quelle', 'Empfangszeit'].map((heading) => (
                    <th key={heading} scope="col" className="p-2">
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {context.underlying_history.series.flatMap((item) =>
                  item.points.map((point) => (
                    <tr
                      key={`${item.identity.key}:${point.trading_date}`}
                      className="border-t border-slate-700 align-top"
                    >
                      <th scope="row" className="p-2 font-normal">
                        {priceChartDate(point.trading_date)}
                      </th>
                      <td className="p-2">
                        {point.value === null ? 'Nicht verfügbar' : historyPrice(point.value)}{' '}
                        {item.currency ?? 'Währung ungeklärt'}
                      </td>
                      <td className="p-2">
                        {point.provider} · {point.provider_symbol}
                      </td>
                      <td className="p-2">{historyTime(point.received_at)}</td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
        )}
      </details>
    </section>
  );
}
