import { useEffect, useRef, useState } from 'react';
import { indicativeReasonLabel } from '../../../shared/indicative-monitoring';
import { priceKindLabel } from '../services/priceHistoryPresentation';
import {
  readQuoteAcquisition,
  requestQuoteAcquisition,
  type QuoteAcquisitionReport,
  type QuoteAcquisitionStatus,
  type QuotePurpose,
} from '../services/quoteAcquisition';

const statusLabels: Record<QuoteAcquisitionStatus, string> = {
  USABLE: 'Brauchbarer Kurs für diesen Zweck.',
  NO_CONFIRMED_ROUTE: 'Keine bestätigte Kursroute.',
  RUNNING: 'Kursabruf läuft.',
  UNSUITABLE: 'Geldkurs ungeeignet oder zu alt.',
  PROVIDER_ERROR: 'Anbieterfehler beim Kursabruf.',
  BLOCKED: 'Eine fachliche Voraussetzung für die Kursprüfung fehlt.',
};
const purposeLabels: Record<QuotePurpose, string> = {
  INDICATIVE_DISPLAY: 'Indikative Anzeige',
  INDICATIVE_RULE: 'Indikative Regelreferenz',
  INDICATIVE_ENTRY_V1: 'Indikativer Einstandsvergleich V1',
  INDICATIVE_ENTRY_V2: 'Indikativer Einstandsvergleich V2',
  ORIGINAL_BID: 'Prüfung mit Original-Geldkurs',
};
const sourceLabels: Record<string, string> = {
  GETTEX_DELAYED: 'gettex (verzögert)',
  BOERSE_STUTTGART_DELAYED: 'Börse Stuttgart (verzögert)',
  FRANKFURT_QUOTES: 'Frankfurt',
  VONTOBEL_MARKETS: 'Vontobel',
  JPMORGAN: 'J.P. Morgan',
  MORGAN_STANLEY: 'Morgan Stanley',
};
const reasonLabels: Record<string, string> = {
  RULE_PRICE_BASIS_UNCONFIRMED: 'Der Kursbezug der Regel ist noch nicht bestätigt.',
  PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS:
    'Das Produktdokument belegt den Basiswert nicht eindeutig. Bitte die Basiswert-ISIN prüfen.',
  PRODUCT_REVIEW_UNIT_UNPROVEN:
    'Für diese Notierung fehlt der Nachweis, dass der Preis für einen einzelnen Optionsschein gilt.',
  POSITION_QUOTE_SOURCE_IDENTITY_CHANGED_OR_DISABLED:
    'Die festgelegte Kursquelle ist deaktiviert oder stimmt nicht mehr mit ihrer bestätigten Identität überein.',
  NO_CONFIRMED_ROUTE_ON_FIXED_VENUE:
    'Für den festgelegten Handelsplatz ist keine bestätigte Kursroute vorhanden.',
  WARRANT_LISTING_PROVENANCE_UNAVAILABLE: 'Die verbindliche Produktnotierung ist nicht belegt.',
  SAVED_QUOTE_SELECTION_AFTER_READ:
    'Die Quellenbindung ist für den ausgewiesenen Prüfzeitpunkt nicht bestätigt.',
  ORIGINAL_BID_SIDE_TIME_MISSING: 'Die eigene Originalzeit des Geldkurses fehlt.',
  ORIGINAL_BID_TOO_OLD: 'Der Original-Geldkurs ist für diese Prüfung zu alt.',
};

function reasonLabel(reason: string): string {
  return Object.hasOwn(reasonLabels, reason) ? reasonLabels[reason] : indicativeReasonLabel(reason);
}

function referenceLabel(kind: string | null | undefined): string {
  return kind === 'LAST_TRADE' || kind === 'PREVIOUS_CLOSE'
    ? priceKindLabel[kind]
    : (kind ?? 'Preisart nicht belegt');
}

interface Props {
  tradeId: string;
  positionId: string;
}

function Acquisition({ tradeId, positionId }: Props) {
  const [report, setReport] = useState<QuoteAcquisitionReport | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);
  const commandPending = useRef(false);
  const generation = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    controllerRef.current = controller;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const read = async () => {
      const currentGeneration = generation.current;
      try {
        if (!commandPending.current) {
          const value = await readQuoteAcquisition(tradeId, positionId, controller.signal);
          if (!controller.signal.aborted && currentGeneration === generation.current) {
            setReport(value);
            setError(null);
          }
        }
      } catch {
        if (!controller.signal.aborted && currentGeneration === generation.current)
          setError('Der Kursprüfstand konnte nicht gelesen werden.');
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(() => void read(), 15_000);
      }
    };
    void read();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [tradeId, positionId]);

  const refresh = async () => {
    const controller = controllerRef.current;
    if (!controller || commandPending.current) return;
    generation.current += 1;
    commandPending.current = true;
    setPending(true);
    setError(null);
    try {
      const value = await requestQuoteAcquisition(
        tradeId,
        positionId,
        controller.signal,
        report?.purpose,
      );
      if (!controller.signal.aborted) setReport(value);
    } catch {
      if (!controller.signal.aborted)
        setError('Der gezielte Kursabruf konnte nicht abgeschlossen werden.');
    } finally {
      commandPending.current = false;
      if (!controller.signal.aborted) setPending(false);
    }
  };

  const running = pending || (!error && report?.status === 'RUNNING');
  const waitingForProvider =
    report?.reason === 'WARRANT_QUOTE_RETRY_PENDING' &&
    report.next_retry_at != null &&
    Date.parse(report.next_retry_at) > Date.now();
  const canRequest =
    report &&
    report.route_count > 0 &&
    report.status !== 'BLOCKED' &&
    report.status !== 'NO_CONFIRMED_ROUTE';

  return (
    <section aria-label="Gezielte Kursprüfung" className="space-y-1 border-b border-slate-700 pb-3">
      {report && <p className="font-medium">{purposeLabels[report.purpose]}</p>}
      <p role="status" aria-live="polite">
        {running
          ? 'Kursabruf läuft.'
          : error
            ? error
            : report
              ? report.status === 'UNSUITABLE' && report.purpose === 'INDICATIVE_RULE'
                ? 'Regelreferenz ungeeignet oder zu alt.'
                : statusLabels[report.status]
              : 'Kursprüfstand wird gelesen …'}
      </p>
      {report && !error && !running && (
        <>
          {report.status === 'USABLE' ? (
            <>
              <p>
                Quelle:{' '}
                {report.selected_source && Object.hasOwn(sourceLabels, report.selected_source)
                  ? sourceLabels[report.selected_source]
                  : report.selected_source}
                {report.bid !== null && ` · Geldkurs: ${report.bid} ${report.currency ?? ''}`}
                {report.bid === null &&
                  report.reference_price != null &&
                  ` · Referenzpreis (${referenceLabel(report.reference_price_type)}): ${report.reference_price} ${report.currency ?? ''}`}
              </p>
              <p>
                {report.time_basis === 'ORIGINAL_BID_TIME'
                  ? 'Original-Geldkurszeit'
                  : 'Kurszeit der Quelle'}
                :{' '}
                {report.observed_at ? (
                  <time dateTime={report.observed_at}>{report.observed_at}</time>
                ) : (
                  'Unbekannt; die Empfangszeit belegt kein Kursalter'
                )}
              </p>
              {report.retrieved_at && (
                <p>
                  Empfangen: <time dateTime={report.retrieved_at}>{report.retrieved_at}</time>
                </p>
              )}
            </>
          ) : report.status === 'BLOCKED' ? (
            <p>Die Prüfung wartet auf die Klärung der folgenden Voraussetzungen.</p>
          ) : (
            <p>Die betroffene Prüfung bleibt ohne geeigneten Kurs nicht auswertbar.</p>
          )}
          {report.prerequisite_reasons.map((reason) => (
            <p key={reason}>{reasonLabel(reason)}</p>
          ))}
          {(report.selection_status === 'SELECTED' ||
            report.prerequisite_reasons.some((reason) =>
              [
                'NO_CONFIRMED_ROUTE_ON_FIXED_VENUE',
                'WARRANT_LISTING_PROVENANCE_UNAVAILABLE',
              ].includes(reason),
            )) && (
            <p className="text-xs text-slate-400">
              Die festgelegte Quelle und der festgelegte Handelsplatz begrenzen die zulässigen
              Kurswege.
            </p>
          )}
          <p className="text-xs text-slate-400">
            Bestätigte Kurswege: {report.route_count} · Geeigneter gespeicherter Geldkurs:{' '}
            {report.stored_bid_suitable ? 'ja' : 'nein'}
          </p>
          {report.budget_exhausted && (
            <p>Das Zeit- oder Abrufbudget dieser Prüfung ist verbraucht.</p>
          )}
          {waitingForProvider && (
            <p>
              Nächster Versuch nach der Anbieterwartezeit
              {report.next_retry_at && (
                <>
                  : <time dateTime={report.next_retry_at}>{report.next_retry_at}</time>
                </>
              )}
              .
            </p>
          )}
        </>
      )}
      {canRequest && (
        <button
          type="button"
          className="rounded border border-sky-700 px-3 py-1 text-sky-200 disabled:opacity-50"
          disabled={running || waitingForProvider}
          onClick={() => void refresh()}
        >
          Kurs gezielt prüfen
        </button>
      )}
    </section>
  );
}

export function PositionQuoteAcquisition(props: Props) {
  return <Acquisition key={`${props.tradeId}:${props.positionId}`} {...props} />;
}
