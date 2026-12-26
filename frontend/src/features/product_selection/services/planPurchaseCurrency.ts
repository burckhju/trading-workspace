import type { TradePlanVersionResponse } from '../../trade_plan/types/api';

/** Reuse only an explicitly bound warrant price currency from the exact approved plan.
 * The entry currency describes the basis value and is never used here.
 */
export function approvedWarrantRuleCurrency(
  version: TradePlanVersionResponse | null | undefined,
  warrantId: string | null | undefined,
): string | null {
  if (!version || version.status !== 'APPROVED' || !warrantId) return null;
  const bindings = [
    ...(version.invalidation.stop_price !== null ? [version.invalidation.price_binding] : []),
    ...version.targets.map((target) => target.price_binding),
  ];
  if (bindings.some((binding) => !binding)) return null;
  const warrantBindings = bindings.filter((binding) => binding?.basis === 'WARRANT');
  if (
    !warrantBindings.length ||
    warrantBindings.some(
      (binding) => binding?.instrument_id !== warrantId || !/^[A-Z]{3}$/.test(binding.currency),
    )
  )
    return null;
  const codes = new Set(warrantBindings.map((binding) => binding!.currency));
  return codes.size === 1 ? warrantBindings[0]!.currency : null;
}
