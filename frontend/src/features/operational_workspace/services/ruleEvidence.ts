import type { RuleSummary } from '../types';

const bidProblems = new Set([
  'NO_USABLE_WARRANT_QUOTE',
  'WARRANT_RULE_BID_REQUIRED',
  'WARRANT_RULE_QUOTE_NOT_QUALIFIED',
  'WARRANT_QUOTE_STALE',
  'WARRANT_QUOTE_MISSING',
]);

export function missingBid(rule: RuleSummary) {
  return rule.basis === 'WARRANT' && bidProblems.has(rule.reason);
}

function instant(value: string | null | undefined) {
  return value && /(?:Z|[+-]\d{2}:\d{2})$/i.test(value) ? Date.parse(value) : NaN;
}

/** The server owns freshness. Incomplete or contradictory evidence never earns a status. */
export function hasRuleEvidence(rule: RuleSummary, referenceOnly: boolean) {
  if (rule.status !== 'CHECKED' && rule.status !== 'TRIGGERED') return false;
  const checkedAt = instant(rule.checked_at);
  if (!rule.currency || !Number.isFinite(checkedAt)) return false;
  if (rule.basis === 'UNDERLYING')
    return rule.reason === 'COMPLETED_UNDERLYING_DAILY_PRICE_CHECKED';
  return (
    rule.basis === 'WARRANT' &&
    !referenceOnly &&
    rule.reason === 'WARRANT_BID_CHECKED' &&
    Boolean(rule.source?.trim()) &&
    rule.source !== 'SPARCERO' &&
    rule.source !== 'EODHD' &&
    instant(rule.observed_at) <= checkedAt
  );
}
