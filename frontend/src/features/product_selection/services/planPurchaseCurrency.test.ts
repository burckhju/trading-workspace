import { expect, it } from 'vitest';
import { selectionPlanFixture } from '../test/planContextFixtures';
import { approvedWarrantRuleCurrency } from './planPurchaseCurrency';

function exact() {
  const version = structuredClone(selectionPlanFixture.latest_version);
  const binding = { basis: 'WARRANT' as const, instrument_id: 'p', currency: 'EUR' };
  version.status = 'APPROVED';
  version.invalidation.price_binding = binding;
  version.targets = version.targets.map((target) => ({ ...target, price_binding: binding }));
  return version;
}

it('only accepts explicitly approved, same-instrument warrant rules and never entry currency', () => {
  const version = exact();
  expect(approvedWarrantRuleCurrency(version, 'p')).toBe('EUR');
  expect(approvedWarrantRuleCurrency(version, 'other')).toBeNull();
  expect(approvedWarrantRuleCurrency({ ...version, status: 'DRAFT' }, 'p')).toBeNull();
  expect(approvedWarrantRuleCurrency(selectionPlanFixture.latest_version, 'p')).toBeNull();
  version.targets[0].price_binding = { basis: 'WARRANT', instrument_id: 'p', currency: 'CHF' };
  expect(approvedWarrantRuleCurrency(version, 'p')).toBeNull();
  version.targets[0].price_binding = null;
  expect(approvedWarrantRuleCurrency(version, 'p')).toBeNull();
});
