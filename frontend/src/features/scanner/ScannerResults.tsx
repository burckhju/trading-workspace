import { useEffect, useRef } from 'react';
import { StockCard } from './StockCard';
import {
  date,
  flow,
  kind,
  number,
  panel,
  sectorName,
  stockStatuses,
  timestamp,
  trend,
} from './presentation';
import type { RunDetail } from './types';

const contextLabels = {
  FAVORABLE: 'Günstig',
  CAUTIOUS: 'Vorsichtig',
  NEUTRAL: 'Neutral',
  UNFAVORABLE: 'Ungünstig',
  NOT_EVALUABLE: 'Nicht auswertbar',
};
interface Props {
  detail: RunDetail;
  sectorCode: string | null;
  symbol: string | null;
  onSelect: (sector: string, symbol?: string) => void;
}
export function ScannerResults({ detail, sectorCode, symbol, onSelect }: Props) {
  const result = detail.result;
  const study = result.study;
  const sector = sectorCode
    ? result.sectors.find((item) => item.sector === sectorCode)
    : (result.sectors.find((item) => item.selected) ?? result.sectors[0]);
  const stocks = result.stocks.filter((stock) => stock.sector === sector?.sector);
  const stock = stocks.find((item) => item.symbol === symbol);
  const stockListHeading = useRef<HTMLHeadingElement>(null);
  const cardHeading = useRef<HTMLHeadingElement>(null);
  const focus = useRef<'stocks' | 'card' | null>(null);
  useEffect(() => {
    if (focus.current === 'card') cardHeading.current?.focus();
    if (focus.current === 'stocks') stockListHeading.current?.focus();
    focus.current = null;
  }, [sectorCode, symbol]);

  return (
    <>
      <section className={panel} aria-label="Laufkontext">
        <div className="flex flex-wrap justify-between gap-4">
          <div>
            <p className="text-sm text-slate-400">Auswertung zum {date(result.as_of)}</p>
            <h2 className="text-xl font-semibold">
              Marktumfeld · {contextLabels[result.market_context]}
            </h2>
            <p className="text-sm">
              {result.benchmark_symbol === 'SPY'
                ? 'SPY · ETF-Stellvertreter für den S&P 500'
                : 'SPX · S&P-500-Index'}
            </p>
          </div>
          <div>
            <p
              className={
                detail.data_kind === 'SYNTHETIC' ? 'font-semibold text-amber-300' : 'font-semibold'
              }
            >
              {kind(detail.data_kind)}
            </p>
            <p>
              {detail.universe_scope === 'COMPLETE' ? 'Volluniversum' : 'Teiluniversum'} ·{' '}
              {detail.member_count} von {detail.expected_member_count} Aktien erfasst
            </p>
            <p className="text-sm text-slate-400">Kenntnisstand {timestamp(result.known_at)}</p>
          </div>
        </div>
        {study ? (
          <div className="space-y-1 text-sm">
            <p>
              {study.evaluated_count} von {study.denominator} Aktien technisch auswertbar ·{' '}
              {study.not_evaluable.length} erfasste Aktien ohne Bewertung · {study.excluded.length}{' '}
              aus der Auswahl ausgeschlossen
            </p>
            <p>
              Technisch qualifiziert ohne Zuflussfilter {study.without_flow.length} · mit
              Zuflussfilter {study.with_flow?.length ?? 'offen'}
            </p>
            {study.gaps.length > 0 && (
              <p className="text-amber-200">
                Historischer Vergleich gesperrt.{' '}
                {study.gaps.includes('HISTORY_RIGHTS_UNCONFIRMED') &&
                  'Die Nutzungsrechte sind ungeklärt. '}
                {study.gaps.some((gap) => gap.startsWith('MISSING_PUBLICATION_')) &&
                  'Für ETF-Flüsse fehlen Meldezeiten. '}
                {study.gaps.some((gap) => gap.startsWith('MISSING_PRIOR_AUM_')) &&
                  'Das Fondsvermögen vor dem Zeitraum ist unzureichend belegt. '}
                Der Laufexport enthält alle Prüfgründe.
              </p>
            )}
          </div>
        ) : (
          <p className="text-sm text-slate-400">Archivlauf ohne gespeicherte Vergleichsgruppen.</p>
        )}
        {result.reasons.length > 0 && (
          <ul className="list-disc space-y-1 pl-5 text-sm text-amber-200">
            {result.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        )}
        <details className="text-sm">
          <summary className="cursor-pointer text-sky-300">Datenquelle und Modellversion</summary>
          <dl className="mt-2 grid gap-1 text-slate-300">
            <div>
              <dt className="inline font-semibold">Quelle </dt>
              <dd className="inline break-words">{detail.source}</dd>
            </div>
            <div>
              <dt className="inline font-semibold">Datenstand (SHA-256) </dt>
              <dd className="inline break-all">{detail.sha256}</dd>
            </div>
            <div>
              <dt className="inline font-semibold">Scanner </dt>
              <dd className="inline">{result.model_version}</dd>
            </div>
            <div>
              <dt className="inline font-semibold">Kandidatenmodell </dt>
              <dd className="inline">{result.candidate_model_version ?? 'Nicht verfügbar'}</dd>
            </div>
            <div>
              <dt className="inline font-semibold">Laufkennung </dt>
              <dd className="inline break-all">{detail.id}</dd>
            </div>
          </dl>
        </details>
      </section>
      <section className={panel} aria-labelledby="scanner-sectors">
        <h2 id="scanner-sectors" className="text-xl font-semibold">
          Sektorranking
        </h2>
        <p className="text-sm text-slate-400">
          Bis zu drei Sektoren mit dem höchsten positiven ETF-Nettozufluss über 20 Handelstage
          kommen in die Auswahl. Zuflüsse in USD. Die relative Stärke misst die Kursentwicklung über
          60 Handelstage gegenüber {result.benchmark_symbol} in Prozentpunkten.
        </p>
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Sektoren nach ETF-Zufluss"
        >
          <table className="w-full text-left text-sm">
            <thead className="text-slate-400">
              <tr>
                {[
                  'Rang',
                  'Sektor / ETF',
                  'Zufluss 20 T',
                  'Zufluss 5 T',
                  '20 T / Fondsvermögen',
                  'Rel. Stärke',
                  'Langfristtrend',
                  'Auswahl',
                ].map((label) => (
                  <th key={label} scope="col" className="p-2">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {result.sectors.map((row) => (
                <tr
                  key={row.sector}
                  className={
                    'border-t border-slate-800 ' +
                    (row.sector === sector?.sector ? 'bg-sky-950/40' : '')
                  }
                >
                  <td className="p-2 tabular-nums">{row.rank ?? '—'}</td>
                  <th scope="row" className="p-2">
                    <button
                      type="button"
                      className="text-left text-sky-300 underline"
                      aria-pressed={row.sector === sector?.sector}
                      onClick={() => {
                        if (row.sector === sectorCode && !symbol) stockListHeading.current?.focus();
                        else focus.current = 'stocks';
                        onSelect(row.sector);
                      }}
                    >
                      {sectorName(row.sector)}
                    </button>
                    <span className="block text-xs font-normal">{row.etf}</span>
                  </th>
                  <td
                    className="whitespace-nowrap p-2 tabular-nums"
                    title={number(row.flow_20d_usd, 'USD')}
                  >
                    {flow(row.flow_20d_usd)}
                  </td>
                  <td
                    className="whitespace-nowrap p-2 tabular-nums"
                    title={number(row.flow_5d_usd, 'USD')}
                  >
                    {flow(row.flow_5d_usd)}
                  </td>
                  <td className="p-2">{number(row.flow_20d_pct_aum, '%')}</td>
                  <td className="p-2">{number(row.relative_strength_pct_points, 'Pp.')}</td>
                  <td className="p-2">{trend(row.long_trend)}</td>
                  <td className={row.selected ? 'p-2 text-emerald-300' : 'p-2 text-slate-400'}>
                    {row.rank === null ? 'Rang offen' : row.selected ? 'In Auswahl' : 'Außerhalb'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className={panel} aria-labelledby="scanner-stocks">
        <h2
          id="scanner-stocks"
          ref={stockListHeading}
          tabIndex={-1}
          className="text-xl font-semibold"
        >
          Aktien{sector ? ' · ' + sectorName(sector.sector) : ''}
        </h2>
        {sector ? (
          <>
            <p className="text-sm text-slate-400">
              {stocks.length} erfasste Aktien in diesem Sektor · Zuflussquelle{' '}
              {sector.flow_sources.join(', ') || 'nicht verfügbar'}
            </p>
            {sector.reasons.length > 0 && (
              <ul className="list-disc pl-5 text-sm text-amber-200">
                {sector.reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            )}
            {stocks.length ? (
              <div
                className="overflow-x-auto"
                tabIndex={0}
                role="region"
                aria-label="Aktien im ausgewählten Sektor"
              >
                <table className="w-full text-left text-sm">
                  <thead className="text-slate-400">
                    <tr>
                      {['Aktie', 'Auswahlstatus', 'Stärke ggü. ' + sector.etf, 'Begründung'].map(
                        (label) => (
                          <th key={label} scope="col" className="p-2">
                            {label}
                          </th>
                        ),
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {stocks.map((row) => (
                      <tr
                        key={row.symbol}
                        className={
                          'border-t border-slate-800 align-top ' +
                          (row === stock ? 'bg-sky-950/40' : '')
                        }
                      >
                        <th scope="row" className="p-2">
                          <button
                            className="text-left text-sky-300 underline"
                            type="button"
                            aria-pressed={row === stock}
                            onClick={() => {
                              if (row === stock) cardHeading.current?.focus();
                              else focus.current = 'card';
                              onSelect(sector.sector, row.symbol);
                            }}
                          >
                            {row.name} ({row.symbol})
                          </button>
                        </th>
                        <td className="p-2">{stockStatuses[row.status]}</td>
                        <td className="p-2">{number(row.relative_strength_pct_points, 'Pp.')}</td>
                        <td className="p-2">{row.reasons[0] ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p>Für diesen Sektor enthält der Datenstand keine Aktien.</p>
            )}
          </>
        ) : (
          <p>Zum ausgewählten Sektor liegen in diesem Lauf keine Ergebnisse vor.</p>
        )}
      </section>
      {stock && (
        <StockCard key={stock.symbol} stock={stock} detail={detail} headingRef={cardHeading} />
      )}
      {symbol && !stock && (
        <p role="status">Diese Aktie ist in der gewählten Sektoransicht nicht enthalten.</p>
      )}
    </>
  );
}
