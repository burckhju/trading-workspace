import { act, fireEvent, render, renderHook, screen, waitFor } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';

import { warrantApiClient } from '../../product/services/client';
import type { WarrantListingResponse } from '../../product/types/api';
import { tradeManagementApiClient } from '../../trade/services/client';
import type { ExecutionCurrencyResolution } from '../../trade/types/api';
import { InitialPurchaseCurrencyField } from '../components/InitialPurchaseCurrencyField';
import { useInitialPurchaseCurrency } from './useInitialPurchaseCurrency';

vi.mock('../../product/services/client', () => ({
  warrantApiClient: { listings: vi.fn() },
}));
vi.mock('../../trade/services/client', () => ({
  tradeManagementApiClient: { executionCurrencyPreview: vi.fn() },
}));

const read = vi.mocked(tradeManagementApiClient.executionCurrencyPreview);
const listings = vi.mocked(warrantApiClient.listings);
const context = { productId: 'warrant-a', date: '2026-08-20', time: '', contextKey: 'plan-a:v1' };
const unknown: ExecutionCurrencyResolution = {
  currency_code: null,
  source: 'UNKNOWN',
  source_execution_ids: [],
  confirmation_ids: [],
  reason: 'NO_HISTORICAL_EVIDENCE',
};
const historical: ExecutionCurrencyResolution = {
  ...unknown,
  currency_code: 'USD',
  source: 'HISTORICAL_LISTINGS',
  evidence_ids: ['source-usd'],
  reason: null,
};

function listing(
  code = 'EUR',
  overrides: Partial<WarrantListingResponse> = {},
): WarrantListingResponse {
  return {
    id: 'listing-a',
    workspace_id: 'workspace-a',
    warrant_id: 'warrant-a',
    trading_venue_id: 'venue-a',
    symbol: 'SYN-A',
    quotation_currency_code: code,
    lifecycle_status: 'ACTIVE',
    version: 1,
    created_at: '2026-08-01T10:00:00Z',
    updated_at: '2026-08-01T10:00:00Z',
    ...overrides,
  };
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: Error) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}

function Form({
  capture,
  disabled = false,
}: {
  capture: (payload: object) => void;
  disabled?: boolean;
}) {
  const currency = useInitialPurchaseCurrency(context);
  return (
    <>
      <InitialPurchaseCurrencyField currency={currency} disabled={disabled} />
      <button onClick={() => capture(currency.declaration())}>Kauf buchen</button>
      <output aria-label="Eigene Währungsänderung">{String(currency.hasUserEdits)}</output>
    </>
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  read.mockResolvedValue(unknown);
  listings.mockResolvedValue([listing()]);
});

it('recognizes the actual empty owner preview whose UNKNOWN result has no reason', async () => {
  read.mockResolvedValue({ ...unknown, reason: null });
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  await waitFor(() => expect(result.current.draft.code).toBe('EUR'));
  expect(result.current.suggestion?.source).toBe('CURRENT_LISTING');
});

it('does not treat an unresolved existing source as the empty owner result', async () => {
  read.mockResolvedValue({ ...unknown, reason: null, evidence_ids: ['unresolved-evidence'] });
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  await waitFor(() => expect(result.current.loading).toBe(false));
  expect(result.current.draft.code).toBe('');
  expect(result.current.suggestion).toBeNull();
});

it('offers the exact product listing as editable proposal and declares it only on booking', async () => {
  const capture = vi.fn();
  render(<Form capture={capture} />);
  const input = screen.getByLabelText('Ausführungswährung (Code)');
  await waitFor(() => expect(input).toHaveValue('EUR'));
  expect(screen.getByText(/Vorschlag EUR aus der bekannten Produktnotierung/)).toBeVisible();
  expect(screen.getByText(/Mit dem Buchen übernehmen Sie den angezeigten Code/)).toBeVisible();
  expect(screen.getByLabelText('Eigene Währungsänderung')).toHaveTextContent('false');
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  expect(capture).not.toHaveBeenCalled();
  expect(read).toHaveBeenCalledExactlyOnceWith(
    { productId: 'warrant-a', side: 'BUY' },
    {
      executed_on: '2026-08-20',
      execution_timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    },
    expect.any(AbortSignal),
  );
  expect(listings).toHaveBeenCalledExactlyOnceWith('warrant-a', expect.any(AbortSignal));
  fireEvent.click(screen.getByRole('button', { name: 'Kauf buchen' }));
  expect(capture).toHaveBeenCalledExactlyOnceWith({
    currency_confirmation: { currency_code: 'EUR', source: 'USER_CONFIRMED', note: null },
  });
});

it('accepts a user-edited actual purchase currency without an extra confirmation checkbox', async () => {
  const capture = vi.fn();
  render(<Form capture={capture} />);
  await waitFor(() =>
    expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('EUR'),
  );
  fireEvent.change(screen.getByLabelText('Ausführungswährung (Code)'), {
    target: { value: 'usd' },
  });
  fireEvent.change(screen.getByLabelText('Beleg / Erläuterung (optional)'), {
    target: { value: 'Synthetische Kaufabrechnung in USD' },
  });
  expect(screen.queryByText(/Vorschlag EUR/)).not.toBeInTheDocument();
  expect(screen.getByLabelText('Eigene Währungsänderung')).toHaveTextContent('true');
  fireEvent.click(screen.getByRole('button', { name: 'Kauf buchen' }));
  expect(capture).toHaveBeenCalledExactlyOnceWith({
    currency_confirmation: {
      currency_code: 'USD',
      source: 'USER_CONFIRMED',
      note: 'Synthetische Kaufabrechnung in USD',
    },
  });
});

it('uses a qualified historical listing proposal before a different current listing', async () => {
  read.mockResolvedValue(historical);
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  await waitFor(() => expect(result.current.loading).toBe(false));
  expect(result.current.suggestion).toEqual({
    code: 'USD',
    source: 'HISTORICAL_LISTINGS',
    listingIds: [],
  });
  expect(result.current.declaration()).toEqual({
    currency_confirmation: { currency_code: 'USD', source: 'USER_CONFIRMED', note: null },
  });
  expect(result.current.hasUserEdits).toBe(false);
});

it('keeps a qualified execution document ahead of a different listing without fabricating a confirmation', async () => {
  // The current product endpoint has no unbooked document import. This checks only
  // the UI's precedence contract should an actual owner-qualified result be supplied.
  read.mockResolvedValue({ ...historical, source: 'EXECUTION_DOCUMENT' });
  const capture = vi.fn();
  render(<Form capture={capture} />);
  await screen.findByText(/Belegte Ausführungswährung USD/);
  expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('USD');
  expect(screen.queryByText(/Vorschlag/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Kauf buchen' }));
  expect(capture).toHaveBeenCalledExactlyOnceWith({});
});

it.each([
  ['CONFLICT', 'DOCUMENT_CONFLICT'],
  ['CONFLICT', 'LISTING_CONFLICT'],
  ['MIXED', 'MULTIPLE_LISTING_CURRENCIES'],
  ['UNKNOWN', 'LISTING_HISTORY_INCOMPLETE'],
  ['UNKNOWN', 'EVIDENCE_HISTORY_INVALID'],
] as const)(
  'leaves only the currency open for %s / %s despite a current EUR listing',
  async (source, reason) => {
    read.mockResolvedValue({ ...unknown, source, reason });
    const { result } = renderHook(() => useInitialPurchaseCurrency(context));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.draft).toEqual({ code: '', note: '' });
    expect(result.current.suggestion).toBeNull();
    expect(result.current.issue).toBeTruthy();
    expect(result.current.declaration()).toEqual({});
  },
);

it.each(
  [
    [],
    [listing('EUR'), listing('USD', { id: 'listing-b' })],
    [listing('EUR', { warrant_id: 'warrant-b' })],
    [listing('EUR', { lifecycle_status: 'INACTIVE' })],
    [listing('eur')],
    [listing('')],
    [listing('EUR'), listing('EUR')],
  ].map((items) => ({ items })),
)(
  'does not propose a code from absent, conflicting or improperly scoped catalogue evidence %j',
  async ({ items }) => {
    listings.mockResolvedValue(items);
    const { result } = renderHook(() => useInitialPurchaseCurrency(context));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.draft.code).toBe('');
    expect(result.current.declaration()).toEqual({});
  },
);

it('uses only an explicit selection listing and never silently substitutes another one', async () => {
  listings.mockResolvedValue([listing('EUR'), listing('USD', { id: 'listing-b' })]);
  const { result, rerender } = renderHook(
    ({ listingId }) => useInitialPurchaseCurrency({ ...context, listingId }),
    { initialProps: { listingId: 'listing-b' } },
  );
  await waitFor(() => expect(result.current.draft.code).toBe('USD'));
  rerender({ listingId: 'listing-missing' });
  expect(result.current.draft.code).toBe('');
  await waitFor(() => expect(result.current.loading).toBe(false));
  expect(result.current.suggestion).toBeNull();
});

it('preserves actual manual currency when the same bound product gains a selection listing', async () => {
  const { result, rerender } = renderHook(
    ({ listingId }) => useInitialPurchaseCurrency({ ...context, listingId }),
    { initialProps: { listingId: null as string | null } },
  );
  await waitFor(() => expect(result.current.draft.code).toBe('EUR'));
  act(() => result.current.setDraft({ code: 'USD', note: 'Tatsächliche Abrechnung' }));
  rerender({ listingId: 'listing-a' });
  expect(result.current.draft).toEqual({ code: 'USD', note: 'Tatsächliche Abrechnung' });
  await waitFor(() => expect(result.current.loading).toBe(false));
  expect(result.current.suggestion).toBeNull();
  expect(result.current.declaration()).toEqual({
    currency_confirmation: {
      currency_code: 'USD',
      source: 'USER_CONFIRMED',
      note: 'Tatsächliche Abrechnung',
    },
  });
});

it('accepts several active listings only when every code agrees', async () => {
  listings.mockResolvedValue([listing(), listing('EUR', { id: 'listing-b' })]);
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  await waitFor(() => expect(result.current.draft.code).toBe('EUR'));
  expect(result.current.suggestion?.listingIds).toEqual(['listing-a', 'listing-b']);
});

it('does not mistake an unreadable owner source for absent evidence and still allows manual facts', async () => {
  read.mockRejectedValue(new Error('Quelle derzeit nicht erreichbar'));
  const capture = vi.fn();
  render(<Form capture={capture} />);
  await screen.findByText('Quelle derzeit nicht erreichbar');
  expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('');
  fireEvent.change(screen.getByLabelText('Ausführungswährung (Code)'), {
    target: { value: 'CHF' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Kauf buchen' }));
  expect(capture).toHaveBeenCalledWith({
    currency_confirmation: { currency_code: 'CHF', source: 'USER_CONFIRMED', note: null },
  });
});

it('keeps qualified history available when only current listings fail to load', async () => {
  read.mockResolvedValue(historical);
  listings.mockRejectedValue(new Error('Katalog nicht erreichbar'));
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  await waitFor(() => expect(result.current.draft.code).toBe('USD'));
  expect(result.current.issue).toBeNull();
});

it('does not load or propose sources without a bound product or actual date', async () => {
  const { result, rerender } = renderHook((props) => useInitialPurchaseCurrency(props), {
    initialProps: { ...context, productId: null as string | null },
  });
  expect(read).not.toHaveBeenCalled();
  expect(listings).not.toHaveBeenCalled();
  rerender({ ...context, date: '' });
  await waitFor(() => expect(result.current.issue).toMatch(/gültiges Kauf-/));
  expect(read).not.toHaveBeenCalled();
  expect(listings).not.toHaveBeenCalled();
  expect(result.current.draft.code).toBe('');
});

it('never overwrites a manual edit or a deliberately cleared code with a late proposal', async () => {
  const pending = deferred<ExecutionCurrencyResolution>();
  read.mockReturnValue(pending.promise);
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  act(() => result.current.setDraft({ code: 'CHF', note: 'Abrechnung' }));
  await act(async () => {
    pending.resolve(historical);
    await pending.promise;
  });
  expect(result.current.draft).toEqual({ code: 'CHF', note: 'Abrechnung' });
  expect(result.current.suggestion).toBeNull();
  act(() => result.current.setDraft({ code: '', note: '' }));
  expect(result.current.draft.code).toBe('');
  expect(result.current.hasUserEdits).toBe(true);
  expect(result.current.declaration()).toEqual({});
});

it('does not let a note-only edit pin an earlier quote over a newly qualified execution currency', async () => {
  const pending = deferred<ExecutionCurrencyResolution>();
  read.mockReturnValue(pending.promise);
  const { result } = renderHook(() => useInitialPurchaseCurrency(context));
  act(() => result.current.setDraft({ code: '', note: 'Synthetische Abrechnung' }));
  await act(async () => {
    pending.resolve({ ...historical, source: 'EXECUTION_DOCUMENT' });
    await pending.promise;
  });
  expect(result.current.draft).toEqual({ code: 'USD', note: 'Synthetische Abrechnung' });
  expect(result.current.suggestion).toBeNull();
  expect(result.current.declaration()).toEqual({
    currency_confirmation: {
      currency_code: 'USD',
      source: 'USER_CONFIRMED',
      note: 'Synthetische Abrechnung',
    },
  });
});

it('invalidates an old proposal immediately when the execution date changes', async () => {
  const pending = deferred<ExecutionCurrencyResolution>();
  read.mockResolvedValueOnce(historical).mockReturnValueOnce(pending.promise);
  const { result, rerender } = renderHook((props) => useInitialPurchaseCurrency(props), {
    initialProps: context,
  });
  await waitFor(() => expect(result.current.draft.code).toBe('USD'));
  rerender({ ...context, date: '2026-08-21' });
  expect(result.current.loading).toBe(true);
  expect(result.current.draft.code).toBe('');
  expect(result.current.declaration()).toEqual({});
  await act(async () => {
    pending.resolve(unknown);
    await pending.promise;
  });
  await waitFor(() => expect(result.current.draft.code).toBe('EUR'));
});

it('discards late successes and failures across A to B to A context changes', async () => {
  const first = deferred<ExecutionCurrencyResolution>();
  const second = deferred<ExecutionCurrencyResolution>();
  read
    .mockReturnValueOnce(first.promise)
    .mockReturnValueOnce(second.promise)
    .mockResolvedValue(unknown);
  const { result, rerender } = renderHook((props) => useInitialPurchaseCurrency(props), {
    initialProps: context,
  });
  act(() => result.current.setDraft({ code: 'CHF', note: '' }));
  rerender({ ...context, contextKey: 'plan-b:v1' });
  expect(result.current.hasUserEdits).toBe(false);
  rerender(context);
  await waitFor(() => expect(result.current.draft.code).toBe('EUR'));
  await act(async () => {
    first.resolve(historical);
    second.reject(new Error('Alte Antwort'));
    await Promise.allSettled([first.promise, second.promise]);
  });
  expect(result.current.draft.code).toBe('EUR');
  expect(result.current.issue).toBeNull();
});

it('explicitly retries failed reads without replacing manual inputs and honors a disabled form', async () => {
  read.mockRejectedValueOnce(new Error('Lesefehler')).mockResolvedValue(unknown);
  const capture = vi.fn();
  const view = render(<Form capture={capture} />);
  await screen.findByText('Lesefehler');
  fireEvent.change(screen.getByLabelText('Ausführungswährung (Code)'), {
    target: { value: 'CHF' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Währungsquellen erneut lesen' }));
  await waitFor(() => expect(read).toHaveBeenCalledTimes(2));
  expect(screen.getByLabelText('Ausführungswährung (Code)')).toHaveValue('CHF');
  view.rerender(<Form capture={capture} disabled />);
  expect(screen.getByLabelText('Ausführungswährung (Code)')).toBeDisabled();
  expect(screen.getByLabelText('Beleg / Erläuterung (optional)')).toBeDisabled();
});
