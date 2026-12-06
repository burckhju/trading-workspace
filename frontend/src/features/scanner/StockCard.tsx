import type { RefObject } from 'react';
import { date, number, panel, stockStatuses, timestamp, trend } from './presentation';
import type { RunDetail, ScannerStock } from './types';
import { CandidateHandoff } from './CandidateHandoff';

function Metrics({ items }: { items: [string, string][] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-4 gap-y-3 sm:grid-cols-3 xl:grid-cols-4">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-xs text-slate-400">{label}</dt>
          <dd className="font-medium tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

const qualification = {
  QUALIFIED: 'Qualifiziert',
  NOT_QUALIFIED: 'Nicht qualifiziert',
  NOT_EVALUABLE: 'Nicht auswertbar',
};
const quality = { GOOD: 'Gut', LIMITED: 'Eingeschränkt', INSUFFICIENT: 'Unzureichend' };

export function StockCard({
  stock,
  detail,
  headingRef,
}: {
  stock: ScannerStock;
  detail: RunDetail;
  headingRef: RefObject<HTMLHeadingElement | null>;
}) {
  const price = (v: string | null) => number(v, stock.currency);
  return (
    <section className={panel} aria-labelledby="scanner-stock-card">
      <header>
        <p className="text-sm text-slate-400">Aktienkarte · {stockStatuses[stock.status]}</p>
        <h2
          ref={headingRef}
          tabIndex={-1}
          id="scanner-stock-card"
          className="text-2xl font-semibold"
        >
          {stock.name} ({stock.symbol})
        </h2>
      </header>
      {stock.reasons.length > 0 && (
        <ul className="list-disc pl-5 text-sm text-amber-200">
          {stock.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      )}
      <h3 className="border-t border-slate-800 pt-3 font-semibold">Technische Kennzahlen</h3>
      <Metrics
        items={[
          ['Schlusskurs', price(stock.close)],
          ['GD50', price(stock.sma_50)],
          ['GD200', price(stock.sma_200)],
          ['Rel. Stärke gegen Sektor (60 T)', number(stock.relative_strength_pct_points, 'Pp.')],
          ['52-Wochen-Hoch', price(stock.high_52w)],
          ['Abstand zum 52-Wochen-Hoch', number(stock.distance_high_52w_pct, '%')],
          ['Mittelfristtrend', trend(stock.medium_trend)],
          ['Langfristtrend', trend(stock.long_trend)],
          [
            'Technische Qualifikation',
            stock.technical_qualification ? qualification[stock.technical_qualification] : '—',
          ],
          ['Datenqualität', quality[stock.quality]],
        ]}
      />
      <p className="text-xs text-slate-400">Kursquelle · {stock.price_source ?? 'Nicht belegt'}</p>
      <h3 className="border-t border-slate-800 pt-3 font-semibold">
        Fundamentaldaten und Vergleichsunternehmen
      </h3>
      <Metrics
        items={[
          ['Umsatzwachstum', number(stock.revenue_growth_pct, '%')],
          ['Gewinnwachstum je Aktie', number(stock.eps_growth_pct, '%')],
          ['Erwartetes KGV', number(stock.forward_pe)],
        ]}
      />
      <p className="text-sm">Ausblick · {stock.outlook || 'Nicht belegt'}</p>
      {stock.peers.length ? (
        <table className="w-full max-w-md text-left text-sm">
          <thead>
            <tr>
              <th scope="col">Vergleichsunternehmen</th>
              <th scope="col">Erwartetes KGV</th>
            </tr>
          </thead>
          <tbody>
            {stock.peers.map((peer) => (
              <tr key={peer.symbol} className="border-t border-slate-800">
                <th className="py-1 font-normal" scope="row">
                  {peer.symbol}
                </th>
                <td>{number(peer.forward_pe)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <p className="text-sm text-slate-400">Keine Vergleichsunternehmen belegt.</p>
      )}
      <p className="text-xs text-slate-400">
        Fundamentalquelle · {stock.fundamentals_source ?? 'Nicht belegt'}{' '}
        {stock.fundamentals_period_end && ' · Periode bis ' + date(stock.fundamentals_period_end)}{' '}
        {stock.fundamentals_known_at && ' · Bekannt seit ' + timestamp(stock.fundamentals_known_at)}
      </p>
      <h3 className="border-t border-slate-800 pt-3 font-semibold">Planungsmarken der Aktie</h3>
      <Metrics
        items={[
          ['Einstieg', price(stock.entry)],
          ['Stopp', price(stock.stop)],
          ['Kursziel 1', price(stock.target1)],
          ['Kursziel 2', price(stock.target2)],
          ['Chance-Risiko-Verhältnis bis Ziel 1', number(stock.crv)],
        ]}
      />
      <p className="text-xs text-slate-400">
        Setupquelle · {stock.setup_source ?? 'Nicht belegt'}{' '}
        {stock.setup_as_of && ' · Stand ' + date(stock.setup_as_of)}{' '}
        {stock.setup_known_at && ' · Bekannt seit ' + timestamp(stock.setup_known_at)}
      </p>
      {detail.data_kind === 'MARKET' &&
        (stock.status === 'WATCH' || stock.status === 'PLANNING_SCENARIO') && (
          <CandidateHandoff stock={stock} runId={detail.id} />
        )}
    </section>
  );
}
