import { cloneElement, type ReactElement } from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import {
  positionPriceHistory,
  positionPriceSeries,
} from '../../../test/positionPriceHistoryFixtures';
import { postTradeReviewContextFixture } from '../../../test/postTradeReviewContextFixture';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';
import { PostTradeReviewContext } from './PostTradeReviewContext';

vi.mock('recharts', async (original) => ({
  ...(await original<typeof import('recharts')>()),
  ResponsiveContainer: ({
    children,
  }: {
    children: ReactElement<{ width: number; height: number }>;
  }) => cloneElement(children, { width: 720, height: 288 }),
}));

function show(context: PostTradeReviewContextResponse = postTradeReviewContextFixture()) {
  return render(
    <MemoryRouter>
      <PostTradeReviewContext context={context} />
    </MemoryRouter>,
  );
}

it('identifies a bound-plan purchase and retains its exact original plan without inventing a selection', () => {
  const context = postTradeReviewContextFixture();
  context.origin = 'WORKSPACE_PLAN';
  show(context);
  expect(screen.getByText(/Trade aus einem gebundenen Tradeplan/)).toBeVisible();
  expect(screen.getByText('Ursprüngliche Planversion V1')).toBeVisible();
  expect(screen.getByRole('link', { name: 'Genau diese Planversion öffnen' })).toHaveAttribute(
    'href',
    expect.stringContaining(`trade_plan_version_id=${context.planning.original!.id}`),
  );
  expect(screen.queryByText('Externer Trade')).not.toBeInTheDocument();
});

it('shows the pinned original, dated draft amendment and complete lifetime owner amounts across the year boundary', async () => {
  const context = postTradeReviewContextFixture();
  context.planning.amendments[0].status = 'DRAFT';
  show(context);
  expect(screen.getByText('Ursprüngliche Planversion V1')).toBeVisible();
  expect(screen.getByText(context.planning.original!.thesis)).toBeVisible();
  expect(screen.getByText('Beim ersten Ziel 50 Stück verkaufen.')).toBeVisible();
  expect(screen.getByText('600,00 EUR')).toBeVisible();
  expect(screen.getByText('650,00 EUR')).toBeVisible();
  expect(screen.getByText('50,00 EUR')).toBeVisible();
  expect(screen.getByText(/Ergebnis nach Gebühren nicht verfügbar/)).toBeVisible();
  expect(
    screen.getByText(/einschließlich Teilverkäufen aus früheren Kalenderjahren/),
  ).toBeVisible();
  await userEvent.click(screen.getByText('Spätere Planänderungen (1)'));
  expect(
    screen.getByText(
      'Status dieser Version: Entwurf. Die Speicherung belegt keine tatsächliche Anwendung beim Trade.',
    ),
  ).toBeVisible();
  expect(screen.getByText(context.planning.amendments[0].thesis)).toBeVisible();
  expect(screen.getByText(context.planning.original!.thesis)).toBeVisible();
  expect(screen.getByRole('link', { name: 'Genau diese Planversion öffnen' })).toHaveAttribute(
    'href',
    expect.stringContaining(`trade_plan_version_id=${context.planning.original!.id}`),
  );
  const table = screen.getByRole('table', { name: 'Tatsächliche Buchungen des gesamten Trades' });
  expect(within(table).getAllByRole('row')).toHaveLength(6);
  const first = within(table).getByRole('row', { name: /Kauf 20.12.2025/ });
  expect(first).toHaveTextContent('100 Stück');
  expect(first).toHaveTextContent('2 EUR');
  expect(first).toHaveTextContent('Uhrzeit nicht dokumentiert');
  expect(first).not.toHaveTextContent(/\d{2}:\d{2}/);
  expect(within(table).getByRole('row', { name: /Nachkauf 22.12.2025/ })).toHaveTextContent(
    '10:30',
  );
  expect(within(table).getByRole('row', { name: /Teilverkauf 29.12.2025/ })).toBeVisible();
  expect(within(table).getByRole('row', { name: /Teilverkauf 03.01.2026/ })).toBeVisible();
  expect(within(table).getByRole('row', { name: /Vollausstieg 07.01.2026/ })).toBeVisible();
});

it('keeps all five booking markers without warrant prices, shares the day range, and puts original levels only on the underlying axis', async () => {
  show();
  const warrant = await screen.findByRole('region', { name: 'Optionsschein · EUR' });
  const underlying = await screen.findByRole('region', { name: 'Basiswert · USD' });
  await waitFor(() => expect(warrant.querySelectorAll('.recharts-scatter-symbol')).toHaveLength(5));
  expect(warrant.querySelector('.recharts-scatter-line')).toBeNull();
  expect(warrant.querySelectorAll('.recharts-reference-area')).toHaveLength(2);
  expect(underlying.querySelectorAll('.recharts-reference-area')).toHaveLength(2);
  expect(within(warrant).getByText('Vollausstieg')).toBeVisible();
  expect(within(underlying).getByText('Vollausstieg')).toBeVisible();
  expect(within(warrant).getByText('Vollausstieg').closest('text')).toHaveAttribute(
    'text-anchor',
    'end',
  );
  expect(within(underlying).getByText('Vollausstieg').closest('text')).toHaveAttribute(
    'text-anchor',
    'end',
  );
  expect(within(underlying).getByText('Ursprünglicher Stop')).toBeVisible();
  expect(within(underlying).getByText('Ursprüngliches Ziel 1')).toBeVisible();
  expect(within(warrant).queryByText('Ursprünglicher Stop')).not.toBeInTheDocument();
  expect(within(underlying).queryByLabelText('Darstellung')).not.toBeInTheDocument();
  expect(
    within(underlying).getByText(/Gespeicherte Tagesschlusskurse, keine ergänzten Zwischenwerte/),
  ).toBeVisible();
  expect(within(underlying).queryByText(/TIME_SERIES_COMPARISON/)).not.toBeInTheDocument();
  expect(
    within(screen.getByRole('region', { name: 'Kursverlauf und Buchungen' })).getByText(
      /Historische Optionsscheinkurse fehlen/,
    ),
  ).toBeVisible();
  const curves = underlying.querySelectorAll('.recharts-line-curve');
  expect(curves.length).toBeGreaterThan(0);
  // Owner-supplied gaps remain visible breaks in the existing EOD renderer.
  expect(curves[0].getAttribute('d')?.match(/M/g)?.length).toBeGreaterThan(1);
});

it('draws every isolated stored underlying observation without connecting the gaps between them', async () => {
  const context = postTradeReviewContextFixture();
  const series = context.underlying_history!.series[0];
  series.points = series.points
    .slice(0, 3)
    .map((point, index) => ({ ...point, gap_before: index > 0 }));
  series.observation_count = 3;
  series.last_date = series.points[2].trading_date;
  show(context);
  const underlying = await screen.findByRole('region', { name: 'Basiswert · USD' });
  await waitFor(() => expect(underlying.querySelectorAll('.recharts-line-dot')).toHaveLength(3));
  const curve = underlying.querySelector('.recharts-line-curve');
  expect(curve?.getAttribute('d')?.match(/M/g)).toHaveLength(3);
  // The null rows inserted for owner-reported gaps never become price points.
  expect(underlying.querySelectorAll('.recharts-line-dot[r="3"]')).toHaveLength(3);
});

it('keeps an external trade without plan usable and never places unknown currency on the EUR axis or substitutes zero for its result', async () => {
  const context = postTradeReviewContextFixture();
  context.origin = 'EXTERNAL';
  context.planning = {
    ...context.planning,
    status: 'EXTERNAL',
    original: null,
    trade_plan_id: null,
    bound_version_id: null,
    amendments: [],
  };
  context.executions[0].currency_resolution = {
    currency_code: null,
    source: 'UNKNOWN',
    source_execution_ids: [],
    confirmation_ids: [],
    reason: 'NO_HISTORICAL_EVIDENCE',
  };
  context.booking_days[0].plottable = false;
  context.booking_days[0].reason = 'CURRENCY_UNKNOWN';
  context.result = {
    ...context.result,
    status: 'MONETARY_UNRESOLVED',
    currency_code: null,
    reasons: ['CURRENCY_UNKNOWN'],
    total_buy_costs: null,
    total_buy_costs_display: null,
    total_sale_proceeds: null,
    total_sale_proceeds_display: null,
    realized_gross_pnl: null,
    realized_gross_pnl_display: null,
  };
  context.levels = [];
  show(context);
  expect(screen.getByText('Externer Trade ohne ursprünglichen Plan')).toBeVisible();
  expect(screen.getAllByText('Nicht berechenbar').length).toBeGreaterThanOrEqual(3);
  expect(screen.queryByText('0,00 EUR')).not.toBeInTheDocument();
  expect(screen.getByText('Kein Preisachsenmarker: Währung ungeklärt.')).toBeVisible();
  const row = within(
    screen.getByRole('table', { name: 'Tatsächliche Buchungen des gesamten Trades' }),
  ).getByRole('row', { name: /Kauf 20.12.2025/ });
  expect(row).toHaveTextContent('2 · Währung ungeklärt');
  const warrant = await screen.findByRole('region', { name: 'Optionsschein · EUR' });
  await waitFor(() => expect(warrant.querySelectorAll('.recharts-scatter-symbol')).toHaveLength(4));
});

it('uses a separate product axis for a proven different booking currency and preserves the mixed-currency limitation', async () => {
  const context = postTradeReviewContextFixture();
  context.executions[4].currency_resolution!.currency_code = 'USD';
  context.result = {
    ...context.result,
    status: 'MONETARY_UNRESOLVED',
    currency_code: null,
    reasons: ['CURRENCY_MIXED'],
    total_buy_costs: null,
    total_buy_costs_display: null,
    total_sale_proceeds: null,
    total_sale_proceeds_display: null,
    realized_gross_pnl: null,
    realized_gross_pnl_display: null,
  };
  show(context);
  const eur = await screen.findByRole('region', { name: 'Optionsschein · EUR' });
  const usd = await screen.findByRole('region', { name: 'Optionsschein · USD' });
  await waitFor(() => expect(eur.querySelectorAll('.recharts-scatter-symbol')).toHaveLength(4));
  expect(usd.querySelectorAll('.recharts-scatter-symbol')).toHaveLength(1);
  expect(screen.getByText(/Käufe oder Verkäufe haben unterschiedliche Währungen/)).toBeVisible();
  expect(within(usd).queryByText('Ursprünglicher Stop')).not.toBeInTheDocument();
});

it('never promotes a later plan to the missing original and explains unresolved management price basis', async () => {
  const context = postTradeReviewContextFixture();
  context.planning = { ...context.planning, status: 'MISSING_VERSION', original: null };
  context.levels = [];
  context.management_events = [
    {
      id: 'change',
      trade_id: context.trade_id,
      event_type: 'STOP_CHANGED',
      effective_at: '2025-12-26T14:00:00Z',
      recorded_at: '2025-12-26T14:01:00Z',
      numeric_value: '98',
      text_value: 'Historischer Stop ohne belegte Achse.',
      supersedes_event_id: null,
      price_binding: null,
    },
  ];
  context.gaps = ['MANAGEMENT_PRICE_BASIS_UNKNOWN'];
  show(context);
  expect(screen.getByText(/Die ursprünglich verwendete Planversion fehlt/)).toBeVisible();
  expect(screen.queryByText('Ursprüngliche Planversion V2')).not.toBeInTheDocument();
  await userEvent.click(screen.getByText('Spätere Planänderungen (1)'));
  expect(screen.getByText(context.planning.amendments[0].thesis)).toBeVisible();
  await userEvent.click(screen.getByText('Spätere Managementänderungen (1)'));
  expect(screen.getByText(/nicht belegt; keine Darstellung auf einer Preisachse/)).toBeVisible();
});

it('preserves actual markers when market series are hidden and opens their exact accessible booking source without hover', async () => {
  const context = postTradeReviewContextFixture();
  const series = positionPriceSeries({
    points: [
      {
        ...positionPriceSeries().points[0],
        observed_at: '2026-01-08T09:00:00Z',
        price: '2.1234567890',
      },
    ],
  });
  context.warrant_history = positionPriceHistory({
    trade_id: context.trade_id,
    warrant_id: context.product_id,
    series: [series],
    events: [],
  });
  show(context);
  const warrant = await screen.findByRole('region', { name: 'Optionsschein · EUR' });
  await waitFor(() => expect(warrant.querySelectorAll('.recharts-scatter-symbol')).toHaveLength(6));
  await userEvent.click(within(warrant).getByRole('checkbox'));
  expect(warrant.querySelectorAll('.recharts-scatter-symbol')).toHaveLength(5);
  await userEvent.click(within(warrant).getByText('Punkte und Buchungen auswählen (EUR)'));
  const first = within(warrant).getByRole('button', { name: /Kauf, Buchung 1/ });
  expect(first).toHaveTextContent('20.12.2025 · Uhrzeit nicht dokumentiert');
  expect(first).not.toHaveTextContent('00:00');
  await userEvent.click(first);
  const row = within(
    screen.getByRole('table', { name: 'Tatsächliche Buchungen des gesamten Trades' }),
  ).getByRole('row', { name: /Kauf 20.12.2025/ });
  expect(row).toHaveFocus();
  await userEvent.click(screen.getByText('Gespeicherte Kurswerte und Quellen'));
  expect(screen.getByRole('region', { name: 'Optionsscheinkurswerte' })).toHaveTextContent(
    '2,1234567890 EUR',
  );
});

it('retains replaced execution evidence without counting an additional marker and shows tables when the date range is unresolved', async () => {
  const context = postTradeReviewContextFixture();
  context.executions.push({
    ...context.executions[0],
    execution_id: 'old-execution',
    is_effective: false,
    superseded_by_execution_id: context.executions[0].execution_id,
    price_per_unit: '99',
  });
  context.range = { start_date: null, full_exit_date: null, end_date: null };
  context.gaps = ['TRADE_RANGE_UNRESOLVED'];
  show(context);
  expect(screen.queryByTestId('position-price-chart')).not.toBeInTheDocument();
  expect(screen.getByText(/Der vollständige Zeitraum ist nicht ausreichend belegt/)).toBeVisible();
  expect(
    within(
      screen.getByRole('table', { name: 'Tatsächliche Buchungen des gesamten Trades' }),
    ).getAllByRole('row'),
  ).toHaveLength(6);
  await userEvent.click(screen.getByText('Ersetzte Buchungen (1)'));
  expect(screen.getByText(/99 EUR/)).toBeVisible();
});

it('separates the retained version from an execution before its approval', () => {
  const context = postTradeReviewContextFixture();
  const buy = context.executions.find((entry) => entry.side === 'BUY' && entry.is_effective)!;
  context.planning.purchase_timings = { [buy.execution_id]: 'BEFORE_APPROVAL' };
  context.levels = [];
  show(context);
  expect(screen.getByText('Gespeicherte Planversion V1')).toBeVisible();
  expect(screen.getByText('Planbezug ungeklärt. Der Kauf lag vor der Freigabe.')).toBeVisible();
  expect(screen.getByText(context.planning.original!.thesis)).toBeVisible();
  expect(screen.queryByText('Ursprüngliche Planversion V1')).not.toBeInTheDocument();
});

it('ends replaced limits before the next change without moving German execution markers', async () => {
  const context = postTradeReviewContextFixture();
  const [stop, target] = context.levels;
  stop.effective_until = '2025-12-29';
  target.effective_until = '2026-01-03';
  context.levels.push(
    { ...stop, id: 'replaced-on-same-day', label: 'Kurzzeitig', effective_from: '2025-12-29' },
    {
      ...stop,
      id: 'later-stop',
      label: 'Geänderter Stop',
      effective_from: '2025-12-29',
      effective_until: null,
      value: '98',
      source: 'MANAGEMENT',
    },
    {
      ...target,
      id: 'later-target',
      label: 'Geändertes Ziel',
      effective_from: '2026-01-03',
      effective_until: null,
      value: '108',
      source: 'MANAGEMENT',
    },
  );
  show(context);
  const underlying = await screen.findByRole('region', { name: 'Basiswert · USD' });
  await within(underlying).findByText('Geänderter Stop');
  expect(within(underlying).getByText('Geändertes Ziel')).toBeVisible();
  const segments = [...underlying.querySelectorAll('.recharts-reference-line line')].filter(
    (line) => line.getAttribute('y1') === line.getAttribute('y2'),
  );
  expect(segments).toHaveLength(4);
  const [oldStop, oldTarget, newStop, newTarget] = segments;
  expect(Number(oldStop.getAttribute('x2'))).toBeLessThan(Number(newStop.getAttribute('x1')));
  expect(Number(oldTarget.getAttribute('x2'))).toBeLessThan(Number(newTarget.getAttribute('x1')));
  expect(within(underlying).queryByText('Kurzzeitig')).not.toBeInTheDocument();
  const { reviewExecutionLabels } = await import('../services/reviewPresentation');
  expect(Object.values(reviewExecutionLabels(context))).toEqual([
    'Kauf',
    'Nachkauf',
    'Teilverkauf',
    'Teilverkauf',
    'Vollausstieg',
  ]);
});
