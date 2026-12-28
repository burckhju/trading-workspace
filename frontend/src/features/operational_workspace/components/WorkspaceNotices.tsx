import { Link } from 'react-router-dom';

import { workspaceActionTarget } from '../services/workspaceActionTarget';
import type { Task, workspaceNotices } from '../services/workspaceNotices';
import type { OperationalAction } from '../types';

const labels: Record<string, string> = {
  POSITION_ALERT: 'Positionshinweis',
  POSITION_DATA_HEALTH: 'Datenqualität',
  NOTIFICATION_DELIVERY_FAILURE: 'Benachrichtigung',
  INITIAL_PURCHASE: 'Kauferfassung',
  OPEN_POSITION_MANAGEMENT: 'Offene Position',
  POST_TRADE_OBSERVATION: 'Nachbeobachtung',
  EXIT_REVIEW: 'Exit Review',
};

function Product({ action }: { action: OperationalAction }) {
  const name = action.product_name?.replace(/\s+/g, ' ').trim();
  if (!name && !action.product_id && !Object.hasOwn(labels, action.action_type)) return null;
  return (
    <>
      <p className="font-medium text-slate-200">{name || 'Optionsschein: Name nicht verfügbar'}</p>
      <p className="text-xs text-slate-400">
        WKN: {action.product_wkn || '—'} · ISIN: {action.product_isin || '—'}
      </p>
    </>
  );
}

function Evidence({ action }: { action: OperationalAction }) {
  return (
    <div className="mt-2 border-l border-slate-700 pl-3 text-xs leading-5 text-slate-400">
      <p>
        {action.title} · {action.detail}
      </p>
      <p>
        {action.source_feature} · {action.resource_type} · {action.resource_id}
        {action.trade_id && action.resource_type !== 'trade' && ' · Trade ' + action.trade_id}
      </p>
      {action.action_type === 'CANDIDATE_READINESS' && <p>{action.next_action}</p>}
      <p>
        Zeitpunkt:{' '}
        {action.occurred_at
          ? new Date(action.occurred_at).toLocaleString('de-DE')
          : 'Nicht verfügbar'}
      </p>
      {action.issues?.map(({ kind, reason }) => (
        <p key={kind}>
          {kind} · {reason || 'Grund unbekannt'}
        </p>
      ))}
      {action.rule_checks?.map((rule, index) => (
        <p key={index}>
          {rule.kind === 'STOP' ? 'Stop' : 'Ziel'} · {rule.threshold} {rule.currency} ·{' '}
          {rule.basis ?? 'Bezug offen'} · {rule.status} · {rule.reason}
          {rule.source && ' · Quelle ' + rule.source}
          {rule.observed_at && ' · Kurszeit ' + new Date(rule.observed_at).toLocaleString('de-DE')}
          {rule.checked_at && ' · ' + new Date(rule.checked_at).toLocaleString('de-DE')}
        </p>
      ))}
    </div>
  );
}

export function DeliveryHistory({ actions }: { actions: OperationalAction[] }) {
  return (
    <details className="text-sm text-slate-400">
      <summary className="cursor-pointer">Frühere Zustellfehler · {actions.length}</summary>
      <p>Der zugehörige Hinweis oder die Position ist inzwischen abgeschlossen.</p>
      <ul className="mt-2 space-y-3">
        {actions.map((action) => (
          <li key={action.id}>
            <Product action={action} />
            <Evidence action={action} />
          </li>
        ))}
      </ul>
    </details>
  );
}

export function ActionCard({ task }: { task: Task }) {
  const { action, urgency, title, detail, next, target } = task.steps[0];
  const facts = new Set(task.steps.map((step) => step.action));
  const otherSteps = new Map(
    task.steps.filter((step) => step.target !== target).map((step) => [step.target, step.title]),
  );
  const accent =
    urgency === 'stop'
      ? 'border-rose-600 text-rose-200'
      : urgency !== 'workflow'
        ? 'border-amber-700 text-amber-200'
        : 'border-slate-700 text-white';
  return (
    <li
      className={`min-w-0 rounded-xl border bg-slate-900/50 p-4 [overflow-wrap:anywhere] ${accent}`}
    >
      <p className="text-xs font-medium text-slate-400">
        {labels[action.action_type] ?? 'Aufgabe'}
        {action.state === 'BLOCKED' && ' · Voraussetzung offen'}
      </p>
      <h3 className="my-1 text-lg font-semibold">{title}</h3>
      <Product action={action} />
      <p className="mt-2 text-sm leading-6 text-slate-300">{detail}</p>
      <Link
        to={target}
        aria-label={next + ': ' + title}
        className="mt-3 inline-block rounded-lg bg-slate-100 px-3 py-2 text-sm font-medium text-slate-950 hover:bg-white focus-visible:outline-2 focus-visible:outline-sky-400"
      >
        {next}
      </Link>
      <details className="mt-3 text-sm text-slate-400">
        <summary className="cursor-pointer">
          Details{facts.size > 1 && ' · ' + facts.size + ' Meldungen'}
          {otherSteps.size > 0 && ' · weitere Schritte'}
        </summary>
        {[...otherSteps].map(([to, label]) => (
          <Link key={to} to={to} className="mt-2 block text-sky-300 underline">
            {label}
          </Link>
        ))}
        {[...facts].map((fact) => (
          <Evidence key={fact.id} action={fact} />
        ))}
      </details>
    </li>
  );
}

export function SupplyNotices({
  groups,
}: {
  groups: ReturnType<typeof workspaceNotices>['supply'];
}) {
  return (
    <section aria-labelledby="today-supply" className="min-w-0 space-y-3">
      <h2 id="today-supply" className="text-xl font-semibold text-white">
        Datenversorgung und Hinweise
      </h2>
      <p className="text-sm text-slate-400">
        Hier siehst du, welche Daten fehlen und welche Bewertungen nur als Orientierung dienen. Den
        Abrufstatus findest du unter{' '}
        <Link to="/data-sources" className="text-sky-300 underline">
          Datenquellen &amp; Diagnose
        </Link>
        .
      </p>
      <div className="divide-y divide-slate-800 rounded-xl border border-slate-800 bg-slate-900/50 [overflow-wrap:anywhere]">
        {groups.map(({ kind, title, trades, warning }) => (
          <details key={kind} className="p-3 text-sm">
            <summary className="cursor-pointer">
              <span className={warning ? 'text-amber-200' : 'text-sky-200'}>{title}</span>{' '}
              <span className="text-slate-300">
                · {trades.size} {trades.size === 1 ? 'Position' : 'Positionen'}
              </span>
            </summary>
            <ul className="mt-3 grid gap-2 lg:grid-cols-2">
              {[...trades].map(([tradeId, facts]) => {
                const [first] = facts;
                return (
                  <li key={tradeId} className="min-w-0 rounded-lg bg-slate-950/60 p-3">
                    <Product action={first} />
                    <Link
                      to={workspaceActionTarget(first)}
                      className="my-2 inline-block text-sky-300 underline"
                    >
                      Position öffnen
                    </Link>
                    {[...facts].map((fact) => (
                      <Evidence key={fact.id} action={fact} />
                    ))}
                  </li>
                );
              })}
            </ul>
          </details>
        ))}
      </div>
    </section>
  );
}
