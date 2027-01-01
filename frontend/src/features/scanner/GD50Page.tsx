import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { scannerClient, scannerError } from './client';
import { downloadJson } from './downloadJson';
import { GD50Results } from './GD50Results';
import { action, control, date, kind, panel, timestamp } from './presentation';
import { ScannerInputs } from './ScannerInputs';
import type { DatasetSummary, GD50Job, RunDetail, RunSummary } from './types';

const deliveryLabel: Record<string, string> = {
  ACCEPTED: 'angenommen',
  CLAIMED: 'Versuch begonnen',
  REJECTED: 'abgelehnt',
  UNCONFIRMED: 'nicht bestätigt',
  CANCELLED: 'abgebrochen',
  PARTIAL: 'teilweise angenommen',
};

const etfs = ['XLC', 'XLY', 'XLP', 'XLE', 'XLF', 'XLV', 'XLI', 'XLB', 'XLRE', 'XLK', 'XLU'];

export function GD50Page() {
  const [files, setFiles] = useState<File[]>([]);
  const [confirm, setConfirm] = useState(false);
  const [pending, setPending] = useState(false);
  const [statusReady, setStatusReady] = useState(false);
  const [problem, setProblem] = useState('');
  const [job, setJob] = useState<GD50Job>({ state: 'IDLE' });
  const [datasets, setDatasets] = useState<DatasetSummary[]>([]);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [runId, setRunId] = useState('');
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [revision, setRevision] = useState(0);
  const [telegram, setTelegram] = useState<Awaited<
    ReturnType<typeof scannerClient.telegramPreview>
  > | null>(null);
  const [telegramError, setTelegramError] = useState('');
  const [telegramLoading, setTelegramLoading] = useState(false);

  async function loadTelegram() {
    setTelegramLoading(true);
    setTelegramError('');
    try {
      setTelegram(await scannerClient.telegramPreview());
    } catch {
      setTelegramError('Telegram-Vorschau konnte nicht geladen werden.');
    } finally {
      setTelegramLoading(false);
    }
  }
  const started = useRef(false);
  const seenJob = useRef('');
  const locked = useRef(false);
  const stateUnknown = useRef(true);
  useEffect(() => {
    const abort = new AbortController();
    Promise.all([scannerClient.datasets(abort.signal), scannerClient.runs(abort.signal)])
      .then(([imports, history]) => {
        if (abort.signal.aborted) return;
        const list = history.filter((r) => r.method_version.startsWith('gd50-'));
        setDatasets(imports);
        setRuns(list);
        setRunId((prev) => prev || list[0]?.id || '');
      })
      .catch((e: unknown) => {
        if (!abort.signal.aborted)
          setProblem(scannerError(e, 'Laufhistorie konnte nicht geladen werden.'));
      });
    return () => abort.abort();
  }, [revision]);
  useEffect(() => {
    if (!runId) return;
    const abort = new AbortController();
    scannerClient
      .run(runId, abort.signal)
      .then((result) => {
        if (!abort.signal.aborted) setDetail(result);
      })
      .catch((e: unknown) => {
        if (!abort.signal.aborted)
          setProblem(scannerError(e, 'GD50-Ergebnis konnte nicht geladen werden.'));
      });
    return () => abort.abort();
  }, [runId, revision]);
  useEffect(() => {
    const abort = new AbortController();
    let timer: number | undefined;
    async function check() {
      try {
        const data = await scannerClient.collection(abort.signal);
        if (abort.signal.aborted) return;
        stateUnknown.current = false;
        setStatusReady(true);
        setProblem((prev) => (prev.startsWith('Abrufstatus unbekannt') ? '' : prev));
        if (!locked.current) setJob(data);
        if (
          !locked.current &&
          data.state === 'COMPLETE' &&
          data.run_id &&
          data.run_id !== seenJob.current
        ) {
          seenJob.current = data.run_id;
          if (started.current) setRunId(data.run_id);
          setRevision((n) => n + 1);
          started.current = false;
        }
      } catch {
        if (!abort.signal.aborted) {
          stateUnknown.current = true;
          setStatusReady(false);
          setProblem('Abrufstatus unbekannt. Kein neuer Abruf gestartet; bitte erneut laden.');
        }
      }
      if (!abort.signal.aborted && job.state === 'RUNNING')
        timer = window.setTimeout(() => void check(), 3000);
    }
    void check();
    return () => {
      abort.abort();
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [job.state, revision]);
  async function collect(sectorOnly = false) {
    if (
      locked.current ||
      (!sectorOnly && !files.length) ||
      !confirm ||
      stateUnknown.current ||
      job.state === 'RUNNING'
    )
      return;
    locked.current = true;
    setPending(true);
    setProblem('');
    started.current = true;
    try {
      const result = await scannerClient.collect(sectorOnly ? [] : files, sectorOnly);
      setJob(result);
      if (result.state === 'COMPLETE' && result.run_id) {
        seenJob.current = result.run_id;
        setRunId(result.run_id);
        setRevision((n) => n + 1);
        started.current = false;
      }
    } catch (reason) {
      started.current = false;
      setProblem(
        reason instanceof Error
          ? reason.message
          : 'Abrufstart nicht bestätigt. Bitte Status prüfen.',
      );
    } finally {
      locked.current = false;
      setPending(false);
    }
  }
  function onRun(data: RunDetail) {
    setRuns((prev) => [data, ...prev.filter((r) => r.id !== data.id)]);
    setDetail(data);
    setRunId(data.id);
  }
  const current = detail?.id === runId ? detail : null;
  const positiveEtfs =
    current?.result.gd50?.sectors.filter((s) => s.selected).map((s) => s.etf) ?? [];
  const suggestedEtfs = positiveEtfs.length
    ? etfs.filter((etf) => positiveEtfs.includes(etf))
    : etfs;
  const setup = (
    <section id="gd50-data" className={panel} aria-label="GD50-Datenbeschaffung">
      <h2 className="text-xl font-semibold">Neuen Tagesstand auswerten</h2>
      <p className="text-sm text-slate-300">
        Die Kursbeschaffung nutzt ausschließlich den eingerichteten EODHD-Zugang und das bestätigte
        enthaltene Tarifbudget. Keine Zusatzverträge. Einmaliger Abruf je gespeichertem
        Originalbestand; keine laufende Web-Abfrage.
      </p>
      <details className="text-sm">
        <summary className="cursor-pointer text-sky-300">
          {positiveEtfs.length
            ? 'Originalbestände der positiven Sektoren herunterladen'
            : 'Originalbestände der 11 Sektor-ETFs herunterladen'}
        </summary>
        <p className="my-2 text-slate-400">
          Die tagesaktuellen Originaldateien von State Street speichern und gemeinsam auswählen. Nur
          positive Sektoren werden bis auf Aktienebene abgefragt; fehlende oder unklare Bestände
          bleiben sichtbar.
        </p>
        <div className="flex flex-wrap gap-2">
          {suggestedEtfs.map((t) => (
            <a
              target="_blank"
              rel="noreferrer"
              key={t}
              className={action}
              href={`https://www.ssga.com/library-content/products/fund-data/etfs/us/holdings-daily-us-en-${t.toLowerCase()}.xlsx`}
            >
              {t} XLSX
            </a>
          ))}
        </div>
      </details>
      <label className="grid gap-1 text-sm">
        State Street Originalbestände (XLSX, 1 bis 11 Dateien desselben Stichtags)
        <input
          type="file"
          className={control}
          multiple
          accept=".xlsx"
          disabled={pending || job.state === 'RUNNING'}
          onChange={(event) => setFiles(Array.from(event.target.files ?? []))}
        />
      </label>
      <p className="text-xs text-slate-400">
        {files.length} Datei(en) ausgewählt. Keine einzelnen Aktien oder Kurse eintippen.
      </p>
      <label className="flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          checked={confirm}
          onChange={(e) => setConfirm(e.target.checked)}
          disabled={pending || job.state === 'RUNNING'}
        />
        <span>
          Privater Gebrauch der bereitgestellten Originalbestände und des vorhandenen EODHD-Tarifs;
          Abruf jetzt starten.
        </span>
      </label>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className={action}
          disabled={pending || !statusReady || job.state === 'RUNNING' || !confirm}
          onClick={() => void collect(true)}
        >
          1. Sektoren ohne Bestandsdateien vergleichen
        </button>
        <button
          type="button"
          className={action}
          disabled={
            pending ||
            !statusReady ||
            job.state === 'RUNNING' ||
            !confirm ||
            !files.length ||
            files.length > 11
          }
          onClick={() => void collect()}
        >
          Sektoren und Aktien auswerten
        </button>
      </div>
      {job.state !== 'IDLE' && (
        <div
          role={job.state === 'FAILED' ? 'alert' : 'status'}
          className={`space-y-1 rounded-lg border p-3 ${job.state === 'FAILED' ? 'border-amber-700 text-amber-200' : 'border-slate-700 text-sky-200'}`}
        >
          <p>{job.phase}</p>
          {job.as_of && (
            <p className="text-xs">
              Stichtag {date(job.as_of)} · {job.processed ?? 0}/{job.expected ?? 0} Aktien
              bearbeitet · {job.call_units ?? 0} API-Kontingenteinheiten
            </p>
          )}
          {job.selected_sectors?.length ? (
            <p className="text-xs">Positive Sektoren: {job.selected_sectors.join(', ')}</p>
          ) : null}
          {job.state === 'COMPLETE' && job.run_id && (
            <button className="underline" onClick={() => setRunId(job.run_id ?? '')}>
              Gespeicherten Lauf öffnen
            </button>
          )}
        </div>
      )}
      {problem && (
        <div role="alert" className="rounded-lg border border-red-800 p-3 text-red-200">
          {problem}{' '}
          <button
            type="button"
            className="ml-2 underline"
            onClick={() => setRevision((n) => n + 1)}
          >
            Erneut laden
          </button>
        </div>
      )}
      <details className="text-sm">
        <summary className="cursor-pointer text-sky-300">
          Alternativ: vorhandenen Kursdatenstand importieren oder erneut auswerten
        </summary>
        <div className="mt-3">
          <ScannerInputs
            method="GD50"
            datasets={datasets}
            onImport={(data) =>
              setDatasets((prev) => [data, ...prev.filter((d) => d.id !== data.id)])
            }
            onRun={onRun}
          />
        </div>
      </details>
    </section>
  );
  return (
    <main className="mx-auto w-full min-w-0 max-w-7xl space-y-5">
      <header>
        <Link to="/market-charts" className="text-sm text-sky-300 underline">
          ← Marktüberblick
        </Link>
        <h1 className="mt-2 text-3xl font-semibold">Sektor- und Aktienscanner · GD50</h1>
        <p className="mt-2 text-slate-300">
          Starke US-Sektoren finden, frische Ausbrüche nach einem Tief erkennen und Kursverläufe
          vergleichen.
        </p>
        <Link to="/scanner" className="mt-3 inline-block text-sm text-sky-300 underline">
          Zum bisherigen ETF-Zufluss-Scanner
        </Link>
        {current && (
          <a className="ml-4 inline-block text-sm text-sky-300 underline" href="#gd50-data">
            Neuen Tagesstand auswerten
          </a>
        )}
      </header>
      {!current && setup}

      <div className="flex flex-wrap items-end justify-between gap-3">
        <label className="grid gap-1 text-sm">
          Gespeicherten GD50-Lauf anzeigen
          <select className={control} value={runId} onChange={(e) => setRunId(e.target.value)}>
            {!runId && <option value="">Noch kein GD50-Lauf vorhanden</option>}
            {runId && !runs.some((r) => r.id === runId) && (
              <option value={runId}>Aktueller Lauf</option>
            )}
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                {date(r.as_of)} · {kind(r.data_kind)} · {timestamp(r.created_at)}
              </option>
            ))}
          </select>
        </label>
        {current && (
          <button
            className={action}
            onClick={() => downloadJson(current, `gd50-${current.as_of}.json`)}
          >
            Ergebnis als JSON
          </button>
        )}
      </div>
      {current ? (
        <GD50Results key={current.id} detail={current} />
      ) : (
        <p className="text-slate-400">
          {runId
            ? 'Laufergebnis wird geladen …'
            : 'Sobald der erste Lauf gespeichert ist, erscheinen hier Sektorvergleich, Kandidaten und Kursverläufe.'}
        </p>
      )}
      {current && setup}
      <section className={panel} aria-label="Telegram-Tagesinfo Aktien">
        <h2 className="font-semibold">Telegram-Tagesinfo Aktien</h2>
        <p className="mt-2 text-sm text-slate-300">
          Separater Bericht ab 07:00 Uhr nach US-Handelstagen. Er nutzt vorhandene Scannerläufe und
          verursacht keine zusätzlichen Kursabrufe. Fehlende aktuelle Auswertungen werden
          ausdrücklich gemeldet.
        </p>
        <button
          className={action + ' mt-3'}
          disabled={telegramLoading}
          onClick={() => void loadTelegram()}
        >
          {telegramLoading ? 'Vorschau wird geladen …' : 'Telegram-Vorschau und Versandstatus'}
        </button>
        {telegramError && (
          <p role="alert" className="mt-2 text-red-300">
            {telegramError}
          </p>
        )}
        {telegram && (
          <div className="mt-3 space-y-2 text-sm">
            <p>
              {telegram.enabled ? 'Aktienbericht aktiviert' : 'Aktienbericht nicht aktiviert'} ·
              kein Versand durch diese Vorschau
            </p>
            {telegram.last && (
              <p>
                Letzter Versandversuch: {date(telegram.last.local_date)} ·{' '}
                {deliveryLabel[telegram.last.status] ?? 'unbekannt'} (
                {telegram.last.chunks_accepted}/{telegram.last.chunks_total} von Telegram
                angenommen)
              </p>
            )}
            <pre className="whitespace-pre-wrap break-words rounded bg-slate-950 p-3 font-sans">
              {telegram.preview}
            </pre>
          </div>
        )}
      </section>
    </main>
  );
}
