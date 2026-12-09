import { MarketApiError } from '../../market/services/http';

const messages: Record<string, string> = {
  SOURCE_BUSY:
    'Die Quelle wird gerade bearbeitet. Es wurde kein neuer Lernbeleg gespeichert. Lade den Stand neu und wiederhole die Übergabe bewusst.',
  SOURCE_VERSION_MISMATCH:
    'Die Bewertungsversion hat sich geändert. Lade den Stand neu und bestätige die neue Version ausdrücklich.',
  SOURCE_NOT_READY: 'Dieser Bewertungsstand ist noch nicht zur Übergabe freigegeben.',
  MATERIALIZATION_CONFLICT:
    'Eine parallele Übergabe steht im Konflikt. Lade den Status neu, bevor du erneut übergibst.',
  IDEMPOTENCY_KEY_REUSED:
    'Dieser Übergabeauftrag gehört zu einem anderen Stand. Lade die konkrete Bewertungsversion neu.',

  POST_TRADE_NOT_ELIGIBLE:
    'Die Nachbeobachtung kann erst nach vollständigem wirtschaftlichem Ausstieg gestartet werden.',
  POST_TRADE_OBSERVATION_ALREADY_EXISTS: 'Für diesen Trade existiert bereits eine Nachbeobachtung.',
  UNDERLYING_LISTING_NOT_RESOLVABLE:
    'Die historische Börsennotierung des Basiswerts konnte nicht eindeutig bestimmt werden.',
  UNDERLYING_LISTING_AMBIGUOUS:
    'Mehrere historische Börsennotierungen des Basiswerts kommen infrage. Die Zuordnung ist ungeklärt.',
  TRADE_NOT_FOUND: 'Der angefragte Trade wurde nicht gefunden.',
  POST_TRADE_CONTEXT_NOT_FOUND: 'Der gespeicherte Tradekontext ist nicht verfügbar.',
  POST_TRADE_CONTEXT_LIMIT:
    'Die vollständigen Tradequellen überschreiten die technische Lesegrenze. Es wird kein unvollständiges Gesamtergebnis angezeigt.',
  POST_TRADE_CONTEXT_UNAVAILABLE:
    'Plan, Buchungen und Kursbelege konnten nicht vollständig gelesen werden. Bitte erneut laden.',
  POST_TRADE_CONTEXT_INVALID:
    'Der gespeicherte Quellenstand ist nicht eindeutig auswertbar. Bitte die Buchungs- und Planquellen prüfen.',
  POST_TRADE_OBSERVATION_NOT_FOUND: 'Für diesen Trade existiert noch keine Nachbeobachtung.',
  EXIT_REVIEW_NOT_FOUND: 'Für diesen Trade existiert noch keine Ausstiegsbewertung.',
  EXIT_REVIEW_VERSION_NOT_FOUND: 'Die angefragte Bewertungsversion wurde nicht gefunden.',
  OBSERVATION_HORIZON_NOT_COMPLETE: 'Der Beobachtungshorizont ist noch nicht vollständig erreicht.',
  EXIT_REVIEW_INCOMPLETE: 'Alle vier Bewertungen müssen vor der Finalisierung ausgefüllt sein.',
  EXIT_REVIEW_RATIONALE_REQUIRED: 'Für die Finalisierung ist eine Begründung erforderlich.',
  EXIT_REVIEW_NOT_EDITABLE:
    'Eine finalisierte Ausstiegsbewertung kann nicht mehr bearbeitet werden.',
  POST_TRADE_VALIDATION_ERROR:
    'Die Angaben zur Nachbereitung konnten nicht bestätigt werden. Bitte die Eingaben und Quellen prüfen.',
};

export function postTradeErrorMessage(error: unknown): string {
  if (error instanceof MarketApiError) {
    const translated = messages[error.response.code];
    if (translated) return translated;
    if (error.status === 401 || error.status === 403) {
      return 'Der Zugriff auf diese Nachbereitung ist nicht freigegeben.';
    }
    if (error.status >= 500) {
      return 'Die Daten zur Nachbereitung sind derzeit nicht erreichbar. Bitte erneut laden.';
    }
  }
  return 'Die Aktion zur Nachbereitung konnte nicht ausgeführt werden. Bitte erneut versuchen.';
}
