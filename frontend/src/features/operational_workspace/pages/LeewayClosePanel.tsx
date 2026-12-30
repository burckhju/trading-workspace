import { useState } from 'react';

import { environment } from '../../../services/environment';
import { requestJson } from '../../market/services/http';

type Reference = {
  isin: string;
  mic: string;
  currency: string;
  price: string;
  observed_at: string;
  retrieved_at: string;
  trading_date: string;
  delayed: boolean;
  stale: boolean | null;
  price_kind: string;
};

type Status = {
  configured: boolean;
  reason: string | null;
  trading_date: string | null;
  session_close: string | null;
  status: string | null;
  requested: number;
  attempted: number;
  observed: number;
  limit: number;
  references: Reference[];
};

function localTime(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? 'unbekannt'
    : date.toLocaleString('de-DE', {
        timeZone: 'Europe/Berlin',
      });
}

function resultLabel(status: string | null) {
  switch (status) {
    case 'COMPLETE':
      return 'Alle angeforderten Referenzen erhalten';
    case 'PARTIAL':
      return 'Nicht alle Referenzen verfügbar oder qualifiziert';
    case 'RUNNING':
      return 'Abruf begonnen, Abschluss noch nicht belegt';
    case 'HTTP_403':
      return 'Zugang für diese Anfrage nicht freigegeben';
    case 'HTTP_429':
      return 'Abrufbegrenzung des Anbieters; kein weiterer Versuch heute';
    case 'HTTP_401':
    case 'HTTP_402':
    case 'DELAY_NOT_CONFIRMED':
      return 'Kostenloser, verzögerter Zugriff nicht bestätigt; Abruf gestoppt';
    default:
      return 'Abruf nicht abgeschlossen; kein weiterer Versuch heute';
  }
}

export function LeewayClosePanel() {
  const [value, setValue] = useState<Status | null>(null);
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    setError(false);
    setValue(null);
    try {
      setValue(
        await requestJson<Status>(
          `${environment.apiBaseUrl}/api/v1/market-data/leeway/close-status`,
        ),
      );
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <details className="mt-4 rounded-lg border border-slate-700 p-3 text-sm text-slate-300">
      <summary className="cursor-pointer font-medium">
        Leeway · Tagesreferenz nach gettex-Handelsschluss
      </summary>
      <p className="mt-2">
        Referenz zum Handelsende, letzter Anbieterpreis (auch Preisfeststellung ohne Umsatz). Kein
        offizieller Schlusskurs, Geldkurs oder Regelvergleich. Der Status liest nur gespeicherte
        Daten.
      </p>
      <button
        type="button"
        disabled={loading}
        onClick={() => void load()}
        className="mt-2 rounded border border-slate-600 px-2 py-1"
      >
        {loading ? 'Leeway-Status wird geladen …' : 'Leeway-Status laden'}
      </button>
      {error && <p role="alert">Leeway-Status konnte nicht geladen werden.</p>}
      {value && !value.configured && (
        <p className="mt-2 text-amber-200">
          Kostenloser Derivatezugang und private Nutzungs-/Speicherrechte noch nicht bestätigt. Kein
          Anbieterabruf.
        </p>
      )}
      {value && value.configured && !value.trading_date && (
        <p className="mt-2">Wartet auf den ersten dokumentierten gettex-Handelsschluss.</p>
      )}
      {value && value.configured && value.trading_date && (
        <div className="mt-2">
          <p>
            Letzter Abrufauftrag: {value.trading_date} · {resultLabel(value.status)}
          </p>
          <p>
            {value.observed} von {value.requested} Referenzen · {value.attempted}/{value.limit}{' '}
            Anfragen
          </p>
          {value.session_close && (
            <p>Dokumentierter Handelsschluss: {localTime(value.session_close)} Uhr</p>
          )}
          {value.references.length > 0 && (
            <details className="mt-2">
              <summary className="cursor-pointer">Gespeicherte Einzelreferenzen</summary>
              <ul className="mt-2 space-y-2">
                {value.references.map((ref, index) => (
                  <li key={`${ref.isin}:${ref.observed_at}:${index}`}>
                    {ref.isin} · {ref.price} {ref.currency} · {ref.mic}
                    <br />
                    Letzter Anbieterpreis: {localTime(ref.observed_at)} Uhr · abgerufen{' '}
                    {localTime(ref.retrieved_at)} Uhr
                    <br />
                    Verzögert,{' '}
                    {ref.stale === null
                      ? 'Feed-Aktualität unbekannt'
                      : 'Feed-Aktualität laut Anbieter beim Abruf'}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </details>
  );
}
