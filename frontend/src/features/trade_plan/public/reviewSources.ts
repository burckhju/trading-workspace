import type { TradePlanVersionResponse } from '../types/api';

/** Immutable plan content; lifecycle/evaluation enrichment is a separate read. */
export type TradePlanSnapshot = Omit<
  TradePlanVersionResponse,
  'candidate_evaluation' | 'approval' | 'events'
>;
export { planStatusLabel } from '../services/planNavigation';
export { purchaseTimingLabel, type PurchaseTiming } from '../services/purchaseTiming';
