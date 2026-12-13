import { requestJson } from '../../market/services/http';
import { quoteAcquisition } from '../test/quoteAcquisitionFixture';
import { readQuoteAcquisition, requestQuoteAcquisition } from './quoteAcquisition';

vi.mock('../../market/services/http', () => ({ requestJson: vi.fn() }));

beforeEach(() => vi.mocked(requestJson).mockReset());

it('keeps passive reads and explicit acquisition on the same position endpoint', async () => {
  const report = quoteAcquisition({ trade_id: 'trade/a' });
  const signal = new AbortController().signal;
  vi.mocked(requestJson).mockResolvedValue(report);
  expect(await readQuoteAcquisition('trade/a', 'synthetic-position', signal)).toBe(report);
  expect(requestJson).toHaveBeenLastCalledWith(
    expect.stringMatching(/\/position-monitoring\/trades\/trade%2Fa\/quote-acquisition$/),
    { method: 'GET', signal },
  );
  expect(
    await requestQuoteAcquisition('trade/a', 'synthetic-position', signal, 'INDICATIVE_ENTRY_V2'),
  ).toBe(report);
  expect(requestJson).toHaveBeenLastCalledWith(
    expect.stringMatching(/\/quote-acquisition\?purpose=INDICATIVE_ENTRY_V2$/),
    { method: 'POST', signal },
  );
  expect(report.bid).toBe('1.2345678901');
});

it('rejects wrong identities, purposes and unknown response shapes', async () => {
  const invalid = [
    null,
    [],
    quoteAcquisition({ trade_id: 'different' }),
    quoteAcquisition({ position_id: 'different' }),
    { ...quoteAcquisition(), purpose: 'EXECUTE_ORDER' },
    { ...quoteAcquisition(), status: 'UNKNOWN' },
    { ...quoteAcquisition(), assessed_at: '2026-12-11T12:00:00' },
    { ...quoteAcquisition(), observed_at: 'not-a-date' },
    { ...quoteAcquisition(), retrieved_at: undefined },
    { ...quoteAcquisition(), route_count: -1 },
    { ...quoteAcquisition(), route_count: 1.5 },
    { ...quoteAcquisition(), attempts: [{ source: 'source' }] },
    { ...quoteAcquisition(), prerequisite_reasons: 'missing' },
    { ...quoteAcquisition(), from_store: 'true' },
    { ...quoteAcquisition(), stored_bid_suitable: 'yes' },
    { ...quoteAcquisition(), execution_usable: true },
    { ...quoteAcquisition(), reference_price: 1.23 },
    { ...quoteAcquisition(), reference_price_type: 123 },
    {
      ...quoteAcquisition(),
      attempts: [
        {
          source: 'FRANKFURT_QUOTES',
          listing_id: 'synthetic-listing',
          status: 'USABLE',
          reasons: [],
          reference_price: 1.23,
        },
      ],
    },
    quoteAcquisition({ selected_source: null }),
  ];
  const signal = new AbortController().signal;
  for (const value of invalid) {
    vi.mocked(requestJson).mockResolvedValueOnce(value);
    await expect(
      readQuoteAcquisition('synthetic-trade', 'synthetic-position', signal),
    ).rejects.toThrow('nicht sicher zuordnen');
  }
  vi.mocked(requestJson).mockResolvedValue(quoteAcquisition());
  await expect(
    readQuoteAcquisition('synthetic-trade', 'synthetic-position', signal, 'ORIGINAL_BID'),
  ).rejects.toThrow('nicht sicher zuordnen');
});

it('preserves the concrete indicative rule purpose and typed reference without a bid', async () => {
  const report = quoteAcquisition({
    purpose: 'INDICATIVE_RULE',
    bid: null,
    reference_price: '1.2345678901',
    reference_price_type: 'LAST_TRADE',
    stored_bid_suitable: false,
  });
  vi.mocked(requestJson).mockResolvedValue(report);
  const signal = new AbortController().signal;
  expect(
    await requestQuoteAcquisition(
      'synthetic-trade',
      'synthetic-position',
      signal,
      'INDICATIVE_RULE',
    ),
  ).toBe(report);
  expect(requestJson).toHaveBeenLastCalledWith(
    expect.stringMatching(/\/quote-acquisition\?purpose=INDICATIVE_RULE$/),
    { method: 'POST', signal },
  );
});

it('accepts a failed check without manufacturing a quote and preserves transport failure', async () => {
  const report = quoteAcquisition({
    status: 'NO_CONFIRMED_ROUTE',
    route_count: 0,
    selected_source: null,
    listing_id: null,
    observed_at: null,
    retrieved_at: null,
    time_basis: null,
    bid: null,
    currency: null,
    stored_bid_suitable: false,
  });
  vi.mocked(requestJson).mockResolvedValueOnce(report);
  const signal = new AbortController().signal;
  expect(await readQuoteAcquisition('synthetic-trade', 'synthetic-position', signal)).toBe(report);
  vi.mocked(requestJson).mockRejectedValueOnce(new Error('synthetic transport failure'));
  await expect(
    requestQuoteAcquisition('synthetic-trade', 'synthetic-position', signal),
  ).rejects.toThrow('synthetic transport failure');
});
