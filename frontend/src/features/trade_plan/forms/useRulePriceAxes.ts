import { useEffect, useState } from 'react';

import type { UnderlyingDetailResponse } from '../../market/types/api';
import { readWarrantListings } from '../../product/public/warrantRead';

export function useRulePriceAxes(
  warrantId: string,
  underlying: UnderlyingDetailResponse | null,
  preloadWarrant = false,
) {
  const [requestedWarrantId, requestWarrant] = useState('');
  const [suggestion, setSuggestion] = useState<{ warrantId: string; currency: string } | null>(
    null,
  );
  // A different product must not inherit a prior choice to look up listings.
  if (requestedWarrantId && requestedWarrantId !== warrantId) requestWarrant('');
  const shouldRead = Boolean(warrantId && (preloadWarrant || requestedWarrantId === warrantId));
  useEffect(() => {
    if (!shouldRead) return;
    const controller = new AbortController();
    setSuggestion(null);
    void Promise.resolve()
      .then(() => readWarrantListings(warrantId, controller.signal))
      .then((listings) => {
        if (controller.signal.aborted) return;
        const active = listings.filter(
          (listing) => listing.warrant_id === warrantId && listing.lifecycle_status === 'ACTIVE',
        );
        const currencies = new Set(active.map((listing) => listing.quotation_currency_code));
        const [currency] = currencies;
        setSuggestion(
          currencies.size === 1 && /^[A-Z]{3}$/.test(currency) ? { warrantId, currency } : null,
        );
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, [shouldRead, warrantId]);

  const underlyingListing = underlying?.listings?.find(
    (listing) =>
      listing.id === underlying.primary_listing?.id &&
      listing.underlying_id === underlying.id &&
      listing.lifecycle_status === 'ACTIVE',
  );
  return {
    warrantId,
    underlyingId: underlying?.id ?? '',
    requestWarrantCurrency: () => requestWarrant(warrantId),
    suggestedCurrencies: {
      UNDERLYING: underlyingListing?.currency_code,
      WARRANT: suggestion?.warrantId === warrantId ? suggestion.currency : undefined,
    },
  };
}
