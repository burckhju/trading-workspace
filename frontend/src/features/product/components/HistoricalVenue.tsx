import { useEffect, useState } from 'react';
import { readDeadlineExitListing } from '../services/deadlineExitListing';
import type { DeadlineExitListingReport } from '../types/deadlineExitListing';

function HistoricalVenueRead({ warrantId }: { warrantId: string }) {
  const [report, setReport] = useState<DeadlineExitListingReport | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    readDeadlineExitListing(warrantId, controller.signal).then(
      (result) => {
        if (!controller.signal.aborted) setReport(result);
      },
      () => {
        if (!controller.signal.aborted) setFailed(true);
      },
    );
    return () => controller.abort();
  }, [warrantId]);
  if (failed) return <p>Frühere Angabe konnte nicht geladen werden.</p>;
  if (!report) return <p>Historie wird geladen …</p>;
  if (!report.revision_number) return <p>Keine frühere Angabe gespeichert.</p>;
  return (
    <p>
      Früher hinterlegt · {report.selected_venue_mic ?? 'zurückgenommen'} · Revision{' '}
      {report.revision_number} · {report.recorded_at}. Diese Angabe dokumentiert keine Ausführung.
      Sie hat keinen Einfluss auf Kurse oder Termine.
    </p>
  );
}

export function HistoricalVenue({ warrantId }: { warrantId: string }) {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="text-xs text-slate-400"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="cursor-pointer">Frühere Handelsplatzangabe</summary>
      {open && <HistoricalVenueRead key={warrantId} warrantId={warrantId} />}
    </details>
  );
}
