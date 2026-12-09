import type {
  ExitReviewAssessment,
  ExitReviewCurrentness,
  ExitReviewStatus,
  PostTradeObservationStatus,
} from '../types/api';

export const assessmentLabels: Record<ExitReviewAssessment, string> = {
  GOOD: 'Gut',
  ACCEPTABLE: 'Akzeptabel',
  IMPROVABLE: 'Verbesserungsfähig',
  NOT_ASSESSABLE: 'Nicht beurteilbar',
};

export const observationStatusLabels: Record<PostTradeObservationStatus, string> = {
  ACTIVE: 'Laufend',
  COMPLETED: 'Abgeschlossen',
};

export const reviewStatusLabels: Record<ExitReviewStatus, string> = {
  DRAFT: 'Entwurf',
  FINALIZED: 'Finalisiert',
};

export const currentnessLabels: Record<ExitReviewCurrentness, string> = {
  CURRENT: 'Aktuell',
  STALE: 'Veraltet',
};

const handoffReasons: Record<string, string> = {
  POST_TRADE_OBSERVATION_MISSING: 'Die Nachbeobachtung wurde noch nicht gestartet.',
  POST_TRADE_OBSERVATION_INCOMPLETE: 'Die Nachbeobachtung ist noch nicht abgeschlossen.',
  OBSERVATION_NOT_COMPLETE: 'Die Nachbeobachtung ist noch nicht abgeschlossen.',
  EXIT_REVIEW_MISSING: 'Die Ausstiegsbewertung wurde noch nicht angelegt.',
  EXIT_REVIEW_VERSION_MISSING: 'Eine gespeicherte Bewertungsversion fehlt.',
  EXIT_REVIEW_NOT_FINALIZED: 'Die Ausstiegsbewertung ist noch nicht finalisiert.',
  EXIT_REVIEW_STALE: 'Die Quellen der Bewertung haben sich geändert. Bitte erneut prüfen.',
  EXIT_REVIEW_SOURCE_UNKNOWN: 'Der Quellenstand der Bewertung konnte nicht bestätigt werden.',
  READY: 'Bereit für die Übergabe an Erkenntnisse.',
};

export function handoffReasonText(reason: string): string {
  return handoffReasons[reason] ?? 'Der Quellenstand ist derzeit nicht zur Übergabe freigegeben.';
}
