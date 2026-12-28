import { Link, useSearchParams } from 'react-router-dom';
import { priceChartDate } from '../../../shared/price-chart-context';
import { tradeWorkspaceLink } from '../../../shared/trade-workspace-navigation';
import {
  executionTimeText,
  type RealizedGrossSource,
} from '../../performance/public/reviewSources';
import { purchaseTimingLabel } from '../../trade_plan/public/reviewSources';
import { executionCurrencyReason, executionCurrencyText } from '../../trade/public/reviewSources';
import {
  reviewDecimal,
  reviewExecutionLabels,
  reviewExecutionRowId,
} from '../services/reviewPresentation';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';

function dateText(source: RealizedGrossSource, zone: string): string {
  if (source.time_precision === 'DATE_ONLY') {
    return `${source.executed_on ? priceChartDate(source.executed_on) : 'Datum nicht dokumentiert'} · Uhrzeit nicht dokumentiert · ${source.execution_timezone ?? 'Zeitzone unbekannt'}`;
  }
  return executionTimeText(source, zone);
}

export function ReviewExecutionTable({ context }: { context: PostTradeReviewContextResponse }) {
  const [query] = useSearchParams();
  const labels = reviewExecutionLabels(context);
  const effective = context.executions.filter((source) => source.is_effective);
  const replaced = context.executions.filter((source) => !source.is_effective);
  const sourceHref = tradeWorkspaceLink(
    'sources',
    context.trade_id,
    query,
    '#trade-execution-sources',
  );
  return (
    <section aria-label="Tatsächliche Käufe und Verkäufe" className="min-w-0 space-y-3">
      <h4 className="font-semibold">Tatsächliche Käufe und Verkäufe</h4>
      <p className="text-sm text-slate-300">
        Jede wirksame Buchung des gesamten Trades. Buchungspreise sind tatsächlich erfasste
        Ausführungen und keine historischen Marktkurse.
      </p>
      <div
        role="region"
        aria-label="Buchungstabelle"
        tabIndex={0}
        className="overflow-x-auto rounded border border-slate-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
      >
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Tatsächliche Buchungen des gesamten Trades</caption>
          <thead className="bg-slate-800 text-slate-200">
            <tr>
              {[
                'Buchung',
                'Ausführungsdatum und bekannte Uhrzeit',
                'Stückzahl',
                'Preis je Stück',
                'Währung und Beleg',
                'Darstellung und Quelle',
              ].map((heading) => (
                <th scope="col" key={heading} className="p-3">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {effective.map((source) => {
              const booking = context.booking_days.find(
                (item) => item.event_id === source.execution_id,
              );
              const currency = source.currency_resolution?.currency_code;
              const reason = executionCurrencyReason(source.currency_resolution?.reason);
              return (
                <tr
                  id={reviewExecutionRowId(context.trade_id, source.execution_id)}
                  tabIndex={-1}
                  key={source.execution_id}
                  className="border-t border-slate-700 align-top focus:outline focus:outline-2 focus:outline-sky-400"
                >
                  <th scope="row" className="p-3 font-medium">
                    {labels[source.execution_id]}
                  </th>
                  <td className="min-w-48 p-3">
                    {dateText(source, context.chart_timezone)}
                    {source.side === 'BUY' && context.planning.original && (
                      <p className="mt-1 text-xs">
                        {purchaseTimingLabel(
                          context.planning.purchase_timings?.[source.execution_id],
                        )}
                      </p>
                    )}
                  </td>
                  <td className="whitespace-nowrap p-3">
                    {source.quantity.toLocaleString('de-DE')} Stück
                  </td>
                  <td className="whitespace-nowrap p-3">
                    {reviewDecimal(source.price_per_unit)} {currency ?? '· Währung ungeklärt'}
                  </td>
                  <td className="min-w-48 p-3">
                    {executionCurrencyText(source.currency_resolution)}
                    {reason && <p className="mt-1 text-xs text-amber-200">{reason}</p>}
                  </td>
                  <td className="min-w-40 p-3 text-xs">
                    <p>
                      {booking?.plottable
                        ? 'Für die Darstellung als Buchungsmarker qualifiziert'
                        : !currency
                          ? 'Kein Preisachsenmarker: Währung ungeklärt.'
                          : 'Kein Preisachsenmarker: Datum oder Kursbezug nicht ausreichend belegt.'}
                    </p>
                    <Link
                      className="mt-2 inline-block rounded text-sky-300 underline"
                      to={sourceHref}
                    >
                      Buchungsquellen dieses Trades öffnen
                    </Link>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {effective.length === 0 && <p>Keine eindeutig wirksamen Buchungen verfügbar.</p>}
      {replaced.length > 0 && (
        <details className="rounded border border-slate-700 p-3 text-sm">
          <summary className="cursor-pointer font-semibold">
            Ersetzte Buchungen ({replaced.length})
          </summary>
          <p className="mt-2 text-slate-300">
            Diese historischen Quellen werden nicht zusätzlich im Diagramm oder im tatsächlichen
            Ergebnis gezählt.
          </p>
          <ul className="mt-2 space-y-2">
            {replaced.map((source) => (
              <li key={source.execution_id} className="border-t border-slate-700 pt-2">
                <p>
                  {source.side === 'BUY' ? 'Kauf' : 'Verkauf'} ·{' '}
                  {source.quantity.toLocaleString('de-DE')} Stück ·{' '}
                  {reviewDecimal(source.price_per_unit)}{' '}
                  {source.currency_resolution?.currency_code ?? 'Währung ungeklärt'}
                </p>
                <p>{dateText(source, context.chart_timezone)}</p>
                <Link className="text-sky-300 underline" to={sourceHref}>
                  Buchungsquellen dieses Trades öffnen
                </Link>
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
