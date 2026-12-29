import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import type { OperationalPosition } from '../types';
import { useEvidenceExpiry } from '../hooks/useEvidenceExpiry';
import { ProductDates } from '../../product/deadlineExitListing';
import { PositionChecks, PositionEvidence } from '../components/PositionChecks';
import { PositionStatus, QuoteStatus } from '../components/PositionStatus';
import { unrealizedPnlReason } from '../../trade/services/valuationQualification';
import {
  positionHint,
  positionRules,
  defaultPositionsView,
  formatUnits,
  hasAlert,
  hasDataProblem,
  money,
  numberLabel,
  pnlClass,
  positionPnl,
  portfolioTotals,
  positionFilters,
  positionSorts,
  positionTone,
  readPositionsView,
  savePositionsView,
  timeLabel,
  visiblePositions,
  type PositionFilter,
  type PositionSort,
  type PositionsView,
} from '../services/positionsView';

const rowBorders = {
  critical: 'border-l-rose-400',
  attention: 'border-l-amber-400',
  data: 'border-l-slate-600',
  ok: 'border-l-emerald-500',
};
const control =
  'rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus-visible:outline-2 focus-visible:outline-sky-300 disabled:opacity-50';

const selectedPositionKey = 'workspace-selected-position-v1';
function readSelectedPosition() {
  try {
    return sessionStorage.getItem(selectedPositionKey);
  } catch {
    return null;
  }
}

export function OpenPositionsPanel({
  positions: snapshot,
  signalsLoading = false,
}: {
  positions: OperationalPosition[];
  signalsLoading?: boolean;
}) {
  const positions = useEvidenceExpiry(snapshot);
  const [view, setView] = useState(readPositionsView);
  const [selected, setSelected] = useState(readSelectedPosition);
  const panel = useRef<HTMLElement>(null);
  const restoredFocus = useRef(false);
  useEffect(() => savePositionsView(view), [view]);
  const filtered = useMemo(() => visiblePositions(positions, view), [positions, view]);
  const totals = useMemo(() => portfolioTotals(positions), [positions]);
  const rules = positions.flatMap(positionRules).filter((r) => r.price !== null);
  const checked = rules.filter(
    ({ rule }) => rule?.status === 'CHECKED' || rule?.status === 'TRIGGERED',
  ).length;
  const pages = Math.max(1, Math.ceil(filtered.length / view.pageSize));
  const page = Math.min(view.page, pages);
  const displayed = filtered.slice((page - 1) * view.pageSize, page * view.pageSize);
  useEffect(() => {
    if (restoredFocus.current || positions.length === 0) return;
    restoredFocus.current = true;
    if (!selected) return;
    const link = Array.from(
      panel.current?.querySelectorAll<HTMLAnchorElement>('[data-position-link]') ?? [],
    ).find((entry) => entry.dataset.positionLink === selected);
    link?.focus({ preventScroll: true });
    link?.scrollIntoView?.({ block: 'nearest' });
  }, [positions, selected]);
  function remember(positionId: string) {
    setSelected(positionId);
    try {
      sessionStorage.setItem(selectedPositionKey, positionId);
    } catch {
      /* Optional view context. */
    }
  }
  function change(update: Partial<PositionsView>) {
    setView((v) => ({ ...v, ...update, page: 1 }));
  }
  function sortBy(sort: PositionSort) {
    change({ sort, descending: view.sort === sort ? !view.descending : false });
  }
  function header(label: string, sort: PositionSort, classes = '') {
    return (
      <th
        scope="col"
        className={`p-3 text-left font-medium ${classes}`}
        aria-sort={view.sort === sort ? (view.descending ? 'descending' : 'ascending') : undefined}
      >
        <button
          type="button"
          onClick={() => sortBy(sort)}
          className="rounded py-1 focus-visible:outline-2 focus-visible:outline-sky-300"
        >
          {label}{' '}
          <span aria-hidden="true">
            {view.sort === sort ? (view.descending ? '▼' : '▲') : '↕'}
          </span>
        </button>
      </th>
    );
  }
  return (
    <section ref={panel} aria-labelledby="open-positions-heading" className="min-w-0 space-y-4">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="open-positions-heading" className="text-xl font-semibold text-white">
            Offene Positionen · {positions.length}
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            <span className={rules.length > checked ? 'text-amber-200' : 'text-slate-300'}>
              {checked} von {rules.length} Stop-/Zielregeln geprüft
            </span>{' '}
            · {positions.filter((p) => p.market_value !== null).length} von {positions.length}{' '}
            bewertet
          </p>
        </div>
        <p className="text-sm text-slate-300">
          {positions.filter(hasAlert).length} mit fachlichen Hinweisen ·{' '}
          {positions.filter(hasDataProblem).length} mit Datenproblemen
        </p>
      </header>
      <details className="rounded-xl border border-slate-700 bg-slate-900/60 p-3">
        <summary className="cursor-pointer text-sm text-slate-200">
          Bewertungssummen je Währung · gesamter offener Bestand
        </summary>
        <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {totals.map(([currency, total]) => (
            <div key={currency} className="rounded-lg border border-slate-700 p-3 text-sm">
              <h3 className="font-semibold">{currency}</h3>
              <p>
                Marktwert: {total.valued ? `${formatUnits(total.value)} ${currency}` : '—'} ·{' '}
                {total.valued}/{total.count} bewertet
              </p>
              <p>
                Nicht realisierter Brutto-G/V:{' '}
                {total.pnlCount ? `${formatUnits(total.pnl, 2, true)} ${currency}` : '—'} ·{' '}
                {total.pnlCount}/{total.count} verfügbar
              </p>
              <p className="text-amber-200">{total.indicative} Bewertungen indikativ / veraltet</p>
              <p className="text-xs text-slate-400">
                Ältester berücksichtigter Kurs: {timeLabel(total.oldest)} · {total.unknownTime}{' '}
                Kurszeitpunkte unbekannt
              </p>
            </div>
          ))}
        </div>
        <p className="mt-2 text-xs text-slate-400">
          Keine Währungsumrechnung. Fehlende Werte zählen nicht als Null. Summen sind bei
          unvollständiger Abdeckung Teilsummen; nicht aktuelle Bewertungen bleiben indikativ. Filter
          verändern diese Bestandssummen nicht.
        </p>
      </details>
      <div className="rounded-xl border border-slate-700 bg-slate-900/40 p-3">
        <div className="flex flex-wrap gap-2 sm:gap-3">
          <label className="min-w-0 basis-full text-sm sm:min-w-56 sm:flex-1">
            <span className="mb-1 block text-slate-300">Position suchen</span>
            <input
              type="search"
              value={view.query}
              maxLength={200}
              onChange={(e) => change({ query: e.target.value })}
              placeholder="Produkt, WKN, ISIN oder Basiswert"
              className={`${control} w-full min-w-0`}
            />
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-slate-300">Sortierung</span>
            <select
              value={view.sort}
              onChange={(e) => change({ sort: e.target.value as PositionSort })}
              className={control}
            >
              {Object.entries(positionSorts).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-slate-300">Reihenfolge</span>
            <select
              value={view.descending ? 'desc' : 'asc'}
              onChange={(e) => change({ descending: e.target.value === 'desc' })}
              className={control}
            >
              <option value="asc">Aufsteigend</option>
              <option value="desc">Absteigend</option>
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-slate-300">Zeilen pro Seite</span>
            <select
              value={view.pageSize}
              onChange={(e) => change({ pageSize: Number(e.target.value) as 25 | 50 | 100 })}
              className={control}
            >
              {[25, 50, 100].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
        </div>
        <div role="group" aria-label="Positionsfilter" className="mt-3 flex flex-wrap gap-2">
          {Object.entries(positionFilters).map(([key, label]) => (
            <button
              key={key}
              type="button"
              aria-pressed={view.filter === key}
              onClick={() => change({ filter: key as PositionFilter })}
              className={`${control} ${view.filter === key ? 'border-sky-400 bg-sky-950 text-sky-100' : ''}`}
            >
              {label}
            </button>
          ))}
          <button
            type="button"
            onClick={() => {
              setSelected(null);
              try {
                sessionStorage.removeItem(selectedPositionKey);
              } catch {
                /* Optional view context. */
              }
              setView({ ...defaultPositionsView });
            }}
            className={control}
          >
            Ansicht zurücksetzen
          </button>
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <p role="status" aria-live="polite">
          {filtered.length} Treffer von {positions.length} offenen Positionen · Seite {page} von{' '}
          {pages}
        </p>
        {signalsLoading && (
          <p className="text-sky-200">
            Positionssignale werden ergänzt … Noch fehlende Signale gelten nicht als unauffällig.
          </p>
        )}
      </div>
      <details className="text-xs leading-5 text-slate-300">
        <summary className="cursor-pointer">Farben und Prüfstatus verstehen</summary>
        Rot markiert einen bestätigten kritischen Hinweis, Gelb eine offene Entscheidung oder
        unsichere Prüfung. Blau kennzeichnet Informationen und indikative Bewertungen, Grün eine
        erfolgreiche Prüfung und Grau fehlende Nachweise. Plus und Minus beim G/V zeigen das
        Ergebnis. Bewertungskurse sind keine Handelssignale. Bei Stop und Ziel gilt der
        Optionsschein, abweichende Regeln nennen den Basiswert.
      </details>
      {filtered.length === 0 ? (
        <p className="rounded-xl border border-slate-700 p-5">
          {positions.length === 0
            ? 'Keine offenen Positionen vorhanden.'
            : 'Keine Position entspricht der Suche und dem Filter.'}
        </p>
      ) : (
        <div
          role="region"
          aria-label="Positionstabelle, horizontal und vertikal scrollbar"
          tabIndex={0}
          className="max-h-[70vh] min-w-0 overflow-auto rounded-xl border border-slate-700 focus-visible:outline-2 focus-visible:outline-sky-300"
        >
          <table className="w-full border-separate border-spacing-0 text-sm text-slate-200">
            <caption className="sr-only">
              Offene Positionen. Spaltenüberschriften sind sortierbar. Fehlende Werte bleiben
              zuletzt; Geldwerte werden nach Währung gruppiert, nicht umgerechnet.
            </caption>
            <thead className="sticky top-0 z-20 bg-slate-900 text-slate-300">
              <tr>
                {header('Produkt', 'product', 'sticky left-0 z-30 min-w-40 bg-slate-900')}
                {header('Status', 'attention')}
                {header('Stück', 'quantity')}
                {header('Bewertungskurs', 'quote')}
                {header('Marktwert', 'value')}
                {header('Nicht realisierter G/V', 'pnl')}
                <th scope="col" className="p-3 text-left font-medium">
                  Stop / Ziel
                </th>
                <th scope="col" className="bg-slate-900 p-3 text-left font-medium">
                  Aktionen
                </th>
              </tr>
            </thead>
            <tbody>
              {displayed.map((p) => (
                <tr
                  key={p.position_id}
                  data-position-id={p.position_id}
                  aria-selected={selected === p.position_id || undefined}
                  className={`group ${selected === p.position_id ? 'bg-sky-950/20' : ''}`}
                >
                  <th
                    scope="row"
                    className={`sticky left-0 z-10 min-w-40 max-w-56 border-b border-b-slate-800 border-l-4 ${rowBorders[positionTone(p)]} bg-slate-950 p-3 text-left font-normal group-hover:bg-slate-900`}
                  >
                    <span className="block font-semibold text-white">
                      {p.underlying_name ?? p.underlying_symbol ?? 'Basiswert unbekannt'}
                    </span>
                    <span className="block text-xs text-slate-300 [overflow-wrap:anywhere]">
                      {p.product_name}
                    </span>
                    <span className="block text-xs text-slate-400">
                      {p.product_wkn || p.product_isin}
                    </span>
                    <PositionEvidence position={p} />
                  </th>
                  <td className="min-w-44 border-b border-slate-800 p-3 text-xs">
                    <PositionStatus position={p} />
                    <p className="mt-1">
                      <ProductDates warrantId={p.product_id} dates={p.product_dates} compact />
                    </p>
                    {positionHint(p) && <p className="mt-1 text-slate-200">{positionHint(p)}</p>}
                  </td>
                  <td className="border-b border-slate-800 p-3 text-right tabular-nums">
                    {p.open_quantity.toLocaleString('de-DE')}
                    <span className="mt-1 block whitespace-nowrap text-xs text-slate-400">
                      Ø Einstand
                    </span>
                    <span className="block whitespace-nowrap text-xs">
                      {numberLabel(p.average_entry_price)}{' '}
                      {p.position_basis?.currency_status === 'KNOWN'
                        ? p.position_basis.cost_basis_currency
                        : '· Währung offen'}
                    </span>
                  </td>
                  <td className="min-w-40 border-b border-slate-800 p-3">
                    <div className="mb-1 font-medium tabular-nums">
                      {p.valuation_price
                        ? numberLabel(p.valuation_price) + ' ' + (p.valuation_currency ?? '')
                        : 'Kein Kurswert'}
                    </div>
                    <QuoteStatus position={p} />
                    <span className="mt-1 block text-xs text-slate-400">
                      {p.quote_observed_at && /(?:Z|[+-]\d{2}:\d{2})$/i.test(p.quote_observed_at)
                        ? timeLabel(p.quote_observed_at)
                        : 'Zeit unbekannt'}
                      {p.quote_source === 'SPARCERO' && ' · Data by Sparcero'}
                    </span>
                  </td>
                  <td className="whitespace-nowrap border-b border-slate-800 p-3 text-right tabular-nums">
                    {money(p.market_value, p.valuation_currency)}
                  </td>
                  <td
                    className={`whitespace-nowrap border-b border-slate-800 p-3 text-right font-medium tabular-nums ${pnlClass(positionPnl(p))}`}
                  >
                    {money(positionPnl(p), p.valuation_currency, true)}
                    {positionPnl(p) === null && (
                      <span className="mt-1 block max-w-64 whitespace-normal text-xs font-normal text-slate-400">
                        {unrealizedPnlReason(p.unrealized_pnl_reason)}
                      </span>
                    )}
                  </td>
                  <td className="min-w-36 border-b border-slate-800 p-3">
                    <PositionChecks position={p} />
                  </td>
                  <td className="min-w-32 border-b border-slate-800 p-3 text-xs">
                    <div className="flex flex-col items-start gap-2">
                      <Link
                        to={`${p.target.split('#')[0]}#trade-risk`}
                        data-position-link={p.position_id}
                        onClick={() => remember(p.position_id)}
                        className="rounded text-sky-200 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-sky-300"
                      >
                        Überwachung
                      </Link>
                      <Link
                        to={`${p.target.split('#')[0]}#trade-overview`}
                        onClick={() => remember(p.position_id)}
                        className="rounded text-slate-100 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-sky-300"
                      >
                        Trade öffnen
                      </Link>
                      <Link
                        to={`${p.target.split('#')[0]}#sale-capture`}
                        onClick={() => remember(p.position_id)}
                        className="rounded border border-sky-800 bg-sky-950/40 px-2 py-1 text-sky-100 focus-visible:outline-2 focus-visible:outline-sky-300"
                      >
                        Verkauf erfassen
                      </Link>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <nav
        aria-label="Positionsseiten"
        className="flex flex-wrap items-center justify-between gap-3 text-sm"
      >
        <span>
          {filtered.length
            ? `${(page - 1) * view.pageSize + 1}–${Math.min(page * view.pageSize, filtered.length)} von ${filtered.length}`
            : '0 Treffer'}
        </span>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={page === 1}
            onClick={() => setView((v) => ({ ...v, page: page - 1 }))}
            className={control}
          >
            Vorherige Seite
          </button>
          <button
            type="button"
            disabled={page === pages}
            onClick={() => setView((v) => ({ ...v, page: page + 1 }))}
            className={control}
          >
            Nächste Seite
          </button>
        </div>
      </nav>
    </section>
  );
}
