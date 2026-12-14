import { Link, useSearchParams } from 'react-router-dom';
import { tradeWorkspaceLink } from '../../../shared/trade-workspace-navigation';
import {
  closedTradeGroupText,
  closedTradeReasonText,
  moneyText,
} from '../../performance/public/reviewSources';
import { reviewDateTime, reviewDecimal, reviewGapLabel } from '../services/reviewPresentation';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';
import { ReviewPlanPanel } from './ReviewPlanPanel';
import { ReviewPriceCharts } from './ReviewPriceCharts';

const managementLabels: Record<string, string> = {
  STOP_CHANGED: 'Stop geändert',
  TARGET_CHANGED: 'Ziel geändert',
  THESIS_UPDATED: 'These angepasst',
  MANAGEMENT_NOTE: 'Managementnotiz',
};

function ManagementChanges({ context }: { context: PostTradeReviewContextResponse }) {
  if (context.management_events.length === 0) return null;
  return (
    <details className="space-y-3 rounded-lg border border-slate-700 p-4 text-sm">
      <summary className="cursor-pointer font-semibold">
        Spätere Managementänderungen ({context.management_events.length})
      </summary>
      <p className="mt-3 text-slate-300">
        Gespeicherte Änderungen mit ihrem eigenen Wirksamkeitsdatum. Sie überschreiben nicht die
        ursprüngliche Planversion.
      </p>
      <ol className="space-y-3">
        {context.management_events.map((event) => (
          <li key={event.id} className="rounded border border-slate-700 p-3">
            <p className="font-medium">
              {managementLabels[event.event_type] ?? 'Dokumentierte Änderung'} ·{' '}
              {reviewDateTime(event.effective_at, context.chart_timezone)}
            </p>
            {event.numeric_value !== null && (
              <p className="mt-1">
                {reviewDecimal(event.numeric_value)}{' '}
                {event.price_binding?.currency ?? '· Währung nicht belegt'} · Kursbezug:{' '}
                {event.price_binding
                  ? event.price_binding.basis === 'WARRANT'
                    ? 'Optionsschein'
                    : 'Basiswert'
                  : 'nicht belegt; keine Darstellung auf einer Preisachse'}
              </p>
            )}
            {event.text_value && (
              <p className="mt-1 whitespace-pre-wrap text-slate-300">{event.text_value}</p>
            )}
            <p className="mt-2 text-xs text-slate-400">
              Erfasst am {reviewDateTime(event.recorded_at, context.chart_timezone)}
            </p>
            {event.supersedes_event_id && (
              <p className="mt-1 break-all text-xs text-slate-400">
                Korrektur des früheren Belegs {event.supersedes_event_id}
              </p>
            )}
          </li>
        ))}
      </ol>
    </details>
  );
}

function ActualResult({ context }: { context: PostTradeReviewContextResponse }) {
  const [query] = useSearchParams();
  const { result } = context;
  return (
    <section
      aria-label="Tatsächliches Ergebnis"
      className="min-w-0 space-y-4 rounded-lg border border-slate-700 bg-slate-900/40 p-4"
    >
      <h3 className="text-lg font-semibold text-white">Tatsächliches Ergebnis</h3>
      <p className="text-sm text-slate-300">
        Der gesamte voll abgeschlossene Trade: alle wirksamen Käufe und Verkäufe, einschließlich
        Teilverkäufen aus früheren Kalenderjahren. Berechnet mit derselben Ergebnislogik wie „Trades
        mit Vollabschluss im Zeitraum“.
      </p>
      <dl className="grid gap-3 sm:grid-cols-3 xl:grid-cols-1">
        {[
          ['Einstandskosten', result.total_buy_costs_display],
          ['Verkaufserlöse', result.total_sale_proceeds_display],
          ['Realisierter Brutto-Gewinn oder -Verlust', result.realized_gross_pnl_display],
        ].map(([label, amount]) => (
          <div key={label} className="rounded-lg border border-slate-600 bg-slate-950/60 p-4">
            <dt className="text-sm text-slate-300">{label}</dt>
            <dd className="mt-2 break-words text-xl font-semibold text-white">
              {moneyText(amount, result.currency_code)}
            </dd>
          </div>
        ))}
      </dl>
      {result.status !== 'QUALIFIED' && (
        <div className="space-y-2 rounded border border-amber-800 p-3 text-sm text-amber-200">
          <p>{closedTradeGroupText[result.status]}</p>
          {result.reasons.map((reason) => (
            <p key={reason}>{closedTradeReasonText(reason)}</p>
          ))}
        </div>
      )}
      <p className="text-sm text-slate-300">
        Brutto vor Gebühren, Kommissionen und Steuern. Keine Währungsumrechnung.
      </p>
      <p className="rounded border border-slate-700 p-3 text-sm text-slate-300">
        Ergebnis nach Gebühren nicht verfügbar: Gebühren und weitere dafür nötige Eingänge sind
        nicht vollständig belegt.
      </p>
      <details className="rounded border border-slate-700 p-3 text-xs text-slate-300">
        <summary className="cursor-pointer font-semibold">
          Ergebnisgrundlage und Quellenstand
        </summary>
        <p className="mt-3">Berechnungsvertrag: {result.definition_version}</p>
        <p className="mt-2 break-all">Quellenstand: {result.basis.id}</p>
        <p className="mt-2">
          Quellen gelesen von {reviewDateTime(result.basis.read_started_at, context.chart_timezone)}{' '}
          bis {reviewDateTime(result.basis.read_completed_at, context.chart_timezone)}.
        </p>
        <p className="mt-2">
          Berechnet am {reviewDateTime(result.basis.calculated_at, context.chart_timezone)}. Dies
          sind die aktuell wirksamen gespeicherten Fakten; kein nachträglich rekonstruierter
          damaliger Wissensstand.
        </p>
        <dl className="mt-3 space-y-1">
          <div>
            <dt className="inline">Ungerundete Einstandskosten: </dt>
            <dd className="inline">{moneyText(result.total_buy_costs, result.currency_code)}</dd>
          </div>
          <div>
            <dt className="inline">Ungerundete Verkaufserlöse: </dt>
            <dd className="inline">
              {moneyText(result.total_sale_proceeds, result.currency_code)}
            </dd>
          </div>
          <div>
            <dt className="inline">Ungerundetes Bruttoergebnis: </dt>
            <dd className="inline">{moneyText(result.realized_gross_pnl, result.currency_code)}</dd>
          </div>
        </dl>
        <Link
          className="mt-3 inline-block rounded text-sky-300 underline"
          to={tradeWorkspaceLink('sources', context.trade_id, query, '#trade-execution-sources')}
        >
          Gespeicherte Quellen dieses Trades öffnen
        </Link>
      </details>
    </section>
  );
}

export function PostTradeReviewContext({ context }: { context: PostTradeReviewContextResponse }) {
  return (
    <section aria-label="Plan, Verlauf und Ergebnis" className="min-w-0 space-y-5">
      <div className="space-y-2">
        <h2 className="text-xl font-semibold text-white">
          Was war geplant? Was ist tatsächlich passiert?
        </h2>
        <p className="text-sm text-slate-300">
          {context.product_name ?? 'Optionsschein mit gespeicherter Produktkennung'} ·{' '}
          {context.origin === 'EXTERNAL'
            ? 'Externer Trade'
            : context.origin === 'WORKSPACE_PLAN'
              ? 'Trade aus einem gebundenen Tradeplan'
              : 'Trade aus dem Arbeitsbereich'}
        </p>
        <p className="text-sm text-slate-400">
          Plan und dokumentierte Entscheidung zuerst betrachten. Die spätere Kursentwicklung
          unterstützt die Reflexion und bleibt vom tatsächlichen Ergebnis und Ihrer Bewertung
          getrennt.
        </p>
      </div>
      <div className="grid min-w-0 items-start gap-5 xl:grid-cols-2">
        <ReviewPlanPanel context={context} />
        <ActualResult context={context} />
      </div>
      <ReviewPriceCharts context={context} />
      <ManagementChanges context={context} />
      {context.gaps.length > 0 && (
        <details className="rounded border border-slate-700 p-4 text-sm">
          <summary className="cursor-pointer font-semibold">
            Datenlücken und Grenzen der gespeicherten Grundlage
          </summary>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-slate-300">
            {context.gaps.map((gap) => (
              <li key={gap}>{reviewGapLabel(gap)}</li>
            ))}
          </ul>
        </details>
      )}
      <p className="text-xs text-slate-400">
        Kontext gelesen am {reviewDateTime(context.read_at, context.chart_timezone)}. Entwürfe,
        abgeschlossene Bewertungen und ihre Quellenbindungen werden durch diese lesende Übersicht
        nicht verändert.
      </p>
    </section>
  );
}
