import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { postTradeApiClient } from '../services/client';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';
import { PostTradeReviewOverview } from './PostTradeReviewOverview';

vi.mock('../services/client', () => ({ postTradeApiClient: { reviewContext: vi.fn() } }));
vi.mock('./PostTradeReviewContext', () => ({
  PostTradeReviewContext: ({ context }: { context: PostTradeReviewContextResponse }) => (
    <p>Geladener Kontext: {context.trade_id}</p>
  ),
}));

const api = vi.mocked(postTradeApiClient);
const context = (tradeId: string) => ({ trade_id: tradeId }) as PostTradeReviewContextResponse;

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: Error) => void;
  const promise = new Promise<T>((yes, no) => {
    resolve = yes;
    reject = no;
  });
  return { promise, resolve, reject };
}

describe('PostTradeReviewOverview passive source read', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    api.reviewContext.mockResolvedValue(context('trade-1'));
  });

  it('reads independently without an observation or assessment prerequisite', async () => {
    render(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={1} />);
    expect(await screen.findByText('Geladener Kontext: trade-1')).toBeVisible();
    expect(api.reviewContext).toHaveBeenCalledExactlyOnceWith('trade-1', expect.any(AbortSignal));
  });

  it('keeps failure and explicit retry separate from assessment data', async () => {
    api.reviewContext.mockRejectedValueOnce(new Error('Internal English error'));
    render(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={1} />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Die Übersicht konnte nicht geladen werden.',
    );
    expect(screen.queryByText(/Internal English error/)).toBeNull();
    expect(
      screen.getByText('Gespeicherte Bewertungen und lokale Eingaben bleiben erhalten.'),
    ).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Übersicht erneut laden' }));
    expect(await screen.findByText('Geladener Kontext: trade-1')).toBeVisible();
    expect(api.reviewContext).toHaveBeenCalledTimes(2);
  });

  it('rejects a response for another trade instead of showing its facts', async () => {
    api.reviewContext.mockResolvedValue(context('unrelated-trade'));
    render(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={1} />);
    expect(await screen.findByRole('alert')).toBeVisible();
    expect(screen.queryByText(/Geladener Kontext/)).toBeNull();
  });

  it('hides the old source on refresh and ignores an obsolete response even if abort is ignored', async () => {
    const obsolete = deferred<PostTradeReviewContextResponse>();
    const current = deferred<PostTradeReviewContextResponse>();
    const mounted = render(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={1} />);
    await screen.findByText('Geladener Kontext: trade-1');
    api.reviewContext.mockReturnValueOnce(obsolete.promise).mockReturnValueOnce(current.promise);
    mounted.rerender(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={2} />);
    expect(screen.queryByText('Geladener Kontext: trade-1')).toBeNull();
    await waitFor(() => expect(api.reviewContext).toHaveBeenCalledTimes(2));
    const obsoleteSignal = api.reviewContext.mock.calls[1][1]!;
    mounted.rerender(<PostTradeReviewOverview tradeId="trade-2" refreshVersion={3} />);
    await waitFor(() => expect(api.reviewContext).toHaveBeenCalledTimes(3));
    expect(obsoleteSignal.aborted).toBe(true);
    await act(async () => {
      obsolete.resolve(context('trade-1'));
      await obsolete.promise;
    });
    expect(screen.queryByText(/Geladener Kontext/)).toBeNull();
    await act(async () => {
      current.resolve(context('trade-2'));
      await current.promise;
    });
    expect(await screen.findByText('Geladener Kontext: trade-2')).toBeVisible();
  });

  it('does not expose obsolete errors after a newer read or unmount', async () => {
    const old = deferred<PostTradeReviewContextResponse>();
    api.reviewContext.mockReturnValueOnce(old.promise);
    const mounted = render(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={1} />);
    mounted.rerender(<PostTradeReviewOverview tradeId="trade-1" refreshVersion={2} />);
    await screen.findByText('Geladener Kontext: trade-1');
    await act(async () => {
      old.reject(new Error('Old failure'));
      await old.promise.catch(() => undefined);
    });
    expect(screen.queryByRole('alert')).toBeNull();
    mounted.unmount();
    expect(api.reviewContext.mock.calls[1][1]?.aborted).toBe(true);
  });
});
