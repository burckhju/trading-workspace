import type { PostTradeReviewContextResponse } from '../types/reviewContext';

export function reviewDateTime(value: string, timeZone: string): string {
  return (
    new Intl.DateTimeFormat('de-DE', {
      timeZone,
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(new Date(value)) + ` · ${timeZone}`
  );
}

export function reviewDecimal(value: string | null): string {
  return value === null ? 'Nicht dokumentiert' : value.replace('.', ',');
}

export function reviewExecutionRowId(tradeId: string, executionId: string): string {
  return `review-${tradeId}-execution-${executionId}`;
}

/** Display names only; order and closing execution come from the owner response. */
export function reviewExecutionLabels(
  context: PostTradeReviewContextResponse,
): Record<string, string> {
  const firstBuy = context.executions.find((entry) => entry.is_effective && entry.side === 'BUY');
  return Object.fromEntries(
    context.executions.map((entry) => [
      entry.execution_id,
      entry.side === 'BUY'
        ? entry.execution_id === firstBuy?.execution_id
          ? 'Kauf'
          : 'Nachkauf'
        : entry.execution_id === context.result.closing_execution_id
          ? 'Vollausstieg'
          : 'Teilverkauf',
    ]),
  );
}

const gapLabels: Record<string, string> = {
  FEES_NOT_RECORDED:
    'Gebühren sind nicht vollständig gespeichert. Ein Ergebnis nach Gebühren ist nicht verfügbar.',
  NO_OBSERVATION:
    'Es wurde noch keine Nachbeobachtung gestartet. Vorhandene Buchungen und Planbelege bleiben sichtbar.',
  OBSERVATION_NOT_STARTED: 'Es wurde noch keine Nachbeobachtung gestartet.',
  NO_WARRANT_HISTORY:
    'Historische Optionsscheinkurse fehlen. Tatsächliche Buchungsmarker bleiben sichtbar; daraus wird keine Kurslinie erzeugt.',
  WARRANT_HISTORY_MISSING:
    'Historische Optionsscheinkurse fehlen. Die Buchungen bleiben als einzelne Marker sichtbar.',
  WARRANT_HISTORY_TRUNCATED:
    'Die gespeicherte Optionsscheinhistorie ist begrenzt; ältere Kurspunkte können fehlen.',
  WARRANT_HISTORY_UNAVAILABLE:
    'Die Optionsscheinhistorie konnte nicht gelesen werden. Die Ausführungsbelege bleiben sichtbar.',
  UNDERLYING_HISTORY_UNAVAILABLE: 'Die gespeicherte Basiswerthistorie konnte nicht gelesen werden.',
  UNDERLYING_HISTORY_MISSING: 'Für den Basiswert sind im Zeitraum keine historischen Kurse belegt.',
  NO_UNDERLYING_HISTORY: 'Für den Basiswert sind im Zeitraum keine historischen Kurse belegt.',
  UNDERLYING_LISTING_MISSING: 'Die historische Basiswertnotierung ist nicht belegt.',
  NO_HISTORICAL_LISTING: 'Die historische Basiswertnotierung ist nicht belegt.',
  HISTORICAL_LISTING_MISSING: 'Die historische Basiswertnotierung ist nicht belegt.',
  ORIGINAL_PLAN_MISSING: 'Die ursprünglich verwendete Planversion ist nicht belegt.',
  MISSING_VERSION: 'Die ursprünglich verwendete Planversion fehlt.',
  CURRENCY_UNKNOWN:
    'Die Ausführungswährung ist nicht vollständig belegt; es erfolgt keine Umrechnung.',
  CURRENCY_MIXED: 'Die Buchungen haben unterschiedliche Währungen; es erfolgt keine Umrechnung.',
  CURRENCY_CONFLICT: 'Die Währungsbelege widersprechen sich.',
  EXECUTION_TIME_UNKNOWN:
    'Mindestens eine Buchung hat keinen ausreichend belegten Ausführungszeitpunkt.',
  FULL_EXIT_UNKNOWN: 'Der tatsächliche Vollausstieg ist nicht ausreichend belegt.',
  HISTORY_INVALID: 'Die wirksame Ausführungshistorie ist nicht eindeutig auswertbar.',
  EXECUTION_CURRENCY_UNRESOLVED:
    'Mindestens eine Buchungswährung ist nicht eindeutig belegt. Ihre Buchung bleibt in der Tabelle sichtbar; ein Marker auf einer Preisachse mit anderer Währung ist nicht zulässig.',
  TRADE_RANGE_UNRESOLVED:
    'Erster Kauf oder tatsächlicher Vollausstieg sind zeitlich nicht ausreichend belegt. Ein gemeinsames vollständiges Diagrammfenster ist deshalb nicht bestimmbar.',
  OBSERVATION_INCOMPLETE:
    'Die vorhandene Nachbeobachtung ist noch unvollständig. Es werden ausschließlich die tatsächlich gespeicherten Beobachtungstage gezeigt.',
  UNDERLYING_LISTING_UNRESOLVED:
    'Die gespeicherte historische Basiswertnotierung lässt sich nicht eindeutig auflösen. Eine aktuelle Notierung wird nicht still als Ersatz eingesetzt.',
  UNDERLYING_LISTING_MISMATCH:
    'Die gespeicherte historische Notierung gehört nicht zum Basiswert dieses Trades. Die Kursreihen werden deshalb nicht vermischt.',
  MANAGEMENT_PRICE_BASIS_UNKNOWN:
    'Für eine spätere Stop- oder Zieländerung ist der Kursbezug nicht belegt. Sie bleibt als datierter Originalbeleg sichtbar und wird auf keiner Preisachse eingezeichnet.',
  PLAN_CURRENCY_UNKNOWN:
    'Die Währung der gespeicherten Planpreise ist nicht eindeutig belegt. Die Originalangaben bleiben sichtbar; daraus werden keine Preisachsenlinien erzeugt.',
  PLAN_TIME_UNRESOLVED:
    'Ob diese Planversion beim ersten Kauf bereits freigegeben und noch gültig war, ist nicht belegt. Ihre Preisgrenzen werden im Diagramm ausgelassen.',
  PLAN_RECORDED_AFTER_ENTRY:
    'Die gebundene Planversion wurde erst nach dem ersten Kauf gespeichert. Sie belegt deshalb nicht, dass ihr Inhalt beim Kauf bereits dokumentiert war.',
};

export function reviewGapLabel(code: string): string {
  return gapLabels[code] ?? 'Ein Teil der historischen Datengrundlage ist nicht belegt.';
}
