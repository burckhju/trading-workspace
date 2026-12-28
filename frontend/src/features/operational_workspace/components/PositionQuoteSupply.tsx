import { useEffect, useState } from 'react';
import {
  readPositionQuoteSupply,
  type PositionQuoteSupply as Supply,
} from '../services/positionQuoteSupply';
import { PositionQuoteAcquisition } from './PositionQuoteAcquisition';

const healthLabels: Record<string, string> = {
  LEGACY_UNBOUND: 'Keine verifizierte Kursroute für diese Position.',
  NO_VERIFIED_QUOTE_SOURCE: 'Keine verifizierte Kursroute für diese Position.',
  AMBIGUOUS_SOURCE: 'Mehrere mögliche Kursrouten. Die Zuordnung ist offen.',
  MAPPING_CONFLICT: 'Die gespeicherte Route stimmt mit der aktuellen Quellenbindung nicht überein.',
  SOURCE_DISABLED: 'Die Kursroute ist derzeit deaktiviert.',
  MISSING_QUOTE: 'Route eingerichtet. Der erste gespeicherte Geldkurs steht aus.',
  INVALID_QUOTE: 'Die gespeicherte Kursbeobachtung ist ungültig.',
  REFRESH_FAILED: 'Kursabruf fehlgeschlagen. Kein verwendbarer Kurs gespeichert.',
  RETAINED_AFTER_REFRESH_ERROR: 'Kursabruf fehlgeschlagen. Der frühere Kurs ist noch gespeichert.',
  STALE: 'Der gespeicherte Geldkurs ist zu alt.',
  LAST_AVAILABLE: 'Letzter Geldkurs der vorigen Sitzung. Die Altersgrenze ist überschritten.',
  REFERENCE_ONLY: 'Nur ein Referenzpreis gespeichert. Der Geldkurs fehlt.',
  QUOTE_TIMESTAMP_UNKNOWN:
    'Die ursprüngliche Kurszeit und das Alter des Geldkurses sind unbekannt.',
};

function quoteLabel(item: NonNullable<Supply['item']>) {
  if (item.source_health === 'FRESH_QUOTE') {
    return item.source_verified && item.bid != null && item.observed_at && !item.refresh_error
      ? 'Gespeicherter Geldkurs innerhalb der Altersgrenze.'
      : 'Kein frischer Geldkurs nachgewiesen.';
  }
  if (item.source_health === 'MISSING_QUOTE' && item.retrieved_at) {
    return 'Route eingerichtet. Die gespeicherte Beobachtung enthält keinen Geldkurs.';
  }
  return Object.hasOwn(healthLabels, item.source_health)
    ? healthLabels[item.source_health]
    : 'Kursversorgung derzeit nicht einordenbar.';
}

interface Props {
  tradeId: string;
  positionId: string;
}

function SupplyDetails({ tradeId, positionId }: Props) {
  const [supply, setSupply] = useState<Supply | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const read = async () => {
      try {
        const report = await readPositionQuoteSupply(tradeId, positionId, controller.signal);
        if (!controller.signal.aborted) {
          setSupply(report);
          setFailed(false);
        }
      } catch {
        if (!controller.signal.aborted) setFailed(true);
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(() => void read(), 15_000);
      }
    };
    void read();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [positionId, tradeId]);
  const item = supply?.item;
  return (
    <section
      aria-label="Kursversorgung der Position"
      className="space-y-1 rounded border border-slate-700 p-3"
    >
      <h4 className="font-semibold">Kursversorgung</h4>
      <PositionQuoteAcquisition tradeId={tradeId} positionId={positionId} />
      {failed ? (
        <p>Die Kursversorgung konnte nicht gelesen werden.</p>
      ) : !supply ? (
        <p>Kursversorgung wird gelesen …</p>
      ) : !item ? (
        <p>Keine offene Position im Kursversorgungsbericht.</p>
      ) : (
        <>
          <p>{quoteLabel(item)}</p>
          {item.source_health === 'RETAINED_AFTER_REFRESH_ERROR' && (
            <p className="text-amber-300">
              Nur zur Bewertung. Dieser Kurs löst keine aktuellen Stop- oder Zielwarnungen aus.
            </p>
          )}
          {item.refresh_error && (
            <p>
              {item.refresh_error === 'WARRANT_NO_QUOTE_RETURNED'
                ? 'Die Quelle hat beim letzten Abruf keinen Kurs geliefert.'
                : 'Fehler beim letzten Kursabruf.'}{' '}
              <code>{item.refresh_error}</code>
            </p>
          )}
          {item.selected_provider && (
            <p>
              {item.selected_provider === 'GETTEX_DELAYED'
                ? 'gettex (verzögert)'
                : item.selected_provider}
              {' · '}
              {item.mic ?? 'Handelsplatz unbekannt'}
              {' · '}
              {item.currency ?? 'Währung unbekannt'}
            </p>
          )}
          {item.bid != null && (
            <p>
              Gespeicherter Geldkurs: {item.bid} {item.currency}
            </p>
          )}
          {item.ask != null && (
            <p>
              Gespeicherter Briefkurs {item.ask} {item.currency}
            </p>
          )}
          {item.observed_at && item.age_seconds != null && item.age_seconds >= 0 && (
            <p>Alter bei Prüfung {Math.floor(item.age_seconds / 60)} Min.</p>
          )}
          {item.observed_at && (
            <p>
              {item.selected_provider === 'GETTEX_DELAYED'
                ? 'Gemeinsame Kurszeit der Quelle'
                : 'Kurszeit der Quelle'}
              : <time dateTime={item.observed_at}>{item.observed_at}</time>
            </p>
          )}
          {item.retrieved_at && (
            <p>
              Abrufzeit: <time dateTime={item.retrieved_at}>{item.retrieved_at}</time>
            </p>
          )}
          {item.max_quote_age_seconds != null && (
            <p>Altersgrenze der Kursversorgung: {item.max_quote_age_seconds} Sekunden</p>
          )}
          <p className="text-xs text-slate-400">
            Prüfstand: <time dateTime={supply.assessed_at}>{supply.assessed_at}</time>
          </p>
        </>
      )}
    </section>
  );
}

export function PositionQuoteSupply(props: Props) {
  return <SupplyDetails key={`${props.tradeId}:${props.positionId}`} {...props} />;
}
