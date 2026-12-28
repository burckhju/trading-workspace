import type { OperationalPosition } from '../types';
import { statusLabel } from '../services/statusLabels';
import { positionTone, timeLabel, referenceOnly } from '../services/positionsView';

const tones = {
  critical: 'border-rose-700 bg-rose-950/50 text-rose-200',
  attention: 'border-amber-700 bg-amber-950/40 text-amber-200',
  data: 'border-slate-700 bg-slate-900/30 text-slate-300',
  ok: 'border-emerald-800 bg-emerald-950/30 text-emerald-200',
  indicative: 'border-sky-800 bg-sky-950/40 text-sky-200',
  missing: 'border-slate-600 bg-slate-800 text-slate-200',
} as const;
export function StatusBadge({
  tone,
  children,
}: {
  tone: keyof typeof tones;
  children: React.ReactNode;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-1 text-xs font-medium ${tones[tone]}`}
    >
      {children}
    </span>
  );
}
export function PositionStatus({ position: p }: { position: OperationalPosition }) {
  const tone = positionTone(p);
  const label =
    tone === 'critical'
      ? '! Kritischer Hinweis'
      : tone === 'attention'
        ? 'Prüfen'
        : tone === 'data'
          ? 'Prüfung unvollständig'
          : '✓ Unauffällig';
  return <StatusBadge tone={tone}>{label}</StatusBadge>;
}
function originalQuoteTime(time: OperationalPosition['quote_observed_at']): string {
  return time && /(?:Z|[+-]\d{2}:\d{2})$/i.test(time) ? timeLabel(time) : 'Unbekannt';
}

export function QuoteStatus({ position: p }: { position: OperationalPosition }) {
  const qualifiedAge =
    originalQuoteTime(p.quote_observed_at) !== 'Unbekannt' &&
    p.quote_age_seconds != null &&
    Number.isFinite(p.quote_age_seconds) &&
    p.quote_age_seconds >= 0;
  const delayed = (p.quote_delay_seconds ?? 0) > 0;
  let label = statusLabel(p.valuation_status);
  if (p.valuation_status === 'AVAILABLE') {
    label = !qualifiedAge
      ? 'Alter nicht belegt'
      : delayed
        ? 'Verzögert, im Alterslimit'
        : 'Aktuell';
  } else if (
    p.valuation_status === 'INDICATIVE' &&
    p.analysis_warning !== 'REFERENCE_PRICE_INDICATIVE_ANALYSIS_ONLY'
  ) {
    label = 'Indikativer Kurs';
  }
  const stale =
    p.quote_age_limit_exceeded === true ||
    (p.quote_source === 'SPARCERO' &&
      p.analysis_warning === 'OUTDATED_QUOTE_INDICATIVE_ANALYSIS_ONLY') ||
    p.valuation_status === 'STALE';
  if (referenceOnly(p)) {
    label =
      p.quote_reference_price_type === 'PREVIOUS_CLOSE'
        ? 'Schlusskurs (indikativ)'
        : p.quote_reference_price_type === 'LAST_TRADE'
          ? 'Letzter Umsatz (indikativ)'
          : 'Indikative Bewertung';
    if (stale) label += ', veraltet';
  } else if (p.valuation_status === 'AVAILABLE' && (stale || p.analysis_warning)) {
    label = stale ? 'Veraltet' : 'Indikative Bewertung';
  }
  const tone =
    referenceOnly(p) ||
    p.valuation_status === 'INDICATIVE' ||
    p.valuation_status === 'LAST_AVAILABLE' ||
    stale
      ? 'indicative'
      : p.valuation_status === 'AVAILABLE' &&
          qualifiedAge &&
          !p.analysis_warning &&
          !delayed &&
          p.quote_reference_price_type === 'BID'
        ? 'ok'
        : 'missing';
  return <StatusBadge tone={tone}>Produktkurs: {label}</StatusBadge>;
}

export function PositionQuoteBasis({ position: p }: { position: OperationalPosition }) {
  const sourceTime = originalQuoteTime(p.quote_observed_at);
  const age =
    sourceTime !== 'Unbekannt' &&
    p.quote_age_seconds != null &&
    Number.isFinite(p.quote_age_seconds) &&
    p.quote_age_seconds >= 0
      ? `${p.quote_age_seconds.toLocaleString('de-DE')} Sek.`
      : 'unbekannt';
  return (
    <span>
      Quelle: {p.quote_source === 'SPARCERO' ? 'Data by Sparcero' : (p.quote_source ?? 'Unbekannt')}{' '}
      {p.quote_source === 'SPARCERO' && p.quote_venue_mic && `· ${p.quote_venue_mic} `}·
      Kurszeitpunkt: {sourceTime} · Kursalter bei der Bewertung: {age}
      {(p.quote_delay_seconds ?? 0) > 0 && ` · verzögert (${p.quote_delay_seconds} Sek.)`}
    </span>
  );
}
