import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { scannerClient, scannerError } from './client';
import { action, control } from './presentation';
import type { HandoffMatches, ScannerStock } from './types';

export function CandidateHandoff({ stock, runId }: { stock: ScannerStock; runId: string }) {
  const [matches, setMatches] = useState<HandoffMatches | null>(null);
  const [selected, setSelected] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const request = useRef<AbortController | null>(null);
  const choice = matches?.choices.find((item) => item.listing_id === selected);

  useEffect(
    () => () => {
      request.current?.abort();
    },
    [],
  );
  async function proceed(command: 'matches' | 'handoff') {
    if (request.current || (command === 'handoff' && !choice)) return;
    const controller = new AbortController();
    request.current = controller;
    setPending(true);
    setError('');
    try {
      if (command === 'matches') {
        const found = await scannerClient.matches(runId, stock.symbol, controller.signal);
        if (!controller.signal.aborted) {
          setMatches(found);
          setSelected('');
        }
      } else if (choice) {
        const result = await scannerClient.handoff(runId, stock.symbol, choice);
        if (controller.signal.aborted) return;
        if (
          result.listing_id !== choice.listing_id ||
          result.underlying_id !== choice.underlying_id
        ) {
          setError(
            'Die bestätigte Zuordnung weicht vom ausgewählten Basiswert ab. Bitte die Zuordnung erneut prüfen.',
          );
          setMatches(null);
          setSelected('');
        } else {
          setMatches({ choices: [choice], candidate_id: result.candidate_id });
        }
      }
    } catch (reason) {
      if (!controller.signal.aborted)
        setError(
          scannerError(
            reason,
            command === 'matches'
              ? 'Basiswerte konnten nicht geladen werden. Zuordnung erneut prüfen.'
              : 'Übergabe konnte nicht bestätigt werden. Zuordnung erneut prüfen.',
          ),
        );
      if (command === 'handoff' && !controller.signal.aborted) {
        setMatches(null);
        setSelected('');
      }
    } finally {
      if (!controller.signal.aborted) {
        setPending(false);
        request.current = null;
      }
    }
  }

  return (
    <div className="space-y-2 border-t border-slate-800 pt-3">
      <h3 className="font-semibold">Übergabe an Handelsideen</h3>
      {matches?.candidate_id ? (
        <Link
          className="text-sky-300 underline"
          to={'/candidates?' + new URLSearchParams({ candidate: matches.candidate_id }).toString()}
        >
          Handelsidee im Workspace öffnen
        </Link>
      ) : !matches ? (
        <button
          type="button"
          className={action}
          disabled={pending}
          onClick={() => void proceed('matches')}
        >
          {pending ? 'Zuordnung wird geprüft …' : 'Lokalen Basiswert zuordnen'}
        </button>
      ) : matches.choices.length === 0 ? (
        <div className="space-y-1 text-sm">
          <p>
            Keine passende aktive US-Notierung für {stock.symbol} gefunden. Bitte ISIN, Ticker und
            Börsencode (MIC) im importierten Mitgliederbestand und in den lokalen Stammdaten
            vergleichen.
          </p>
          <Link
            className="text-sky-300 underline"
            to={'/underlyings?' + new URLSearchParams({ query: stock.symbol }).toString()}
          >
            Basiswert in den Stammdaten prüfen
          </Link>
          <button
            type="button"
            className="ml-3 text-sky-300 underline"
            disabled={pending}
            onClick={() => void proceed('matches')}
          >
            Zuordnung erneut prüfen
          </button>
        </div>
      ) : (
        <div className="min-w-0 space-y-2">
          <label className="grid min-w-0 max-w-xl gap-1 text-sm">
            Lokale Aktie und Handelsplatz
            <select
              value={selected}
              disabled={pending}
              className={control}
              onChange={(event) => setSelected(event.target.value)}
            >
              <option value="">Passende Notierung auswählen</option>
              {matches.choices.map((item) => (
                <option key={item.listing_id} value={item.listing_id}>
                  {item.name} · {item.ticker} · {item.mic} · {item.isin ?? 'Ohne ISIN'}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className={action}
            disabled={!choice || pending}
            onClick={() => void proceed('handoff')}
          >
            {pending ? 'Übergabe läuft …' : 'Als Handelsidee übernehmen'}
          </button>
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm text-amber-200">
          {error}
        </p>
      )}
    </div>
  );
}
