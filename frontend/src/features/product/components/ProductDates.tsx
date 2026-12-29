import { HistoricalVenue } from './HistoricalVenue';
import type { ProductDateReport } from '../types/deadlineExitListing';

const berlin = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Berlin' });

function display(day: string) {
  return day.split('-').reverse().join('.');
}

function documentedDates(report: ProductDateReport) {
  const events = report.trading_days.map((day) => ({
    date: day.last_trading_on,
    label: `Letzter Handelstag ${day.venue_mic}`,
    venue: true,
  }));
  if (report.product_end_on) {
    events.push({ date: report.product_end_on, label: 'Produktende', venue: false });
  }
  if (report.payment_on) {
    const label =
      report.payment_qualifier === 'EXPECTED_LATEST'
        ? 'Zahlung voraussichtlich bis'
        : report.payment_qualifier === 'EXPECTED'
          ? 'Zahlung voraussichtlich'
          : 'Zahlung';
    events.push({ date: report.payment_on, label, venue: false });
  }
  return events.sort((left, right) => left.date.localeCompare(right.date));
}

export function ProductDates({
  warrantId,
  dates,
  compact = false,
}: {
  warrantId?: string | null;
  dates?: ProductDateReport | null;
  compact?: boolean;
}) {
  const report = warrantId && dates?.warrant_id === warrantId ? dates : null;
  const events = report ? documentedDates(report) : [];
  const today = berlin.format(new Date());
  const next = events.find((event) => event.date >= today) ?? events.at(-1);
  const summary = next ? (
    <span className="text-sky-200">
      {next.label} <time dateTime={next.date}>{display(next.date)}</time>
      {next.date < today && ' · vergangen'}
      {next.venue && ' · nur zur Orientierung'}
      {next.venue && report && report.trading_days.length > 1 && ', keine allgemeine Verkaufsfrist'}
    </span>
  ) : (
    <span className="text-slate-400">Produkttermin nicht belegt</span>
  );
  if (compact || !warrantId) return summary;
  if (!report)
    return (
      <>
        {summary}
        <HistoricalVenue key={warrantId} warrantId={warrantId} />
      </>
    );
  return (
    <section aria-label="Dokumentierte Produkttermine" className="space-y-2 break-words text-sm">
      {events.length ? (
        <ul className="space-y-1">
          {events.map((event) => (
            <li key={event.label}>
              {event.label} <time dateTime={event.date}>{display(event.date)}</time>
            </li>
          ))}
        </ul>
      ) : (
        summary
      )}
      {report.trading_days.length > 0 && (
        <p className="text-slate-300">
          Die Handelstage gelten jeweils nur für den genannten Handelsplatz. Sie dienen zur
          Orientierung. Eine allgemeine Verkaufsfrist oder eine Uhrzeit deiner Bank ist damit nicht
          belegt.
        </p>
      )}
      <details className="text-xs text-slate-400">
        <summary className="cursor-pointer">Datenherkunft der Produkttermine</summary>
        {report.product_document_source_reference && (
          <p>
            Produktdokument · {report.product_document_source_reference} ·{' '}
            {report.product_document_revision_id}
          </p>
        )}
        {report.trading_days.map((day) => (
          <p key={day.venue_mic}>
            {day.venue_mic} · {day.source_reference} · {day.revision_id} · {day.verification}
          </p>
        ))}
        {report.reasons.length > 0 && (
          <p>Offene Voraussetzungen für die Kalendererinnerung · {report.reasons.join(', ')}</p>
        )}
      </details>
      <HistoricalVenue key={warrantId} warrantId={warrantId} />
    </section>
  );
}
