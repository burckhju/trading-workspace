import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { marketApiClient, MarketApiError } from '../../market';
import { warrantReadClient, type WarrantResponse } from '../../product';
import { tradeManagementApiClient } from '../services/client';
import type { InitialPurchaseResponse } from '../types/api';
import { ExternalPurchaseForm } from './ExternalPurchaseForm';

vi.mock('../../market', async (original) => ({
  ...(await original<typeof import('../../market')>()),
  marketApiClient: { getUnderlying: vi.fn(), listIssuers: vi.fn() },
}));
vi.mock('../../product', () => ({
  warrantReadClient: { get: vi.fn(), terms: vi.fn(), listings: vi.fn() },
}));
vi.mock('../services/client', () => ({
  tradeManagementApiClient: { purchaseExternal: vi.fn(), executionCurrencyPreview: vi.fn() },
}));

const productClient = vi.mocked(warrantReadClient);
const marketClient = vi.mocked(marketApiClient);
const tradeClient = vi.mocked(tradeManagementApiClient);
const productId = '00000000-0000-4000-8000-000000000101';
const secondProductId = '00000000-0000-4000-8000-000000000102';
const stamp = '2026-01-02T10:00:00Z';

function product(id = productId): WarrantResponse {
  return {
    id,
    workspace_id: 'workspace',
    issuer_id: 'issuer',
    underlying_id: 'underlying',
    product_family: 'WARRANT',
    display_name: 'Synthetischer Schein',
    isin: id === productId ? 'DE000TEST124' : 'DE000TEST132',
    wkn: id === productId ? 'TEST12' : 'TEST13',
    lifecycle_status: 'ACTIVE',
    version: 1,
    created_at: stamp,
    updated_at: stamp,
  };
}

function receipt(id = productId): InitialPurchaseResponse {
  return {
    trade: {
      id: 'trade',
      product_id: id,
      origin: 'EXTERNAL',
      trade_plan_id: null,
      trade_plan_version_id: null,
      product_selection_id: null,
      product_evaluation_id: null,
      created_at: stamp,
    },
    execution: {
      id: 'execution',
      trade_id: 'trade',
      product_id: id,
      side: 'BUY',
      quantity: 11,
      price_per_unit: '2.35',
      gross_amount: '25.85',
      executed_at: stamp,
      recorded_at: stamp,
      currency_resolution: {
        currency_code: 'USD',
        source: 'USER_CONFIRMED',
        source_execution_ids: ['execution'],
        confirmation_ids: ['confirmation'],
      },
    },
    position: {
      id: 'position',
      trade_id: 'trade',
      product_id: id,
      open_quantity: 11,
      cost_basis: '25.85',
      average_entry_price: '2.35',
      realized_gross_pnl: '0',
      opened_at: stamp,
      last_execution_at: stamp,
      closed_at: null,
      is_closed: false,
    },
  };
}

function show(id = productId) {
  return render(
    <MemoryRouter>
      <ExternalPurchaseForm productId={id} />
    </MemoryRouter>,
  );
}

function fill() {
  fireEvent.change(screen.getByLabelText('Kaufdatum'), { target: { value: '2026-01-02' } });
  fireEvent.change(screen.getByLabelText('Kaufmenge'), { target: { value: '11' } });
  fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '2,35' } });
  fireEvent.input(screen.getByLabelText('Ausführungswährung (Code)'), {
    target: { value: 'USD' },
  });
  fireEvent.change(screen.getByLabelText('Beleg / Erläuterung (optional)'), {
    target: { value: 'Synthetischer USD-Kaufbeleg' },
  });
}

beforeEach(() => {
  vi.resetAllMocks();
  sessionStorage.clear();
  productClient.get.mockImplementation((id) => Promise.resolve(product(id)));
  productClient.terms.mockImplementation((id) =>
    Promise.resolve([
      {
        id: 'terms',
        warrant_id: id,
        version_no: 1,
        effective_from: stamp,
        effective_to: null,
        option_direction: 'CALL',
        strike: '100.11',
        strike_currency_code: 'CHF',
        maturity_date: '2027-01-02',
        ratio: '0.1',
        created_at: stamp,
      },
    ]),
  );
  productClient.listings.mockImplementation((id) =>
    Promise.resolve([
      {
        id: 'listing',
        workspace_id: 'workspace',
        warrant_id: id,
        trading_venue_id: 'venue',
        symbol: null,
        quotation_currency_code: 'EUR',
        lifecycle_status: 'ACTIVE',
        version: 1,
        created_at: stamp,
        updated_at: stamp,
      },
    ]),
  );
  marketClient.getUnderlying.mockResolvedValue({
    id: 'underlying',
    name: 'Synthetischer USD-Basiswert',
    isin: 'US00SYNTH011',
    wkn: 'SYNTH0',
    lifecycle_status: 'ACTIVE',
    type: 'STOCK',
    quality_status: 'COMPLETE',
    primary_listing: null,
    version: 1,
    created_at: stamp,
    updated_at: stamp,
    listings: [],
  });
  marketClient.listIssuers.mockResolvedValue({
    items: [
      {
        id: 'issuer',
        display_name: 'Test-Emittent',
        legal_name: 'Test-Emittent',
        country_code: null,
        lei: null,
      },
    ],
  });
  tradeClient.executionCurrencyPreview.mockResolvedValue({
    currency_code: null,
    source: 'UNKNOWN',
    source_execution_ids: [],
    confirmation_ids: [],
    reason: 'NO_HISTORICAL_EVIDENCE',
  });
  tradeClient.purchaseExternal.mockResolvedValue(receipt());
});

describe('ExternalPurchaseForm', () => {
  it('carries exact product identity and books actual USD facts despite an EUR listing', async () => {
    show();
    expect(await screen.findByText(/ISIN DE000TEST124/)).toBeInTheDocument();
    expect(screen.getByText('EUR')).toBeInTheDocument();
    expect(screen.getByLabelText('Kaufdatum')).toHaveValue('');
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('');
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('');
    expect(screen.queryByRole('textbox', { name: /ISIN/ })).not.toBeInTheDocument();
    fill();
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Kauf gespeichert/);
    expect(tradeClient.purchaseExternal).toHaveBeenCalledOnce();
    expect(tradeClient.purchaseExternal).toHaveBeenCalledWith({
      product_id: productId,
      quantity: 11,
      price_per_unit: '2.35',
      executed_on: '2026-01-02',
      execution_timezone: expect.any(String),
      request_id: expect.any(String),
      currency_confirmation: {
        currency_code: 'USD',
        source: 'USER_CONFIRMED',
        note: 'Synthetischer USD-Kaufbeleg',
      },
    });
    expect(
      screen.queryByRole('button', { name: 'Externen Kauf bestätigen und buchen' }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Gespeicherte Buchung öffnen' })).toHaveAttribute(
      'href',
      '/trade-management?trade_id=trade',
    );
  });

  it('reports all missing fields at the inputs and centrally and protects precise decimals', async () => {
    show();
    const form = await screen.findByRole('form', { name: 'Externen Kauf buchen' });
    fireEvent.submit(form);
    expect(screen.getByRole('alert')).toHaveTextContent('Stückzahl');
    for (const name of ['Kaufdatum', 'Kaufpreis', 'Kaufmenge', 'Ausführungswährung (Code)'])
      expect(screen.getByLabelText(name)).toHaveAttribute('aria-invalid', 'true');
    fill();
    fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '1,00000000001' } });
    fireEvent.submit(form);
    expect(screen.getByLabelText('Kaufpreis')).toHaveAccessibleDescription(/nicht gerundet/);
    expect(screen.getByLabelText('Kaufpreis')).toHaveFocus();
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('1,00000000001');
    expect(screen.getByLabelText('Kaufmenge')).toHaveValue(11);
    expect(tradeClient.purchaseExternal).not.toHaveBeenCalled();
  });

  it('prefills the unique product currency after the actual date and confirms it only on saving', async () => {
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fireEvent.change(screen.getByLabelText('Kaufdatum'), { target: { value: '2026-01-02' } });
    await waitFor(() =>
      expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR'),
    );
    expect(screen.getByText(/Vorschlag EUR aus der bekannten Produktnotierung/)).toBeVisible();
    expect(productClient.listings).toHaveBeenCalledTimes(1);
    expect(tradeClient.purchaseExternal).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText('Kaufmenge'), { target: { value: '11' } });
    fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '2,35' } });
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Kauf gespeichert/);
    expect(tradeClient.purchaseExternal.mock.calls[0][0].currency_confirmation).toEqual({
      currency_code: 'EUR',
      source: 'USER_CONFIRMED',
      note: null,
    });
  });

  it('does not prefill a conflicting historical result from the current product currency', async () => {
    tradeClient.executionCurrencyPreview.mockResolvedValue({
      currency_code: null,
      source: 'CONFLICT',
      source_execution_ids: [],
      confirmation_ids: [],
      reason: 'DOCUMENT_CONFLICT',
    });
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fireEvent.change(screen.getByLabelText('Kaufdatum'), { target: { value: '2026-01-02' } });
    await screen.findByText(/Die zugeordneten Ausführungsbelege nennen unterschiedliche Währungen/);
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('');
    expect(tradeClient.purchaseExternal).not.toHaveBeenCalled();
  });

  it('keeps entered execution facts after the product status changes', async () => {
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    productClient.get.mockResolvedValue({ ...product(), lifecycle_status: 'INACTIVE', version: 2 });
    fireEvent.click(screen.getByRole('button', { name: 'Produktdaten aktualisieren' }));
    await screen.findByText(/Inaktiv; vorhandene Produktidentität/);
    expect(screen.getByLabelText('Kaufmenge')).toHaveValue(11);
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('2,35');
    expect(screen.getByLabelText('Kaufdatum')).toHaveValue('2026-01-02');
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('USD');
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Kauf gespeichert/);
    expect(tradeClient.purchaseExternal.mock.calls[0][0].product_id).toBe(productId);
  });

  it('does not require missing optional reference data or a market quote', async () => {
    productClient.terms.mockRejectedValue(new Error('Unavailable'));
    productClient.listings.mockResolvedValue([]);
    show();
    await screen.findByText(/Einzelne Stammdaten sind derzeit nicht lesbar/);
    fill();
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Kauf gespeichert/);
    expect(tradeClient.purchaseExternal).toHaveBeenCalledOnce();
  });

  it('retains the exact request on an unknown result and retries only the same booking', async () => {
    tradeClient.purchaseExternal.mockRejectedValueOnce(new Error('Network failed'));
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Der Speicherstand ist unklar/);
    expect(screen.getByLabelText('Kaufpreis')).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Gleiche Buchung erneut prüfen' }));
    await screen.findByText(/Kauf gespeichert/);
    expect(tradeClient.purchaseExternal.mock.calls[1][0]).toEqual(
      tradeClient.purchaseExternal.mock.calls[0][0],
    );
  });

  it('retains the direct purchase after a conflict and links only the confirmed open trade', async () => {
    tradeClient.purchaseExternal.mockRejectedValueOnce(
      new MarketApiError(409, {
        code: 'OPEN_TRADE_EXISTS',
        message: 'Für diesen Optionsschein besteht bereits ein offener Trade.',
        details: [
          {
            field: 'product_id',
            message: 'Offener Trade',
            context: { existing_trade_id: 'prior' },
          },
        ],
        timestamp: stamp,
      }),
    );
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    expect(await screen.findByRole('alert')).toHaveFocus();
    expect(screen.getByRole('link', { name: /Bestehende Buchungen prüfen/ })).toHaveAttribute(
      'href',
      '/trade-management?trade_id=prior#execution-dates',
    );
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('2,35');
    expect(screen.getByLabelText('Kaufmenge')).toHaveValue(11);
    expect(tradeClient.purchaseExternal).toHaveBeenCalledOnce();
  });

  it('shows a rejected booking while retaining editable facts', async () => {
    tradeClient.purchaseExternal.mockRejectedValueOnce(
      new MarketApiError(422, {
        code: 'INVALID',
        message: 'Buchung prüfen',
        details: [],
        timestamp: stamp,
      }),
    );
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText('Buchung prüfen');
    expect(screen.getByLabelText('Kaufpreis')).toBeEnabled();
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('2,35');
  });

  it('rejects fractional quantities even when conversion to Number would round to an integer', async () => {
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    const quantity = screen.getByLabelText('Kaufmenge');
    fireEvent.change(quantity, { target: { value: '2.00000000000000001' } });
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Die Stückzahl ist ungültig.');
    expect(quantity).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('2,35');
    expect(tradeClient.purchaseExternal).not.toHaveBeenCalled();
  });

  it('asks only for actual currency and invalid date when these facts are absent', async () => {
    show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    fireEvent.input(screen.getByLabelText('Ausführungswährung (Code)'), { target: { value: '' } });
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Bitte die tatsächliche Ausführungswährung laut Abrechnung/);
    expect(tradeClient.purchaseExternal).not.toHaveBeenCalled();
    fireEvent.input(screen.getByLabelText('Ausführungswährung (Code)'), {
      target: { value: 'USD' },
    });
    fireEvent.change(screen.getByLabelText('Kaufdatum'), { target: { value: '' } });
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Bitte ein gültiges Kauf-/);
    expect(tradeClient.purchaseExternal).not.toHaveBeenCalled();
  });

  it('keeps identically named products separate and ignores a late read for the first product', async () => {
    let resolve!: (value: WarrantResponse) => void;
    productClient.get.mockImplementationOnce(
      () =>
        new Promise((yes) => {
          resolve = yes;
        }),
    );
    const host = show();
    host.rerender(
      <MemoryRouter>
        <ExternalPurchaseForm productId={secondProductId} />
      </MemoryRouter>,
    );
    await screen.findByText(/ISIN DE000TEST132/);
    await act(async () => {
      resolve(product());
      await Promise.resolve();
    });
    expect(screen.queryByText(/ISIN DE000TEST124/)).not.toBeInTheDocument();
    fill();
    tradeClient.purchaseExternal.mockResolvedValue(receipt(secondProductId));
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Kauf gespeichert/);
    expect(tradeClient.purchaseExternal.mock.calls[0][0].product_id).toBe(secondProductId);
  });

  it('fails closed on a different loaded or returned product identity', async () => {
    productClient.get.mockResolvedValueOnce(product(secondProductId));
    show();
    await screen.findByText(/Die geladene Produkt-ID passt nicht/);
    expect(screen.queryByLabelText('Kaufpreis')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Produktdaten aktualisieren' }));
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    tradeClient.purchaseExternal.mockResolvedValueOnce(receipt(secondProductId));
    fireEvent.submit(screen.getByRole('form', { name: 'Externen Kauf buchen' }));
    await screen.findByText(/Der Speicherstand ist unklar/);
    expect(screen.queryByText(/Kauf gespeichert/)).not.toBeInTheDocument();
  });

  it('prevents concurrent submissions and leaves a completed request alone after unmount', async () => {
    let resolve!: (value: InitialPurchaseResponse) => void;
    tradeClient.purchaseExternal.mockImplementationOnce(
      () =>
        new Promise((yes) => {
          resolve = yes;
        }),
    );
    const host = show();
    await screen.findByText(/ISIN DE000TEST124/);
    fill();
    const form = screen.getByRole('form', { name: 'Externen Kauf buchen' });
    fireEvent.submit(form);
    fireEvent.submit(form);
    await waitFor(() => expect(tradeClient.purchaseExternal).toHaveBeenCalledOnce());
    host.unmount();
    await act(async () => {
      resolve(receipt());
      await Promise.resolve();
    });
    expect(tradeClient.purchaseExternal).toHaveBeenCalledOnce();
  });
});
