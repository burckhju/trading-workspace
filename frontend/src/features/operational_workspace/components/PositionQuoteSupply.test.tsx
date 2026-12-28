import { act, cleanup, render, screen } from '@testing-library/react';
import { readPositionQuoteSupply } from '../services/positionQuoteSupply';
import { PositionQuoteSupply } from './PositionQuoteSupply';

vi.mock('../services/positionQuoteSupply', () => ({ readPositionQuoteSupply: vi.fn() }));
vi.mock('./PositionQuoteAcquisition', () => ({ PositionQuoteAcquisition: () => null }));

beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(readPositionQuoteSupply).mockReset();
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

it('rereads stored details after background acquisition without leaving the initial stale bid', async () => {
  const item = {
    trade_id: 'synthetic-trade',
    position_id: 'synthetic-position',
    selected_provider: 'GETTEX_DELAYED',
    mic: 'MUND',
    currency: 'EUR',
    source_health: 'STALE',
    source_verified: true,
    bid: '1.20',
    observed_at: '2026-12-11T09:00:00Z',
    retrieved_at: '2026-12-11T09:15:00Z',
    max_quote_age_seconds: 1800,
    refresh_error: null,
  };
  vi.mocked(readPositionQuoteSupply)
    .mockResolvedValueOnce({ assessed_at: '2026-12-11T12:00:00Z', item })
    .mockResolvedValueOnce({
      assessed_at: '2026-12-11T12:00:15Z',
      item: {
        ...item,
        source_health: 'FRESH_QUOTE',
        bid: '1.25',
        observed_at: '2026-12-11T11:45:00Z',
        retrieved_at: '2026-12-11T11:59:00Z',
      },
    });
  render(<PositionQuoteSupply tradeId="synthetic-trade" positionId="synthetic-position" />);
  await act(async () => Promise.resolve());
  expect(screen.getByText('Der gespeicherte Geldkurs ist zu alt.')).toBeInTheDocument();
  await act(async () => vi.advanceTimersByTimeAsync(15_000));
  expect(screen.getByText('Gespeicherter Geldkurs: 1.25 EUR')).toBeInTheDocument();
  expect(
    screen.getByText('Gespeicherter Geldkurs innerhalb der Altersgrenze.'),
  ).toBeInTheDocument();
  expect(screen.queryByText('Der gespeicherte Geldkurs ist zu alt.')).not.toBeInTheDocument();
  expect(readPositionQuoteSupply).toHaveBeenCalledTimes(2);
});

it('keeps the original sides and age visible after a failed refresh', async () => {
  vi.mocked(readPositionQuoteSupply).mockResolvedValue({
    assessed_at: '2026-12-11T12:00:00Z',
    item: {
      trade_id: 'synthetic-trade',
      position_id: 'synthetic-position',
      selected_provider: 'GETTEX_DELAYED',
      mic: 'MUND',
      currency: 'EUR',
      source_health: 'RETAINED_AFTER_REFRESH_ERROR',
      source_verified: true,
      bid: '1.20',
      ask: '1.23',
      observed_at: '2026-12-11T11:10:00Z',
      retrieved_at: '2026-12-11T11:25:00Z',
      max_quote_age_seconds: 3600,
      age_seconds: 3000,
      refresh_error: 'WARRANT_NO_QUOTE_RETURNED',
    },
  });
  render(<PositionQuoteSupply tradeId="synthetic-trade" positionId="synthetic-position" />);
  await act(async () => Promise.resolve());
  expect(screen.getByText(/Nur zur Bewertung/)).toBeInTheDocument();
  expect(screen.getByText('Gespeicherter Briefkurs 1.23 EUR')).toBeInTheDocument();
  expect(screen.getByText('Alter bei Prüfung 50 Min.')).toBeInTheDocument();
  expect(screen.getByText('WARRANT_NO_QUOTE_RETURNED')).toBeInTheDocument();
  expect(screen.getByText('2026-12-11T11:10:00Z')).toBeInTheDocument();
});

it('clears a transient read error after the next passive result and stops polling on unmount', async () => {
  vi.mocked(readPositionQuoteSupply)
    .mockRejectedValueOnce(new Error('offline'))
    .mockResolvedValue({ assessed_at: '2026-12-11T12:00:00Z', item: null });
  const view = render(
    <PositionQuoteSupply tradeId="synthetic-trade" positionId="synthetic-position" />,
  );
  await act(async () => Promise.resolve());
  expect(screen.getByText('Die Kursversorgung konnte nicht gelesen werden.')).toBeInTheDocument();
  await act(async () => vi.advanceTimersByTimeAsync(15_000));
  expect(screen.getByText('Keine offene Position im Kursversorgungsbericht.')).toBeInTheDocument();
  expect(
    screen.queryByText('Die Kursversorgung konnte nicht gelesen werden.'),
  ).not.toBeInTheDocument();
  view.unmount();
  await act(async () => vi.advanceTimersByTimeAsync(15_000));
  expect(readPositionQuoteSupply).toHaveBeenCalledTimes(2);
  expect(vi.mocked(readPositionQuoteSupply).mock.calls[1][2].aborted).toBe(true);
});

it('drops all previous position details before reading a different position', async () => {
  vi.mocked(readPositionQuoteSupply)
    .mockResolvedValueOnce({ assessed_at: '2026-12-11T12:00:00Z', item: null })
    .mockReturnValueOnce(new Promise(() => {}));
  const view = render(
    <PositionQuoteSupply tradeId="synthetic-trade" positionId="synthetic-position" />,
  );
  await act(async () => Promise.resolve());
  expect(screen.getByText('Keine offene Position im Kursversorgungsbericht.')).toBeInTheDocument();
  view.rerender(<PositionQuoteSupply tradeId="next-trade" positionId="next-position" />);
  expect(screen.getByText('Kursversorgung wird gelesen …')).toBeInTheDocument();
  expect(
    screen.queryByText('Keine offene Position im Kursversorgungsbericht.'),
  ).not.toBeInTheDocument();
  expect(vi.mocked(readPositionQuoteSupply).mock.calls[0][2].aborted).toBe(true);
});
