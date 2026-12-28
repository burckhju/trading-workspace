import type { UnderlyingDetailResponse } from '../../market/types/api';
import { useWarrantCurrency } from '../../product/public/useWarrantCurrency';

export function useRulePriceAxes(
  warrantId: string,
  underlying: UnderlyingDetailResponse | null,
  preloadWarrant = false,
) {
  const { requestWarrantCurrency, currency } = useWarrantCurrency(warrantId, preloadWarrant);
  return {
    warrantId,
    underlyingId: underlying?.id ?? '',
    requestWarrantCurrency,
    suggestedCurrencies: {
      UNDERLYING: primaryCurrency(underlying),
      WARRANT: currency,
    },
  };
}

export function primaryCurrency(underlying: UnderlyingDetailResponse | null) {
  const primary = underlying?.primary_listing;
  if (!underlying || !primary || !/^[A-Z]{3}$/.test(primary.currency_code)) return undefined;
  const matches = underlying.listings?.filter(
    (listing) =>
      listing.id === underlying.primary_listing?.id &&
      listing.underlying_id === underlying.id &&
      listing.lifecycle_status === 'ACTIVE',
  );
  return matches?.length === 1 && matches[0].currency_code === primary.currency_code
    ? primary.currency_code
    : undefined;
}
