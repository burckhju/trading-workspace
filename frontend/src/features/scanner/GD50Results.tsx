import { useState } from 'react';
import { GD50Chart } from './GD50Chart';
import { SectorComparison } from './SectorComparison';
import { date, kind, number, panel, sectorName, timestamp } from './presentation';
import type { DecimalValue, RunDetail } from './types';

function pct(v: DecimalValue) {
  if (v === null) return '—';
  const n = Number(v);
  return (
    new Intl.NumberFormat('de-DE', {
      maximumFractionDigits: Math.abs(n) < 0.005 ? 3 : 2,
      signDisplay: 'exceptZero',
    }).format(n) + ' %'
  );
}
const statusLabels = {
  RECOVERY: 'Erholung',
  CROSS_ONLY: 'Nur Kreuzung',
  NO_SIGNAL: 'Kein frisches Signal',
  NOT_EVALUABLE: 'Nicht beurteilbar',
};

export function GD50Results({ detail }: { detail: RunDetail }) {
  const [sector, setSector] = useState('');
  const [selectedSymbol, setSelectedSymbol] = useState('');
  const result = detail.result.gd50;
  if (!result) return <p role="alert">Dieser Lauf enthält keine GD50-Auswertung.</p>;
  const signals = result.stocks.filter((s) => s.status === 'RECOVERY' || s.status === 'CROSS_ONLY');
  const filtered = signals.filter((s) => !sector || s.sector === sector);
  const stock = filtered.find((s) => s.symbol === selectedSymbol) ?? filtered[0];
  const selected = result.sectors.filter((s) => s.selected);
  const checked = result.stocks.filter((s) => s.status !== 'NOT_EVALUABLE').length;
  const max = Math.max(1, ...result.sectors.map((s) => Math.abs(Number(s.return_20 ?? 0))));
  return (
    <>
      <section className={panel} aria-label="GD50-Überblick">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xl font-semibold">Markt und Chancen · {date(detail.as_of)}</h2>
          <span
            className={`rounded-full border px-3 py-1 text-sm ${result.complete ? 'border-teal-600 text-teal-200' : 'border-amber-600 text-amber-200'}`}
          >
            {result.complete
              ? 'Auswahl vollständig ausgewertet'
              : 'Auswahl teilweise / Datenlücken'}
          </span>
        </div>
        <p
          className={
            detail.data_kind === 'SYNTHETIC'
              ? 'font-semibold text-amber-300'
              : 'text-sm text-slate-300'
          }
        >
          {kind(detail.data_kind)} · abgeschlossene US-Handelssitzung · SPY-Referenz:{' '}
          {pct(result.benchmark_return_20)}
        </p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ['Positive Sektoren', `${selected.length}/11`],
            ['Aktien geprüft', `${checked}/${result.stocks.length}`],
            ['Erholungen', String(signals.filter((s) => s.status === 'RECOVERY').length)],
            ['Weitere Kreuze', String(signals.filter((s) => s.status === 'CROSS_ONLY').length)],
          ].map(([label, v]) => (
            <div key={label} className="rounded-lg border border-slate-700 bg-slate-950/70 p-3">
              <p className="text-xs text-slate-400">{label}</p>
              <p className="text-2xl font-semibold text-sky-200">{v}</p>
            </div>
          ))}
        </div>
        <p className="text-sm text-slate-300">
          Positive 20-Tages-Entwicklung filtert die Sektoren. Die Kursanalyse ist eine Beobachtung,
          keine Kaufempfehlung oder Orderfreigabe.
        </p>
      </section>
      {detail.sector_comparison && (
        <SectorComparison key={detail.id} periods={detail.sector_comparison.periods} />
      )}
      <section className={panel} aria-label="Sektorentwicklung">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xl font-semibold">Aktienauswahl nach Sektoren (20 T)</h2>
          <button className="text-sm text-sky-300 underline" onClick={() => setSector('')}>
            Alle Kandidaten anzeigen
          </button>
        </div>
        <p className="text-sm text-slate-400">
          Balken: 20 Sitzungen · ausschüttungs- und splitbereinigte ETF-Kurse. Ein Sektor ist
          auswählbar, um die Kandidaten zu filtern.
        </p>
        <div className="space-y-2">
          {result.sectors.map((s) => (
            <button
              type="button"
              key={s.sector}
              aria-pressed={sector === s.sector}
              onClick={() => {
                setSector(s.sector);
                setSelectedSymbol('');
              }}
              className={`grid w-full gap-1 rounded-lg border p-2 text-left sm:grid-cols-[minmax(9rem,1fr)_minmax(9rem,1.3fr)_minmax(8rem,1fr)] sm:items-center ${sector === s.sector ? 'border-sky-400 bg-sky-950/40' : 'border-slate-800 hover:border-slate-600'}`}
            >
              <span className="font-medium">
                {sectorName(s.sector)} <span className="text-xs text-slate-400">{s.etf}</span>
              </span>
              <span className="flex items-center gap-2">
                <span className="relative block h-3 flex-1 overflow-hidden rounded bg-slate-800">
                  <span className="absolute left-1/2 top-0 h-full w-px bg-slate-400" />
                  {s.return_20 !== null && (
                    <span
                      className={`absolute top-0 h-full ${Number(s.return_20) > 0 ? 'bg-teal-400' : 'bg-rose-400'}`}
                      style={{
                        width: `${(Math.abs(Number(s.return_20)) / max) * 50}%`,
                        left:
                          Number(s.return_20) > 0
                            ? '50%'
                            : `${50 - (Math.abs(Number(s.return_20)) / max) * 50}%`,
                      }}
                    />
                  )}
                </span>
                <span className="w-20 text-right tabular-nums">{pct(s.return_20)}</span>
              </span>
              <span className="text-xs text-slate-300">
                5T {pct(s.return_5)} · 60T {pct(s.return_60)}
                <br />
                {s.selected ? (
                  <span className="text-teal-300">
                    {s.checked}/{s.expected ?? '?'} geprüft · {s.signals} Signale{' '}
                    {!s.membership_complete && ' · Bestand offen'}
                  </span>
                ) : s.evaluability === 'MISSING' ? (
                  <span className="text-amber-300">Daten fehlen</span>
                ) : (
                  'Nicht ausgewählt'
                )}
              </span>
            </button>
          ))}
        </div>
        <details className="text-sm">
          <summary className="cursor-pointer text-sky-300">
            Sektor-GD50, relative Stärke und Bestandsbelege
          </summary>
          <ul className="mt-2 space-y-2">
            {result.sectors.map((s) => (
              <li key={s.etf}>
                <strong>{s.etf}</strong> · Abstand zum GD50 {pct(s.distance_gd50)} · ggü. SPY{' '}
                {s.relative_20 === null ? '—' : number(s.relative_20, 'Pp.')} ·{' '}
                {s.reason ?? s.source ?? 'Kursquelle fehlt'}
                <br />
                <span className="break-words text-slate-400">
                  {s.membership_source ?? 'Kein stichtagsgleicher Bestandsbeleg.'}
                </span>
              </li>
            ))}
          </ul>
        </details>
      </section>
      <section className={panel} aria-label="Beobachtungskandidaten">
        <h2 className="text-xl font-semibold">
          Beobachtungskandidaten {sector ? '· ' + sectorName(sector) : ''}
        </h2>
        {!filtered.length ? (
          <p className="text-slate-300">
            {result.complete
              ? 'Keine frischen GD50-Ausbrüche im gewählten Umfang.'
              : 'Keine belegten Signale im auswertbaren Teil. Datenlücken beachten.'}
          </p>
        ) : (
          <>
            <div className="grid gap-2 md:grid-cols-2">
              {filtered.map((s) => (
                <button
                  type="button"
                  key={s.symbol}
                  aria-pressed={s.symbol === stock?.symbol}
                  onClick={() => setSelectedSymbol(s.symbol)}
                  className={`rounded-lg border p-3 text-left ${stock?.symbol === s.symbol ? 'border-sky-400 bg-sky-950/40' : 'border-slate-700'}`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <span className="font-semibold">
                      {s.symbol} · {s.name}
                    </span>
                    <span className={s.status === 'RECOVERY' ? 'text-teal-300' : 'text-amber-300'}>
                      {statusLabels[s.status]}
                    </span>
                  </div>
                  <span className="text-xs text-slate-400">
                    {sectorName(s.sector)} · Kreuz {s.signal_date ? date(s.signal_date) : '—'}
                  </span>
                  <div className="mt-2 grid grid-cols-3 gap-2 text-sm tabular-nums">
                    <span>
                      Schluss
                      <br />
                      {number(s.close, '$')}
                    </span>
                    <span>
                      GD50
                      <br />
                      {number(s.gd50, '$')}
                    </span>
                    <span>
                      Abstand
                      <br />
                      {pct(s.distance)}
                    </span>
                  </div>
                </button>
              ))}
            </div>
            {stock && (
              <div className="space-y-3">
                <GD50Chart key={stock.symbol} stock={stock} />
                <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-950/50 p-3 sm:grid-cols-4 text-sm">
                  <div>
                    Tief
                    <br />
                    <strong>
                      {stock.low_date ? date(stock.low_date) : '—'} · {number(stock.low, '$')}
                    </strong>
                  </div>
                  <div>
                    Erholung
                    <br />
                    <strong>{pct(stock.recovery)}</strong>
                  </div>
                  <div>
                    GD50 · 5 T<br />
                    <strong>{pct(stock.gd50_change_5)}</strong>
                  </div>
                  <div>
                    Tage unter GD50
                    <br />
                    <strong>{stock.below_sessions ?? '—'}</strong>
                  </div>
                </div>
                <p className="text-sm text-slate-300">
                  {stock.reason}{' '}
                  {stock.gd50_change_5 !== null && Number(stock.gd50_change_5) < 0
                    ? 'GD50 fällt noch.'
                    : ''}{' '}
                  {stock.distance !== null && Number(stock.distance) > 2
                    ? 'Abstand zum GD50 bereits über 2 %.'
                    : ''}
                </p>
                <details className="text-sm">
                  <summary className="cursor-pointer text-sky-300">Signalbelege</summary>
                  <p>
                    Kreuzkurs {number(stock.signal_close, 'USD')} · damaliger GD50{' '}
                    {number(stock.signal_gd50, 'USD')} · vorheriger Rückgang {pct(stock.drawdown)} ·
                    Volumenfaktor {number(stock.volume_ratio)} (verkürzte Sitzung beachten).
                  </p>
                  <p className="break-words text-slate-400">
                    {stock.source ?? 'Keine Quelle belegt.'}
                  </p>
                </details>
              </div>
            )}
          </>
        )}
        <details className="text-sm">
          <summary className="cursor-pointer text-sky-300">
            Vollständige Prüfliste ({result.stocks.length})
          </summary>
          <div className="mt-2 max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-900">
                <tr>
                  {['Aktie', 'Sektor', 'Status', 'Abstand', 'Begründung'].map((h) => (
                    <th key={h} className="p-2">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.stocks.map((s) => (
                  <tr key={s.symbol} className="border-t border-slate-800">
                    <th scope="row" className="p-2">
                      {s.symbol}
                    </th>
                    <td className="p-2">{sectorName(s.sector)}</td>
                    <td className="p-2">{statusLabels[s.status]}</td>
                    <td className="p-2">{pct(s.distance)}</td>
                    <td className="p-2">{s.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>
      <section className={panel}>
        <details>
          <summary className="cursor-pointer font-semibold text-sky-300">
            Methode und Herkunft
          </summary>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
            <li>
              11 Sektor-ETFs · Auswahl 20-Tages-Rendite strikt über null · relative Stärke zu SPY.
            </li>
            <li>
              Kreuz innerhalb der letzten 5 abgeschlossenen Sitzungen: vorher ≤ eigener GD50, danach
              &gt; eigener GD50, aktuell weiterhin darüber.
            </li>
            <li>
              Erholung: mindestens 3 Sitzungen vorher unter/auf GD50, Schlusstief in den 20
              Sitzungen davor mindestens 5 % unter früherem 20-Sitzungs-Hoch, aktuell mindestens 3 %
              über Tief.
            </li>
            <li>
              Aktienkurse splitbereinigt; getrennte vollständig adjustierte ETF-Renditen. Keine
              fortgeschriebenen Lücken.
            </li>
            <li>
              Quelle: {detail.source} · Kenntnisstand {timestamp(detail.known_at)} · Methode{' '}
              {detail.method_version}
            </li>
          </ul>
        </details>
      </section>
    </>
  );
}
