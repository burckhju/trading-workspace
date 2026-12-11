import type { OnboardingField, OnboardingPreview } from '../types/onboarding';

export function onboardingField(overrides: Partial<OnboardingField> = {}): OnboardingField {
  return {
    key: 'display_name',
    label: 'Produktname',
    current_value: null,
    proposed_value: 'Synthetischer Optionsschein',
    status: 'FOUND',
    required: true,
    input_kind: 'text',
    sources: [
      {
        key: 'display_name',
        value: 'Synthetischer Optionsschein',
        source: {
          kind: 'ISSUER_DOCUMENT',
          reference: 'https://issuer.example/synthetic-kid.pdf',
          label: 'Synthetisches Emittentendokument',
          observed_at: '2026-12-11T12:00:00Z',
          sha256: 'a'.repeat(64),
        },
      },
    ],
    options: [],
    ...overrides,
  };
}

export function onboardingPreview(overrides: Partial<OnboardingPreview> = {}): OnboardingPreview {
  return {
    proposal_id: 'proposal-1',
    fingerprint: 'reviewed-basis-1',
    isin: 'DE000SYN0013',
    existing_product_id: null,
    import_row_id: null,
    fields: [onboardingField()],
    missing_required: [],
    conflicts: [],
    open_evidence: ['Original-Geldkurs fehlt.'],
    readiness: {
      route: { state: 'CONFIRMED', message: 'Der Kursweg zur EUR-Notierung ist bestätigt.' },
      bid: { state: 'OPEN', message: 'Kein geeigneter aktueller Geldkurs gespeichert.' },
      cost_comparison: { state: 'BLOCKED', message: 'Tatsächliche Kaufbuchung fehlt.' },
    },
    can_confirm: true,
    listings: [],
    ...overrides,
  };
}
