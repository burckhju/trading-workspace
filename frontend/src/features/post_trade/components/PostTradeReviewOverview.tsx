import { useEffect, useState } from 'react';

import { postTradeApiClient } from '../services/client';
import { postTradeErrorMessage } from '../services/errors';
import type { PostTradeReviewContextResponse } from '../types/reviewContext';
import { PostTradeReviewContext } from './PostTradeReviewContext';

type ContextRead = {
  tradeId: string;
  refreshVersion: number;
  retry: number;
} & (
  | { status: 'loaded'; context: PostTradeReviewContextResponse }
  | { status: 'error'; message: string }
);

/** A passive, independently retryable read never gates or hydrates an assessment draft. */
export function PostTradeReviewOverview({
  tradeId,
  refreshVersion,
}: {
  tradeId: string;
  refreshVersion: number;
}) {
  const [read, setRead] = useState<ContextRead | null>(null);
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    if (refreshVersion === 0) return;
    const controller = new AbortController();
    void postTradeApiClient
      .reviewContext(tradeId, controller.signal)
      .then((context) => {
        if (controller.signal.aborted) return;
        if (context.trade_id !== tradeId) {
          throw new Error('Die geladene Übersicht gehört zu einem anderen Trade.');
        }
        setRead({ tradeId, refreshVersion, retry, status: 'loaded', context });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setRead({
            tradeId,
            refreshVersion,
            retry,
            status: 'error',
            message: postTradeErrorMessage(error),
          });
        }
      });
    return () => controller.abort();
  }, [tradeId, refreshVersion, retry]);

  // Hide a prior generation already during render, including its financial values.
  const current =
    read?.tradeId === tradeId && read.refreshVersion === refreshVersion && read.retry === retry
      ? read
      : null;

  if (current?.status === 'loaded') return <PostTradeReviewContext context={current.context} />;

  return (
    <section
      aria-label="Plan, Verlauf und Ergebnis"
      className="rounded-xl border border-slate-800 p-5"
    >
      <h2 className="text-lg font-semibold">Plan, Verlauf und Ergebnis</h2>
      {current?.status === 'error' ? (
        <>
          <p role="alert" className="mt-3 text-sm text-amber-200">
            Die Übersicht konnte nicht geladen werden. {current.message}
          </p>
          <p className="mt-2 text-sm text-slate-400">
            Gespeicherte Bewertungen und lokale Eingaben bleiben erhalten.
          </p>
          <button
            type="button"
            className="mt-3 rounded-lg border border-slate-600 px-4 py-2"
            onClick={() => setRetry((value) => value + 1)}
          >
            Übersicht erneut laden
          </button>
        </>
      ) : (
        <p role="status" className="mt-3 text-sm text-slate-400">
          Plan, Buchungen und gespeicherte Kursdaten werden geladen …
        </p>
      )}
    </section>
  );
}
