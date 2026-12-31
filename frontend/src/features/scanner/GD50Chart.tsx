import { useEffect, useRef, useState } from 'react';
import { date, number } from './presentation';
import type { GD50Stock, GD50Point } from './types';

const H = 260;
const left = 60;
const right = 18;
const top = 20;
const bottom = 38;

function segments(
  points: GD50Point[],
  key: 'close' | 'gd50',
  x: (i: number) => number,
  y: (v: number) => number,
) {
  let open = false;
  return points
    .map((point, i) => {
      const value = point[key];
      if (value === null || !Number.isFinite(Number(value))) {
        open = false;
        return '';
      }
      const command = open ? 'L' : 'M';
      open = true;
      return `${command}${x(i)} ${y(Number(value))}`;
    })
    .join(' ');
}

export function GD50Chart({ stock }: { stock: GD50Stock }) {
  const [window, setWindow] = useState(80);
  const [offset, setOffset] = useState(0);
  const chartRef = useRef<SVGSVGElement>(null);
  const [W, setWidth] = useState(720);
  useEffect(() => {
    const node = chartRef.current;
    if (!node || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(([entry]) => {
      if (entry && entry.contentRect.width > 0)
        setWidth(Math.max(260, Math.floor(entry.contentRect.width)));
    });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  const points = stock.chart.slice(-window);
  const index = Math.max(0, points.length - 1 - offset);
  const selected = points[index];
  const values = points
    .flatMap((p) => [p.close, p.gd50])
    .filter((v) => v !== null)
    .map(Number);
  if (!selected || !values.length) return <p>Kein belegter Kursverlauf verfügbar.</p>;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = Math.max((max - min) * 0.08, min * 0.002, 0.01);
  const low = min - pad;
  const high = max + pad;
  const x = (n: number) => left + (n * (W - left - right)) / Math.max(points.length - 1, 1);
  const y = (v: number) => top + ((high - v) / (high - low)) * (H - top - bottom);
  const marker = (day: string | null, color: string, label: string) => {
    const i = points.findIndex((p) => p.date === day);
    if (i < 0 || points[i].close === null) return null;
    return (
      <g>
        <line x1={x(i)} x2={x(i)} y1={top} y2={H - bottom} stroke={color} strokeDasharray="4 4" />
        <circle cx={x(i)} cy={y(Number(points[i].close))} r={5} fill={color}>
          <title>
            {label} {date(points[i].date)}
          </title>
        </circle>
      </g>
    );
  };
  return (
    <section
      aria-label={`Kursverlauf ${stock.symbol}`}
      className="rounded-lg border border-slate-700 bg-slate-950/60 p-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">{stock.symbol} · Schlusskurs und GD50 (USD)</h3>
        <div className="flex gap-2" aria-label="Zeitraum">
          {[20, 50, 80].map((n) => (
            <button
              type="button"
              key={n}
              onClick={() => {
                setWindow(n);
                setOffset(0);
              }}
              aria-pressed={window === n}
              className={`rounded border px-2 py-1 text-xs ${window === n ? 'border-sky-400 bg-sky-950 text-sky-200' : 'border-slate-700'}`}
            >
              {n} T
            </button>
          ))}
        </div>
      </div>
      <div className="my-2 flex flex-wrap gap-3 text-xs">
        <span className="text-teal-300">● Schlusskurs</span>
        <span className="text-amber-300">● GD50</span>
        <span className="text-rose-300">● Tief</span>
        <span className="text-sky-300">● Ausbruch</span>
      </div>
      <svg
        ref={chartRef}
        viewBox={`0 0 ${W} ${H}`}
        className="block h-[260px] w-full"
        role="img"
        aria-label={`Tages-Schlusskurs und GD50 für ${stock.symbol}, ${date(points[0].date)} bis ${date(points[points.length - 1].date)}`}
      >
        {Array.from({ length: 5 }, (_, i) => {
          const v = low + (i * (high - low)) / 4;
          return (
            <g key={i}>
              <line x1={left} x2={W - right} y1={y(v)} y2={y(v)} stroke="#334155" />
              <text x={left - 7} y={y(v) + 4} textAnchor="end" fill="#cbd5e1" fontSize="11">
                {number(String(v))}
              </text>
            </g>
          );
        })}
        <path d={segments(points, 'close', x, y)} fill="none" stroke="#5eead4" strokeWidth="2.5" />
        <path d={segments(points, 'gd50', x, y)} fill="none" stroke="#fbbf24" strokeWidth="2" />
        {marker(stock.low_date, '#fda4af', 'Tief')}
        {marker(stock.signal_date, '#7dd3fc', 'Ausbruch')}
        <line
          x1={x(index)}
          x2={x(index)}
          y1={top}
          y2={H - bottom}
          stroke="#f8fafc"
          strokeOpacity=".7"
        />
        {selected.close !== null && (
          <circle cx={x(index)} cy={y(Number(selected.close))} r={4} fill="#f8fafc" />
        )}
        {[0, Math.floor((points.length - 1) / 2), points.length - 1]
          .filter((v, i, a) => a.indexOf(v) === i)
          .map((i) => (
            <text
              key={i}
              x={x(i)}
              y={H - 14}
              textAnchor={i === 0 ? 'start' : i === points.length - 1 ? 'end' : 'middle'}
              fill="#cbd5e1"
              fontSize="11"
            >
              {date(points[i].date)}
            </text>
          ))}
      </svg>
      <label className="grid gap-1 text-xs text-slate-300">
        Handelstag im Kursverlauf
        <input
          type="range"
          min={0}
          max={points.length - 1}
          value={index}
          onChange={(e) => setOffset(points.length - 1 - Number(e.target.value))}
        />
      </label>
      <p className="mt-2 text-sm tabular-nums" aria-live="polite">
        {date(selected.date)} · Schluss {number(selected.close, 'USD')} · GD50{' '}
        {number(selected.gd50, 'USD')}
      </p>
    </section>
  );
}
