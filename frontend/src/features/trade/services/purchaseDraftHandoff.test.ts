import { afterEach, expect, it, vi } from 'vitest';
import {
  consumePurchaseDraft,
  peekPurchaseDraft,
  readPurchaseDraftToken,
  stagePurchaseDraft,
} from './purchaseDraftHandoff';

const draft = {
  quantity: '3',
  price: '0.1234567890',
  date: '2026-01-02',
  time: '10:15',
  currency: { code: 'USD', note: 'Synthetischer Beleg' },
};

afterEach(() => vi.useRealTimers());

it('keeps facts transient, bound to the exact token, trade and product, and consumes them once', () => {
  const token = stagePurchaseDraft('trade', 'product', draft);
  expect(readPurchaseDraftToken({ purchaseDraftToken: token })).toBe(token);
  expect(readPurchaseDraftToken({ purchaseDraftToken: 123 })).toBeNull();
  expect(readPurchaseDraftToken(null)).toBeNull();
  expect(peekPurchaseDraft(token, 'wrong', 'product')).toBeNull();
  expect(peekPurchaseDraft(token, 'trade', 'wrong')).toBeNull();
  expect(peekPurchaseDraft('wrong-token', 'trade', 'product')).toBeNull();
  expect(peekPurchaseDraft(token, 'trade', 'product')).toEqual(draft);
  const received = peekPurchaseDraft(token, 'trade', 'product')!;
  received.currency.code = 'EUR';
  expect(peekPurchaseDraft(token, 'trade', 'product')?.currency.code).toBe('USD');
  consumePurchaseDraft('wrong-token');
  expect(peekPurchaseDraft(token, 'trade', 'product')).toEqual(draft);
  consumePurchaseDraft(token);
  expect(peekPurchaseDraft(token, 'trade', 'product')).toBeNull();
});

it('never revives an expired or superseded handoff', () => {
  vi.useFakeTimers();
  const old = stagePurchaseDraft('trade', 'product', draft);
  const current = stagePurchaseDraft('trade', 'product', draft);
  expect(peekPurchaseDraft(old, 'trade', 'product')).toBeNull();
  vi.advanceTimersByTime(10 * 60 * 1000);
  expect(peekPurchaseDraft(current, 'trade', 'product')).toBeNull();
  consumePurchaseDraft(current);
});
