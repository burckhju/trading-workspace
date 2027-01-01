import { useEffect, useRef, useState } from 'react';
import { date, panel, sectorName } from './presentation';
import type { DecimalValue, SectorComparisonPeriod, SectorComparisonSeries } from './types';

const colors: Record<string, string> = {
  '10': '#fbbf24', // energy
  '15': '#e879f9',
  '20': '#fb923c',
  '25': '#38bdf8',
  '30': '#a3e635',
  '35': '#5eead4',
  '40': '#c4b5fd',
  '45': '#818cf8',
  '50': '#f87171',
  '55': '#fde68a',
  '60': '#f9a8d4',
};
const color = (row: SectorComparisonSeries) => (row.sector ? colors[row.sector] : '#f8fafc');
const label = (row: SectorComparisonSeries) =>
  row.sector ? sectorName(row.sector) : 'Vergleichsindex';
const format = (v: DecimalValue, unit = '%') => {
  if (v === null) return '—';
  const n = Number(v);
  if (n !== 0 && Math.abs(n) < 0.001) return (n > 0 ? '+' : '−') + '<0,001 ' + unit;
  return (
    new Intl.NumberFormat('de-DE', {
      maximumFractionDigits: Math.abs(n) < 0.01 ? 3 : 2,
      signDisplay: 'exceptZero',
    }).format(n) +
    ' ' +
    unit
  );
};

function returnClass(value: DecimalValue) {
  return value === null
    ? 'text-slate-400'
    : Number(value) > 0
      ? 'text-teal-300'
      : Number(value) < 0
        ? 'text-rose-300'
        : 'text-slate-200';
}

function ComparisonChart({
  period,
  visible,
}: {
  period: SectorComparisonPeriod;
  visible: SectorComparisonSeries[];
}) {
  const ref = useRef<SVGSVGElement>(null);
  const [width, setWidth] = useState(720);
  const [position, setPosition] = useState(period.dates.length - 1);
  useEffect(() => {
    if (!ref.current || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(([entry]) => {
      if (entry?.contentRect.width) setWidth(Math.max(250, Math.floor(entry.contentRect.width)));
    });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  const index = Math.min(position, period.dates.length - 1);
  const H = 300;
  const left = 55;
  const right = 12;
  const top = 18;
  const bottom = 40;
  const points = visible
    .flatMap((series) => series.points)
    .filter((point): point is string => point !== null)
    .map(Number);
  const low = Math.min(0, ...points);
  const high = Math.max(0, ...points);
  const pad = Math.max((high - low) * 0.08, 0.2);
  const x = (n: number) =>
    left + (n * (width - left - right)) / Math.max(1, period.dates.length - 1);
  const y = (v: number) => top + ((high + pad - v) / (high - low + 2 * pad)) * (H - top - bottom);
  return (
    <div className="min-w-0 rounded-xl border border-slate-700 bg-slate-950/60 p-3">
      {!points.length && (
        <p className="text-sm text-amber-300">Keine belegbaren Kurven im gewählten Umfang.</p>
      )}
      <svg
        ref={ref}
        viewBox={`0 0 ${width} ${H}`}
        className="block h-[300px] w-full"
        role="img"
        aria-label={`Sektorverläufe in Prozent über ${period.sessions} US-Handelstage`}
      >
        {Array.from({ length: 5 }, (_, i) => {
          const v = low - pad + (i * (high - low + 2 * pad)) / 4;
          return (
            <g key={i}>
              <line x1={left} x2={width - right} y1={y(v)} y2={y(v)} stroke="#334155" />
              <text x={left - 5} y={y(v) + 4} textAnchor="end" fill="#cbd5e1" fontSize="10">
                {format(String(v))}
              </text>
            </g>
          );
        })}
        <line
          x1={left}
          x2={width - right}
          y1={y(0)}
          y2={y(0)}
          stroke="#94a3b8"
          strokeDasharray="3 4"
        />
        {visible.map((row) => {
          let open = false;
          const path = row.points
            .map((point, i) => {
              if (point === null) {
                open = false;
                return '';
              }
              const prefix = open ? 'L' : 'M';
              open = true;
              return `${prefix}${x(i)} ${y(Number(point))}`;
            })
            .join(' ');
          return (
            <g key={row.symbol}>
              <path
                d={path}
                fill="none"
                stroke={color(row)}
                strokeWidth={row.sector ? 2 : 2.5}
                strokeDasharray={row.sector ? undefined : '6 4'}
              >
                <title>
                  {label(row)} · {row.symbol}
                </title>
              </path>
              {row.points[index] != null && (
                <circle cx={x(index)} cy={y(Number(row.points[index]))} r="3" fill={color(row)} />
              )}
            </g>
          );
        })}
        <line
          x1={x(index)}
          x2={x(index)}
          y1={top}
          y2={H - bottom}
          stroke="#e2e8f0"
          strokeOpacity=".6"
        />
        {[0, Math.floor((period.dates.length - 1) / 2), period.dates.length - 1].map((i) => (
          <text
            key={i}
            x={x(i)}
            y={H - 12}
            textAnchor={i === 0 ? 'start' : i === period.dates.length - 1 ? 'end' : 'middle'}
            fill="#cbd5e1"
            fontSize="10"
          >
            {date(period.dates[i])}
          </text>
        ))}
      </svg>
      <label className="grid gap-1 text-xs text-slate-300">
        Handelstag im Sektorvergleich
        <input
          type="range"
          min={0}
          max={period.dates.length - 1}
          value={index}
          onChange={(e) => setPosition(Number(e.target.value))}
        />
      </label>
      <p className="mt-2 text-sm text-slate-300">
        Stand am {date(period.dates[index])} · relativ zum gemeinsamen Start
      </p>
      <div className="mt-2 grid grid-cols-2 gap-1 sm:grid-cols-3 lg:grid-cols-4" aria-live="polite">
        {visible.map((row) => (
          <span
            key={row.symbol}
            className="flex items-center justify-between gap-2 text-xs tabular-nums"
          >
            <span style={{ color: color(row) }}>{row.symbol}</span>
            <span>{format(row.points[index] ?? null)}</span>
          </span>
        ))}
      </div>
    </div>
  );
}

export function SectorComparison({ periods }: { periods: SectorComparisonPeriod[] }) {
  const [selected, setSelected] = useState(20);
  const [hidden, setHidden] = useState<string[]>([]);
  const period = periods.find((p) => p.sessions === selected) ?? periods[0];
  if (!period)
    return (
      <p className="text-sm text-slate-400">
        Keine ausreichend lange belegte Sektorhistorie verfügbar.
      </p>
    );
  const sectors = period.series.filter((r) => r.sector !== null);
  const eligible = sectors
    .filter((r) => r.return_pct !== null)
    .sort(
      (a, b) => Number(b.return_pct) - Number(a.return_pct) || a.symbol.localeCompare(b.symbol),
    );
  const missing = sectors.filter((r) => r.return_pct === null);
  const winners = eligible.filter((r) => Number(r.return_pct) > 0);
  const losers = eligible.filter((r) => Number(r.return_pct) < 0);
  const unchanged = eligible.length - winners.length - losers.length;
  const benchmark = period.series.find((r) => r.sector === null);
  const beat = eligible.filter((r) => r.relative_pp !== null && Number(r.relative_pp) > 0).length;
  return (
    <section className={panel} aria-label="Sektor-Kursvergleich">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">Sektoren: Gewinner und Verlierer</h2>
          <p className="text-sm text-slate-400">
            US-Sektor-ETFs · gemeinsamer Start 0 % · split- und ausschüttungsbereinigte
            USD-Schlusskurse
          </p>
        </div>
        <div className="flex flex-wrap gap-1" aria-label="Zeitraum Sektoren">
          {[5, 20, 60, 120].map((n) => (
            <button
              type="button"
              key={n}
              disabled={!periods.some((p) => p.sessions === n)}
              aria-pressed={period.sessions === n}
              onClick={() => setSelected(n)}
              className={`rounded-lg border px-3 py-1.5 text-sm disabled:opacity-40 ${period.sessions === n ? 'border-sky-400 bg-sky-950 text-sky-200' : 'border-slate-700'}`}
            >
              {n} Handelstage
            </button>
          ))}
        </div>
      </div>
      <p className="text-sm text-slate-300">
        {date(period.dates[0])} bis {date(period.dates[period.dates.length - 1])} ·{' '}
        {eligible.length}/11 Sektoren vollständig belegbar · {benchmark?.symbol ?? 'Referenz'}{' '}
        {format(benchmark?.return_pct ?? null)}.
      </p>
      <div className="grid gap-2 sm:grid-cols-3">
        <div className="rounded-lg border border-teal-900 bg-teal-950/25 p-3">
          <p className="text-sm text-teal-300">Gewinner · {winners.length}</p>
          <p className="mt-1 font-semibold">
            {winners[0]
              ? label(winners[0]) + ' ' + format(winners[0].return_pct)
              : 'Keine belegten Gewinner'}
          </p>
          <p className="text-xs text-slate-400">
            {winners.map((r) => r.symbol).join(' · ') || '—'}
          </p>
        </div>
        <div className="rounded-lg border border-rose-900 bg-rose-950/25 p-3">
          <p className="text-sm text-rose-300">Verlierer · {losers.length}</p>
          <p className="mt-1 font-semibold">
            {losers.length
              ? label(losers[losers.length - 1]) +
                ' ' +
                format(losers[losers.length - 1].return_pct)
              : 'Keine belegten Verlierer'}
          </p>
          <p className="text-xs text-slate-400">{losers.map((r) => r.symbol).join(' · ') || '—'}</p>
        </div>
        <div className="rounded-lg border border-slate-700 bg-slate-950/50 p-3">
          <p className="text-sm text-slate-300">Relative Stärke</p>
          <p className="mt-1 font-semibold">
            {benchmark?.return_pct != null
              ? `${beat}/${eligible.length} stärker als ${benchmark.symbol}`
              : 'Referenz nicht beurteilbar'}
          </p>
          <p className="text-xs text-slate-400">
            {unchanged} unverändert · {missing.length} mit Datenlücken
          </p>
        </div>
      </div>
      {missing.length > 0 && (
        <p className="text-sm text-amber-300">
          Ohne Rang bei Datenlücken: {missing.map((r) => r.symbol).join(', ')}. Keine
          Fortschreibung.
        </p>
      )}
      <ComparisonChart
        key={period.sessions}
        period={period}
        visible={period.series.filter((row) => !hidden.includes(row.symbol))}
      />
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm text-slate-400">
          Kurven ein-/ausblenden · Rangliste bleibt vollständig
        </p>
        <button
          type="button"
          onClick={() => setHidden([])}
          className="text-sm text-sky-300 underline"
        >
          Alle Kurven
        </button>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
        {period.series.map((row) => (
          <button
            type="button"
            key={row.symbol}
            aria-pressed={!hidden.includes(row.symbol)}
            onClick={() =>
              setHidden((prev) =>
                prev.includes(row.symbol)
                  ? prev.filter((s) => s !== row.symbol)
                  : [...prev, row.symbol],
              )
            }
            className={`flex items-center gap-2 rounded-lg border p-2 text-left text-xs ${hidden.includes(row.symbol) ? 'opacity-50 border-slate-800' : 'border-slate-600'}`}
          >
            <span className="block h-1 w-5 shrink-0" style={{ backgroundColor: color(row) }} />
            <span>
              {label(row)} <span className="text-slate-400">{row.symbol}</span>
            </span>
          </button>
        ))}
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm tabular-nums">
          <caption className="sr-only">Sektorrangliste im gewählten Zeitraum</caption>
          <thead className="border-b border-slate-600 text-xs text-slate-400">
            <tr>
              <th className="p-2">Rang</th>
              <th className="p-2">Sektor</th>
              <th className="p-2 text-right">Entwicklung</th>
              <th className="p-2 text-right">ggü. {benchmark?.symbol ?? 'Referenz'}</th>
              <th className="p-2 text-right">Belegte Tage</th>
            </tr>
          </thead>
          <tbody>
            {[...eligible, ...missing].map((row) => (
              <tr key={row.symbol} className="border-b border-slate-800">
                <td className="p-2">{row.return_pct !== null ? eligible.indexOf(row) + 1 : '—'}</td>
                <th scope="row" className="p-2 font-normal">
                  <span
                    className="mr-2 inline-block h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: color(row) }}
                  />
                  {label(row)} <span className="text-xs text-slate-400">{row.symbol}</span>
                </th>
                <td className={`p-2 text-right font-semibold ${returnClass(row.return_pct)}`}>
                  {format(row.return_pct)}
                </td>
                <td className="p-2 text-right">{format(row.relative_pp, 'Pp.')}</td>
                <td className="p-2 text-right text-xs text-slate-400">
                  {row.valid_sessions}/{period.dates.length}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-slate-400">
        Nur lückenlose Reihen werden gewertet. Positiv/negativ bedeutet absolute Entwicklung; die
        relative Stärke ist eine separate Differenz in Prozentpunkten. Der Aktienfilter bleibt
        unabhängig beim 20-Tages-Signal.
      </p>
    </section>
  );
}
