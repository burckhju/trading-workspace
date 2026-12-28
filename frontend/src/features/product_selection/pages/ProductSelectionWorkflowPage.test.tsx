import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest';

import { tradePlanApiClient } from '../../trade_plan/services/client';
import { selectionPlanFixture } from '../test/planContextFixtures';
import { ProductSelectionWorkflowPage } from './ProductSelectionWorkflowPage';

const approvedPlan = {
  warrant_name: 'Synthetic Plan Call',
  warrant_id: 'warrant',
  warrant_isin: 'DE000DX12345',
  id: '00000000-0000-4000-8000-000000000201',
  underlying_id: '00000000-0000-4000-8000-000000000301',
  origin_type: 'MANUAL',
  created_at: '2026-09-08T10:00:00Z',
  latest_version_id: '00000000-0000-4000-8000-000000000202',
  latest_version: 3,
  status: 'APPROVED',
};

const draftPlan = {
  ...approvedPlan,
  id: '00000000-0000-4000-8000-000000000211',
  latest_version_id: '00000000-0000-4000-8000-000000000212',
  status: 'DRAFT',
};

const underlying = {
  id: approvedPlan.underlying_id,
  name: 'DAX',
  asset_class: 'INDEX',
  currency: 'EUR',
  isin: 'DE0008469008',
  wkn: '846900',
  status: 'ACTIVE',
  primary_listing: {
    id: '00000000-0000-4000-8000-000000000401',
    ticker: 'DAX',
  },
};

beforeEach(() => {
  vi.spyOn(tradePlanApiClient, 'versions').mockImplementation((id) =>
    Promise.resolve([
      id === approvedPlan.id
        ? selectionPlanFixture.latest_version
        : {
            ...selectionPlanFixture.latest_version,
            id: draftPlan.latest_version_id,
            trade_plan_id: draftPlan.id,
            status: 'DRAFT',
          },
    ]),
  );
});
afterEach(() => vi.restoreAllMocks());

describe('ProductSelectionWorkflowPage', () => {
  afterEach(() => vi.restoreAllMocks());

  it('offers approved trade plans without requiring UUID input', async () => {
    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(JSON.stringify([approvedPlan, draftPlan]), { status: 200 }),
      )
      .mockResolvedValueOnce(new Response(JSON.stringify(underlying), { status: 200 }));

    render(
      <MemoryRouter initialEntries={['/product-selection']}>
        <ProductSelectionWorkflowPage />
      </MemoryRouter>,
    );

    expect(await screen.findByRole('heading', { name: 'Synthetic Plan Call' })).toBeInTheDocument();
    expect(screen.getByText('TP-00000000')).toBeInTheDocument();
    expect(screen.queryByLabelText('TradePlan-ID')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('TradePlanVersion-ID')).not.toBeInTheDocument();

    const link = screen.getByRole('link', {
      name: 'Produktauswahl für diesen Tradeplan öffnen',
    });
    expect(link).toHaveAttribute(
      'href',
      `/product-selection?trade_plan_id=${approvedPlan.id}&trade_plan_version_id=${approvedPlan.latest_version_id}`,
    );
  });

  it('shows a helpful empty state when no approved plan exists', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify([draftPlan]), { status: 200 }),
    );

    render(
      <MemoryRouter initialEntries={['/product-selection']}>
        <ProductSelectionWorkflowPage />
      </MemoryRouter>,
    );

    expect(
      await screen.findByRole('heading', { name: 'Kein freigegebener Tradeplan verfügbar' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Zu den Tradeplänen' })).toHaveAttribute(
      'href',
      '/trade-plans/overview',
    );
  });
});

it('uses the exact selected product name with WKN/ISIN, not the plan reference or underlying as product', async () => {
  const plan = {
    ...approvedPlan,
    underlying_name: 'DAX',
    underlying_isin: 'DE0008469008',
    underlying_wkn: '846900',
    warrant_name: 'Selected DAX Call',
    selected_product: {
      run_id: 'selected-run',
      product_evaluation_id: 'evaluation',
      warrant_id: 'warrant',
      display_name: 'Selected DAX Call',
      wkn: 'DX1234',
      isin: 'DE000DX12345',
    },
  };
  const fetchMock = vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue(new Response(JSON.stringify([plan]), { status: 200 }));
  render(
    <MemoryRouter>
      <ProductSelectionWorkflowPage />
    </MemoryRouter>,
  );
  expect(await screen.findByRole('heading', { name: 'Selected DAX Call' })).toBeInTheDocument();
  expect(screen.getByText(/WKN DX1234/)).toHaveTextContent('DE000DX12345');
  expect(screen.getByText(/Basiswert: DAX/)).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Ausgewähltes Produkt öffnen' })).toHaveAttribute(
    'href',
    `/product-selection?run_id=selected-run&trade_plan_id=${approvedPlan.id}&trade_plan_version_id=${approvedPlan.latest_version_id}`,
  );
  expect(fetchMock).toHaveBeenCalledTimes(1);
});
it('shows explicit no-selection for the current version and never inherits another product', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(
      JSON.stringify([{ ...approvedPlan, underlying_name: 'DAX', selected_product: null }]),
      { status: 200 },
    ),
  );
  render(
    <MemoryRouter>
      <ProductSelectionWorkflowPage />
    </MemoryRouter>,
  );
  expect(
    await screen.findByText(
      /Kein Auswahlbeleg für diese Version.*direkt für den gebundenen Optionsschein/,
    ),
  ).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Kauf für diesen Optionsschein erfassen' }),
  ).toHaveAttribute(
    'href',
    `/product-selection?trade_plan_id=${approvedPlan.id}&trade_plan_version_id=${approvedPlan.latest_version_id}#purchase`,
  );
  expect(
    screen.queryByRole('link', { name: 'Ausgewähltes Produkt öffnen' }),
  ).not.toBeInTheDocument();
});

it('offers the earlier approved version explicitly while latest is a draft, without inheriting latest product labels', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(
      JSON.stringify([
        {
          ...approvedPlan,
          latest_version_id: 'new-draft',
          latest_version: 4,
          status: 'DRAFT',
          underlying_name: 'DAX',
          selected_product: null,
        },
      ]),
      { status: 200 },
    ),
  );
  vi.mocked(tradePlanApiClient.versions).mockResolvedValue([
    selectionPlanFixture.latest_version,
    { ...selectionPlanFixture.latest_version, id: 'new-draft', version: 4, status: 'DRAFT' },
  ]);
  render(
    <MemoryRouter>
      <ProductSelectionWorkflowPage />
    </MemoryRouter>,
  );
  expect(await screen.findByRole('heading', { name: 'Synthetic Plan Call' })).toBeInTheDocument();
  expect(
    screen.getByRole('link', { name: 'Produktauswahl für diesen Tradeplan öffnen' }),
  ).toHaveAttribute(
    'href',
    `/product-selection?trade_plan_id=${approvedPlan.id}&trade_plan_version_id=${approvedPlan.latest_version_id}`,
  );
  expect(screen.getByRole('link', { name: 'Planversion ansehen' })).toHaveAttribute(
    'href',
    `/trade-plans?trade_plan_id=${approvedPlan.id}&trade_plan_version_id=${approvedPlan.latest_version_id}`,
  );
  expect(screen.getByText('3')).toBeInTheDocument();
  expect(
    screen.queryByRole('link', { name: 'Ausgewähltes Produkt öffnen' }),
  ).not.toBeInTheDocument();
});

it('keeps a legacy selection available as history while its plan has no bound warrant', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    Response.json([
      {
        ...approvedPlan,
        underlying_name: 'Synthetic stock',
        warrant_id: null,
        selected_product: {
          run_id: 'old-run',
          warrant_id: 'historical-warrant',
          isin: 'DE000SYN0001',
        },
      },
    ]),
  );
  render(
    <MemoryRouter>
      <ProductSelectionWorkflowPage />
    </MemoryRouter>,
  );
  expect(
    await screen.findByRole('link', { name: 'Historischen Auswahlbeleg ansehen' }),
  ).toHaveAttribute(
    'href',
    `/product-selection?run_id=old-run&trade_plan_id=${approvedPlan.id}&trade_plan_version_id=${approvedPlan.latest_version_id}`,
  );
  expect(
    screen.queryByRole('link', { name: 'Kauf für diesen Optionsschein erfassen' }),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole('link', { name: 'Produktauswahl für diesen Tradeplan öffnen' }),
  ).not.toBeInTheDocument();
});
