import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import {
  readQuoteAcquisition,
  requestQuoteAcquisition,
  type QuoteAcquisitionReport,
} from '../services/quoteAcquisition';
import { quoteAcquisition } from '../test/quoteAcquisitionFixture';
import { PositionQuoteAcquisition } from './PositionQuoteAcquisition';

vi.mock('../services/quoteAcquisition', () => ({
  readQuoteAcquisition: vi.fn(),
  requestQuoteAcquisition: vi.fn(),
}));

beforeEach(() => {
  vi.mocked(readQuoteAcquisition).mockReset().mockResolvedValue(quoteAcquisition());
  vi.mocked(requestQuoteAcquisition).mockReset().mockResolvedValue(quoteAcquisition());
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const show = () =>
  render(<PositionQuoteAcquisition tradeId="synthetic-trade" positionId="synthetic-position" />);

it('reads on mount and shows purpose, precise bid, source and separate source/receipt times', async () => {
  show();
  expect(screen.getByText('Kursprüfstand wird gelesen …')).toBeInTheDocument();
  expect(await screen.findByText('Brauchbarer Kurs für diesen Zweck.')).toBeInTheDocument();
  expect(screen.getByText('Indikativer Einstandsvergleich V2')).toBeInTheDocument();
  expect(screen.getByText(/Quelle: gettex \(verzögert\)/)).toHaveTextContent(
    'Geldkurs: 1.2345678901 EUR',
  );
  expect(screen.getByText('2026-12-11T11:45:00Z')).toHaveAttribute('dateTime');
  expect(screen.getByText('2026-12-11T11:59:00Z')).toHaveAttribute('dateTime');
  expect(screen.getByText(/Geeigneter gespeicherter Geldkurs: ja/)).toBeInTheDocument();
  expect(readQuoteAcquisition).toHaveBeenCalledExactlyOnceWith(
    'synthetic-trade',
    'synthetic-position',
    expect.any(AbortSignal),
  );
  expect(requestQuoteAcquisition).not.toHaveBeenCalled();
});

it('polls only the passive read without invoking acquisition', async () => {
  vi.useFakeTimers();
  show();
  await act(async () => Promise.resolve());
  await act(async () => vi.advanceTimersByTimeAsync(15_000));
  expect(readQuoteAcquisition).toHaveBeenCalledTimes(2);
  expect(requestQuoteAcquisition).not.toHaveBeenCalled();
});

it.each([
  ['LAST_TRADE', 'Letzter Handel'],
  ['PREVIOUS_CLOSE', 'Vorheriger Schlusskurs'],
] as const)(
  'shows a usable %s as a typed reference without implying a suitable bid',
  async (kind, label) => {
    vi.mocked(readQuoteAcquisition).mockResolvedValue(
      quoteAcquisition({
        purpose: 'INDICATIVE_RULE',
        selected_source: 'FRANKFURT_QUOTES',
        bid: null,
        reference_price: '1.2345678901',
        reference_price_type: kind,
        stored_bid_suitable: false,
      }),
    );
    show();
    expect(await screen.findByText('Indikative Regelreferenz')).toBeInTheDocument();
    expect(screen.getByText(/Quelle: Frankfurt/)).toHaveTextContent(
      `Referenzpreis (${label}): 1.2345678901 EUR`,
    );
    expect(screen.queryByText(/Geldkurs: 1\.2345678901/)).not.toBeInTheDocument();
    expect(screen.getByText(/Geeigneter gespeicherter Geldkurs: nein/)).toBeInTheDocument();
    expect(screen.getByText('2026-12-11T11:45:00Z')).toHaveAttribute('dateTime');
    expect(requestQuoteAcquisition).not.toHaveBeenCalled();
  },
);

it('runs the same backend command only on click and prevents duplicate clicks while running', async () => {
  let finish: ((report: QuoteAcquisitionReport) => void) | undefined;
  vi.mocked(requestQuoteAcquisition).mockReturnValue(
    new Promise((resolve) => {
      finish = resolve;
    }),
  );
  show();
  const button = await screen.findByRole('button', { name: 'Kurs gezielt prüfen' });
  fireEvent.click(button);
  fireEvent.click(button);
  expect(button).toBeDisabled();
  expect(screen.getByText('Kursabruf läuft.')).toBeInTheDocument();
  expect(requestQuoteAcquisition).toHaveBeenCalledExactlyOnceWith(
    'synthetic-trade',
    'synthetic-position',
    expect.any(AbortSignal),
    'INDICATIVE_ENTRY_V2',
  );
  await act(async () => {
    finish?.(quoteAcquisition({ status: 'UNSUITABLE', stored_bid_suitable: false }));
    await Promise.resolve();
  });
  expect(screen.getByText('Geldkurs ungeeignet oder zu alt.')).toBeInTheDocument();
  expect(
    screen.getByText(/Prüfung bleibt ohne geeigneten Kurs nicht auswertbar/),
  ).toBeInTheDocument();
  expect(button).toBeEnabled();
});

it.each([
  ['NO_CONFIRMED_ROUTE', 'Keine bestätigte Kursroute.'],
  ['PROVIDER_ERROR', 'Anbieterfehler beim Kursabruf.'],
  ['RUNNING', 'Kursabruf läuft.'],
] as const)('shows %s distinctly', async (status, label) => {
  vi.mocked(readQuoteAcquisition).mockResolvedValue(
    quoteAcquisition({ status, route_count: status === 'NO_CONFIRMED_ROUTE' ? 0 : 1 }),
  );
  show();
  expect(await screen.findByText(label)).toBeInTheDocument();
  if (status === 'NO_CONFIRMED_ROUTE') expect(screen.queryByRole('button')).not.toBeInTheDocument();
  if (status === 'RUNNING') expect(screen.getByRole('button')).toBeDisabled();
  expect(requestQuoteAcquisition).not.toHaveBeenCalled();
});

it('shows missing professional evidence and fixed venue without starting more providers', async () => {
  vi.mocked(readQuoteAcquisition).mockResolvedValue(
    quoteAcquisition({
      status: 'BLOCKED',
      route_count: 0,
      selection_status: null,
      stored_bid_suitable: false,
      prerequisite_reasons: ['RULE_PRICE_BASIS_UNCONFIRMED', 'NO_CONFIRMED_ROUTE_ON_FIXED_VENUE'],
    }),
  );
  show();
  expect(
    await screen.findByText('Der Kursbezug der Regel ist noch nicht bestätigt.'),
  ).toBeInTheDocument();
  expect(screen.getByText(/Für den festgelegten Handelsplatz/)).toBeInTheDocument();
  expect(screen.getByText(/begrenzen die zulässigen Kurswege/)).toBeInTheDocument();
  expect(screen.queryByRole('button')).not.toBeInTheDocument();
  expect(requestQuoteAcquisition).not.toHaveBeenCalled();
});

it.each([
  ['PRODUCT_DOCUMENT_UNDERLYING_AMBIGUOUS', /Basiswert-ISIN prüfen/],
  ['PRODUCT_REVIEW_UNIT_UNPROVEN', /Preis für einen einzelnen Optionsschein/],
] as const)('explains %s independently of a missing quote', async (reason, message) => {
  vi.mocked(readQuoteAcquisition).mockResolvedValue(
    quoteAcquisition({
      status: 'BLOCKED',
      reason,
      prerequisite_reasons: [reason],
      stored_bid_suitable: false,
    }),
  );
  show();
  expect(await screen.findByText(message)).toBeInTheDocument();
  expect(screen.getByText(/wartet auf die Klärung/)).toBeInTheDocument();
  expect(screen.queryByText(/ohne geeigneten Kurs/)).not.toBeInTheDocument();
  expect(requestQuoteAcquisition).not.toHaveBeenCalled();
});

it('does not present a recent receipt as original quote time', async () => {
  vi.mocked(readQuoteAcquisition).mockResolvedValue(
    quoteAcquisition({ observed_at: null, time_basis: 'ORIGINAL_TIME_UNKNOWN' }),
  );
  show();
  expect(
    await screen.findByText(/Unbekannt; die Empfangszeit belegt kein Kursalter/),
  ).toBeInTheDocument();
  expect(screen.getByText('2026-12-11T11:59:00Z')).toBeInTheDocument();
  expect(screen.queryByText('2026-12-11T11:45:00Z')).not.toBeInTheDocument();
});

it.each([
  ['2026-12-11T12:05:00Z', true],
  ['2026-12-11T11:59:00Z', false],
  [null, false],
] as const)(
  'uses only a future provider deadline to disable retry: %s',
  async (deadline, waiting) => {
    vi.useFakeTimers();
    vi.setSystemTime('2026-12-11T12:00:00Z');
    vi.mocked(readQuoteAcquisition).mockResolvedValue(
      quoteAcquisition({
        status: 'PROVIDER_ERROR',
        reason: 'WARRANT_QUOTE_RETRY_PENDING',
        next_retry_at: deadline,
      }),
    );
    show();
    await act(async () => Promise.resolve());
    if (waiting) {
      expect(screen.getByText(/Nächster Versuch nach der Anbieterwartezeit/)).toBeInTheDocument();
      expect(screen.getByText('2026-12-11T12:05:00Z')).toHaveAttribute('dateTime');
      expect(screen.getByRole('button')).toBeDisabled();
    } else {
      expect(
        screen.queryByText(/Nächster Versuch nach der Anbieterwartezeit/),
      ).not.toBeInTheDocument();
      expect(screen.getByRole('button')).toBeEnabled();
    }
    expect(requestQuoteAcquisition).not.toHaveBeenCalled();
  },
);

it('shows read and command errors and ends the loading state', async () => {
  vi.mocked(readQuoteAcquisition).mockRejectedValueOnce(new Error('offline'));
  const first = show();
  expect(
    await screen.findByText('Der Kursprüfstand konnte nicht gelesen werden.'),
  ).toBeInTheDocument();
  expect(screen.queryByText(/wird gelesen/)).not.toBeInTheDocument();
  first.unmount();
  vi.mocked(requestQuoteAcquisition).mockRejectedValueOnce(new Error('provider failed'));
  show();
  fireEvent.click(await screen.findByRole('button', { name: 'Kurs gezielt prüfen' }));
  expect(
    await screen.findByText('Der gezielte Kursabruf konnte nicht abgeschlossen werden.'),
  ).toBeInTheDocument();
  expect(screen.queryByText('Kursabruf läuft.')).not.toBeInTheDocument();
  expect(screen.getByRole('button')).toBeEnabled();
});

it('ignores a late poll after a newer manual result', async () => {
  vi.useFakeTimers();
  let finishPoll: ((report: QuoteAcquisitionReport) => void) | undefined;
  vi.mocked(readQuoteAcquisition)
    .mockResolvedValueOnce(quoteAcquisition())
    .mockReturnValueOnce(
      new Promise((resolve) => {
        finishPoll = resolve;
      }),
    );
  vi.mocked(requestQuoteAcquisition).mockResolvedValue(
    quoteAcquisition({ status: 'PROVIDER_ERROR', stored_bid_suitable: false }),
  );
  show();
  await act(async () => Promise.resolve());
  await act(async () => vi.advanceTimersByTimeAsync(15_000));
  fireEvent.click(screen.getByRole('button'));
  await act(async () => Promise.resolve());
  await act(async () => {
    finishPoll?.(quoteAcquisition());
    await Promise.resolve();
  });
  expect(screen.getByText('Anbieterfehler beim Kursabruf.')).toBeInTheDocument();
  expect(screen.queryByText('Brauchbarer Kurs für diesen Zweck.')).not.toBeInTheDocument();
});

it('ends an earlier running indication when the next passive read fails', async () => {
  vi.useFakeTimers();
  vi.mocked(readQuoteAcquisition)
    .mockResolvedValueOnce(quoteAcquisition({ status: 'RUNNING' }))
    .mockRejectedValueOnce(new Error('offline'));
  show();
  await act(async () => Promise.resolve());
  expect(screen.getByText('Kursabruf läuft.')).toBeInTheDocument();
  await act(async () => vi.advanceTimersByTimeAsync(15_000));
  expect(screen.getByText('Der Kursprüfstand konnte nicht gelesen werden.')).toBeInTheDocument();
  expect(screen.queryByText('Kursabruf läuft.')).not.toBeInTheDocument();
});

it('aborts reads when the position changes and hides the former quote', async () => {
  const view = show();
  await screen.findByText('Brauchbarer Kurs für diesen Zweck.');
  const initialSignal = vi.mocked(readQuoteAcquisition).mock.calls[0][2];
  vi.mocked(readQuoteAcquisition).mockReturnValue(new Promise(() => {}));
  view.rerender(<PositionQuoteAcquisition tradeId="another-trade" positionId="another-position" />);
  expect(initialSignal.aborted).toBe(true);
  expect(screen.getByText('Kursprüfstand wird gelesen …')).toBeInTheDocument();
  expect(screen.queryByText(/1\.2345678901/)).not.toBeInTheDocument();
  expect(requestQuoteAcquisition).not.toHaveBeenCalled();
});
