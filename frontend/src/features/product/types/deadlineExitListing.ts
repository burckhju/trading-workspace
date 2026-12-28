export interface DeadlineExitListingOption {
  listing_id: string;
  listing_version: number;
  venue_version: number;
  venue_name: string;
  venue_mic: string;
  quotation_currency_code: string;
  symbol: string | null;
}

export interface DeadlineExitListingReport {
  warrant_id: string;
  status: 'AVAILABLE' | 'MISSING' | 'UNSUITABLE';
  reasons: string[];
  revision_number: number;
  selected_listing_id: string | null;
  selected_venue_mic: string | null;
  terms_id: string;
  recorded_at: string | null;
  available_listings: DeadlineExitListingOption[];
  definition_version: 'product-deadline-exit-choice-v1';
}

/** Independently documented product dates. Never a source of execution data. */
export interface ProductDateReport {
  warrant_id: string;
  product_end_on: string | null;
  payment_on: string | null;
  payment_qualifier: 'DOCUMENTED_DATE' | 'EXPECTED' | 'EXPECTED_LATEST' | null;
  product_document_source_reference: string | null;
  product_document_revision_id: string | null;
  trading_days: {
    venue_mic: string;
    last_trading_on: string;
    source_reference: string;
    revision_id: string;
    verification: string;
  }[];
  reasons: string[];
}
