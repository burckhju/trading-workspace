import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { position } from '../../../test/positionFixture';
import { OpenPositionsPanel } from './OpenPositionsPanel';
import { PositionDetails } from '../components/PositionDetails';

beforeEach(() => sessionStorage.clear());

it('shows qualified coverage and missing-currency reasons in rows and details without gain colors', async () => {
  render(
    <MemoryRouter>
      <OpenPositionsPanel
        positions={[
          {
            ...position({ product_name: 'Unbekannte Kaufwährung' }),
            unrealized_pnl_usable: false,
            unrealized_pnl_reason: 'COST_BASIS_CURRENCY_UNKNOWN',
          },
          {
            ...position({ position_id: 'qualified', product_name: 'Belegter Kauf' }),
            unrealized_pnl_usable: true,
            unrealized_pnl_reason: 'COST_BASIS_CURRENCY_MATCHED',
          },
        ]}
      />
    </MemoryRouter>,
  );
  const row = screen.getByRole('row', { name: /Unbekannte Kaufwährung/ });
  expect(within(row).getByText('25,00 EUR')).toBeInTheDocument();
  expect(within(row).queryByText('+5,00 EUR')).not.toBeInTheDocument();
  expect(within(row).getByText('—').closest('td')).toHaveClass('text-slate-300');
  expect(within(row).getByText(/Kaufwährung.*nicht.*belegt/i)).toBeInTheDocument();
  await userEvent.click(screen.getByText(/Bewertungssummen je Währung/));
  expect(screen.getByText('Marktwert: 50,00 EUR · 2/2 bewertet')).toBeInTheDocument();
  expect(
    screen.getByText('Nicht realisierter Brutto-G/V: +5,00 EUR · 1/2 verfügbar'),
  ).toBeInTheDocument();
  render(
    <MemoryRouter>
      <PositionDetails
        position={position({
          product_name: 'Unbekannte Kaufwährung',
          unrealized_pnl_usable: false,
          unrealized_pnl_reason: 'COST_BASIS_CURRENCY_UNKNOWN',
        })}
      />
    </MemoryRouter>,
  );
  const details = screen.getByRole('region', { name: 'Details Unbekannte Kaufwährung' });
  expect(within(details).getByText(/Kaufwährung.*nicht.*belegt/i)).toBeInTheDocument();
  expect(within(details).getByText('25,00 EUR')).toBeInTheDocument();
  expect(within(details).getByText(/Quelle: TEST_PROVIDER/)).toBeInTheDocument();
  expect(within(details).queryByText(/Keine Orderfreigabe/)).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Gewinn' }));
  expect(screen.queryByRole('row', { name: /Unbekannte Kaufwährung/ })).not.toBeInTheDocument();
  expect(screen.getByRole('row', { name: /Belegter Kauf/ })).toBeInTheDocument();
  await userEvent.click(screen.getByRole('button', { name: 'Verlust' }));
  expect(screen.getByText(/Keine Position entspricht/)).toBeInTheDocument();
});

it('keeps 4/3 visible in the list and details without changing monetary values or totals', async () => {
  const average = '1.333333333333333333333333333';
  const p = position({
    average_entry_price: average,
    open_quantity: 3,
    cost_basis: '4.00',
    market_value: '6.00',
    unrealized_gross_pnl: '2.00',
    position_basis: {
      basis_id: 'p1',
      definition_version: 'position-unrealized-gross-v1',
      position: {
        id: 'position-1',
        trade_id: 'trade-1',
        product_id: 'product-1',
        open_quantity: 3,
        cost_basis: '4.00',
        average_entry_price: average,
        realized_gross_pnl: '0',
        opened_at: '2026-09-08T08:00:00Z',
        last_execution_at: '2026-09-08T09:00:00Z',
        closed_at: null,
      },
      cost_basis_currency: 'EUR',
      currency_status: 'KNOWN',
      effective_execution_ids: ['first', 'additional'],
      buy_currency_evidence: [],
    },
  });
  const original = JSON.stringify(p);
  render(
    <MemoryRouter>
      <OpenPositionsPanel positions={[p]} />
      <PositionDetails position={p} />
    </MemoryRouter>,
  );
  for (const view of [
    screen.getByRole('row', { name: /Test Warrant/ }),
    screen.getByRole('region', { name: 'Details Test Warrant' }),
  ]) {
    expect(within(view).getByText('≈ 1,3333 EUR')).toBeVisible();
    expect(within(view).getByText('6,00 EUR')).toBeVisible();
    expect(within(view).getByText('+2,00 EUR')).toBeVisible();
  }
  expect(screen.getByText('Ungerundeter Anzeigewert ' + average)).toBeVisible();
  await userEvent.click(screen.getByText(/Bewertungssummen je Währung/));
  expect(screen.getByText('Marktwert: 6,00 EUR · 1/1 bewertet')).toBeVisible();
  expect(
    screen.getByText('Nicht realisierter Brutto-G/V: +2,00 EUR · 1/1 verfügbar'),
  ).toBeVisible();
  expect(JSON.stringify(p)).toBe(original);
});

it('does not replace missing cost evidence with the quote currency', () => {
  const p = position({
    average_entry_price: '0E-10',
    position_basis: null,
    valuation_currency: 'CHF',
  });
  render(
    <MemoryRouter>
      <OpenPositionsPanel positions={[p]} />
      <PositionDetails position={p} />
    </MemoryRouter>,
  );
  expect(screen.getAllByText('0 · Währung offen')).toHaveLength(2);
});
