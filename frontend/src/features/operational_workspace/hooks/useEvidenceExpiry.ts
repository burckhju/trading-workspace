import { useEffect, useMemo, useReducer } from 'react';
import type { RuleSummary } from '../types';

interface Evidence {
  quote_valid_until?: string | null;
  rule_checks?: RuleSummary[];
}

/** Retire a server-qualified snapshot at its actual limit, without polling providers. */
export function useEvidenceExpiry<T extends Evidence>(rows: T[]): T[] {
  const [revision, tick] = useReducer((value: number) => value + 1, 0);
  const { current, next } = useMemo(() => {
    const now = Date.now();
    let next = Infinity;
    function expired(limit: string | null | undefined) {
      if (limit == null) return false;
      const end = Date.parse(limit);
      if (!Number.isFinite(end) || end < now) return true;
      next = Math.min(next, end + 1);
      return false;
    }
    const current = rows.map((row) => {
      const stale = expired(row.quote_valid_until);
      const checks = row.rule_checks?.map((rule) =>
        expired(rule.valid_until)
          ? {
              ...rule,
              status: 'UNCHECKED' as const,
              reason:
                rule.basis === 'WARRANT' ? 'WARRANT_QUOTE_STALE' : 'COMPLETED_DAILY_PRICE_STALE',
            }
          : rule,
      );
      return { ...row, ...(stale && { quote_age_limit_exceeded: true }), rule_checks: checks };
    });
    return { current, next, revision };
  }, [rows, revision]);
  useEffect(() => {
    if (!Number.isFinite(next)) return;
    const wake = () => {
      if (Date.now() >= next) tick();
    };
    const timer = window.setTimeout(tick, Math.min(2147483647, Math.max(0, next - Date.now())));
    document.addEventListener('visibilitychange', wake);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', wake);
    };
  }, [next, revision]);
  return current;
}
