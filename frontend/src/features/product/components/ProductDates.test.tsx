import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { readDeadlineExitListing, saveDeadlineExitListing } from '../services/deadlineExitListing';
import { savedDeadlineExitReport } from '../test/deadlineExitListingFixture';
import type { DeadlineExitListingReport, ProductDateReport } from '../types/deadlineExitListing';
import { ProductDates } from './ProductDates';

vi.mock('../services/deadlineExitListing', () => ({
  readDeadlineExitListing: vi.fn(),
  saveDeadlineExitListing: vi.fn(),
}));

beforeEach(() => {
  vi.mocked(readDeadlineExitListing).mockReset().mockResolvedValue(savedDeadlineExitReport());
});

const warrantId = 'synthetic-warrant';
const day = {
  venue_mic: 'XSTU',
  last_trading_on: '2099-01-14',
  source_reference: 'https://example.invalid/listing-original',
  revision_id: 'synthetic-listing-revision',
  verification: 'SYNTHETIC_LISTING',
};
const dates: ProductDateReport = {
  warrant_id: warrantId,
  product_end_on: '2099-01-15',
  payment_on: '2099-01-20',
  payment_qualifier: 'EXPECTED',
  product_document_source_reference: 'https://example.invalid/kid',
  product_document_revision_id: 'synthetic-kid',
  trading_days: [day, { ...day, venue_mic: 'XBER', last_trading_on: '2099-01-13' }],
  reasons: ['SYNTHETIC_CALENDAR_GAP'],
};

it('shows only the next documented date and its venue without making a venue choice', () => {
  const { rerender } = render(<ProductDates warrantId={warrantId} dates={dates} compact />);
  expect(screen.getByText('13.01.2099').parentElement).toHaveTextContent(
    'Letzter Handelstag XBER 13.01.2099 · nur zur Orientierung, keine allgemeine Verkaufsfrist',
  );
  expect(screen.queryByText('14.01.2099')).not.toBeInTheDocument();
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
  expect(screen.queryByText(/SYNTHETIC/)).not.toBeInTheDocument();
  rerender(<ProductDates warrantId={warrantId} dates={{ ...dates, trading_days: [] }} compact />);
  expect(screen.getByText('15.01.2099').parentElement).toHaveTextContent('Produktende');
  rerender(<ProductDates warrantId="different" dates={dates} compact />);
  expect(screen.getByText('Produkttermin nicht belegt')).toBeInTheDocument();
  expect(readDeadlineExitListing).not.toHaveBeenCalled();
  expect(saveDeadlineExitListing).not.toHaveBeenCalled();
});

it('keeps past trading days separate from future payments and never invents a product end', () => {
  const { rerender } = render(
    <ProductDates
      warrantId={warrantId}
      dates={{
        ...dates,
        product_end_on: null,
        trading_days: [{ ...day, last_trading_on: '2001-01-01' }],
      }}
      compact
    />,
  );
  expect(screen.getByText('20.01.2099').parentElement).toHaveTextContent('Zahlung voraussichtlich');
  expect(screen.queryByText(/Produktende/)).not.toBeInTheDocument();
  rerender(
    <ProductDates
      warrantId={warrantId}
      dates={{
        ...dates,
        product_end_on: null,
        payment_on: null,
        trading_days: [{ ...day, last_trading_on: '2001-01-01' }],
      }}
      compact
    />,
  );
  expect(screen.getByText('01.01.2001').parentElement).toHaveTextContent('vergangen');
});

it('keeps each documented venue distinct and discloses diagnostics only on demand', async () => {
  const user = userEvent.setup();
  render(<ProductDates warrantId={warrantId} dates={dates} />);
  expect(screen.getByText('14.01.2099').parentElement).toHaveTextContent('XSTU');
  expect(screen.getByText('13.01.2099').parentElement).toHaveTextContent('XBER');
  expect(screen.getByText(/allgemeine Verkaufsfrist/)).toBeVisible();
  expect(screen.getByText(/SYNTHETIC_CALENDAR_GAP/)).not.toBeVisible();
  await user.click(screen.getByText('Datenherkunft der Produkttermine'));
  expect(screen.getByText(/SYNTHETIC_CALENDAR_GAP/)).toBeVisible();
  expect(readDeadlineExitListing).not.toHaveBeenCalled();
  await user.click(screen.getByText('Frühere Handelsplatzangabe'));
  expect(await screen.findByText(/Früher hinterlegt/)).toHaveTextContent('XSYN');
  expect(screen.getByText(/Früher hinterlegt/)).toHaveTextContent('keine Ausführung');
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
  expect(screen.queryByRole('button')).not.toBeInTheDocument();
  expect(saveDeadlineExitListing).not.toHaveBeenCalled();
});

it('discards late historical data across product changes and preserves dates on errors', async () => {
  const user = userEvent.setup();
  let resolve!: (value: DeadlineExitListingReport) => void;
  vi.mocked(readDeadlineExitListing)
    .mockReturnValueOnce(
      new Promise((done) => {
        resolve = done;
      }),
    )
    .mockRejectedValueOnce(new Error('synthetic'));
  const { rerender } = render(<ProductDates warrantId="other" dates={dates} />);
  await user.click(screen.getByText('Frühere Handelsplatzangabe'));
  await screen.findByText('Historie wird geladen …');
  rerender(<ProductDates warrantId={warrantId} dates={dates} />);
  act(() => resolve(savedDeadlineExitReport({ warrant_id: 'other' })));
  expect(screen.queryByText(/XSYN/)).not.toBeInTheDocument();
  await user.click(screen.getByText('Frühere Handelsplatzangabe'));
  expect(await screen.findByText(/konnte nicht geladen werden/)).toBeVisible();
  expect(screen.getByText('15.01.2099')).toBeVisible();
  expect(saveDeadlineExitListing).not.toHaveBeenCalled();
});
