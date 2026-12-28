import { useEffect } from 'react';
import { Link } from 'react-router-dom';

import { ActionCard, DeliveryHistory, SupplyNotices } from '../components/WorkspaceNotices';
import { useEvidenceExpiry } from '../hooks/useEvidenceExpiry';
import { useWorkspaceActions } from '../hooks/useWorkspaceActions';
import { workspaceNotices } from '../services/workspaceNotices';
import type { OperationalPriority } from '../types';

const sections: { priority: OperationalPriority; title: string; description: string }[] = [
  {
    priority: 'ACTION',
    title: 'Jetzt prüfen',
    description:
      'Offene Entscheidungen und bestätigte Hinweise. Pro Position steht der wichtigste Schritt zuerst.',
  },
  {
    priority: 'REVIEW',
    title: 'Nachbereiten',
    description: 'Abgeschlossene Trades mit offenem Nachbereitungsbedarf.',
  },
  {
    priority: 'BLOCKED',
    title: 'Voraussetzungen klären',
    description: 'Hier ist vor dem nächsten Schritt noch eine Voraussetzung offen.',
  },
];

export function TodayPage() {
  const { response, loading, error, reload } = useWorkspaceActions();
  useEffect(() => {
    // On return from another app or tab, re-read saved facts without polling providers.
    const onReturn = () => {
      if (!loading && document.visibilityState === 'visible') void reload();
    };
    document.addEventListener('visibilitychange', onReturn);
    return () => document.removeEventListener('visibilitychange', onReturn);
  }, [loading, reload]);
  const actions = useEvidenceExpiry(response?.actions ?? []);
  const { items, supply, deliveryHistory } = workspaceNotices(actions);
  const groups = sections
    .map((section) => ({
      ...section,
      items: items.filter(({ steps }) => {
        const { action } = steps[0];
        const priority = action.action_type === 'TRADE_PLAN_REVIEW' ? 'ACTION' : action.priority;
        return priority === section.priority;
      }),
    }))
    .filter(({ items }) => items.length > 0);
  const groupColumns =
    groups.length === 3 ? 'xl:grid-cols-3' : groups.length === 2 ? 'xl:grid-cols-2' : '';
  return (
    <section className="w-full min-w-0 space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold text-white">Aktuelles</h1>
          <p className="mt-2 max-w-3xl text-sm text-slate-400">
            Was erfordert jetzt deine Aufmerksamkeit? Hinweise aus deinen Positionen und laufenden
            Arbeitswegen.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void reload()}
          disabled={loading}
          className="rounded-lg border border-slate-700 px-3 py-2 text-sm disabled:opacity-50"
        >
          {loading ? 'Aktualisiere …' : 'Aktualisieren'}
        </button>
      </header>
      <nav aria-label="Häufige Aufgaben" className="flex flex-wrap gap-3 text-sm">
        <Link to="/workspace" className="rounded-lg bg-sky-950 px-4 py-2 text-sky-100">
          Depot öffnen
        </Link>
        <Link to="/executions" className="rounded-lg border border-slate-700 px-4 py-2">
          Ausführung erfassen
        </Link>
        <Link to="/trade-plans" className="rounded-lg border border-slate-700 px-4 py-2">
          Tradeplan anlegen
        </Link>
      </nav>
      {loading && (
        <p role="status" className="text-sm text-slate-400">
          Aktuelle Hinweise werden geladen …
        </p>
      )}
      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-800 bg-rose-950/30 p-4 text-sm text-rose-200"
        >
          <p>{error}</p>
          {response && (
            <p>Der letzte geladene Stand bleibt sichtbar. Die aktuelle Lage ist ungeprüft.</p>
          )}
          <button type="button" onClick={() => void reload()} className="mt-2 underline">
            Erneut versuchen
          </button>
        </div>
      )}
      {!loading && !error && items.length === 0 && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-6">
          <h2 className="text-xl font-semibold">
            {supply.length ? 'Aktuell keine persönliche Aufgabe' : 'Aktuell keine offenen Hinweise'}
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            {supply.length
              ? 'Einzelne Prüfungen können dennoch ausstehen.'
              : 'Eine leere Hinweisliste bestätigt keine vollständige Überwachung.'}{' '}
            Den Überwachungszustand jeder Position findest du im Depot.
          </p>
        </section>
      )}
      {groups.length > 0 && (
        <div className={`grid items-start gap-6 ${groupColumns}`}>
          {groups.map(({ priority, title, description, items }) => (
            <section key={priority} aria-labelledby={`today-${priority}`} className="min-w-0">
              <h2 id={`today-${priority}`} className="text-xl font-semibold text-white">
                {title} <span className="text-slate-500">· {items.length}</span>
              </h2>
              <p className="mt-1 text-sm text-slate-400">{description}</p>
              <ul className={`mt-3 grid gap-3 ${groups.length === 1 ? 'xl:grid-cols-2' : ''}`}>
                {items.map((task) => (
                  <ActionCard key={task.key} task={task} />
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
      {supply.length > 0 ? (
        <SupplyNotices groups={supply} />
      ) : (
        <Link to="/data-sources" className="inline-block text-sm text-sky-300 underline">
          Datenquellen &amp; Diagnose
        </Link>
      )}
      {deliveryHistory.length > 0 && <DeliveryHistory actions={deliveryHistory} />}
      {response && (
        <p className="text-xs text-slate-500">
          Stand der Hinweise: {new Date(response.generated_at).toLocaleString('de-DE')}
        </p>
      )}
    </section>
  );
}
