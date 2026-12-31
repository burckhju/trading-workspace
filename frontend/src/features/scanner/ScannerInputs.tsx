import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { scannerClient, scannerError } from './client';
import { action, control, date, kind, panel } from './presentation';
import type { DatasetSummary, RunDetail } from './types';

import { downloadJson } from './downloadJson';

interface Props {
  datasets: DatasetSummary[];
  onImport: (dataset: DatasetSummary) => void;
  onRun: (detail: RunDetail) => void;
  method?: 'GD50';
}

export function ScannerInputs({ datasets, onImport, onRun, method }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [chosen, setChosen] = useState('');
  const [pending, setPending] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const visit = useRef<object | null>(null);
  const locked = useRef(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const selected = chosen || datasets[0]?.id || '';
  useEffect(() => {
    visit.current = {};
    return () => {
      visit.current = null;
    };
  }, []);

  async function perform(task: 'import' | 'start' | 'template') {
    if (locked.current) return;
    const current = visit.current;
    locked.current = true;
    setPending(task);
    setError('');
    setMessage('');
    try {
      if (task === 'template') {
        const template = await scannerClient.template();
        if (visit.current === current) downloadJson(template, 'scanner-beispieldaten.json');
      } else if (task === 'import' && file) {
        if (file.size > 32 * 1024 * 1024) {
          setError('Der Datenstand überschreitet die zulässige Dateigröße von 32 MiB.');
          return;
        }
        let payload: unknown;
        try {
          payload = JSON.parse(await file.text()) as unknown;
        } catch {
          if (visit.current === current)
            setError('Datei nicht lesbar. Bitte eine gültige JSON-Datei auswählen.');
          return;
        }
        if (visit.current !== current) return;
        const dataset = await scannerClient.import(payload);
        if (visit.current !== current) return;
        onImport(dataset);
        setChosen(dataset.id);
        setFile(null);
        if (fileInput.current) fileInput.current.value = '';
        setMessage('Datenstand gespeichert und für den nächsten Lauf ausgewählt.');
      } else if (task === 'start' && selected) {
        const detail = await (method
          ? scannerClient.start(selected, method)
          : scannerClient.start(selected));
        if (visit.current !== current) return;
        onRun(detail);
        setMessage('Das Ergebnis des ausgewählten Datenstands ist geöffnet.');
      }
    } catch (reason) {
      if (visit.current === current)
        setError(
          scannerError(
            reason,
            {
              import: 'Import fehlgeschlagen. Dateiformat und Verbindung prüfen.',
              start: 'Scannerlauf fehlgeschlagen. Datenstand und Verbindung prüfen.',
              template: 'Vorlage konnte nicht geladen werden. Verbindung prüfen.',
            }[task],
          ),
        );
    } finally {
      if (visit.current === current) {
        locked.current = false;
        setPending('');
      }
    }
  }

  function submit(event: FormEvent, task: 'import' | 'start') {
    event.preventDefault();
    void perform(task);
  }

  return (
    <section className={panel} aria-labelledby="scanner-inputs">
      <h2 id="scanner-inputs" className="text-xl font-semibold">
        Datenstand und Scannerlauf
      </h2>
      <div className="grid gap-5 lg:grid-cols-2">
        <form onSubmit={(event) => submit(event, 'import')} className="min-w-0 space-y-2">
          <label className="grid min-w-0 max-w-full gap-1 text-sm">
            Datenstand importieren (JSON)
            <input
              ref={fileInput}
              type="file"
              accept="application/json,.json"
              disabled={!!pending}
              className={control}
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null);
                setError('');
                setMessage('');
              }}
            />
          </label>
          <div className="flex flex-wrap items-center gap-3">
            <button className={action} disabled={!!pending || !file}>
              {pending === 'import' ? 'Import läuft …' : 'Datei importieren'}
            </button>
            {!method && (
              <button
                type="button"
                className="text-sm text-sky-300 underline"
                disabled={!!pending}
                onClick={() => void perform('template')}
              >
                JSON-Vorlage mit Beispieldaten herunterladen
              </button>
            )}
          </div>
        </form>
        <form onSubmit={(event) => submit(event, 'start')} className="min-w-0 space-y-2">
          <label className="grid min-w-0 max-w-full gap-1 text-sm">
            Datenstand für den Lauf
            <select
              className={control}
              value={selected}
              disabled={!!pending || !datasets.length}
              onChange={(event) => {
                setChosen(event.target.value);
                setMessage('');
                setError('');
              }}
            >
              {!datasets.length && <option value="">Noch kein Datenstand importiert</option>}
              {datasets.map((item) => (
                <option value={item.id} key={item.id}>
                  {date(item.as_of)} · {item.source} · {kind(item.data_kind)} ·{' '}
                  {item.id.slice(0, 8)}
                </option>
              ))}
            </select>
          </label>
          <button className={action} disabled={!!pending || !selected}>
            {pending === 'start' ? 'Auswertung läuft …' : 'Scannerlauf starten'}
          </button>
        </form>
      </div>
      {error && (
        <p role="alert" className="text-amber-200">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="text-sky-200">
          {message}
        </p>
      )}
    </section>
  );
}
