import { describe, expect, it } from 'vitest';
import type { WarrantTermsResponse } from '../../product/types/api';
import { entryDistance, type EntryAxis, type UnderlyingQuote } from './entryDistance';

const now = Date.parse('2026-09-10T12:00:00Z');
const binding = { basis: 'UNDERLYING' as const, currency: 'USD', instrument_id: 'stock' };
const axis: EntryAxis = {
  underlyingId: 'stock',
  currency: 'USD',
  warrantId: 'w',
  direction: 'LONG',
  stop: { price_binding: binding, stop_price: '98', invalidation_rule: null, rationale: null },
};
const quote: UnderlyingQuote = {
  bid: '100',
  ask: '105',
  source: 'Synthetic',
  observedAt: now,
  underlyingId: 'stock',
  currency: 'USD',
};
const call: WarrantTermsResponse = {
  warrant_id: 'w',
  option_direction: 'CALL',
  id: 'terms',
  version_no: 1,
  effective_from: '2026-01-01T10:00:00Z',
  effective_to: null,
  strike: '90',
  ratio: '1',
  created_at: '2026-01-01T10:00:00Z',
  maturity_date: '2027-01-01',
};

describe('B07 · separate LONG underlying bid distance', () => {
  it.each([
    ['98.01', '1,99', false],
    ['98', '2,00', true],
    ['97,99', '2,01', true],
    ['98.0000000001', '1,9999…', false],
  ] as const)('compares stop %s before rounding', (stop, percent, passed) => {
    expect(
      entryDistance({ ...axis, stop: { ...axis.stop, stop_price: stop } }, quote, [call], now),
    ).toEqual({ passed, percent, validThrough: now + 3600000 });
  });
  it('never substitutes the plan reference or a missing original side', () => {
    for (const q of [
      null,
      { ...quote, bid: '' },
      { ...quote, ask: '' },
      { ...quote, source: ' ' },
      { ...quote, ask: '99' },
      { ...quote, currency: 'EUR' },
      { ...quote, underlyingId: 'w' },
      { ...quote, observedAt: now + 1 },
      { ...quote, observedAt: now - 3600001 },
    ])
      expect(entryDistance(axis, q, [call], now)).toEqual({ reason: expect.any(String) });
  });
  it('requires a confirmed stop axis and CALL direction', () => {
    for (const price_binding of [
      null,
      { ...binding, basis: 'WARRANT' as const },
      { ...binding, currency: 'EUR' },
      { ...binding, instrument_id: 'other' },
    ])
      expect(
        entryDistance({ ...axis, stop: { ...axis.stop, price_binding } }, quote, [call], now),
      ).toHaveProperty('reason');
    for (const terms of [
      [],
      [call, call],
      [{ ...call, option_direction: 'PUT' as const }],
      [{ ...call, warrant_id: 'another' }],
      [{ ...call, effective_to: '2026-09-10T12:00:00Z' }],
    ])
      expect(entryDistance(axis, quote, terms, now)).toHaveProperty('reason');
    expect(entryDistance({ ...axis, direction: 'SHORT' }, quote, [call], now)).toHaveProperty(
      'reason',
    );
  });
});
