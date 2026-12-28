import { useEffect, useState } from 'react';
import { readWarrantListings } from './warrantRead';

/** Only the exact product's unambiguous active quote currency may prefill a new threshold. */
export function useWarrantCurrency(warrantId: string, preloadWarrant = false) {
  const [requestedWarrantId, requestWarrant] = useState('');
  const [suggestion, setSuggestion] = useState<{ warrantId: string; currency: string } | null>(
    null,
  );
  // A different product must not inherit a prior choice to look up listings.
  if (requestedWarrantId && requestedWarrantId !== warrantId) requestWarrant('');
  const shouldRead = Boolean(warrantId && (preloadWarrant || requestedWarrantId === warrantId));
  useEffect(() => {
    if (!shouldRead) {
      setSuggestion(null);
      return;
    }
    const controller = new AbortController();
    setSuggestion(null);
    void Promise.resolve()
      .then(() => readWarrantListings(warrantId, controller.signal))
      .then((listings) => {
        if (controller.signal.aborted) return;
        if (listings.some((item) => item.warrant_id !== warrantId)) return;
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

  return {
    requestWarrantCurrency: () => requestWarrant(warrantId),
    currency: suggestion?.warrantId === warrantId ? suggestion.currency : undefined,
  };
}
