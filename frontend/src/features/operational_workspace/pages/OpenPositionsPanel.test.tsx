import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import type { OperationalPosition } from '../types';
import { position } from '../../../test/positionFixture';
import { OpenPositionsPanel } from './OpenPositionsPanel';
import { PositionDetails } from '../components/PositionDetails';

function show(positions: OperationalPosition[]) {
  return render(
    <MemoryRouter>
      <OpenPositionsPanel positions={positions} />
    </MemoryRouter>,
  );
}
beforeEach(() => sessionStorage.clear());

it('shows readable identifiers, separate colored P/L and explicit status', () => {
  show([
    position({
      quote_age_seconds: 45,
      quote_reference_price_type: 'BID',
      valuation_price: '2.5',
      rule_checks: (['STOP', 'TARGET'] as const).map((kind) => ({
        kind,
        threshold: kind === 'STOP' ? '19000' : '20500',
        currency: 'EUR',
        basis: 'UNDERLYING',
        status: 'CHECKED',
        reason: 'COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED',
        checked_at: '2026-09-08T08:01:00Z',
      })),
    }),
  ]);
  expect(screen.getByText('Test Warrant')).toBeInTheDocument();
  expect(screen.getByText(/WKN TEST12/)).toHaveTextContent('DE000TEST1234');
  expect(screen.getByText('✓ Unauffällig')).toHaveClass('text-emerald-200');
  expect(screen.getByText('+5,00 EUR')).toHaveClass('text-emerald-300');
  expect(screen.getByRole('link', { name: 'Verkauf erfassen' })).toHaveAttribute(
    'href',
    '/trade-management?trade_id=trade-1#sale-capture',
  );
  expect(screen.getByRole('link', { name: 'Trade öffnen' })).toHaveAttribute(
    'href',
    '/trade-management?trade_id=trade-1#trade-overview',
  );
});
it('keeps stale price and missing P/L distinct from zero and permits explicit capture', () => {
  show([position({ valuation_status: 'STALE', market_value: null, unrealized_gross_pnl: null })]);
  expect(screen.getByText('Prüfung unvollständig')).toBeInTheDocument();
  expect(screen.getByText('Produktkurs: Veraltet')).toBeInTheDocument();
  expect(within(screen.getByRole('table')).getAllByText('—')).toHaveLength(2);
  render(
    <MemoryRouter>
      <PositionDetails
        position={position({
          valuation_status: 'STALE',
          market_value: null,
          unrealized_gross_pnl: null,
        })}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText(/Kursdaten veraltet:/)).toHaveTextContent('Keine Orderfreigabe');
  expect(screen.getAllByText(/Quelle: TEST_PROVIDER/)).toHaveLength(2);
  expect(screen.getByText('Monitoring: Aktuell')).toBeInTheDocument();
  expect(
    screen.getByText('Positionssignal: keine besondere Aufmerksamkeit nötig'),
  ).toBeInTheDocument();
});
it('keeps an older delayed valuation and discloses its source clock next to it', () => {
  show([
    position({
      valuation_status: 'STALE',
      quote_source: 'GETTEX_DELAYED',
      quote_observed_at: '2026-09-08T08:00:00Z',
      quote_age_seconds: 5100,
      quote_delay_seconds: 900,
    }),
  ]);
  const row = within(screen.getByText('Test Warrant').closest('tr')!);
  expect(row.getByText('25,00 EUR')).toBeInTheDocument();
  expect(row.getByText('Produktkurs: Veraltet')).toBeInTheDocument();
  expect(row.getByText(/Quelle: GETTEX_DELAYED/)).toHaveTextContent(
    /Kurszeitpunkt: .*Kursalter bei der Bewertung: 5.100 Sek. · verzögert/,
  );
});

it('does not present a missing or unqualified source clock as fresh', () => {
  show([
    position({
      quote_observed_at: '2026-09-08T08:00:00',
      quote_age_seconds: 60,
    }),
  ]);
  expect(screen.getByText('Produktkurs: Alter nicht belegt')).toBeInTheDocument();
  expect(screen.getByText(/Quelle: TEST_PROVIDER/)).toHaveTextContent(
    'Kurszeitpunkt: Unbekannt · Kursalter bei der Bewertung: unbekannt',
  );
});

it('keeps old alerts visible without suggesting a current trigger when checks are missing', async () => {
  show([
    position({
      open_alert_count: 1,
      open_alert_types: ['STOP_REACHED'],
      position_signal: null,
      valuation_status: 'MISSING',
    }),
  ]);
  expect(screen.getByText('Prüfen')).toHaveClass('text-amber-200');
  expect(screen.getByText('Offenen Stop-Hinweis prüfen.')).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Datenprobleme' }));
  expect(
    screen.getByText('1 Treffer von 1 offenen Positionen · Seite 1 von 1'),
  ).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Fachliche Hinweise' }));
  expect(screen.getByRole('table')).toBeInTheDocument();
});
it('warns in blue for indicative quotes and retains negative P/L separately', () => {
  show([
    position({
      valuation_status: 'INDICATIVE',
      unrealized_gross_pnl: '-558',
      quote_source: 'FRANKFURT_QUOTES',
      analysis_warning: 'INDICATIVE',
    }),
  ]);
  expect(screen.getByText('Produktkurs: Indikativer Kurs')).toHaveClass('text-sky-200');
  expect(screen.getByText('−558,00 EUR')).toHaveClass('text-rose-300');
  render(
    <MemoryRouter>
      <PositionDetails
        position={position({
          valuation_status: 'INDICATIVE',
          unrealized_gross_pnl: '-558',
          quote_source: 'FRANKFURT_QUOTES',
          analysis_warning: 'INDICATIVE',
        })}
      />
    </MemoryRouter>,
  );
  expect(
    screen.getByText(/Bewertungshinweis: Die gemeldete Ursache ist nicht bekannt/),
  ).toHaveTextContent('Keine Orderfreigabe');
  expect(screen.getAllByText(/Quelle: FRANKFURT_QUOTES/)).toHaveLength(2);
});
it('searches all 100 positions before pagination and keeps the same underlying products distinct', async () => {
  const user = userEvent.setup();
  show(
    Array.from({ length: 100 }, (_, i) =>
      position({
        trade_id: `t-${i}`,
        position_id: `p-${i}`,
        product_name: `Warrant ${String(i).padStart(3, '0')}`,
        product_wkn: `W${i}`,
        product_isin: `ISIN-${i}`,
      }),
    ),
  );
  expect(screen.getByRole('table').querySelectorAll('tbody tr')).toHaveLength(25);
  await user.click(screen.getByRole('button', { name: 'Nächste Seite' }));
  expect(screen.getByText('Warrant 025')).toBeInTheDocument();
  await user.type(screen.getByRole('searchbox'), 'ISIN-99');
  expect(screen.getByText('Warrant 099')).toBeInTheDocument();
  expect(screen.getByRole('status')).toHaveTextContent('1 Treffer von 100');
  await user.clear(screen.getByRole('searchbox'));
  await user.type(screen.getByRole('searchbox'), 'Test Underlying W99');
  expect(screen.getByText('Warrant 099')).toBeInTheDocument();
  await user.click(screen.getByRole('button', { name: 'Ansicht zurücksetzen' }));
  await user.selectOptions(screen.getByLabelText('Zeilen pro Seite'), '100');
  expect(screen.getByRole('table').querySelectorAll('tbody tr')).toHaveLength(100);
});
it('preserves query and sort after returning and resets or clamps stale pages', async () => {
  const user = userEvent.setup();
  const items = [
    position(),
    position({ position_id: 'p2', product_name: 'Another', open_quantity: 20 }),
  ];
  const first = show(items);
  await user.type(screen.getByRole('searchbox'), 'Test');
  await user.selectOptions(screen.getByLabelText('Sortierung'), 'quantity');
  first.unmount();
  const second = show(items);
  expect(screen.getByRole('searchbox')).toHaveValue('Test');
  expect(screen.getByLabelText('Sortierung')).toHaveValue('quantity');
  second.unmount();
});
it('sorts using native accessible headers, filters P/L without turning missing into a loss', async () => {
  const user = userEvent.setup();
  show([
    position(),
    position({ position_id: 'p2', product_name: 'Loss', unrealized_gross_pnl: '-2' }),
    position({ position_id: 'p3', product_name: 'Missing', unrealized_gross_pnl: null }),
  ]);
  await user.click(screen.getByRole('button', { name: /^Nicht realisierter G\/V/ }));
  expect(screen.getByRole('columnheader', { name: /Nicht realisierter G\/V/ })).toHaveAttribute(
    'aria-sort',
    'ascending',
  );
  await user.click(screen.getByRole('button', { name: /^Nicht realisierter G\/V/ }));
  expect(screen.getByRole('columnheader', { name: /Nicht realisierter G\/V/ })).toHaveAttribute(
    'aria-sort',
    'descending',
  );
  await user.click(screen.getByRole('button', { name: 'Verlust' }));
  expect(screen.getByText('Loss')).toBeInTheDocument();
  expect(screen.queryByText('Missing')).not.toBeInTheDocument();
  await user.click(screen.getByRole('button', { name: 'Gewinn' }));
  expect(screen.getByText('Test Warrant')).toBeInTheDocument();
  expect(screen.queryByText('Loss')).not.toBeInTheDocument();
});
it('shows currency-specific covered totals and unknown values honestly', async () => {
  show([
    position({ market_value: '0.1' }),
    position({ position_id: 'p2', market_value: '0.2', valuation_status: 'INDICATIVE' }),
    position({ position_id: 'p3', valuation_currency: 'CHF', market_value: '100' }),
    position({ position_id: 'p4', market_value: null, unrealized_gross_pnl: null }),
    position({ position_id: 'p5', valuation_currency: null }),
  ]);
  await userEvent.click(screen.getByText(/Bewertungssummen je Währung/));
  expect(screen.getByText('Marktwert: 0,30 EUR · 2/3 bewertet')).toBeInTheDocument();
  expect(screen.getByText('Marktwert: 100,00 CHF · 1/1 bewertet')).toBeInTheDocument();
  expect(screen.getByText('Marktwert: — · 0/1 bewertet')).toBeInTheDocument();
});
it('handles empty results and no positions', async () => {
  const first = show([]);
  expect(screen.getByText('Keine offenen Positionen vorhanden.')).toBeInTheDocument();
  first.unmount();
  show([position()]);
  await userEvent.type(screen.getByRole('searchbox'), 'not-found');
  expect(
    screen.getByText('Keine Position entspricht der Suche und dem Filter.'),
  ).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Nächste Seite' })).toBeDisabled();
});

it('resets the selected position with filters without retaining a competing detail owner', async () => {
  const user = userEvent.setup();
  show([position()]);
  await user.type(screen.getByRole('searchbox'), 'Test');
  await user.click(screen.getByRole('link', { name: 'Überwachung' }));
  expect(sessionStorage.getItem('workspace-selected-position-v1')).toBe('position-1');
  expect(screen.queryByRole('region', { name: 'Details Test Warrant' })).not.toBeInTheDocument();
  await user.click(screen.getByRole('button', { name: 'Ansicht zurücksetzen' }));
  expect(screen.getByRole('searchbox')).toHaveValue('');
  expect(sessionStorage.getItem('workspace-selected-position-v1')).toBeNull();
  expect(screen.getByRole('table').querySelectorAll('tbody tr[data-position-id]')).toHaveLength(1);
});

it('restores query, sorting, page and selected position focus on return from the trade', async () => {
  const user = userEvent.setup();
  const items = Array.from({ length: 28 }, (_, i) =>
    position({
      position_id: `p-${i}`,
      trade_id: `t-${i}`,
      product_name: `Return ${String(i).padStart(2, '0')}`,
      target: `/trade-management?trade_id=t-${i}`,
    }),
  );
  const first = show(items);
  await user.type(screen.getByRole('searchbox'), 'Return');
  await user.selectOptions(screen.getByLabelText('Sortierung'), 'product');
  await user.click(screen.getByRole('button', { name: 'Nächste Seite' }));
  await user.click(screen.getAllByRole('link', { name: 'Überwachung' })[1]);
  first.unmount();
  show(items);
  expect(screen.getByRole('searchbox')).toHaveValue('Return');
  expect(screen.getByLabelText('Sortierung')).toHaveValue('product');
  expect(screen.getByRole('status')).toHaveTextContent('Seite 2 von 2');
  expect(screen.getAllByRole('link', { name: 'Überwachung' })[1]).toHaveFocus();
});

it('separates indicative valuation, old rules, and a single prioritised action', async () => {
  const basis = {
    kind: 'STOP',
    threshold: '1.00',
    currency: 'EUR',
    basis: 'WARRANT',
    status: 'CHECKED',
    reason: 'WARRANT_BID_CHECKED',
    source: 'SPARCERO',
    checked_at: '2026-09-08T08:01:00Z',
  } as const;
  show([
    position({
      valuation_status: 'INDICATIVE',
      valuation_price: '0.94',
      quote_source: 'SPARCERO',
      quote_reference_price_type: 'LAST_TRADE',
      quote_age_limit_exceeded: true,
      stop_price: '1',
      target_price: '2',
      rule_checks: [
        basis,
        {
          ...basis,
          kind: 'TARGET',
          threshold: '2',
          status: 'UNCONFIRMED',
          basis: null,
          currency: null,
          reason: 'RULE_PRICE_BASIS_UNCONFIRMED',
        },
      ],
    }),
  ]);
  expect(screen.getByText(/0 von 2 Stop-/)).toBeInTheDocument();
  expect(screen.getByText('0,94 EUR')).toBeInTheDocument();
  expect(screen.getByText(/Letzter Umsatz \(indikativ\), veraltet/)).toHaveClass('text-sky-200');
  expect(screen.getByText('Nicht geprüft')).toBeInTheDocument();
  expect(screen.getByText(/Kursbezug in der Überwachung bestätigen/)).toBeInTheDocument();
  expect(
    screen.queryByText(/✓ Unauffällig|Geprüft · unauffällig|Erreicht/),
  ).not.toBeInTheDocument();
  const evidence = screen.getByText(/RULE_PRICE_BASIS_UNCONFIRMED/);
  expect(evidence.closest('details')).not.toHaveAttribute('open');
  await userEvent.click(screen.getByText('Datenherkunft'));
  expect(evidence.closest('details')).toHaveAttribute('open');
});

it('does not count missing or outdated evidence against a changed threshold as a check', () => {
  show([
    position({
      stop_price: '3',
      target_price: null,
      rule_checks: [
        {
          kind: 'STOP',
          threshold: '2',
          basis: 'WARRANT',
          currency: 'EUR',
          status: 'TRIGGERED',
          reason: 'WARRANT_BID_CHECKED',
          checked_at: '2026-09-08T08:01:00Z',
        },
      ],
    }),
  ]);
  expect(screen.getByText(/0 von 1 Stop-/)).toBeInTheDocument();
  expect(screen.getByText('Ziel · fehlt')).toBeInTheDocument();
  expect(screen.queryByText(/Erreicht|Unauffällig/)).not.toBeInTheDocument();
});

it('retires checked bids at the server limit while the depot stays open', async () => {
  vi.useFakeTimers();
  try {
    const at = new Date().toISOString();
    const limit = new Date(Date.now() + 1000).toISOString();
    show([
      position({
        quote_age_seconds: 0,
        quote_observed_at: at,
        quote_valid_until: limit,
        quote_reference_price_type: 'BID',
        valuation_price: '2.5',
        stop_price: '2',
        target_price: null,
        rule_checks: [
          {
            kind: 'STOP',
            threshold: '2',
            basis: 'WARRANT',
            currency: 'EUR',
            status: 'CHECKED',
            source: 'TEST_PROVIDER',
            checked_at: at,
            observed_at: at,
            valid_until: limit,
            reason: 'WARRANT_BID_CHECKED',
          },
        ],
      }),
    ]);
    expect(screen.getByText(/1 von 1 Stop-/)).toBeInTheDocument();
    await act(() => {
      vi.advanceTimersByTime(1001);
    });
    expect(screen.getByText(/0 von 1 Stop-/)).toBeInTheDocument();
    expect(screen.getByText('Produktkurs: Veraltet')).toBeInTheDocument();
    expect(screen.queryByText(/Geprüft · unauffällig/)).not.toBeInTheDocument();
  } finally {
    vi.useRealTimers();
  }
});
