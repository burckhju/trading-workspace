import type { OperationalAction, RuleSummary } from '../types';
import { hasRuleEvidence, missingBid } from './ruleEvidence';
import { workspaceActionTarget } from './workspaceActionTarget';

const supplyLabels = {
  BID: 'Stop/Ziel kann derzeit nicht geprüft werden – bestätigter Geldkurs fehlt.',
  UNCHECKED: 'Für mindestens eine Stop- oder Zielregel fehlt eine bestätigte Prüfung.',
  DEADLINE_DATA: 'Für die Terminüberwachung fehlen Produkt- oder Kalenderbelege.',
  ENTRY_DATA: 'Der Einstandsvergleich ist nicht prüfbar.',
  POSITION_DATA: 'Daten für die Positionsprüfung fehlen.',
  UNDERLYING_DATA: 'Tagesdaten des Basiswerts fehlen oder sind nicht aktuell.',
  VALUATION_CURRENCY:
    'Unterschiedliche Währungen verhindern die Berechnung von Gewinn und Verlust.',
  PRODUCT_DATA: 'Eine aktuelle Produktbewertung fehlt.',
  DELIVERY: 'Benachrichtigung fehlgeschlagen. Prüfe die Hinweise direkt im Depot.',
  INDICATIVE: 'Bewertung nur indikativ. Der Kurs bestätigt keine Regelprüfung.',
  LAST_AVAILABLE: 'Letzter verfügbarer Bewertungskurs. Aktualität nicht bestätigt.',
  INDICATIVE_ENTRY_LOSS: 'Preisindikation unter Einstand. Kein bestätigtes Handelssignal.',
};
type SupplyKind = keyof typeof supplyLabels;
const order = [
  'stop',
  'target',
  'openAlert',
  'deadline',
  'review',
  'confirmation',
  'workflow',
] as const;
type Urgency = (typeof order)[number];

interface Step {
  action: OperationalAction;
  title: string;
  detail: string;
  next: string;
  target: string;
  urgency: Urgency;
}

export interface Task {
  key: string;
  steps: Step[];
}

type ByTrade = Map<string, Set<OperationalAction>>;

function ruleLabel(rules: RuleSummary[]) {
  const hasStop = rules.some((rule) => rule.kind === 'STOP');
  const hasTarget = rules.some((rule) => rule.kind === 'TARGET');
  return hasStop && hasTarget ? 'Stop und Ziel' : hasStop ? 'Stop' : 'Ziel';
}

/** Rebuild from each confirmed read. Only owner-provided trade IDs bind separate resources. */
export function workspaceNotices(actions: OperationalAction[]) {
  const tasks = new Map<string, Task>();
  const supply = new Map<SupplyKind, ByTrade>();
  const deliveryHistory: OperationalAction[] = [];
  for (const action of actions) {
    const { trade_id, rule_checks = [] } = action;
    function task(
      urgency: Urgency,
      title = action.title,
      detail = action.detail,
      next = action.next_action,
      target = workspaceActionTarget(action),
    ) {
      const key = trade_id ? 'trade:' + trade_id : action.id;
      const item = tasks.get(key) ?? { key, steps: [] as Step[] };
      item.steps.push({ action, urgency, title, detail, next, target });
      tasks.set(key, item);
    }
    function data(kind: SupplyKind) {
      const trades = supply.get(kind) ?? new Map<string, Set<OperationalAction>>();
      const key = trade_id ?? action.id;
      const facts = trades.get(key) ?? new Set<OperationalAction>();
      facts.add(action);
      trades.set(key, facts);
      supply.set(kind, trades);
    }

    // Preserve independent workflows and untyped older responses. Never join by ISIN or URL.
    if (action.action_type === 'CANDIDATE_READINESS') {
      task(
        'workflow',
        action.title,
        'Für die Bewertung fehlt eine Voraussetzung. Den Grund findest du in den Details.',
        'Kandidaten öffnen',
      );
      continue;
    }
    if (
      !trade_id ||
      ![
        'OPEN_POSITION_MANAGEMENT',
        'POSITION_DATA_HEALTH',
        'POSITION_ALERT',
        'NOTIFICATION_DELIVERY_FAILURE',
      ].includes(action.action_type)
    ) {
      task('workflow');
      continue;
    }
    if (action.action_type === 'NOTIFICATION_DELIVERY_FAILURE') {
      if (action.issues?.some(({ kind }) => kind === 'DELIVERY_HISTORY')) {
        deliveryHistory.push(action);
      } else {
        data('DELIVERY');
      }
      continue;
    }
    if (action.action_type === 'POSITION_ALERT') {
      switch (action.alert_type) {
        case 'STOP_REACHED':
        case 'TARGET_REACHED':
          task(
            'openAlert',
            action.alert_type === 'STOP_REACHED' ? 'Offener Stop-Hinweis' : 'Offener Zielhinweis',
            'Prüfe den gemeldeten Kurs und den aktuellen Stand. Die Meldung kann älter sein.',
            'Überwachung öffnen',
          );
          break;
        case 'INDICATIVE_ENTRY_LOSS':
          data('INDICATIVE_ENTRY_LOSS');
          break;
        case 'POSITION_DATA_UNAVAILABLE':
          if (!action.issues?.length) data('POSITION_DATA');
          break;
        case 'PRODUCT_DEADLINE_REVIEW':
          task(
            'deadline',
            'Produkttermin prüfen',
            'Gleiche Termine und Handelszeiten mit der Bank ab. Ein Prüftag ist keine allgemeine Verkaufsfrist.',
            'Terminhinweis öffnen',
          );
          break;
        default:
          task(
            'review',
            action.title,
            'Prüfe den Hinweis und die zugrunde liegenden Daten.',
            'Überwachung öffnen',
          );
      }
    }

    for (const issue of action.issues ?? []) {
      if (issue.kind === 'PURCHASE_CURRENCY' && issue.reason !== 'COST_BASIS_CURRENCY_UNKNOWN') {
        data('VALUATION_CURRENCY');
      } else if (issue.kind === 'PURCHASE_CURRENCY') {
        task(
          'confirmation',
          'Kaufwährung prüfen',
          'Vergleiche die wirksamen Käufe mit den Belegen. Der Gewinn oder Verlust ist nicht berechenbar.',
          'Buchungen öffnen',
          action.target.split('#')[0] + '#execution-dates',
        );
      } else {
        data(
          Object.hasOwn(supplyLabels, issue.kind) ? (issue.kind as SupplyKind) : 'POSITION_DATA',
        );
      }
    }

    const tradePath = action.target.split('#')[0];
    const unconfirmed = rule_checks.filter((rule) => rule.status === 'UNCONFIRMED');
    if (unconfirmed.length) {
      task(
        'confirmation',
        'Kursbezug für ' + ruleLabel(unconfirmed) + ' bestätigen',
        'Prüfe Instrument und Währung der bestehenden Regel. Ohne Bestätigung bleibt die Prüfung aus.',
        'Regeln öffnen',
        tradePath + '#trade-management-state',
      );
    }
    const referenceOnly =
      action.issues?.some(({ kind }) =>
        ['INDICATIVE', 'LAST_AVAILABLE', 'PRODUCT_DATA'].includes(kind),
      ) ?? false;
    for (const rule of rule_checks) {
      if (rule.status === 'UNCONFIRMED') continue;
      if (!hasRuleEvidence(rule, referenceOnly)) {
        data(missingBid(rule) ? 'BID' : 'UNCHECKED');
      } else if (rule.status === 'TRIGGERED') {
        task(
          rule.kind === 'STOP' ? 'stop' : 'target',
          ruleLabel([rule]) + ' bei der letzten Prüfung erreicht',
          'Prüfe den aktuellen Kurs in deiner Bank-App.',
          'Überwachung öffnen',
          tradePath + '#trade-risk',
        );
      }
    }
  }

  const items = [...tasks.values()];
  const compare = (a: Step, b: Step) => order.indexOf(a.urgency) - order.indexOf(b.urgency);
  for (const { steps } of items) steps.sort(compare);
  items.sort((a, b) => compare(a.steps[0], b.steps[0]));
  return {
    items,
    deliveryHistory,
    supply: (Object.keys(supplyLabels) as SupplyKind[]).flatMap((kind) => {
      const trades = supply.get(kind);
      return trades
        ? [
            {
              kind,
              title: supplyLabels[kind],
              trades,
              warning: ['BID', 'UNCHECKED', 'DELIVERY'].includes(kind),
            },
          ]
        : [];
    }),
  };
}
