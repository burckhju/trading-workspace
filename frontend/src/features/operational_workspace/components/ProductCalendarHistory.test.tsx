import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { requestJson } from '../../market/services/http';
import { ProductCalendarHistory } from './ProductCalendarHistory';

vi.mock('../../market/services/http', () => ({ requestJson: vi.fn() }));

const stored = {
  trade_id: 'trade/one',
  position_id: 'position-A',
  read_status: 'READ_ONLY',
  scope: 'DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1',
  qualified_b05: false,
  product_cutoff_status: 'UNVERIFIED',
  definition_version: 'product-deadline-review-v1',
  latest_assessment: {
    id: 'check-1',
    evaluated_at: '2026-12-27T14:00:00Z',
    outcome: 'BEFORE_WARNING',
    calculation: {
      calendar_precision: 'DAY_ONLY',
      calendar_revision_id: 'revision-A',
      exit_session_date: '2027-01-27',
      warning_session_date: '2027-01-26',
    },
    product_evidence: { source_reference: 'https://example.invalid/XSTU' },
  },
};

beforeEach(() => vi.mocked(requestJson).mockReset());

it('opens one saved calendar read, discloses its scope and never fabricates a sale time', async () => {
  const user = userEvent.setup();
  vi.mocked(requestJson).mockResolvedValue(stored);
  render(<ProductCalendarHistory tradeId="trade/one" positionId="position-A" />);
  expect(requestJson).not.toHaveBeenCalled();
  await user.click(screen.getByText('Gespeicherte Kalenderprüfung'));
  expect(await screen.findByText(/revision-A/)).toBeVisible();
  expect(screen.getByText(/Nur Börsentage/)).toBeVisible();
  expect(screen.getByText(/Prüftag/)).toHaveTextContent('2027-01-27');
  expect(screen.getByText(/Verkaufsfrist/)).toHaveTextContent('nicht belegt');
  expect(requestJson).toHaveBeenCalledExactlyOnceWith(
    expect.stringMatching(/trades\/trade%2Fone\/product-deadline-review\?position_id=position-A$/),
    { signal: expect.any(AbortSignal) },
  );
});

it('withholds historical evidence on position changes and foreign replies', async () => {
  const user = userEvent.setup();
  vi.mocked(requestJson).mockResolvedValue(stored);
  const { rerender } = render(
    <ProductCalendarHistory tradeId="trade/one" positionId="position-A" />,
  );
  await user.click(screen.getByText('Gespeicherte Kalenderprüfung'));
  await screen.findByText(/revision-A/);
  rerender(<ProductCalendarHistory tradeId="trade/one" positionId="position-B" />);
  expect(await screen.findByText(/nicht verlässlich lesbar/)).toBeVisible();
  expect(screen.queryByText(/revision-A/)).not.toBeInTheDocument();
});

it('shows missing proof without treating a failed read as a clean check', async () => {
  const user = userEvent.setup();
  vi.mocked(requestJson)
    .mockResolvedValueOnce({ ...stored, latest_assessment: null })
    .mockRejectedValueOnce(new Error('synthetic'));
  const { rerender } = render(
    <ProductCalendarHistory tradeId="trade/one" positionId="position-A" />,
  );
  await user.click(screen.getByText('Gespeicherte Kalenderprüfung'));
  expect(await screen.findByText(/Keine Kalenderprüfung/)).toBeVisible();
  rerender(<ProductCalendarHistory tradeId="trade/one" positionId="position-A" reloadToken={1} />);
  expect(await screen.findByText(/nicht verlässlich lesbar/)).toBeVisible();
});
