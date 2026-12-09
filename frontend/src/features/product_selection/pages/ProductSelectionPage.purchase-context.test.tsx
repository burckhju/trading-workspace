import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';

import { marketApiClient } from '../../market/services/client';
import { warrantApiClient } from '../../product/services/client';
import { tradeManagementApiClient } from '../../trade/services/client';
import { tradePlanApiClient } from '../../trade_plan/services/client';
import { tradePlanOverviewApiClient } from '../../trade_plan/services/overviewClient';
import { productSelectionApiClient } from '../services/client';
import { selectionPlanFixture } from '../test/planContextFixtures';
import type {
  ProductSelectionRunDetailResponse,
  ProductSelectionRunSummaryResponse,
} from '../types/api';
import { ProductSelectionPage } from './ProductSelectionPage';

const plan = selectionPlanFixture;
const version = plan.latest_version;
const productId = plan.plan.warrant_id!;
const run: ProductSelectionRunDetailResponse = {
  run: {
    id: 'synthetic-run',
    trade_plan_id: plan.plan.id,
    trade_plan_version_id: version.id,
    trade_plan_version_status: 'APPROVED',
    underlying_id: plan.plan.underlying_id,
    evaluated_at: '2026-08-20T12:00:00Z',
    created_at: '2026-08-20T12:00:00Z',
    created_by: 'synthetic-actor',
    universe_model: { model_id: 'universe', model_version: '1' },
    eligibility_model: { model_id: 'eligibility', model_version: '1' },
    evaluation_model: { model_id: 'evaluation', model_version: '1' },
  },
  evaluations: [
    {
      id: 'synthetic-evaluation',
      run_id: 'synthetic-run',
      warrant_id: productId,
      warrant_terms_version_id: 'synthetic-terms',
      warrant_listing_id: 'synthetic-listing',
      evaluated_at: '2026-08-20T12:00:00Z',
      eligibility_model: { model_id: 'eligibility', model_version: '1' },
      evaluation_model: { model_id: 'evaluation', model_version: '1' },
      inputs: [],
      criteria: [],
      metrics: [],
      eligibility_status: 'ELIGIBLE',
      reasons: [],
    },
  ],
  universe_omissions: [],
  selection: null,
};
const selected: ProductSelectionRunDetailResponse = {
  ...run,
  selection: {
    id: 'synthetic-selection',
    run_id: run.run.id,
    product_evaluation_id: run.evaluations[0].id,
    selected_at: run.run.evaluated_at,
    selected_by: 'synthetic-actor',
    rationale: null,
  },
};
const planRoute = `/product-selection?trade_plan_id=${plan.plan.id}&trade_plan_version_id=${version.id}#purchase`;

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

beforeEach(() => {
  sessionStorage.clear();
  vi.spyOn(tradePlanApiClient, 'get').mockResolvedValue(plan);
  vi.spyOn(tradePlanApiClient, 'version').mockResolvedValue(version);
  vi.spyOn(tradePlanOverviewApiClient, 'list').mockResolvedValue([]);
  vi.spyOn(warrantApiClient, 'list').mockResolvedValue([]);
  vi.spyOn(warrantApiClient, 'terms').mockResolvedValue([]);
  vi.spyOn(warrantApiClient, 'listings').mockResolvedValue([
    {
      id: 'synthetic-listing',
      warrant_id: productId,
      workspace_id: 'synthetic-workspace',
      trading_venue_id: 'synthetic-venue',
      symbol: null,
      quotation_currency_code: 'EUR',
      lifecycle_status: 'ACTIVE',
      version: 1,
      created_at: '2026-08-20T12:00:00Z',
      updated_at: '2026-08-20T12:00:00Z',
    },
  ]);
  vi.spyOn(marketApiClient, 'listIssuers').mockResolvedValue({ items: [] });
  vi.spyOn(productSelectionApiClient, 'get').mockResolvedValue(run);
  vi.spyOn(productSelectionApiClient, 'listForTradePlanVersion').mockResolvedValue([]);
  vi.spyOn(productSelectionApiClient, 'select').mockResolvedValue(selected);
  vi.spyOn(tradeManagementApiClient, 'executionCurrencyPreview').mockResolvedValue({
    currency_code: null,
    source: 'UNKNOWN',
    source_execution_ids: [],
    confirmation_ids: [],
    reason: null,
  });
  vi.spyOn(tradeManagementApiClient, 'purchaseFromPlan').mockRejectedValue(
    new Error('Synthetischer Capture abgefangen'),
  );
  vi.spyOn(tradeManagementApiClient, 'purchaseFromSelection').mockRejectedValue(
    new Error('Synthetischer Capture abgefangen'),
  );
});
afterEach(() => vi.restoreAllMocks());

function open(url: string) {
  render(
    <MemoryRouter initialEntries={[url]}>
      <ProductSelectionPage />
    </MemoryRouter>,
  );
}

function fillFacts() {
  fireEvent.change(screen.getByLabelText('Kaufdatum', { exact: true }), {
    target: { value: '2026-08-20' },
  });
  fireEvent.change(screen.getByLabelText('Kaufmenge'), { target: { value: '7' } });
  fireEvent.change(screen.getByLabelText('Kaufpreis'), { target: { value: '4,56' } });
}

it('retains actual currency and purchase facts when the same bound product gains explicit selection provenance', async () => {
  const user = userEvent.setup();
  open(`/product-selection?run_id=${run.run.id}#purchase`);
  await waitFor(() => expect(screen.getByLabelText('Kaufpreis')).toBeEnabled());
  await waitFor(() =>
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR'),
  );
  fillFacts();
  fireEvent.change(screen.getByLabelText('Ausführungswährung (Code)'), {
    target: { value: 'USD' },
  });
  fireEvent.change(screen.getByLabelText('Beleg / Erläuterung (optional)'), {
    target: { value: 'Tatsächliche synthetische Abrechnung in USD' },
  });
  await user.click(screen.getByRole('link', { name: 'Vergleich und Auswahl' }));
  await user.click(screen.getByRole('button', { name: 'Dieses Produkt auswählen' }));
  await user.click(screen.getByRole('button', { name: 'Auswahl dokumentieren' }));
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  await user.click(screen.getByRole('link', { name: 'Kauf erfassen' }));
  expect(screen.getByLabelText('Kaufmenge')).toHaveValue(7);
  expect(screen.getByLabelText('Kaufpreis')).toHaveValue('4,56');
  expect(screen.getByLabelText('Kaufdatum', { exact: true })).toHaveValue('2026-08-20');
  expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('USD');
  expect(screen.getByLabelText('Beleg / Erläuterung (optional)')).toHaveValue(
    'Tatsächliche synthetische Abrechnung in USD',
  );
  await user.click(screen.getByRole('button', { name: 'Kauf erfassen und Position eröffnen' }));
  await screen.findByText('Synthetischer Capture abgefangen');
  expect(tradeManagementApiClient.purchaseFromSelection).toHaveBeenCalledExactlyOnceWith(
    expect.objectContaining({
      product_selection_id: selected.selection!.id,
      quantity: 7,
      price_per_unit: '4.56',
      currency_confirmation: {
        currency_code: 'USD',
        source: 'USER_CONFIRMED',
        note: 'Tatsächliche synthetische Abrechnung in USD',
      },
    }),
  );
  expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
});

it('cannot submit a direct plan purchase while the saved selection is still being resolved', async () => {
  const history = deferred<ProductSelectionRunSummaryResponse[]>();
  const savedRun = deferred<ProductSelectionRunDetailResponse>();
  vi.mocked(productSelectionApiClient.listForTradePlanVersion).mockReturnValue(history.promise);
  vi.mocked(productSelectionApiClient.get).mockReturnValue(savedRun.promise);
  open(planRoute);
  await screen.findByLabelText('Kaufpreis');
  expect(screen.getByLabelText('Kaufpreis')).toBeDisabled();
  const form = screen.getByLabelText('Kaufpreis').closest('form');
  if (!form) throw new Error('Kaufmaske erwartet');
  fillFacts();
  fireEvent.submit(form);
  expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
  await act(async () => {
    history.resolve([run.run]);
    await history.promise;
  });
  expect(screen.getByLabelText('Kaufpreis')).toBeDisabled();
  fireEvent.submit(form);
  expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
  await act(async () => {
    savedRun.resolve(selected);
    await savedRun.promise;
  });
  await waitFor(() => expect(screen.getByLabelText('Kaufpreis')).toBeEnabled());
  fillFacts();
  fireEvent.submit(form);
  await screen.findByText('Synthetischer Capture abgefangen');
  expect(tradeManagementApiClient.purchaseFromSelection).toHaveBeenCalledExactlyOnceWith(
    expect.objectContaining({
      product_selection_id: selected.selection!.id,
      price_per_unit: '4.56',
    }),
  );
  expect(tradeManagementApiClient.purchaseFromPlan).not.toHaveBeenCalled();
});
