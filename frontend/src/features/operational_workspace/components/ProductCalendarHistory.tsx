import { useEffect, useState } from 'react';
import { operationalWorkspaceApiClient } from '../services/client';
import { timeLabel } from '../services/positionsView';

interface Props {
  tradeId: string;
  positionId: string;
  reloadToken?: string | number;
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function text(value: unknown) {
  return typeof value === 'string' && value.trim() ? value : 'nicht belegt';
}

function SavedCalendar({ tradeId, positionId }: Props) {
  const [report, setReport] = useState<unknown>(undefined);
  useEffect(() => {
    const controller = new AbortController();
    operationalWorkspaceApiClient.getDeadlineHistory(tradeId, positionId, controller.signal).then(
      (result) => {
        if (!controller.signal.aborted) setReport(result);
      },
      () => {
        if (!controller.signal.aborted) setReport(null);
      },
    );
    return () => controller.abort();
  }, [tradeId, positionId]);

  if (report === undefined) return <p>Kalendernachweis wird geladen …</p>;
  if (
    !record(report) ||
    report.trade_id !== tradeId ||
    report.position_id !== positionId ||
    report.read_status !== 'READ_ONLY' ||
    report.scope !== 'DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1' ||
    report.qualified_b05 !== false ||
    report.product_cutoff_status !== 'UNVERIFIED'
  ) {
    return <p>Der gespeicherte Kalendernachweis ist nicht verlässlich lesbar.</p>;
  }
  const check = report.latest_assessment;
  if (!record(check)) return <p>Keine Kalenderprüfung belegt.</p>;
  const calendar = record(check.calculation) ? check.calculation : {};
  const product = record(check.product_evidence) ? check.product_evidence : {};
  return (
    <div className="mt-2 space-y-1 [overflow-wrap:anywhere]">
      <p>
        Letzter gespeicherter Stand · {timeLabel(text(check.evaluated_at))} · {text(check.outcome)}
      </p>
      <p>
        Prüftag {text(calendar.exit_session_date)} · Vorwarnung{' '}
        {text(calendar.warning_session_date)}
      </p>
      <p>
        Kalenderrevision {text(calendar.calendar_revision_id)} ·{' '}
        {text(calendar.calendar_verification)}
      </p>
      {calendar.calendar_precision === 'DAY_ONLY' && calendar.status !== 'NOT_ASSESSABLE' && (
        <p>Nur Börsentage belegt, keine Uhrzeiten.</p>
      )}
      <p>Das ist eine Kalendererinnerung. Eine Verkaufsfrist deiner Bank ist nicht belegt.</p>
      <p>Produktdokument · {text(product.product_document_source_reference)}</p>
      <p>Handelsplatzbeleg · {text(product.source_reference)}</p>
      {Array.isArray(check.reasons) && check.reasons.length > 0 && (
        <p>Prüfgründe · {check.reasons.map(text).join(', ')}</p>
      )}
      <p>
        Regel {text(report.definition_version)} · Nachweis {text(check.id)}
      </p>
    </div>
  );
}

/** Read the persisted snapshot only on demand. Never start a check or refresh. */
export function ProductCalendarHistory(props: Props) {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="mt-3 text-sm text-slate-400"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="cursor-pointer">Gespeicherte Kalenderprüfung</summary>
      {open && (
        <SavedCalendar
          key={JSON.stringify([props.tradeId, props.positionId, props.reloadToken])}
          {...props}
        />
      )}
    </details>
  );
}
