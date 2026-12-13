export interface OnboardingSource {
  kind: string;
  reference: string;
  label: string;
  observed_at: string;
  sha256: string | null;
}

export interface OnboardingFact {
  key: string;
  value: string;
  source: OnboardingSource;
}

export interface OnboardingField {
  key: string;
  label: string;
  current_value: string | null;
  proposed_value: string | null;
  status: 'FOUND' | 'UNCHANGED' | 'CONFLICT' | 'MISSING' | 'DECIDED';
  required: boolean;
  input_kind: 'text' | 'decimal' | 'date' | 'choice';
  sources: OnboardingFact[];
  options: { value: string; label: string }[];
}

export interface OnboardingCheck {
  state: 'CONFIRMED' | 'OPEN' | 'BLOCKED';
  message: string;
}

export interface OnboardingListing {
  venue_mic: string;
  quotation_currency: string;
  symbol: string | null;
  source: OnboardingSource;
}

export interface OnboardingPreview {
  proposal_id: string;
  fingerprint: string;
  isin: string;
  existing_product_id: string | null;
  import_row_id: string | null;
  fields: OnboardingField[];
  missing_required: string[];
  conflicts: string[];
  open_evidence: string[];
  readiness: {
    route: OnboardingCheck;
    bid: OnboardingCheck;
    cost_comparison: OnboardingCheck;
  };
  can_confirm: boolean;
  listings?: OnboardingListing[];
}

export interface OnboardingResult {
  outcome: 'CONFIRMED' | 'REFRESHED';
  product_id: string | null;
  underlying_id: string | null;
  proposal: OnboardingPreview | null;
  replayed: boolean;
}

export interface ConfirmedWarrant {
  product_id: string;
  underlying_id: string;
}
