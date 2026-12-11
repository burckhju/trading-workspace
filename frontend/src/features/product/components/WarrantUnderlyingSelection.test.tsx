import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';

import { marketApiClient } from '../../market/services/client';
import { MarketApiError } from '../../market/services/http';
import type { UnderlyingSummaryResponse } from '../../market/types/api';
import { warrantApiClient } from '../services/client';
import { WarrantCreateForm } from './WarrantCreateForm';

vi.mock('../../market/services/client', () => ({
  marketApiClient: {
    searchUnderlyings: vi.fn(),
    getUnderlying: vi.fn(),
    createUnderlying: vi.fn(),
    listTradingVenues: vi.fn(),
    listCurrencies: vi.fn(),
  },
}));
vi.mock('../services/client', () => ({ warrantApiClient: { create: vi.fn() } }));

const market = vi.mocked(marketApiClient);
const timestamp = '2026-12-11T12:00:00Z';
const stock = (index: number): UnderlyingSummaryResponse => ({
  id: `00000000-0000-4000-8000-${String(index).padStart(12, '0')}`,
  type: 'STOCK',
  name: `Synthetische Aktie ${String(index).padStart(3, '0')}`,
  isin: `DE${String(index).padStart(10, '0')}`,
  wkn: `S${String(index).padStart(5, '0')}`,
  lifecycle_status: 'ACTIVE',
  quality_status: 'COMPLETE',
  version: 1,
  created_at: timestamp,
  updated_at: timestamp,
  primary_listing: null,
});
const stocks = Array.from({ length: 105 }, (_, index) => stock(index + 1));
const target = stocks[104];
const issuer = {
  id: 'issuer-1',
  display_name: 'Synthetic Bank',
  legal_name: 'Synthetic Bank',
  country_code: 'DE',
  lei: null,
};
const guard = vi.fn();
function renderForm() {
  render(
    <MemoryRouter>
      <WarrantCreateForm
        issuers={[issuer]}
        underlyings={stocks.slice(0, 100)}
        venues={[]}
        onCreated={vi.fn()}
        onCancel={vi.fn()}
        onGuardChange={guard}
      />
    </MemoryRouter>,
  );
}
function fillWarrant() {
  fireEvent.change(screen.getByLabelText('Anzeigename *'), {
    target: { value: 'Synthetischer Schein' },
  });
  fireEvent.change(screen.getByLabelText('Emittent *'), { target: { value: issuer.id } });
  fireEvent.change(screen.getByLabelText('ISIN'), { target: { value: 'DE000SYN0013' } });
  fireEvent.change(screen.getByLabelText('Strike *'), { target: { value: '150' } });
  fireEvent.change(screen.getByLabelText('Fälligkeit *'), { target: { value: '2099-12-31' } });
  fireEvent.change(screen.getByLabelText(/^Bezugsverhältnis/), { target: { value: '0.1' } });
}

beforeEach(() => {
  vi.resetAllMocks();
  market.searchUnderlyings.mockImplementation((parameters = {}) => {
    const query = parameters.query?.toLowerCase().trim() ?? '';
    const matching = stocks.filter((item) =>
      `${item.name} ${item.isin} ${item.wkn}`.toLowerCase().includes(query),
    );
    const offset = parameters.offset ?? 0;
    const limit = parameters.limit ?? 100;
    return Promise.resolve({
      items: matching.slice(offset, offset + limit),
      total: matching.length,
      offset,
      limit,
    });
  });
  market.listCurrencies.mockResolvedValue({
    items: [{ code: 'EUR', name: 'Euro', minor_unit: 2, reference_version: 'test' }],
  });
  market.listTradingVenues.mockResolvedValue({
    items: [
      {
        id: 'venue-1',
        mic: 'XETR',
        name: 'Synthetic Venue',
        country_code: 'DE',
        timezone: 'Europe/Berlin',
        reference_version: 'test',
      },
    ],
  });
  market.getUnderlying.mockResolvedValue({ ...target, listings: [] });
});

it('finds an existing unlisted stock outside the initial 100 by name or identifier and keeps its ID', async () => {
  renderForm();
  fillWarrant();
  expect(screen.queryByRole('option', { name: new RegExp(target.name) })).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: target.name } });
  expect(await screen.findByRole('option', { name: new RegExp(target.name) })).toHaveValue(
    target.id,
  );
  expect(market.searchUnderlyings).toHaveBeenLastCalledWith(
    expect.objectContaining({ query: target.name, offset: 0, limit: 100 }),
    expect.any(AbortSignal),
  );
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: target.id } });
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: target.isin } });
  await waitFor(() =>
    expect(market.searchUnderlyings).toHaveBeenLastCalledWith(
      expect.objectContaining({ query: target.isin }),
      expect.any(AbortSignal),
    ),
  );
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(target.id);
  expect(screen.getByLabelText('Anzeigename *')).toHaveValue('Synthetischer Schein');
  fireEvent.submit(screen.getByRole('form', { name: 'Optionsschein anlegen' }));
  await waitFor(() =>
    expect(warrantApiClient.create).toHaveBeenCalledWith(
      expect.objectContaining({ underlying_id: target.id }),
    ),
  );
  expect(market.createUnderlying).not.toHaveBeenCalled();
});

it('pages through the complete result set without replacing an explicit selection', async () => {
  renderForm();
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: stocks[0].id } });
  fireEvent.click(await screen.findByRole('button', { name: 'Weitere Basiswerte' }));
  expect(await screen.findByRole('option', { name: new RegExp(target.name) })).toHaveValue(
    target.id,
  );
  expect(market.searchUnderlyings).toHaveBeenLastCalledWith(
    { query: undefined, offset: 100, limit: 100 },
    expect.any(AbortSignal),
  );
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(stocks[0].id);
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: target.id } });
  fireEvent.click(screen.getByRole('button', { name: 'Vorherige Basiswerte' }));
  await screen.findByRole('button', { name: 'Weitere Basiswerte' });
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(target.id);
});

it('searches by WKN and clears a search without sending an empty q parameter', async () => {
  renderForm();
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: target.wkn } });
  expect(await screen.findByRole('option', { name: new RegExp(target.name) })).toHaveValue(
    target.id,
  );
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: '  ' } });
  await screen.findByRole('button', { name: 'Weitere Basiswerte' });
  expect(market.searchUnderlyings).toHaveBeenLastCalledWith(
    { query: undefined, offset: 0, limit: 100 },
    expect.any(AbortSignal),
  );
});

it('keeps same-name stocks distinct and never selects a name match automatically', async () => {
  const sameName = stocks.slice(0, 2).map((item) => ({ ...item, name: 'Synthetische Doppel AG' }));
  market.searchUnderlyings.mockResolvedValue({ items: sameName, total: 2, offset: 0, limit: 100 });
  renderForm();
  fillWarrant();
  const options = await screen.findAllByRole('option', { name: /Synthetische Doppel AG/ });
  expect(options).toHaveLength(2);
  expect(options[0]).toHaveTextContent(sameName[0].isin!);
  expect(options[1]).toHaveTextContent(sameName[1].isin!);
  expect(screen.getByLabelText('Basiswert *')).toHaveValue('');
  fireEvent.submit(screen.getByRole('form', { name: 'Optionsschein anlegen' }));
  expect(warrantApiClient.create).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: sameName[1].id } });
  fireEvent.submit(screen.getByRole('form', { name: 'Optionsschein anlegen' }));
  await waitFor(() =>
    expect(warrantApiClient.create).toHaveBeenCalledWith(
      expect.objectContaining({ underlying_id: sameName[1].id }),
    ),
  );
});

it('shows a blocked stock with the owner reason and next step without allowing its selection', async () => {
  const inactive = {
    ...target,
    lifecycle_status: 'INACTIVE' as const,
    reference_eligibility: {
      eligible: false,
      code: 'UNDERLYING_INACTIVE',
      reason: 'Der Basiswert ist deaktiviert.',
      next_step: 'In den Stammdaten prüfen und bei Bedarf ausdrücklich reaktivieren.',
    },
  };
  market.searchUnderlyings.mockResolvedValue({
    items: [inactive],
    total: 1,
    offset: 0,
    limit: 100,
  });
  renderForm();
  fillWarrant();
  expect(await screen.findByRole('option', { name: /Nicht verwendbar/ })).toBeDisabled();
  expect(screen.getByText(/Der Basiswert ist deaktiviert/)).toHaveTextContent(
    /ausdrücklich reaktivieren/,
  );
  expect(market.searchUnderlyings).toHaveBeenLastCalledWith(
    { query: undefined, offset: 0, limit: 100 },
    expect.any(AbortSignal),
  );
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: inactive.id } });
  expect(screen.getByLabelText('Basiswert *')).toHaveValue('');
  fireEvent.submit(screen.getByRole('form', { name: 'Optionsschein anlegen' }));
  expect(warrantApiClient.create).not.toHaveBeenCalled();
  expect(market.createUnderlying).not.toHaveBeenCalled();
});

function duplicateError(
  context: Record<string, unknown> | null = { existing_underlying_id: target.id },
) {
  return new MarketApiError(409, {
    code: 'UNDERLYING_DUPLICATE_ISIN',
    message: 'Diese ISIN ist bereits vorhanden.',
    details: [{ field: 'isin', message: 'Vorhandene Kennung', context }],
    timestamp,
  });
}

async function attemptStockCreation() {
  renderForm();
  fillWarrant();
  fireEvent.click(screen.getByRole('button', { name: 'Aktie anlegen' }));
  const dialog = screen.getByRole('dialog', { name: 'Aktie anlegen' });
  const fields = within(dialog);
  fireEvent.change(await fields.findByLabelText('Name *'), {
    target: { value: 'Geänderter Anzeigename' },
  });
  fireEvent.change(fields.getByLabelText('ISIN'), { target: { value: target.isin } });
  fireEvent.change(fields.getByLabelText('Ticker *'), { target: { value: 'SYN105' } });
  fireEvent.click(fields.getByRole('button', { name: 'Speichern' }));
  return { dialog, fields };
}

it('offers the exact duplicate stock and preserves all warrant data when it is explicitly reused', async () => {
  market.createUnderlying.mockRejectedValue(duplicateError());
  await attemptStockCreation();
  fireEvent.click(await screen.findByRole('button', { name: 'Vorhandene Aktie verwenden' }));
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  expect(market.getUnderlying).toHaveBeenCalledExactlyOnceWith(target.id);
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(target.id);
  expect(screen.getByLabelText('Anzeigename *')).toHaveValue('Synthetischer Schein');
  expect(screen.getByLabelText('ISIN')).toHaveValue('DE000SYN0013');
  expect(screen.getByLabelText('Emittent *')).toHaveValue(issuer.id);
  expect(screen.getByLabelText('Strike *')).toHaveValue('150');
  expect(screen.getByLabelText('Fälligkeit *')).toHaveValue('2099-12-31');
  expect(screen.getByLabelText(/^Bezugsverhältnis/)).toHaveValue('0.1');
  fireEvent.submit(screen.getByRole('form', { name: 'Optionsschein anlegen' }));
  await waitFor(() =>
    expect(warrantApiClient.create).toHaveBeenCalledWith(
      expect.objectContaining({ underlying_id: target.id }),
    ),
  );
  expect(market.createUnderlying).toHaveBeenCalledTimes(1);
});

it('does not offer automatic reuse for a conflict without a unique identity, even with a matching name', async () => {
  market.createUnderlying.mockRejectedValue(duplicateError({ identity_conflict: true }));
  await attemptStockCreation();
  expect(await screen.findByRole('alert')).toHaveTextContent('Diese ISIN ist bereits vorhanden');
  expect(
    screen.queryByRole('button', { name: 'Vorhandene Aktie verwenden' }),
  ).not.toBeInTheDocument();
  expect(market.getUnderlying).not.toHaveBeenCalled();
  expect(warrantApiClient.create).not.toHaveBeenCalled();
});

it('explains why an exact duplicate is blocked and never reactivates or selects it', async () => {
  market.createUnderlying.mockRejectedValue(duplicateError());
  market.getUnderlying.mockResolvedValue({
    ...target,
    listings: [],
    lifecycle_status: 'INACTIVE',
    reference_eligibility: {
      eligible: false,
      code: 'UNDERLYING_INACTIVE',
      reason: 'Der Basiswert ist deaktiviert.',
      next_step: 'In den Stammdaten prüfen und bei Bedarf ausdrücklich reaktivieren.',
    },
  });
  await attemptStockCreation();
  expect(await screen.findByText(/Der Basiswert ist deaktiviert/)).toHaveTextContent(
    /ausdrücklich reaktivieren/,
  );
  expect(
    screen.queryByRole('button', { name: 'Vorhandene Aktie verwenden' }),
  ).not.toBeInTheDocument();
  expect(screen.getByLabelText('Basiswert *')).toHaveValue('');
  expect(warrantApiClient.create).not.toHaveBeenCalled();
});

it('rejects a mismatched exact read and retains the draft when the duplicate cannot be verified', async () => {
  market.createUnderlying.mockRejectedValue(duplicateError());
  market.getUnderlying.mockResolvedValue({ ...stocks[0], listings: [] });
  await attemptStockCreation();
  await screen.findByText(/Die vorhandene Aktie konnte nicht geprüft werden/);
  expect(
    screen.queryByRole('button', { name: 'Vorhandene Aktie verwenden' }),
  ).not.toBeInTheDocument();
  expect(screen.getByLabelText('Anzeigename *')).toHaveValue('Synthetischer Schein');
  expect(screen.getByLabelText('Basiswert *')).toHaveValue('');
});

it('removes a duplicate offer when its identifying inputs change', async () => {
  market.createUnderlying.mockRejectedValue(duplicateError());
  const { fields } = await attemptStockCreation();
  await fields.findByRole('button', { name: 'Vorhandene Aktie verwenden' });
  fireEvent.change(fields.getByLabelText('ISIN'), { target: { value: stocks[0].isin } });
  expect(
    fields.queryByRole('button', { name: 'Vorhandene Aktie verwenden' }),
  ).not.toBeInTheDocument();
  expect(screen.getByLabelText('Basiswert *')).toHaveValue('');
});

it('keeps the warrant draft after creating a genuinely new stock through the existing form', async () => {
  market.createUnderlying.mockResolvedValue(target);
  await attemptStockCreation();
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(target.id);
  expect(screen.getByLabelText('Anzeigename *')).toHaveValue('Synthetischer Schein');
  expect(market.createUnderlying).toHaveBeenCalledTimes(1);
});

it('does not apply an obsolete search response after a newer search has finished', async () => {
  let resolve!: (response: Awaited<ReturnType<typeof marketApiClient.searchUnderlyings>>) => void;
  const old = new Promise<Awaited<ReturnType<typeof marketApiClient.searchUnderlyings>>>(
    (accept) => {
      resolve = accept;
    },
  );
  market.searchUnderlyings.mockImplementation(async (parameters) =>
    parameters?.query === 'Alt' ? old : { items: [target], offset: 0, limit: 100, total: 1 },
  );
  renderForm();
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: 'Alt' } });
  await waitFor(() =>
    expect(market.searchUnderlyings).toHaveBeenCalledWith(
      expect.objectContaining({ query: 'Alt' }),
      expect.any(AbortSignal),
    ),
  );
  fireEvent.change(screen.getByLabelText('Basiswert suchen'), { target: { value: target.name } });
  await screen.findByRole('option', { name: new RegExp(target.name) });
  await act(async () => {
    resolve({ items: [stocks[0]], offset: 0, limit: 100, total: 1 });
    await old;
  });
  expect(screen.getByRole('option', { name: new RegExp(target.name) })).toHaveValue(target.id);
  expect(
    screen.queryByRole('option', { name: new RegExp(stocks[0].name) }),
  ).not.toBeInTheDocument();
});

it('keeps an explicit selection on a failed search and allows a deliberate read retry', async () => {
  market.searchUnderlyings.mockRejectedValueOnce(new Error('offline'));
  renderForm();
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: stocks[0].id } });
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Basiswerte konnten nicht geladen werden',
  );
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(stocks[0].id);
  fireEvent.click(screen.getByRole('button', { name: 'Suche wiederholen' }));
  await screen.findByRole('button', { name: 'Weitere Basiswerte' });
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(stocks[0].id);
});

it('keeps the entered warrant and displays the server reason when its selected stock was deactivated meanwhile', async () => {
  vi.mocked(warrantApiClient.create).mockRejectedValue(
    new MarketApiError(409, {
      code: 'WARRANT_REFERENCE_INACTIVE',
      message:
        'Der Basiswert ist deaktiviert. In den Stammdaten prüfen und bei Bedarf ausdrücklich reaktivieren.',
      details: [],
      timestamp,
    }),
  );
  renderForm();
  fillWarrant();
  fireEvent.change(screen.getByLabelText('Basiswert *'), { target: { value: stocks[0].id } });
  fireEvent.submit(screen.getByRole('form', { name: 'Optionsschein anlegen' }));
  expect(await screen.findByRole('alert')).toHaveTextContent(
    /Der Basiswert ist deaktiviert.*ausdrücklich reaktivieren/,
  );
  expect(screen.getByLabelText('Anzeigename *')).toHaveValue('Synthetischer Schein');
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(stocks[0].id);
  expect(market.createUnderlying).not.toHaveBeenCalled();
});

it('keeps option-only changes in the inline stock form when discarding is declined', async () => {
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
  renderForm();
  fillWarrant();
  fireEvent.click(screen.getByRole('button', { name: 'Aktie anlegen' }));
  const dialog = screen.getByRole('dialog', { name: 'Aktie anlegen' });
  fireEvent.change(await within(dialog).findByLabelText('Basiswertart'), {
    target: { value: 'ETF' },
  });
  fireEvent(dialog, new Event('cancel', { cancelable: true }));
  expect(confirm).toHaveBeenCalledTimes(1);
  expect(dialog).toBeInTheDocument();
  expect(within(dialog).getByLabelText('Basiswertart')).toHaveValue('ETF');
  expect(screen.getByLabelText('Anzeigename *')).toHaveValue('Synthetischer Schein');
});

it('blocks closing and repeated submission synchronously during an inline stock save', async () => {
  let resolve!: (value: UnderlyingSummaryResponse) => void;
  const pending = new Promise<UnderlyingSummaryResponse>((accept) => {
    resolve = accept;
  });
  market.createUnderlying.mockReturnValue(pending);
  const confirm = vi.spyOn(window, 'confirm');
  const { dialog, fields } = await attemptStockCreation();
  fireEvent.submit(fields.getByRole('form', { name: 'Basiswert anlegen' }));
  fireEvent(dialog, new Event('cancel', { cancelable: true }));
  expect(confirm).not.toHaveBeenCalled();
  expect(dialog).toBeInTheDocument();
  expect(fields.getByLabelText('Name *')).toBeDisabled();
  expect(guard).toHaveBeenLastCalledWith({ dirty: true, busy: true });
  expect(market.createUnderlying).toHaveBeenCalledTimes(1);
  await act(async () => {
    resolve(target);
    await pending;
  });
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  expect(screen.getByLabelText('Basiswert *')).toHaveValue(target.id);
});
