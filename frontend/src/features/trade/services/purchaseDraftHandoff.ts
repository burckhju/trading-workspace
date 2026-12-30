import type { ExecutionCurrencyDraft } from './executionCurrency';

export interface PurchaseDraft {
  quantity: string;
  price: string;
  date: string;
  time: string;
  currency: ExecutionCurrencyDraft;
}

interface Handoff {
  token: string;
  tradeId: string;
  productId: string;
  draft: PurchaseDraft;
  expiresAt: number;
}

// Only the opaque token enters router history. Actual booking facts remain in
// memory, are scoped to one verified trade/product and cannot replay on reload.
let pending: Handoff | null = null;

export function stagePurchaseDraft(tradeId: string, productId: string, draft: PurchaseDraft) {
  const token = crypto.randomUUID();
  pending = {
    token,
    tradeId,
    productId,
    draft: { ...draft, currency: { ...draft.currency } },
    expiresAt: Date.now() + 10 * 60 * 1000,
  };
  return token;
}

export function readPurchaseDraftToken(state: unknown): string | null {
  if (!state || typeof state !== 'object' || !('purchaseDraftToken' in state)) return null;
  return typeof state.purchaseDraftToken === 'string' ? state.purchaseDraftToken : null;
}

export function peekPurchaseDraft(
  token: string | null | undefined,
  tradeId: string,
  productId: string | undefined,
): PurchaseDraft | null {
  if (
    !pending ||
    !token ||
    pending.token !== token ||
    pending.tradeId !== tradeId ||
    pending.productId !== productId ||
    pending.expiresAt <= Date.now()
  )
    return null;
  return { ...pending.draft, currency: { ...pending.draft.currency } };
}

export function consumePurchaseDraft(token: string | null | undefined) {
  if (token && pending?.token === token) pending = null;
}
