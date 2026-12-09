import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { postTradeReviewContextFixture } from '../../../test/postTradeReviewContextFixture';
import { PostTradeReviewContext } from './PostTradeReviewContext';

vi.mock('../../operational_workspace/public/priceChart', () => ({
  PositionPricePlot: () => {
    throw new Error('Synthetic chart render failure');
  },
}));
vi.mock('../../analysis/public/priceChart', () => ({
  TimeSeriesChart: () => {
    throw new Error('Synthetic chart render failure');
  },
}));

it('retains the independent plan, amounts, all bookings and stored daily sources when the optional chart renderer fails', async () => {
  const error = vi.spyOn(console, 'error').mockImplementation(() => undefined);
  try {
    render(
      <MemoryRouter>
        <PostTradeReviewContext context={postTradeReviewContextFixture()} />
      </MemoryRouter>,
    );
    expect(await screen.findAllByRole('alert')).toHaveLength(2);
    expect(screen.getByText('Ursprüngliche Planversion V1')).toBeVisible();
    expect(screen.getByText('50,00 EUR')).toBeVisible();
    expect(
      screen.getByRole('table', { name: 'Tatsächliche Buchungen des gesamten Trades' }),
    ).toBeVisible();
    await userEvent.click(screen.getByText('Gespeicherte Kurswerte und Quellen'));
    expect(screen.getByRole('region', { name: 'Basiswertkurswerte' })).toBeVisible();
    expect(screen.getByRole('region', { name: 'Basiswertkurswerte' })).toHaveTextContent('120 USD');
  } finally {
    error.mockRestore();
  }
});
