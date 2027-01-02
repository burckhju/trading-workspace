import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { scannerClient } from './client';
import { ScannerPage } from './ScannerPage';
import type { DatasetSummary, RunDetail, ScannerStock, Sector } from './types';

vi.mock('./client', async (original) => ({
  ...(await original<typeof import('./client')>()),
  scannerClient: {
    datasets: vi.fn(),
    runs: vi.fn(),
    run: vi.fn(),
    import: vi.fn(),
    start: vi.fn(),
    matches: vi.fn(),
    handoff: vi.fn(),
  },
}));

const ds: DatasetSummary = {
  id: 'data1',
  as_of: '2026-11-30',
  known_at: '2026-11-30T23:00:00Z',
  source: 'Testquelle',
  created_at: '2026-12-01T00:00:00Z',
  sha256: 'abcdef',
  data_kind: 'SYNTHETIC',
  universe_scope: 'PARTIAL',
  expected_member_count: 503,
  member_count: 1,
};
const sector: Sector = {
  sector: '30',
  etf: 'XLP',
  rank: 1,
  selected: true,
  flow_5d_usd: '2500000',
  flow_20d_usd: '4000000',
  flow_20d_pct_aum: '0.7',
  relative_strength_pct_points: '7',
  long_trend: 'POSITIVE',
  flow_sources: ['Testquelle'],
  reasons: [],
};
const stock: ScannerStock = {
  name: 'Beispielfirma',
  symbol: 'DEMO',
  sector: '30',
  currency: 'USD',
  status: 'PLANNING_SCENARIO',
  technical_qualification: 'QUALIFIED',
  medium_trend: 'POSITIVE',
  long_trend: 'POSITIVE',
  relative_strength_pct_points: '4',
  close: '100',
  sma_50: '91',
  sma_200: '80',
  high_52w: '102',
  distance_high_52w_pct: '-1.96',
  quality: 'GOOD',
  price_source: 'Kursquelle',
  revenue_growth_pct: '10',
  eps_growth_pct: '20',
  outlook: 'Stabile Prognose',
  forward_pe: '22',
  peers: [{ symbol: 'PEER', forward_pe: '24' }],
  fundamentals_source: 'Quartalsbericht',
  fundamentals_known_at: null,
  fundamentals_period_end: null,
  entry: '100',
  stop: '90',
  target1: '125',
  target2: null,
  crv: '2.5',
  setup_source: 'Test-Setup',
  setup_known_at: null,
  setup_as_of: null,
  reasons: ['Kriterien erfüllt.'],
};
const detail: RunDetail = {
  ...ds,
  id: 'run1',
  dataset_id: ds.id,
  as_of: ds.as_of,
  created_at: ds.created_at,
  method_version: '1.0',
  data_kind: ds.data_kind,
  universe_scope: ds.universe_scope,
  expected_member_count: 503,
  member_count: 1,
  result: {
    model_version: '1.0',
    as_of: ds.as_of,
    known_at: ds.known_at,
    benchmark_symbol: 'SPY',
    market_context: 'FAVORABLE',
    candidate_model_version: '1.0',
    reasons: [],
    stocks: [stock],
    sectors: [
      sector,
      {
        ...sector,
        sector: '55',
        etf: 'XLU',
        selected: false,
        rank: null,
        flow_20d_usd: null,
        reasons: ['Zuflussdaten fehlen.'],
      },
    ],
  },
};

function open(url = '/scanner') {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <ScannerPage />
    </MemoryRouter>,
  );
}
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(scannerClient.datasets).mockResolvedValue([ds]);
  vi.mocked(scannerClient.runs).mockResolvedValue([detail]);
  vi.mocked(scannerClient.run).mockResolvedValue(detail);
});

describe('Sektor- und Aktienscanner', () => {
  it('öffnet einen archivierten Lauf, zeigt Datenlücken und bleibt bis zur Bedienung lesend', async () => {
    open('/scanner?run=run1');
    expect(await screen.findByText('SPY · ETF-Stellvertreter für den S&P 500')).toBeInTheDocument();
    expect(screen.getByText('Teiluniversum · 1 von 503 Aktien erfasst')).toBeInTheDocument();
    expect(screen.getByText('Archivlauf ohne gespeicherte Vergleichsgruppen.')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Versorger' }));
    expect(screen.getByText('Zuflussdaten fehlen.')).toBeInTheDocument();
    expect(
      screen.getByText('Für diesen Sektor enthält der Datenstand keine Aktien.'),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Basiskonsum' }));
    fireEvent.click(screen.getByRole('button', { name: 'Beispielfirma (DEMO)' }));
    const card = screen.getByRole('region', { name: 'Beispielfirma (DEMO)' });
    expect(within(card).getByText('Chance-Risiko-Verhältnis bis Ziel 1')).toBeInTheDocument();
    expect(within(card).getByText('2,5')).toBeInTheDocument();
    expect(within(card).getByText('PEER')).toBeInTheDocument();
    expect(within(card).queryByRole('button', { name: /Handelsidee/ })).not.toBeInTheDocument();
    expect(scannerClient.start).not.toHaveBeenCalled();
    expect(scannerClient.import).not.toHaveBeenCalled();
  });

  it('unterscheidet technische Gruppen, offene Auswahl und fehlende Rechte', async () => {
    vi.mocked(scannerClient.run).mockResolvedValue({
      ...detail,
      result: {
        ...detail.result,
        study: {
          denominator: 503,
          evaluated_count: 1,
          not_evaluable: [],
          excluded: [],
          without_flow: ['DEMO'],
          with_flow: null,
          gaps: ['PARTIAL_UNIVERSE', 'HISTORY_RIGHTS_UNCONFIRMED', 'MISSING_PUBLICATION_XLE'],
        },
      },
    });
    open('/scanner?run=run1');
    expect(await screen.findByText(/1 von 503 Aktien technisch auswertbar/)).toBeInTheDocument();
    expect(screen.getByText(/ohne Zuflussfilter 1 · mit Zuflussfilter offen/)).toBeInTheDocument();
    expect(screen.getByText(/Nutzungsrechte sind ungeklärt/)).toHaveTextContent(
      'Für ETF-Flüsse fehlen Meldezeiten.',
    );
    expect(scannerClient.start).not.toHaveBeenCalled();
  });

  it('benötigt einen ausdrücklichen Import und separaten Laufstart', async () => {
    vi.mocked(scannerClient.datasets).mockResolvedValue([]);
    vi.mocked(scannerClient.runs).mockResolvedValue([]);
    vi.mocked(scannerClient.import).mockResolvedValue(ds);
    vi.mocked(scannerClient.start).mockResolvedValue(detail);
    open();
    expect(await screen.findByRole('button', { name: 'Scannerlauf starten' })).toBeDisabled();
    const file = new File(['{"schema_version":"1"}'], 'daten.json', { type: 'application/json' });
    Object.defineProperty(file, 'text', { value: () => Promise.resolve('{"schema_version":"1"}') });
    fireEvent.change(screen.getByLabelText('Datenstand importieren (JSON)'), {
      target: { files: [file] },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Datei importieren' }));
    await screen.findByText('Datenstand gespeichert und für den nächsten Lauf ausgewählt.');
    expect(scannerClient.import).toHaveBeenCalledWith({ schema_version: '1' });
    expect(scannerClient.start).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Scannerlauf starten' }));
    await waitFor(() => expect(scannerClient.start).toHaveBeenCalledWith('data1'));
    expect(await screen.findByRole('heading', { name: 'Sektorranking' })).toBeInTheDocument();
  });

  it('öffnet eine echte Handelsidee nur nach gezielter Zuordnung und Bestätigung', async () => {
    const realRun: RunDetail = { ...detail, data_kind: 'MARKET' };
    vi.mocked(scannerClient.run).mockResolvedValue(realRun);
    const choice = {
      underlying_id: 'stock-id',
      listing_id: 'listing-id',
      name: 'Lokaler Basiswert',
      ticker: 'DEMO',
      mic: 'XNYS',
      isin: 'US0000000000',
    };
    vi.mocked(scannerClient.matches).mockResolvedValue({ choices: [choice], candidate_id: null });
    vi.mocked(scannerClient.handoff).mockResolvedValue({ ...choice, candidate_id: 'idea-id' });
    open('/scanner?run=run1&sector=30&stock=DEMO');
    const inspect = await screen.findByRole('button', { name: 'Lokalen Basiswert zuordnen' });
    expect(scannerClient.matches).not.toHaveBeenCalled();
    fireEvent.click(inspect);
    const submit = await screen.findByRole('button', { name: 'Als Handelsidee übernehmen' });
    expect(submit).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Lokale Aktie und Handelsplatz'), {
      target: { value: 'listing-id' },
    });
    expect(scannerClient.handoff).not.toHaveBeenCalled();
    fireEvent.click(submit);
    expect(
      await screen.findByRole('link', { name: 'Handelsidee im Workspace öffnen' }),
    ).toHaveAttribute('href', '/candidates?candidate=idea-id');
    expect(scannerClient.handoff).toHaveBeenCalledWith('run1', 'DEMO', choice);
  });

  it('zeigt bei ungültigem Archivverweis keine Werte des neuesten Laufs', async () => {
    vi.mocked(scannerClient.run).mockRejectedValue(new Error('missing'));
    open('/scanner?run=absent');
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Dieser gespeicherte Lauf konnte nicht geladen werden.',
    );
    expect(screen.queryByRole('heading', { name: 'Sektorranking' })).not.toBeInTheDocument();
  });
});
