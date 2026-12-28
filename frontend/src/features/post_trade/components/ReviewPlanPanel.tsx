import { Link, useSearchParams } from 'react-router-dom';
import { tradePlanLink } from '../../../shared/trade-workspace-navigation';
import { planStatusLabel, type TradePlanSnapshot } from '../../trade_plan/public/reviewSources';
import { reviewDateTime, reviewDecimal } from '../services/reviewPresentation';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';

const missingPlanText: Record<PostTradeReviewContextResponse['planning']['status'], string> = {
  AVAILABLE: 'Die ursprüngliche Planversion ist nicht verfügbar.',
  EXTERNAL: 'Externer Trade ohne ursprünglichen Plan',
  MISSING_VERSION:
    'Die ursprünglich verwendete Planversion fehlt. Der aktuelle Plan wird nicht als Ersatz verwendet.',
  MISSING_PLAN:
    'Kein ursprünglicher Tradeplan belegt. Buchungen, Verlauf und Ergebnis bleiben nutzbar.',
  IDENTITY_MISMATCH:
    'Die Planbindung stimmt nicht mit diesem Trade überein. Kein aktueller Plan wird als ursprünglicher Plan eingesetzt.',
};

function PlanContent({ plan }: { plan: TradePlanSnapshot }) {
  const currency = plan.entry.currency;
  return (
    <div className="space-y-4 text-sm">
      <div>
        <h5 className="font-semibold text-slate-200">Begründung und These</h5>
        <p className="whitespace-pre-wrap text-slate-300">{plan.thesis}</p>
      </div>
      <dl className="grid gap-4 sm:grid-cols-2">
        <div>
          <dt className="font-semibold text-slate-200">Geplanter Einstieg</dt>
          <dd className="text-slate-300">
            {plan.entry.type === 'PRICE_RANGE'
              ? `${reviewDecimal(plan.entry.price_from)} bis ${reviewDecimal(plan.entry.price_to)} ${currency}`
              : plan.entry.type === 'TRIGGER'
                ? plan.entry.trigger
                : `${reviewDecimal(plan.entry.price)} ${currency}`}
            {plan.entry.reference_price !== null && (
              <p>
                Referenzpreis: {reviewDecimal(plan.entry.reference_price)} {currency}
              </p>
            )}
            {plan.entry.rationale && <p className="whitespace-pre-wrap">{plan.entry.rationale}</p>}
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-slate-200">Stop und Ungültigkeit</dt>
          <dd className="text-slate-300">
            {plan.invalidation.stop_price !== null
              ? `${reviewDecimal(plan.invalidation.stop_price)} ${plan.invalidation.price_binding?.currency ?? currency}`
              : 'Kein numerischer Stop dokumentiert'}
            {plan.invalidation.invalidation_rule && (
              <p className="whitespace-pre-wrap">{plan.invalidation.invalidation_rule}</p>
            )}
            {plan.invalidation.rationale && (
              <p className="whitespace-pre-wrap">{plan.invalidation.rationale}</p>
            )}
          </dd>
        </div>
      </dl>
      <div>
        <h5 className="font-semibold text-slate-200">Ziele und dokumentierte Zielregeln</h5>
        <ol className="mt-1 space-y-2">
          {plan.targets.map((target) => (
            <li key={target.sequence}>
              <p>
                Ziel {target.sequence}: {reviewDecimal(target.price)}{' '}
                {target.price_binding?.currency ?? currency}
              </p>
              <p className="whitespace-pre-wrap text-slate-300">
                {target.rationale ?? 'Keine Zielbegründung dokumentiert.'}
              </p>
            </li>
          ))}
        </ol>
      </div>
      <div>
        <h5 className="font-semibold text-slate-200">
          Dokumentierte Regeln für Teilverkäufe und Plannotizen
        </h5>
        <p className="whitespace-pre-wrap text-slate-300">
          {plan.risk_assumptions.notes ?? 'Keine gesonderten Plannotizen dokumentiert.'}
        </p>
        <p className="mt-1 text-xs text-slate-400">
          Originalnotizen und Zielbegründungen bleiben im Wortlaut erhalten. Eine strukturierte
          Teilverkaufsregel ist im Plan nicht gespeichert; aus den Zielen wird keine Stückzahl
          abgeleitet.
        </p>
      </div>
      <details className="rounded border border-slate-700 p-3">
        <summary className="cursor-pointer font-medium">
          Weitere ursprüngliche Risikoannahmen
        </summary>
        <p className="mt-2 whitespace-pre-wrap">{plan.risk_assumptions.thesis_risk}</p>
        <p className="mt-2 whitespace-pre-wrap">
          Maximale Verlustannahme:{' '}
          {plan.risk_assumptions.max_loss_assumption ?? 'Nicht dokumentiert'}
        </p>
      </details>
    </div>
  );
}

export function ReviewPlanPanel({ context }: { context: PostTradeReviewContextResponse }) {
  const [query] = useSearchParams();
  const { planning } = context;
  const plan = planning.original;
  return (
    <section
      aria-label="Ursprünglicher Tradeplan"
      className="min-w-0 space-y-4 rounded-lg border border-slate-700 bg-slate-900/40 p-4"
    >
      <h3 className="text-lg font-semibold text-white">Ursprünglicher Tradeplan</h3>
      {plan ? (
        <>
          <div className="space-y-1">
            <h4 className="font-semibold text-sky-200">
              {planning.purchase_timings &&
              !Object.values(planning.purchase_timings).every(
                (value) => value === 'VALID_AT_EXECUTION',
              )
                ? 'Gespeicherte Planversion'
                : 'Ursprüngliche Planversion'}{' '}
              V{plan.version}
            </h4>
            <p className="text-xs text-slate-400">
              Gespeichert am {reviewDateTime(plan.created_at, context.chart_timezone)} ·{' '}
              {planStatusLabel(plan.status)}
            </p>
            {planning.approved_at && (
              <p className="text-xs text-slate-400">
                Freigegeben am {reviewDateTime(planning.approved_at, context.chart_timezone)}
                {planning.superseded_at && (
                  <>
                    {' '}
                    · Abgelöst am {reviewDateTime(planning.superseded_at, context.chart_timezone)}
                  </>
                )}
              </p>
            )}
            <p className="text-sm text-slate-300">
              Die zeitliche Zuordnung steht bei jedem Kauf in der Buchungstabelle. Der Zeitpunkt der
              Kaufentscheidung ist nicht gesondert belegt.
            </p>
            <p className="text-sm text-slate-300">
              Kursbezug: Basiswert {context.underlying_name ?? 'mit gespeicherter Kennung'} ·{' '}
              {plan.entry.currency}. Der Plan bleibt an die beim Trade gespeicherte Version
              gebunden.
            </p>
          </div>
          <PlanContent plan={plan} />
          <Link
            className="inline-block rounded text-sm text-sky-300 underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
            to={tradePlanLink(plan.trade_plan_id, plan.id, context.trade_id, query)}
          >
            Genau diese Planversion öffnen
          </Link>
        </>
      ) : (
        <p className="rounded border border-slate-600 p-3 text-sm text-slate-300">
          {missingPlanText[planning.status]}
        </p>
      )}
      {planning.amendments.length > 0 && (
        <details className="space-y-3 rounded border border-slate-600 p-3">
          <summary className="cursor-pointer font-semibold">
            Spätere Planänderungen ({planning.amendments.length})
          </summary>
          <p className="mt-3 text-sm text-slate-300">
            Diese später gespeicherten Versionen ersetzen nicht den ursprünglichen Plan.
          </p>
          {planning.amendments.map((amendment) => (
            <article
              key={amendment.id}
              aria-label={`Spätere Planversion V${amendment.version}`}
              className="space-y-3 border-t border-slate-700 pt-3"
            >
              <h4 className="font-semibold">
                Planversion V{amendment.version} ·{' '}
                {reviewDateTime(amendment.created_at, context.chart_timezone)}
              </h4>
              <p className="text-sm text-slate-400">
                Status dieser Version: {planStatusLabel(amendment.status)}. Die Speicherung belegt
                keine tatsächliche Anwendung beim Trade.
              </p>
              <p className="whitespace-pre-wrap text-sm">
                Änderungsgrund: {amendment.change_reason ?? 'Nicht dokumentiert'}
              </p>
              <PlanContent plan={amendment} />
              <Link
                className="inline-block rounded text-sm text-sky-300 underline"
                to={tradePlanLink(amendment.trade_plan_id, amendment.id, context.trade_id, query)}
              >
                Planversion V{amendment.version} öffnen
              </Link>
            </article>
          ))}
        </details>
      )}
    </section>
  );
}
