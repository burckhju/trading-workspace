import { executionTime } from '../services/capture';
import { tradeManagementApiClient } from '../services/client';
import type { ExecutionCurrencyResolution } from '../types/api';

/** Read the existing owner's evidence for this unsaved initial BUY only. */
export function readInitialPurchaseCurrency(
  productId: string,
  date: string,
  time: string,
  signal?: AbortSignal,
): Promise<ExecutionCurrencyResolution> {
  return tradeManagementApiClient.executionCurrencyPreview(
    { productId, side: 'BUY' },
    executionTime(date, time),
    signal,
  );
}
