import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { requestJson } from '../../market/services/http';
import { MarketDataRefreshPanel } from './MarketDataRefreshPanel';

vi.mock('../../market/services/http', () => ({ requestJson: vi.fn() }));
const request = vi.mocked(requestJson);
const sample = {
  enabled: true,
  running: false,
  leader: true,
  last_error: null,
  settings: {
    warrants_interval_seconds: 300,
    underlyings_interval_seconds: 3600,
    discovery_interval_seconds: 3600,
  },
  jobs: [
    {
      job: 'WARRANT_QUOTES:1',
      name: 'BNP Call',
      isin: 'DE000BN00012',
      status: 'AVAILABLE',
      reason: 'QUOTE_OBSERVATIONS_AVAILABLE',
      next_run_at: '2026-09-12T12:05:00Z',
    },
    {
      job: 'UNDERLYING_EOD:2',
      name: 'Stock',
      isin: null,
      status: 'BLOCKED',
      reason: 'EODHD_DISABLED',
      next_run_at: '2026-09-12T13:00:00Z',
    },
  ],
};

const referenceSettings = {
  ...sample.settings,
  held_eodhd_enabled: true,
  held_references_enabled: true,
};
const reference = {
  isin: 'US0378331005',
  provider: 'EODHD',
  mic: 'XNAS',
  exchange: 'US',
  symbol: 'AAPL',
  currency: 'USD',
  price_type: 'EOD',
  close: '201.0098765432',
  trading_date: '2026-09-11',
  retrieved_at: '2026-09-12T08:15:11.123456Z',
  execution_usable: false,
};
const referenceJob = {
  ...sample.jobs[0],
  job: 'HELD_REFERENCE_EOD:stock:primary',
  reason: 'EODHD_REFERENCE_CLOSE',
  name: 'Beispielaktie',
  isin: reference.isin,
  listing_mic: 'XETR',
  listing_currency: 'EUR',
  held: true,
  stock_reference: reference,
};

function openStatus() {
  render(<MarketDataRefreshPanel />);
  fireEvent.click(screen.getByText('Automatischer Kursabruf'));
  fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
}

beforeEach(() => {
  vi.resetAllMocks();
});

describe('MarketDataRefreshPanel', () => {
  it('keeps reference prices separate from a missing primary listing', async () => {
    request.mockResolvedValue({
      ...sample,
      settings: referenceSettings,
      jobs: [
        {
          ...sample.jobs[1],
          job: 'EODHD_MAPPING:stock:primary',
          isin: reference.isin,
          reason: 'EODHD_ISIN_NOT_FOUND_ON_VENUE',
          search_reason: 'EODHD_SEARCH_OTHER_VENUES_ONLY',
          id_mapping_reason: 'EODHD_ID_MAPPING_CATALOG_CONFLICT',
        },
        referenceJob,
      ],
    });
    openStatus();
    expect(await screen.findByText(/201,0098765432 USD/)).toHaveTextContent('2026-09-11');
    expect(screen.getByText(/EODHD · AAPL.US · XNAS/)).toHaveTextContent('08:15:11 UTC');
    expect(screen.getByText('Hinterlegte Notierung · XETR · EUR')).toBeInTheDocument();
    expect(screen.getByText(/Nur Anzeige, keine Regelwarnungen/)).toBeInTheDocument();
    expect(screen.getByText(/zur Anzeige freigegeben/)).toBeInTheDocument();
    expect(screen.getByText(/Die Suche fand die ISIN nur an anderen Börsen/)).toBeInTheDocument();
    expect(screen.getByText(/ID-Verzeichnis und Börsenkatalog stimmen/)).toBeInTheDocument();
    expect(request).toHaveBeenCalledTimes(1);
  });

  it.each([
    [true, false, 'anderer Börsen sind ausgeschaltet'],
    [false, true, 'Freigabe für Bestandsaktien fehlt'],
  ] as const)('requires both grants (%s, %s)', async (held, references, message) => {
    request.mockResolvedValue({
      ...sample,
      settings: {
        ...sample.settings,
        held_eodhd_enabled: held,
        held_references_enabled: references,
      },
      jobs: [referenceJob],
    });
    openStatus();
    expect(await screen.findByText(message, { exact: false })).toBeInTheDocument();
    expect(screen.queryByText(/201,0098765432/)).not.toBeInTheDocument();
  });

  it('rejects invalid reference evidence and unrelated or unsuccessful jobs', async () => {
    const invalid = [
      { isin: 'US0000000000' },
      { close: '0.00' },
      { close: '-4' },
      { execution_usable: true },
      { currency: 'EUR' },
      { trading_date: '2026-09-12' },
      { trading_date: '2026-02-31' },
      { retrieved_at: '2026-09-12T08:15:11' },
    ];
    request.mockResolvedValue({
      ...sample,
      settings: referenceSettings,
      jobs: [
        ...invalid.map((fields, index) => ({
          ...referenceJob,
          job: `HELD_REFERENCE_EOD:${index}:primary`,
          stock_reference: { ...reference, ...fields },
        })),
        { ...referenceJob, job: 'UNDERLYING_EOD:stock:primary' },
        { ...referenceJob, status: 'BLOCKED', reason: 'EODHD_REFERENCE_IDENTITY_REQUIRED' },
      ],
    });
    openStatus();
    expect(await screen.findByText(/Nachweis an der Referenzbörse/)).toBeInTheDocument();
    const errors = screen.getAllByText(/Referenzschlusskurs ist unvollständig/);
    expect(errors).toHaveLength(invalid.length);
    expect(screen.queryByText(/AAPL.US/)).not.toBeInTheDocument();
    expect(screen.queryByText(/201,0098765432/)).not.toBeInTheDocument();
  });

  it('explains quota, local listing and market data gaps separately', async () => {
    const reasons = [
      'EODHD_QUOTA_DAY_STALE',
      'EODHD_QUOTA_EXTRA_INVALID',
      'EODHD_QUOTA_EXTRA_PRESENT',
      'EODHD_DAILY_LIMIT_REACHED',
      'EODHD_QUOTA_CHECK_EXPIRED',
      'VONTOBEL_ACTIVE_LISTING_REQUIRED',
      'VONTOBEL_VERIFIED_SPREAD_REQUIRED',
      'GETTEX_DISCOVERY_NO_MATCH',
    ];
    request.mockResolvedValue({
      ...sample,
      jobs: reasons.map((reason, index) => ({
        ...sample.jobs[1],
        job: `${reason.split('_')[0]}_MAPPING:${index}`,
        reason,
        held: true,
      })),
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText(/Verbrauch eines früheren Tages/)).toBeInTheDocument();
    expect(screen.getByText(/Stand zugekaufter Abrufe/)).toBeInTheDocument();
    expect(screen.getByText(/meldet Zusatzguthaben/)).toBeInTheDocument();
    expect(screen.getByText(/HTTP 402/)).toBeInTheDocument();
    expect(screen.getByText(/Kontonachweis ist während/)).toBeInTheDocument();
    expect(screen.getByText(/Für Vontobel fehlt eine aktive Notierung/)).toBeInTheDocument();
    expect(screen.getByText(/Vontobel-Briefkurs/)).toBeInTheDocument();
    expect(screen.getByText(/Beide gettex-Dateien/)).toBeInTheDocument();
    expect(request).toHaveBeenCalledTimes(1);
  });

  it('counts waiting and running initial searches for held instruments separately', async () => {
    const pending = { ...sample.jobs[0], held: true, status: 'PENDING' };
    request.mockResolvedValue({
      ...sample,
      current_jobs: { WARRANT_DISCOVERY: 'GETTEX_MAPPING:2' },
      jobs: [
        { ...pending, job: 'GETTEX_MAPPING:1' },
        { ...pending, job: 'GETTEX_MAPPING:2' },
        { ...pending, job: 'GETTEX_MAPPING:3', held: false },
        { ...pending, job: 'EODHD_MAPPING:1' },
        { ...pending, job: 'EODHD_MAPPING:2', status: 'BLOCKED' },
      ],
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText('gettex · 1 wartend · 1 laufend')).toBeInTheDocument();
    expect(screen.getByText('EODHD · 1 wartend · 0 laufend')).toBeInTheDocument();
    expect(request).toHaveBeenCalledTimes(1);
  });

  it('distinguishes a paused EODHD search from a missing warrant quote', async () => {
    request.mockResolvedValue({
      ...sample,
      settings: { ...sample.settings, auto_configure: false, held_eodhd_enabled: true },
      jobs: [
        {
          job: 'EODHD_MAPPING:held:primary',
          name: 'Basisaktie',
          held: true,
          status: 'BLOCKED',
          reason: 'EODHD_INCLUDED_QUOTA_LOW',
        },
      ],
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText(/EODHD prüft bei offenen Positionen/)).toBeInTheDocument();
    expect(screen.getByText(/Zusatzguthaben erhöht das Abruflimit nicht/)).toBeInTheDocument();
    expect(screen.getByText(/Basisaktie.*EODHD-Zuordnung/)).toBeInTheDocument();
    expect(screen.getByText(/verbleibende EODHD-Kontingent/)).toBeInTheDocument();
    expect(request).toHaveBeenCalledTimes(1);
  });

  it('loads diagnostics on demand and displays intervals and per-product coverage', async () => {
    request.mockResolvedValue(sample);
    render(<MarketDataRefreshPanel />);
    expect(request).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText(/Optionsscheine: alle 5 Min/)).toBeInTheDocument();
    expect(screen.getByText(/BNP Call/)).toBeInTheDocument();
    expect(screen.getByText(/Zuordnung oder Zugang fehlt/)).toBeInTheDocument();
    expect(request.mock.calls[0][0]).toContain('/market-data/refresh/status');
  });
  it('shows held products awaiting their first fetch without inventing timestamps', async () => {
    request.mockResolvedValue({
      ...sample,
      running: true,
      current_job: 'WARRANT_QUOTES:held',
      pending_jobs: 2,
      jobs: [
        {
          job: 'WARRANT_QUOTES:held',
          name: 'Held Call',
          isin: 'DE000VH2LU21',
          held: true,
          status: 'PENDING',
          reason: 'AWAITING_FIRST_REFRESH',
          next_run_at: null,
        },
        {
          job: 'WARRANT_QUOTES:later',
          name: 'Later Call',
          isin: null,
          held: false,
          status: 'PENDING',
          reason: 'AWAITING_FIRST_REFRESH',
          next_run_at: null,
        },
      ],
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText(/Held Call.*Offene Position/)).toBeInTheDocument();
    expect(screen.getByText('Abruf läuft')).toBeInTheDocument();
    expect(screen.getByText('Erster Abruf steht aus')).toBeInTheDocument();
    expect(screen.queryByText(/Nächste Prüfung frühestens/)).not.toBeInTheDocument();
    expect(screen.getByText(/Noch 2 Aufgaben/)).toBeInTheDocument();
  });
  it('shows both active lanes and highlights both running jobs', async () => {
    request.mockResolvedValue({
      ...sample,
      running: true,
      current_job: 'WARRANT_QUOTES:1',
      current_jobs: { WARRANTS: 'WARRANT_QUOTES:1', UNDERLYINGS: 'UNDERLYING_EOD:2' },
      lanes: {
        WARRANTS: {
          running: true,
          current_job: 'WARRANT_QUOTES:1',
          pending_jobs: 52,
          last_error: null,
        },
        UNDERLYINGS: {
          running: true,
          current_job: 'UNDERLYING_EOD:2',
          pending_jobs: 4,
          last_error: null,
        },
      },
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText(/Basiswerte: Abruf läuft · 4 Aufgaben/)).toBeInTheDocument();
    expect(screen.getByText(/Optionsscheine: Abruf läuft · 52 Aufgaben/)).toBeInTheDocument();
    expect(screen.getAllByText(/^Abruf läuft/)).toHaveLength(2);
    expect(screen.queryByText('Zuordnung oder Zugang fehlt')).not.toBeInTheDocument();
  });
  it.each([
    [true, 'eingeschaltet'],
    [false, 'ausgeschaltet'],
  ] as const)('shows the effective gettex setup setting %s', async (enabled, expected) => {
    request.mockResolvedValue({
      ...sample,
      settings: { ...sample.settings, auto_configure: !enabled, gettex_setup_enabled: enabled },
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(
      await screen.findByText(
        `Die automatische Einrichtung belegter gettex-Notierungen ist im Scheduler ${expected}.`,
      ),
    ).toBeInTheDocument();
  });
  it('distinguishes disabled configuration from failed retrieval', async () => {
    request.mockResolvedValue({ ...sample, enabled: false, jobs: [] });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(
      await screen.findByText('Automatischer Kursabruf ist ausgeschaltet.'),
    ).toBeInTheDocument();
    request.mockRejectedValue(new Error('network'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Abrufstatus konnte nicht geladen werden.',
    );
    expect(
      screen.queryByText('Automatischer Kursabruf ist ausgeschaltet.'),
    ).not.toBeInTheDocument();
  });
  it('shows overdue repeat checks even after every first check completed', async () => {
    request.mockResolvedValue({
      ...sample,
      pending_jobs: 0,
      lanes: {
        WARRANTS: {
          running: true,
          current_job: null,
          pending_jobs: 0,
          due_jobs: 48,
          overdue_jobs: 48,
          max_overdue_seconds: 1694,
          last_error: null,
        },
      },
      jobs: [{ ...sample.jobs[0], status: 'DEFERRED', reason: 'FRANKFURT_REQUEST_THROTTLED' }],
    });
    render(<MarketDataRefreshPanel />);
    fireEvent.click(screen.getByText('Automatischer Kursabruf'));
    fireEvent.click(screen.getByRole('button', { name: 'Abrufstatus laden' }));
    expect(await screen.findByText(/48 fällig · davon 48 überfällig/)).toBeInTheDocument();
    expect(screen.getByText(/längster Rückstand 29 Min/)).toBeInTheDocument();
    expect(screen.getByText(/Abruflimit erreicht · Wiederholung eingeplant/)).toBeInTheDocument();
    expect(screen.queryByText('Abruf prüfen')).not.toBeInTheDocument();
  });
});
