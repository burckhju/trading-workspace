import { useEffect, useRef, useState } from 'react';

import { tradeManagementApiClient } from './client';
import type { PositionResponse, ProductPositionValuationResponse } from '../types/api';

/** Technical readiness of the host's independently validated position read. */
export interface PositionReadState {
  status: 'loading' | 'ready' | 'invalidated' | 'error';
  revision: number;
}

export interface ProductValuationReadProps {
  tradeId: string;
  productId: string;
  position: PositionResponse | null;
  cancelled: boolean;
  positionRead: PositionReadState;
}

type ReadResult = { key: string } & (
  | { value: ProductPositionValuationResponse; error?: never }
  | { value?: never; error: string }
);

export function useProductValuationRead(
  { tradeId, productId, position, cancelled, positionRead }: ProductValuationReadProps,
  provided = false,
) {
  const [result, setResult] = useState<ReadResult | null>(null);
  const generation = useRef(0);
  const positionId = position?.id;
  const matchingPosition = position?.trade_id === tradeId && position?.product_id === productId;
  const inactive = cancelled || position?.is_cancelled || position?.is_closed;
  const readable = positionRead.status === 'ready' && matchingPosition && !inactive && !provided;
  const key = JSON.stringify([
    tradeId,
    productId,
    positionId,
    matchingPosition,
    inactive,
    positionRead.status,
    positionRead.revision,
  ]);
  // Invalidate completed results during render as well: returning to A after B
  // must not revive A's former success/error before the new effect has run.
  if (result && result.key !== key) setResult(null);
  const current = result?.key === key ? result : null;

  useEffect(() => {
    const requestGeneration = ++generation.current;
    if (!readable) return undefined;
    const controller = new AbortController();
    const isCurrent = () => !controller.signal.aborted && generation.current === requestGeneration;
    async function load() {
      try {
        const next = await tradeManagementApiClient.productValuation(tradeId, controller.signal);
        if (!isCurrent()) return;
        const basis = next?.position_basis?.position;
        if (
          !next ||
          !Array.isArray(next.source_attempts) ||
          (next.position_basis != null && !basis)
        )
          throw new Error(
            'Die Produktbewertung konnte nicht vollständig gelesen werden. Bitte erneut laden.',
          );
        if (
          next.trade_id !== tradeId ||
          next.position_id !== positionId ||
          (basis &&
            (basis.id !== positionId ||
              basis.trade_id !== tradeId ||
              basis.product_id !== productId))
        )
          throw new Error(
            'Die gelesene Produktbewertung gehört nicht zu diesem Trade und seiner Position.',
          );
        setResult({ key, value: next });
      } catch (caught) {
        if (isCurrent())
          setResult({
            key,
            error:
              caught instanceof Error
                ? caught.message
                : 'Produktbewertung konnte nicht geladen werden.',
          });
      }
    }
    void load();
    return () => {
      controller.abort();
      generation.current += 1;
    };
  }, [key, readable, tradeId, productId, positionId]);

  return { matchingPosition, inactive, current };
}
