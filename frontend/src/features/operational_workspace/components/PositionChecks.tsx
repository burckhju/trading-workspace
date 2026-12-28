import { ProductDates } from '../../product/deadlineExitListing';
import { PositionValuationBasisDetails } from '../../trade/components/PositionValuationBasisDetails';
import type { OperationalPosition, RuleSummary } from '../types';
import {
  dateLabel,
  numberLabel,
  positionRules,
  purchaseDate,
  timeLabel,
} from '../services/positionsView';
import { PositionQuoteBasis } from './PositionStatus';

export function PositionChecks({ position: p }: { position: OperationalPosition }) {
  return (
    <div className="space-y-2 text-xs">
      {positionRules(p).map(({ kind, price, rule }) => {
        const label = kind === 'STOP' ? 'Stop' : 'Ziel';
        const status = rule?.status;
        const triggered = status === 'TRIGGERED';
        const checked = status === 'CHECKED';
        const tone = triggered
          ? kind === 'STOP'
            ? 'text-rose-200'
            : 'text-amber-200'
          : checked
            ? 'text-emerald-200'
            : status === 'UNCONFIRMED'
              ? 'text-amber-200'
              : 'text-slate-400';
        return (
          <div key={kind}>
            <span className="font-medium tabular-nums">
              {label} {price === null ? '· fehlt' : numberLabel(price)} {rule?.currency}
            </span>
            {price !== null && (
              <span className={'block ' + tone}>
                {rule?.basis === 'UNDERLYING' && 'Basiswert · '}
                {triggered
                  ? 'Erreicht'
                  : checked
                    ? 'Geprüft · unauffällig'
                    : status === 'UNCONFIRMED'
                      ? 'Bezug unbestätigt'
                      : 'Nicht geprüft'}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}

function checkEvidence(rule: RuleSummary) {
  const basis =
    rule.basis === 'WARRANT'
      ? 'Optionsschein'
      : rule.basis === 'UNDERLYING'
        ? 'Basiswert'
        : 'Bezug ungeklärt';
  return (
    <p key={rule.kind} className="break-all">
      {rule.kind === 'STOP' ? 'Stop' : 'Ziel'} · {basis} · {numberLabel(rule.threshold)}{' '}
      {rule.currency}
      {' · '}
      {rule.reason}
      {rule.source && ' · ' + rule.source}
      {rule.observed_at && ' · Kurs vom ' + timeLabel(rule.observed_at)}
      {rule.checked_at && ' · Durchlauf vom ' + timeLabel(rule.checked_at)}
    </p>
  );
}

export function PositionEvidence({ position: p }: { position: OperationalPosition }) {
  return (
    <details className="mt-1 text-xs text-slate-400">
      <summary className="cursor-pointer text-sky-200">Datenherkunft</summary>
      <div className="mt-2 w-64 max-w-[70vw] space-y-2 whitespace-normal [overflow-wrap:anywhere]">
        <p>
          WKN {p.product_wkn ?? '—'} · ISIN {p.product_isin ?? '—'}
        </p>
        <p>Kaufdatum {dateLabel(purchaseDate(p))}</p>
        <PositionQuoteBasis position={p} />
        <p>
          Kursart {p.quote_reference_price_type ?? 'unbekannt'} · Handelsplatz der Quelle{' '}
          {p.quote_venue_mic ?? 'unbekannt'} · Abruf {timeLabel(p.quote_retrieved_at)}
        </p>
        {p.analysis_warning && <p>{p.analysis_warning}</p>}
        {p.rule_checks?.map(checkEvidence)}
        <ProductDates warrantId={p.product_id} dates={p.product_dates} />
        <PositionValuationBasisDetails basis={p.position_basis} />
      </div>
    </details>
  );
}
