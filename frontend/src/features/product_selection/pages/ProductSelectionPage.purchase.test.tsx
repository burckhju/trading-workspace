import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { marketApiClient } from '../../market/services/client';
import { warrantApiClient } from '../../product/services/client';
import type { WarrantListingResponse, WarrantResponse } from '../../product/types/api';
import { tradeManagementApiClient } from '../../trade/services/client';
import type { InitialPurchaseResponse, PlanPurchaseRequest } from '../../trade/types/api';
import { tradePlanApiClient } from '../../trade_plan/services/client';
import { tradePlanOverviewApiClient } from '../../trade_plan/services/overviewClient';
import type { TradePlanDetailResponse } from '../../trade_plan/types/api';
import { productSelectionApiClient } from '../services/client';
import { selectionPlanFixture } from '../test/planContextFixtures';
import { ProductSelectionPage } from './ProductSelectionPage';

const plans: TradePlanDetailResponse[] = ['a', 'b'].map((suffix) => ({
  plan: {
    ...selectionPlanFixture.plan,
    id: `plan-${suffix}`,
    warrant_id: `warrant-${suffix}`,
  },
  latest_version: {
    ...selectionPlanFixture.latest_version,
    id: `version-${suffix}`,
    trade_plan_id: `plan-${suffix}`,
    entry: { ...selectionPlanFixture.latest_version.entry, price: '100.11', currency: 'USD' },
  },
}));
const products: WarrantResponse[] = plans.map(({ plan }, index) => ({
  id: plan.warrant_id!,
  workspace_id: 'workspace',
  issuer_id: 'issuer',
  underlying_id: plan.underlying_id,
  product_family: 'WARRANT',
  display_name: `Synthetischer Schein ${index === 0 ? 'Alpha' : 'Beta'}`,
  isin: index === 0 ? 'DE000SYNTHA1' : 'DE000SYNTHB1',
  wkn: index === 0 ? 'SYNTHA' : 'SYNTHB',
  lifecycle_status: 'ACTIVE',
  version: 1,
  created_at: '2026-08-16T09:00:00Z',
  updated_at: '2026-08-16T09:00:00Z',
}));

function listing(
  productId: string,
  code = 'EUR',
  id = `listing-${productId}`,
): WarrantListingResponse {
  return {
    id,
    workspace_id: 'workspace',
    warrant_id: productId,
    trading_venue_id: 'venue',
    symbol: null,
    quotation_currency_code: code,
    lifecycle_status: 'ACTIVE',
    version: 1,
    created_at: '2026-08-16T09:00:00Z',
    updated_at: '2026-08-16T09:00:00Z',
  };
}

function captured(request: PlanPurchaseRequest): InitialPurchaseResponse {
  return {
    trade: {
      id: '12345678-trade',
      product_id: request.product_id,
      origin: 'WORKSPACE_PLAN',
      trade_plan_id: request.trade_plan_id,
      trade_plan_version_id: request.trade_plan_version_id,
      product_selection_id: null,
      product_evaluation_id: null,
      created_at: '2026-12-09T10:00:00Z',
    },
    execution: {
      id: 'execution',
      trade_id: '12345678-trade',
      product_id: request.product_id,
      side: 'BUY',
      quantity: request.quantity,
      price_per_unit: request.price_per_unit,
      gross_amount: '23.50',
      executed_at: '2026-08-20T00:00:00Z',
      recorded_at: '2026-12-09T10:00:00Z',
      currency_resolution: {
        currency_code: request.currency_confirmation?.currency_code ?? null,
        source: request.currency_confirmation ? 'USER_CONFIRMED' : 'UNKNOWN',
        source_execution_ids: ['execution'],
        confirmation_ids: request.currency_confirmation ? ['confirmation'] : [],
      },
    },
    position: {
      id: 'position',
      trade_id: '12345678-trade',
      product_id: request.product_id,
      open_quantity: request.quantity,
      cost_basis: '23.50',
      average_entry_price: request.price_per_unit,
      realized_gross_pnl: '0',
      opened_at: '2026-08-20T00:00:00Z',
      last_execution_at: '2026-08-20T00:00:00Z',
      closed_at: null,
      is_closed: false,
    },
  };
}

function open(plan = plans[0]) {
  return render(
    <MemoryRouter
      initialEntries={[
        `/product-selection?trade_plan_id=${plan.plan.id}&trade_plan_version_id=${plan.latest_version.id}#purchase`,
      ]}
    >
      <ProductSelectionPage />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  sessionStorage.clear();
  vi.spyOn(tradePlanApiClient, 'get').mockImplementation((id) =>
    Promise.resolve(plans.find((p) => p.plan.id === id)!),
  );
  vi.spyOn(tradePlanApiClient, 'version').mockImplementation((id) =>
    Promise.resolve(plans.find((p) => p.plan.id === id)!.latest_version),
  );
  vi.spyOn(productSelectionApiClient, 'listForTradePlanVersion').mockResolvedValue([]);
  vi.spyOn(productSelectionApiClient, 'start');
  vi.spyOn(productSelectionApiClient, 'select');
  vi.spyOn(warrantApiClient, 'list').mockResolvedValue(products);
  vi.spyOn(warrantApiClient, 'listings').mockImplementation((id) => Promise.resolve([listing(id)]));
  vi.spyOn(warrantApiClient, 'terms').mockImplementation((id) =>
    Promise.resolve([
      {
        id: `terms-${id}`,
        warrant_id: id,
        version_no: 1,
        effective_from: '2026-08-16T09:00:00Z',
        effective_to: null,
        option_direction: 'CALL',
        strike: '150.00',
        strike_currency_code: 'USD',
        maturity_date: '2099-12-31',
        ratio: '0.1',
        created_at: '2026-08-16T09:00:00Z',
      },
    ]),
  );
  vi.spyOn(marketApiClient, 'listIssuers').mockResolvedValue({
    items: [
      {
        id: 'issuer',
        legal_name: 'Synthetic Issuer',
        display_name: 'Synthetischer Emittent',
        country_code: null,
        lei: null,
      },
    ],
  });
  vi.spyOn(tradePlanOverviewApiClient, 'list').mockResolvedValue([]);
  vi.spyOn(tradeManagementApiClient, 'executionCurrencyPreview').mockResolvedValue({
    currency_code: null,
    source: 'UNKNOWN',
    source_execution_ids: [],
    confirmation_ids: [],
    evidence_ids: [],
    evidence: [],
    reason: null,
  });
  vi.spyOn(tradeManagementApiClient, 'purchaseFromSelection');
  vi.spyOn(tradeManagementApiClient, 'purchaseFromPlan').mockImplementation((request) =>
    Promise.resolve(captured(request)),
  );
});
afterEach(() => vi.restoreAllMocks());

async function fillActualPurchase() {
  fireEvent.change(screen.getByLabelText('Kaufdatum', { exact: true }), {
    target: { value: '2026-08-20' },
  });
  fireEvent.change(screen.getByLabelText('Kaufmenge'), { target: { value: '10' } });
  fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '2,35' } });
  await waitFor(() =>
    expect(screen.queryByText('Währungsquellen werden geprüft …')).not.toBeInTheDocument(),
  );
}

describe('initial purchase from the exact bound plan', () => {
  it.each([0, 1])(
    'reuses warrant %i on the same underlying and commits only entered actual facts',
    async (index) => {
      const user = userEvent.setup();
      open(plans[index]);
      const identity = await screen.findByRole('region', { name: 'Optionsschein für diesen Kauf' });
      await waitFor(() =>
        expect(within(identity).getByText(products[index].display_name)).toBeInTheDocument(),
      );
      expect(within(identity).getByText(new RegExp(products[index].isin!))).toBeInTheDocument();
      expect(
        within(identity).queryByText(products[1 - index].display_name),
      ).not.toBeInTheDocument();
      await within(identity).findByText('Synthetischer Emittent');
      expect(within(identity).getByText('150.00 USD')).toBeInTheDocument();
      expect(within(identity).getByText('0.1')).toBeInTheDocument();
      expect(within(identity).getByText('2099-12-31')).toBeInTheDocument();
      await waitFor(() =>
        expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR'),
      );
      expect(screen.getByText(/Vorschlag EUR/)).toBeInTheDocument();
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
      expect(screen.getByLabelText('Kaufpreis')).toHaveValue('');
      expect(screen.getByLabelText('Kaufmenge')).toHaveValue(null);
      expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
      await fillActualPurchase();
      await user.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
      await screen.findByRole('heading', { name: 'TR-12345678' });
      expect(tradeManagementApiClient.purchaseFromPlan).toHaveBeenCalledExactlyOnceWith({
        trade_plan_id: plans[index].plan.id,
        trade_plan_version_id: plans[index].latest_version.id,
        product_id: products[index].id,
        quantity: 10,
        price_per_unit: '2.35',
        executed_on: '2026-08-20',
        execution_timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        currency_confirmation: { currency_code: 'EUR', source: 'USER_CONFIRMED', note: null },
        request_id: expect.any(String),
      });
      expect(tradeManagementApiClient.purchaseFromSelection).not.toHaveBeenCalled();
      expect(productSelectionApiClient.start).not.toHaveBeenCalled();
      expect(productSelectionApiClient.select).not.toHaveBeenCalled();
    },
  );

  it('reuses the approved exact warrant rule currency when no listing exists; does not use USD stock entry', async () => {
    const plan = structuredClone(plans[0]);
    const binding = {
      basis: 'WARRANT' as const,
      instrument_id: plan.plan.warrant_id!,
      currency: 'EUR',
    };
    plan.latest_version.invalidation.price_binding = binding;
    plan.latest_version.targets = plan.latest_version.targets.map((target) => ({
      ...target,
      price_binding: binding,
    }));
    vi.mocked(warrantApiClient.listings).mockResolvedValue([]);
    vi.mocked(tradePlanApiClient.get).mockResolvedValue(plan);
    vi.mocked(tradePlanApiClient.version).mockResolvedValue(plan.latest_version);
    open(plan);
    await waitFor(() =>
      expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR'),
    );
    expect(
      screen.getByText(/Vorschlag EUR aus dem bestätigten Optionsschein-Kursbezug/),
    ).toBeVisible();
    await fillActualPurchase();
    fireEvent.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
    await screen.findByRole('heading', { name: 'TR-12345678' });
    expect(
      vi.mocked(tradeManagementApiClient.purchaseFromPlan).mock.calls[0][0].currency_confirmation,
    ).toEqual({
      currency_code: 'EUR',
      source: 'USER_CONFIRMED',
      note: null,
    });
  });

  it('waits for the automatic currency proposal instead of accidentally booking an unknown currency', async () => {
    let finish!: (
      value: Awaited<ReturnType<typeof tradeManagementApiClient.executionCurrencyPreview>>,
    ) => void;
    const pending = new Promise<
      Awaited<ReturnType<typeof tradeManagementApiClient.executionCurrencyPreview>>
    >((resolve) => {
      finish = resolve;
    });
    vi.mocked(tradeManagementApiClient.executionCurrencyPreview).mockReturnValue(pending);
    open();
    await screen.findByLabelText('Kaufpreis');
    fireEvent.change(screen.getByLabelText('Kaufmenge'), { target: { value: '10' } });
    fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '2,35' } });
    const button = screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' });
    expect(button).toBeDisabled();
    expect(screen.getByText(/Der Währungsvorschlag wird noch geprüft/)).toBeVisible();
    expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
    finish({
      currency_code: null,
      source: 'UNKNOWN',
      source_execution_ids: [],
      confirmation_ids: [],
      reason: null,
    });
    await waitFor(() => expect(button).toBeEnabled());
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR');
    fireEvent.click(button);
    await screen.findByRole('heading', { name: 'TR-12345678' });
    expect(
      vi.mocked(tradeManagementApiClient.purchaseFromPlan).mock.calls[0][0].currency_confirmation
        ?.currency_code,
    ).toBe('EUR');
  });

  it('keeps booking blocked if a manually entered currency is cleared while the proposal is pending', async () => {
    vi.mocked(tradeManagementApiClient.executionCurrencyPreview).mockReturnValue(
      new Promise(() => {}),
    );
    open();
    await screen.findByLabelText('Kaufpreis');
    fireEvent.change(screen.getByLabelText('Kaufmenge'), { target: { value: '10' } });
    fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '2,35' } });
    const code = screen.getByLabelText('Ausführungswährung (Code)');
    const button = screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' });
    fireEvent.input(code, { target: { value: 'EUR' } });
    expect(button).toBeEnabled();
    fireEvent.input(code, { target: { value: '' } });
    expect(button).toBeDisabled();
    fireEvent.click(button);
    fireEvent.submit(button.closest('form')!);
    expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
    fireEvent.input(code, { target: { value: 'EU' } });
    expect(button).toBeDisabled();
    fireEvent.input(code, { target: { value: 'USD' } });
    expect(button).toBeEnabled();
    fireEvent.click(button);
    await screen.findByRole('heading', { name: 'TR-12345678' });
    expect(
      vi.mocked(tradeManagementApiClient.purchaseFromPlan).mock.calls[0][0].currency_confirmation,
    ).toEqual({ currency_code: 'USD', source: 'USER_CONFIRMED', note: null });
  });

  it('lets the actual currency on the receipt override the quoted EUR without asking for master data', async () => {
    open();
    await waitFor(() =>
      expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR'),
    );
    await fillActualPurchase();
    fireEvent.input(screen.getByLabelText('Ausführungswährung (Code)'), {
      target: { value: 'USD' },
    });
    fireEvent.change(screen.getByLabelText('Beleg / Erläuterung (optional)'), {
      target: { value: 'Synthetische Kaufabrechnung: USD' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
    await screen.findByRole('heading', { name: 'TR-12345678' });
    expect(
      vi.mocked(tradeManagementApiClient.purchaseFromPlan).mock.calls[0][0].currency_confirmation,
    ).toEqual({
      currency_code: 'USD',
      source: 'USER_CONFIRMED',
      note: 'Synthetische Kaufabrechnung: USD',
    });
  });

  it.each(['missing', 'conflicting'] as const)(
    'leaves only the currency unresolved with %s evidence, retaining completed actual fields',
    async (kind) => {
      vi.mocked(warrantApiClient.listings).mockImplementation((id) =>
        Promise.resolve(
          kind === 'missing' ? [] : [listing(id), listing(id, 'CHF', 'second-listing')],
        ),
      );
      open();
      await screen.findByLabelText('Kaufpreis');
      await fillActualPurchase();
      expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('');
      expect(screen.getByLabelText('Kaufpreis')).toHaveValue('2,35');
      expect(screen.getByLabelText('Kaufmenge')).toHaveValue(10);
      expect(screen.getByLabelText('Kaufdatum', { exact: true })).toHaveValue('2026-08-20');
      fireEvent.input(screen.getByLabelText('Ausführungswährung (Code)'), {
        target: { value: 'EUR' },
      });
      fireEvent.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
      await screen.findByRole('heading', { name: 'TR-12345678' });
      expect(
        vi.mocked(tradeManagementApiClient.purchaseFromPlan).mock.calls[0][0].price_per_unit,
      ).toBe('2.35');
    },
  );

  it('retains the purchase draft through the selection tab and the same retry identity after a failed response', async () => {
    const capture = vi
      .mocked(tradeManagementApiClient.purchaseFromPlan)
      .mockRejectedValueOnce(new Error('Antwort unterbrochen'));
    const user = userEvent.setup();
    open();
    await screen.findByLabelText('Kaufpreis');
    await fillActualPurchase();
    fireEvent.input(screen.getByLabelText('Ausführungswährung (Code)'), {
      target: { value: 'CHF' },
    });
    await user.click(screen.getByRole('link', { name: 'Vergleich und Auswahl' }));
    await user.click(screen.getByRole('link', { name: 'Kauf erfassen' }));
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('CHF');
    expect(screen.getByLabelText('Kaufpreis')).toHaveValue('2,35');
    await user.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
    await screen.findByText('Antwort unterbrochen');
    await user.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
    await screen.findByRole('heading', { name: 'TR-12345678' });
    expect(capture.mock.calls[0][0]).toEqual(capture.mock.calls[1][0]);
  });

  it('keeps an unbound legacy plan blocked and does not create an execution', async () => {
    vi.mocked(tradePlanApiClient.get).mockResolvedValue({
      ...plans[0],
      plan: { ...plans[0].plan, warrant_id: null },
    });
    open();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'kein Optionsschein eindeutig zugeordnet',
    );
    expect(screen.queryByLabelText('Kaufpreis')).not.toBeInTheDocument();
    expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
  });
});
