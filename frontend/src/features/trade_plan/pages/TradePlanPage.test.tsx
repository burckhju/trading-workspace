import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, createMemoryRouter, RouterProvider } from 'react-router-dom';

import { candidateApiClient } from '../../candidate/services/client';
import { warrantApiClient } from '../../product/services/client';
import { warrantFixture } from '../test/warrantFixture';
import { marketApiClient } from '../../market/services/client';
import { MarketApiError, MarketTransportError } from '../../market/services/http';
import type { UnderlyingDetailResponse } from '../../market/types/api';
import { tradePlanApiClient } from '../services/client';
import type { TradePlanDetailResponse, TradePlanVersionResponse } from '../types/api';
import { TradePlanPage } from './TradePlanPage';
import { TradePlanWorkflowPage } from './TradePlanWorkflowPage';

vi.mock('../services/client', () => ({
  tradePlanApiClient: {
    create: vi.fn(),
    get: vi.fn(),
    versions: vi.fn(),
    version: vi.fn(),
    amend: vi.fn(),
    submitForReview: vi.fn(),
    approve: vi.fn(),
    returnToDraft: vi.fn(),
    abandon: vi.fn(),
    delete: vi.fn(),
  },
}));
vi.mock('../../product/services/client', () => ({
  warrantApiClient: { list: vi.fn(), get: vi.fn(), listings: vi.fn() },
}));
vi.mock('../../market/services/client', () => ({
  marketApiClient: { getUnderlying: vi.fn(), searchUnderlyings: vi.fn() },
}));
vi.mock('../../candidate/services/client', () => ({
  candidateApiClient: { list: vi.fn(), evaluations: vi.fn() },
}));
const mockedClient = vi.mocked(tradePlanApiClient);
const marketApi = vi.mocked(marketApiClient);
const candidateApi = vi.mocked(candidateApiClient);

const version: TradePlanVersionResponse = {
  id: '22222222-2222-4222-8222-222222222222',
  trade_plan_id: '11111111-1111-4111-8111-111111111111',
  version: 3,
  direction: 'LONG',
  thesis: 'Continuation thesis',
  entry: {
    type: 'PRICE',
    currency: 'EUR',
    price: '100',
    price_from: null,
    price_to: null,
    trigger: null,
    reference_price: null,
    valid_until: null,
    rationale: null,
  },
  invalidation: { stop_price: '95', invalidation_rule: 'Close below support', rationale: null },
  targets: [{ sequence: 1, price: '110', rationale: null }],
  risk_assumptions: { thesis_risk: 'Breakout failure', max_loss_assumption: null, notes: null },
  status: 'APPROVED',
  created_at: '2026-08-11T15:00:00Z',
  created_by: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  previous_version_id: '33333333-3333-4333-8333-333333333333',
  change_reason: 'Raise stop',
  candidate_evaluation: {
    candidate_id: '44444444-4444-4444-8444-444444444444',
    evaluation_id: '55555555-5555-4555-8555-555555555555',
    evaluation_version: 7,
    direction: 'LONG',
    model_id: 'TOP_DOWN_CANDIDATE',
    model_version: '1.0.0',
    qualification: 'QUALIFIED',
    quality_status: 'GOOD',
    evaluated_at: '2026-08-11T14:30:00Z',
    sources: [
      {
        role: 'MARKET_CONTEXT',
        source_type: 'MarketContextAssessment',
        source_id: '66666666-6666-4666-8666-666666666666',
        source_version: 2,
        model_id: 'MARKET_CONTEXT',
        model_version: '1.0.0',
      },
    ],
  },
  approval: {
    approval_id: '77777777-7777-4777-8777-777777777777',
    trade_plan_version_id: '22222222-2222-4222-8222-222222222222',
    version: 3,
    actor: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    approved_at: '2026-08-11T15:10:00Z',
    correlation_id: 'corr-approve',
  },
  events: [
    {
      id: '88888888-8888-4888-8888-888888888888',
      event_type: 'APPROVED',
      from_status: 'READY_FOR_REVIEW',
      to_status: 'APPROVED',
      reason: null,
      actor: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      correlation_id: 'corr-approve',
      occurred_at: '2026-08-11T15:10:00Z',
    },
  ],
};

const detail: TradePlanDetailResponse = {
  plan: {
    id: '11111111-1111-4111-8111-111111111111',
    warrant_id: 'warrant-a',
    underlying_id: '99999999-9999-4999-8999-999999999999',
    origin_type: 'CANDIDATE_EVALUATION',
    candidate_id: '44444444-4444-4444-8444-444444444444',
    candidate_evaluation_id: '55555555-5555-4555-8555-555555555555',
    created_at: '2026-08-11T14:45:00Z',
    created_by: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  },
  latest_version: version,
};

const underlying: UnderlyingDetailResponse = {
  id: detail.plan.underlying_id,
  type: 'STOCK',
  name: 'Apple Inc.',
  isin: 'US0378331005',
  wkn: '865985',
  lifecycle_status: 'ACTIVE',
  quality_status: 'VERIFIED',
  version: 1,
  created_at: version.created_at,
  updated_at: version.created_at,
  primary_listing: null,
  listings: [],
};
const manualDetail: TradePlanDetailResponse = {
  plan: {
    ...detail.plan,
    origin_type: 'MANUAL',
    candidate_id: null,
    candidate_evaluation_id: null,
  },
  latest_version: {
    ...version,
    version: 1,
    status: 'DRAFT',
    previous_version_id: null,
    change_reason: null,
    candidate_evaluation: null,
    approval: null,
    events: [],
  },
};
function mount(path = `/trade-plans?underlying_id=${underlying.id}`) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <TradePlanPage />
    </MemoryRouter>,
  );
}
async function fillContent() {
  await screen.findByLabelText('Handelsidee und Begründung');
  await waitFor(() =>
    expect(screen.getByLabelText('Währung für Stop und Ziele')).toHaveValue('EUR'),
  );
  expect(screen.getByLabelText('Währung')).toHaveValue('');
  fireEvent.change(screen.getByLabelText('Handelsidee und Begründung'), {
    target: { value: 'Breakout continuation' },
  });
  fireEvent.change(screen.getByLabelText('Währung'), { target: { value: 'USD' } });
  fireEvent.change(screen.getByLabelText('Einstiegspreis'), {
    target: { value: '100.000000123456789' },
  });
  fireEvent.change(screen.getByLabelText('Technischer Stop'), { target: { value: '95' } });
  fireEvent.change(screen.getByLabelText('Kursziel 1'), { target: { value: '110' } });
  fireEvent.change(screen.getByLabelText('Risikoannahme'), {
    target: { value: 'False breakout' },
  });
}
function submit() {
  fireEvent.click(screen.getByRole('button', { name: 'Tradeplan als Entwurf speichern' }));
}

describe('TradePlanPage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(warrantApiClient.listings).mockImplementation((warrantId) =>
      Promise.resolve([
        {
          id: 'listing-' + warrantId,
          warrant_id: warrantId,
          quotation_currency_code: 'EUR',
          lifecycle_status: 'ACTIVE',
        } as Awaited<ReturnType<typeof warrantApiClient.listings>>[number],
      ]),
    );
    vi.mocked(warrantApiClient.list).mockResolvedValue([warrantFixture(underlying.id)]);
    vi.mocked(warrantApiClient.get).mockResolvedValue(warrantFixture(underlying.id));
    marketApi.getUnderlying.mockResolvedValue(underlying);
    mockedClient.get.mockResolvedValue(manualDetail);
    mockedClient.versions.mockResolvedValue([manualDetail.latest_version]);
    mockedClient.version.mockResolvedValue(manualDetail.latest_version);
    mockedClient.create.mockResolvedValue(manualDetail);
    candidateApi.list.mockResolvedValue([
      {
        id: detail.plan.candidate_id!,
        underlying_id: underlying.id,
        status: 'READY_FOR_PLANNING',
        created_at: version.created_at,
        created_by: version.created_by,
      },
    ]);
    candidateApi.evaluations.mockResolvedValue([
      {
        id: detail.plan.candidate_evaluation_id!,
        version: 7,
        direction: 'LONG',
        model_id: 'TOP_DOWN_CANDIDATE',
        model_version: '1.0.0',
        qualification: 'QUALIFIED',
        quality_status: 'GOOD',
        warnings: [],
        evaluated_at: version.created_at,
        criteria: [],
      },
    ]);
  });

  it('shows exact stored candidate provenance, source snapshots and lifecycle on the central view', async () => {
    mockedClient.get.mockResolvedValue(detail);
    mockedClient.versions.mockResolvedValue([version]);
    mount(`/trade-plans?trade_plan_id=${detail.plan.id}`);
    await screen.findByRole('heading', { name: 'TP-11111111' });
    fireEvent.click(screen.getByText('Herkunft und Verlauf anzeigen'));
    fireEvent.click(screen.getByText('Technische Herkunftsnachweise anzeigen'));
    expect(screen.getByText(/gespeicherte Evaluation v7/)).toBeInTheDocument();
    expect(screen.getAllByText(/MARKET_CONTEXT/).length).toBeGreaterThan(0);
    expect(screen.getByText('Lifecycle für Version 3')).toBeInTheDocument();
    expect(screen.getByText(/Correlation corr-approve/)).toBeInTheDocument();
    expect(screen.getByText('Freigabenachweis')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Produktauswahl starten' })).toHaveAttribute(
      'href',
      `/product-selection?trade_plan_id=${detail.plan.id}&trade_plan_version_id=${version.id}`,
    );
    expect(screen.queryByLabelText('Underlying-ID')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Handelsidee und Begründung')).not.toBeInTheDocument();
  });

  it('creates with one bound underlying, explicit plan currency and full content, then shows only the central view', async () => {
    mount();
    await fillContent();
    expect(screen.queryByLabelText('Underlying-ID')).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Apple Inc.' })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Invalidierungsregel'), {
      target: { value: 'Close below support' },
    });
    fireEvent.change(screen.getByLabelText('Zielbegründung 1'), {
      target: { value: 'Prior high' },
    });
    fireEvent.click(screen.getByText('Weitere Risikoangaben'));
    fireEvent.change(screen.getByLabelText('Maximaler Verlust (Annahme, optional)'), {
      target: { value: '5%' },
    });
    fireEvent.change(screen.getByLabelText('Ergänzende Risikonotizen'), {
      target: { value: 'No position sizing' },
    });
    submit();
    await waitFor(() => expect(mockedClient.create).toHaveBeenCalledTimes(1));
    expect(mockedClient.create.mock.calls[0][0]).toEqual({
      origin_type: 'MANUAL',
      underlying_id: underlying.id,
      warrant_id: 'warrant-a',
      thesis: 'Breakout continuation',
      entry: { type: 'PRICE', currency: 'USD', price: '100.000000123456789' },
      invalidation: {
        stop_price: '95',
        invalidation_rule: 'Close below support',
        price_binding: { basis: 'WARRANT', instrument_id: 'warrant-a', currency: 'EUR' },
      },
      targets: [
        {
          sequence: 1,
          price: '110',
          rationale: 'Prior high',
          price_binding: { basis: 'WARRANT', instrument_id: 'warrant-a', currency: 'EUR' },
        },
      ],
      risk_assumptions: {
        thesis_risk: 'False breakout',
        max_loss_assumption: '5%',
        notes: 'No position sizing',
      },
    });
    await screen.findByRole('heading', { name: 'TP-11111111' });
    expect(screen.getByText('Tradeplan wurde als Entwurf gespeichert.')).toBeInTheDocument();
    expect(screen.queryByLabelText('Handelsidee und Begründung')).not.toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Tradeplan als Entwurf speichern' }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Zur Prüfung einreichen' })).toBeInTheDocument();
  });

  it('prefills a single rule axis from the exact selected warrant and applies it to additional targets', async () => {
    mount();
    await fillContent();
    expect(screen.getByLabelText('Instrument für Stop und Ziele')).toHaveValue('WARRANT');
    expect(screen.getByLabelText('Währung für Stop und Ziele')).toHaveValue('EUR');
    expect(screen.queryByLabelText('Instrument für Stop')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Währung für Kursziel 1')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Ziel hinzufügen' }));
    fireEvent.change(screen.getByLabelText('Kursziel 2'), { target: { value: '120' } });
    submit();
    await waitFor(() => expect(mockedClient.create).toHaveBeenCalledTimes(1));
    const request = mockedClient.create.mock.calls[0][0];
    const binding = { basis: 'WARRANT', instrument_id: 'warrant-a', currency: 'EUR' };
    expect(request.invalidation.price_binding).toEqual(binding);
    expect(request.targets.map((target) => target.price_binding)).toEqual([binding, binding]);
    expect(request.entry.currency).toBe('USD');
    expect(warrantApiClient.listings).toHaveBeenCalledTimes(1);
  });

  it('does not infer a currency from conflicting active listings and allows one manual currency for both rules', async () => {
    vi.mocked(warrantApiClient.listings).mockResolvedValue(
      ['EUR', 'CHF'].map((currency) => ({
        warrant_id: 'warrant-a',
        lifecycle_status: 'ACTIVE',
        quotation_currency_code: currency,
      })) as Awaited<ReturnType<typeof warrantApiClient.listings>>,
    );
    mount();
    const currency = await screen.findByLabelText('Währung für Stop und Ziele');
    await waitFor(() => expect(warrantApiClient.listings).toHaveBeenCalledTimes(1));
    expect(currency).toHaveValue('');
    expect(screen.getByRole('button', { name: 'Tradeplan als Entwurf speichern' })).toBeDisabled();
    fireEvent.change(currency, { target: { value: 'eur' } });
    await fillContent();
    submit();
    await waitFor(() => expect(mockedClient.create).toHaveBeenCalledTimes(1));
    expect(mockedClient.create.mock.calls[0][0].invalidation.price_binding?.currency).toBe('EUR');
    expect(mockedClient.create.mock.calls[0][0].targets[0].price_binding?.currency).toBe('EUR');
  });

  it('keeps a manually entered shared currency even when the listing read finishes later', async () => {
    let deliver!: (listings: Awaited<ReturnType<typeof warrantApiClient.listings>>) => void;
    vi.mocked(warrantApiClient.listings).mockReturnValue(
      new Promise((resolve) => (deliver = resolve)),
    );
    mount();
    const currency = await screen.findByLabelText('Währung für Stop und Ziele');
    fireEvent.change(currency, { target: { value: 'CHF' } });
    await waitFor(() => expect(warrantApiClient.listings).toHaveBeenCalledTimes(1));
    await act(async () => {
      deliver([
        { warrant_id: 'warrant-a', lifecycle_status: 'ACTIVE', quotation_currency_code: 'EUR' },
      ] as Awaited<ReturnType<typeof warrantApiClient.listings>>);
      await Promise.resolve();
    });
    expect(currency).toHaveValue('CHF');
    expect(screen.getByLabelText('Währung')).toHaveValue('');
  });

  it('ignores a delayed quote-currency lookup for a previously selected warrant', async () => {
    vi.mocked(warrantApiClient.list).mockResolvedValue([
      warrantFixture(underlying.id),
      warrantFixture(underlying.id, 'warrant-b'),
    ]);
    type Listings = Awaited<ReturnType<typeof warrantApiClient.listings>>;
    let deliverOld!: (listings: Listings) => void;
    vi.mocked(warrantApiClient.listings).mockImplementation((id) => {
      if (id === 'warrant-a') return new Promise((resolve) => (deliverOld = resolve));
      return Promise.resolve(
        ['USD', 'CHF'].map((currency) => ({
          warrant_id: id,
          lifecycle_status: 'ACTIVE',
          quotation_currency_code: currency,
        })) as Listings,
      );
    });
    mount();
    const select = await screen.findByLabelText('Optionsschein für diesen Tradeplan');
    fireEvent.change(select, { target: { value: 'warrant-a' } });
    await waitFor(() => expect(warrantApiClient.listings).toHaveBeenCalledTimes(1));
    fireEvent.change(select, { target: { value: 'warrant-b' } });
    await waitFor(() => expect(warrantApiClient.listings).toHaveBeenCalledTimes(2));
    await act(async () => {
      deliverOld([
        { warrant_id: 'warrant-a', lifecycle_status: 'ACTIVE', quotation_currency_code: 'EUR' },
      ] as Listings);
      await Promise.resolve();
    });
    expect(screen.getByLabelText('Währung für Stop und Ziele')).toHaveValue('');
    expect(screen.getByRole('button', { name: 'Tradeplan als Entwurf speichern' })).toBeDisabled();
  });

  it('retains explicit values when switching to individual rules and allows a different axis for the target', async () => {
    mount();
    await fillContent();
    fireEvent.change(screen.getByLabelText('Instrument für Stop und Ziele'), {
      target: { value: 'SEPARATE' },
    });
    expect(screen.getByLabelText('Instrument für Stop')).toHaveValue('WARRANT');
    expect(screen.getByLabelText('Währung für Kursziel 1')).toHaveValue('EUR');
    fireEvent.change(screen.getByLabelText('Instrument für Kursziel 1'), {
      target: { value: 'UNDERLYING' },
    });
    fireEvent.change(screen.getByLabelText('Währung für Kursziel 1'), { target: { value: 'USD' } });
    submit();
    await waitFor(() => expect(mockedClient.create).toHaveBeenCalledTimes(1));
    expect(mockedClient.create.mock.calls[0][0]).toMatchObject({
      invalidation: {
        price_binding: { basis: 'WARRANT', instrument_id: 'warrant-a', currency: 'EUR' },
      },
      targets: [
        { price_binding: { basis: 'UNDERLYING', instrument_id: underlying.id, currency: 'USD' } },
      ],
    });
  });

  it('requires renewed price-axis selection when switching warrants after entering thresholds', async () => {
    vi.mocked(warrantApiClient.list).mockResolvedValue([
      warrantFixture(underlying.id),
      warrantFixture(underlying.id, 'warrant-b'),
    ]);
    mount();
    const select = await screen.findByLabelText('Optionsschein für diesen Tradeplan');
    fireEvent.change(select, { target: { value: 'warrant-a' } });
    await fillContent();
    fireEvent.change(select, { target: { value: 'warrant-b' } });
    expect(screen.getByLabelText('Instrument für Stop und Ziele')).toHaveValue('SEPARATE');
    expect(screen.getByLabelText('Technischer Stop')).toHaveValue('95');
    expect(screen.getByLabelText('Instrument für Stop')).toHaveValue('');
    expect(screen.getByLabelText('Instrument für Kursziel 1')).toHaveValue('');
    expect(screen.getByRole('alert')).toHaveTextContent('Optionsschein gewechselt');
  });

  it('pins a concrete CandidateEvaluation despite a newer evaluation and never sends an underlying override', async () => {
    const exact = (await candidateApi.evaluations(detail.plan.candidate_id!))[0];
    candidateApi.evaluations.mockResolvedValue([
      { ...exact, id: 'new-evaluation', version: 8 },
      exact,
    ]);
    mockedClient.create.mockResolvedValue({
      ...detail,
      latest_version: { ...version, status: 'DRAFT' },
    });
    mount(
      `/trade-plans?candidate_id=${detail.plan.candidate_id}&candidate_evaluation_id=${detail.plan.candidate_evaluation_id}`,
    );
    await fillContent();
    fireEvent.change(screen.getByLabelText('Einstiegsart'), { target: { value: 'TRIGGER' } });
    fireEvent.change(screen.getByLabelText('Trigger'), { target: { value: 'Break above 101' } });
    expect(screen.getByText(/CandidateEvaluation · Version 7/)).toBeInTheDocument();
    expect(screen.queryByLabelText('Candidate-ID')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('CandidateEvaluation-ID')).not.toBeInTheDocument();
    submit();
    await waitFor(() => expect(mockedClient.create).toHaveBeenCalledTimes(1));
    expect(mockedClient.create.mock.calls[0][0]).toMatchObject({
      origin_type: 'CANDIDATE_EVALUATION',
      candidate_id: detail.plan.candidate_id,
      candidate_evaluation_id: detail.plan.candidate_evaluation_id,
      entry: { type: 'TRIGGER', trigger: 'Break above 101', price: null },
    });
    expect(mockedClient.create.mock.calls[0][0]).not.toHaveProperty('underlying_id');
  });

  it('locks all affected inputs synchronously and ignores repeated submission', async () => {
    let resolve!: (value: TradePlanDetailResponse) => void;
    mockedClient.create.mockReturnValue(
      new Promise((done) => {
        resolve = done;
      }),
    );
    mount();
    await fillContent();
    const form = screen.getByLabelText('Handelsidee und Begründung').closest('form')!;
    act(() => {
      fireEvent.submit(form);
      fireEvent.submit(form);
    });
    expect(mockedClient.create).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText('Handelsidee und Begründung')).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Ursprung wechseln' })).toBeDisabled();
    await act(async () => {
      resolve(manualDetail);
      await Promise.resolve();
    });
    expect(await screen.findByRole('heading', { name: 'TP-11111111' })).toBeInTheDocument();
  });

  it('retains inputs and a visible conflict without changing the selected origin', async () => {
    mockedClient.create.mockRejectedValue(
      new MarketApiError(409, {
        code: 'CONTEXT_CONFLICT',
        message: 'Ursprung ist nicht mehr verfügbar',
        details: [],
        timestamp: version.created_at,
      }),
    );
    mount();
    await fillContent();
    submit();
    expect(await screen.findByText('Ursprung ist nicht mehr verfügbar')).toBeInTheDocument();
    expect(screen.getByLabelText('Handelsidee und Begründung')).toHaveValue(
      'Breakout continuation',
    );
    expect(screen.getByLabelText('Währung')).toHaveValue('USD');
    expect(mockedClient.create).toHaveBeenCalledTimes(1);
  });

  it('does not repeat a write when the result is unknown', async () => {
    mockedClient.create.mockRejectedValue(new MarketTransportError('network unavailable'));
    mount();
    await fillContent();
    submit();
    expect(await screen.findByText(/Abschluss der Speicherung ist unklar/)).toBeInTheDocument();
    expect(screen.getByLabelText('Handelsidee und Begründung')).toHaveValue(
      'Breakout continuation',
    );
    expect(screen.getByRole('button', { name: 'Tradeplan als Entwurf speichern' })).toBeDisabled();
    expect(mockedClient.create).toHaveBeenCalledTimes(1);
  });

  it('retains a confirmed creation when the following read fails', async () => {
    mockedClient.get.mockRejectedValue(new Error('reload failed'));
    mount();
    await fillContent();
    submit();
    expect(await screen.findByRole('heading', { name: 'TP-11111111' })).toBeInTheDocument();
    expect(screen.getByText('Tradeplan wurde als Entwurf gespeichert.')).toBeInTheDocument();
    expect(
      await screen.findByText(/Planansicht konnte nicht aktualisiert werden: reload failed/),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText('Handelsidee und Begründung')).not.toBeInTheDocument();
    expect(mockedClient.create).toHaveBeenCalledTimes(1);
  });

  it.each([
    { underlying_id: 'other-underlying' },
    { warrant_id: 'other-warrant-on-same-underlying' },
  ])(
    'does not accept contradictory instrument references in a creation receipt (%o)',
    async (mismatch) => {
      mockedClient.create.mockResolvedValue({
        ...manualDetail,
        plan: { ...manualDetail.plan, ...mismatch },
      });
      mount();
      await fillContent();
      submit();
      expect(
        await screen.findByText(/zurückgegebenen Referenzen passen nicht/),
      ).toBeInTheDocument();
      expect(screen.getByLabelText('Handelsidee und Begründung')).toHaveValue(
        'Breakout continuation',
      );
      expect(
        screen.getByRole('button', { name: 'Tradeplan als Entwurf speichern' }),
      ).toBeDisabled();
    },
  );

  it.each(['empty', 'approved', 'manual-candidate', 'missing-version-id'])(
    'treats malformed success %s as an unconfirmed result and preserves input',
    async (kind) => {
      const returned = kind === 'empty' ? null : structuredClone(manualDetail);
      if (returned && kind === 'approved') returned.latest_version.status = 'APPROVED';
      if (returned && kind === 'manual-candidate')
        returned.plan.candidate_id = 'unexpected-candidate';
      if (returned && kind === 'missing-version-id') returned.latest_version.id = '';
      mockedClient.create.mockResolvedValue(returned as TradePlanDetailResponse);
      mount();
      await fillContent();
      submit();
      expect(
        await screen.findByText(/zurückgegebenen Referenzen passen nicht/),
      ).toBeInTheDocument();
      expect(screen.getByLabelText('Handelsidee und Begründung')).toHaveValue(
        'Breakout continuation',
      );
      expect(
        screen.getByRole('button', { name: 'Tradeplan als Entwurf speichern' }),
      ).toBeDisabled();
      expect(mockedClient.create).toHaveBeenCalledTimes(1);
    },
  );

  it('requires an explicit discard before changing an unsaved origin and preserves it when cancelled', async () => {
    const router = createMemoryRouter(
      [{ path: '/trade-plans', element: <TradePlanWorkflowPage /> }],
      { initialEntries: [`/trade-plans?underlying_id=${underlying.id}`] },
    );
    render(<RouterProvider router={router} />);
    await fillContent();
    fireEvent.click(screen.getByRole('button', { name: 'Ursprung wechseln' }));
    expect(await screen.findByRole('alertdialog')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Hier bleiben' })).toHaveFocus();
    fireEvent.click(screen.getByRole('button', { name: 'Hier bleiben' }));
    expect(screen.getByLabelText('Handelsidee und Begründung')).toHaveValue(
      'Breakout continuation',
    );
    fireEvent.click(screen.getByRole('button', { name: 'Ursprung wechseln' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Eingaben verwerfen und wechseln' }));
    expect(await screen.findByLabelText('Basiswert suchen')).toBeInTheDocument();
    expect(mockedClient.create).not.toHaveBeenCalled();
  });
});
