import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { scannerClient, scannerError } from './client';
import { ScannerInputs } from './ScannerInputs';
import { downloadJson } from './downloadJson';
import { ScannerResults } from './ScannerResults';
import { action, control, date, kind, timestamp } from './presentation';
import type { DatasetSummary, RunDetail, RunSummary } from './types';

export function ScannerPage() {
  const [params, setParams] = useSearchParams();
  const [datasets, setDatasets] = useState<DatasetSummary[]>([]);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [indexError, setIndexError] = useState('');
  const [detailError, setDetailError] = useState<{ id: string; message: string } | null>(null);
  const [revision, setRevision] = useState(0);
  const runId = params.get('run') ?? runs[0]?.id ?? '';
  const current = detail?.id === runId ? detail : null;

  useEffect(() => {
    const abort = new AbortController();
    setIndexError('');
    setLoading(true);
    Promise.all([scannerClient.datasets(abort.signal), scannerClient.runs(abort.signal)])
      .then(([imports, history]) => {
        if (abort.signal.aborted) return;
        setDatasets(imports);
        setRuns(history.filter((item) => !item.method_version.startsWith('gd50-')));
      })
      .catch((reason: unknown) => {
        if (!abort.signal.aborted)
          setIndexError(
            scannerError(reason, 'Datenstände und Laufhistorie konnten nicht geladen werden.'),
          );
      })
      .finally(() => {
        if (!abort.signal.aborted) setLoading(false);
      });
    return () => abort.abort();
  }, [revision]);

  useEffect(() => {
    if (!runId) return;
    const abort = new AbortController();
    setDetailError(null);
    scannerClient
      .run(runId, abort.signal)
      .then((data) => {
        if (!abort.signal.aborted) setDetail(data);
      })
      .catch((reason: unknown) => {
        if (!abort.signal.aborted)
          setDetailError({
            id: runId,
            message: scannerError(reason, 'Dieser gespeicherte Lauf konnte nicht geladen werden.'),
          });
      });
    return () => abort.abort();
  }, [runId, revision]);

  function select(id: string, sector?: string, stock?: string) {
    const next = new URLSearchParams({ run: id });
    if (sector) next.set('sector', sector);
    if (stock) next.set('stock', stock);
    setParams(next);
  }

  function onRun(data: RunDetail) {
    setRuns((prev) => [data, ...prev.filter((item) => item.id !== data.id)]);
    setDetail(data);
    setDetailError(null);
    select(data.id);
  }

  return (
    <div className="mx-auto w-full min-w-0 max-w-7xl space-y-5">
      <header>
        <Link className="text-sm text-sky-300 underline" to="/market-charts">
          ← Marktüberblick
        </Link>
        <h1 className="mt-2 text-3xl font-semibold">Sektor- und Aktienscanner</h1>
        <p className="mt-2 text-slate-300">
          Sektor-ETF-Zuflüsse vergleichen und Aktien der führenden Sektoren prüfen.
        </p>
        <Link
          className="mt-3 inline-block rounded-lg border border-sky-600 px-4 py-2 text-sky-200 hover:bg-sky-950"
          to="/scanner/gd50"
        >
          Zum GD50-Aktienscanner
        </Link>
      </header>
      {(indexError || detailError?.id === runId) && (
        <div
          role="alert"
          className="space-x-3 rounded-lg border border-amber-800 p-3 text-amber-200"
        >
          <span>{indexError || detailError?.message}</span>
          <button className="underline" onClick={() => setRevision((n) => n + 1)}>
            Erneut laden
          </button>
        </div>
      )}
      {loading ? (
        <p role="status">Datenstände und Läufe werden geladen …</p>
      ) : (
        <ScannerInputs
          datasets={datasets}
          onImport={(data) =>
            setDatasets((prev) => [data, ...prev.filter((item) => item.id !== data.id)])
          }
          onRun={onRun}
        />
      )}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <label className="grid min-w-0 max-w-full gap-1 text-sm">
          Gespeicherten Lauf anzeigen
          <select
            className={control}
            value={runId}
            disabled={!runs.length}
            onChange={(event) => select(event.target.value)}
          >
            {!runId && <option value="">Noch kein Lauf vorhanden</option>}
            {runId && !runs.some((item) => item.id === runId) && (
              <option value={runId}>Ausgewählter Lauf · {runId.slice(0, 8)}</option>
            )}
            {runs.map((item) => (
              <option key={item.id} value={item.id}>
                {date(item.as_of)} · {kind(item.data_kind)} ·{' '}
                {item.universe_scope === 'PARTIAL' ? 'Teiluniversum' : 'Volluniversum'} ·{' '}
                {timestamp(item.created_at)} · {item.id.slice(0, 8)}
              </option>
            ))}
          </select>
        </label>
        {current && (
          <button
            type="button"
            className={action}
            onClick={() => downloadJson(current, `scanner-${current.as_of}-${current.id}.json`)}
          >
            Laufergebnis als JSON herunterladen
          </button>
        )}
      </div>
      {runId && !current && detailError?.id !== runId && (
        <p role="status">Laufergebnis wird geladen …</p>
      )}
      {!loading && !runId && !indexError && (
        <p className="text-slate-400">
          Für die erste Auswertung einen Datenstand importieren und den Scannerlauf starten.
        </p>
      )}
      {current?.result.gd50 && (
        <Link className="text-sky-300 underline" to="/scanner/gd50">
          Dieser Lauf gehört zum GD50-Scanner.
        </Link>
      )}
      {current && !current.result.gd50 && (
        <ScannerResults
          key={current.id}
          detail={current}
          sectorCode={params.get('sector')}
          symbol={params.get('stock')}
          onSelect={(sector, stock) => select(current.id, sector, stock)}
        />
      )}
    </div>
  );
}
