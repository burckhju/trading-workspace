import { MarketApiError } from './http';
import type { UnderlyingSummaryResponse } from '../types/api';

/** Display the owner's decision; the write API always rechecks the reference. */
export function underlyingReferenceBlock(item: UnderlyingSummaryResponse): string | null {
  if (item.reference_eligibility) {
    if (item.reference_eligibility.eligible) return null;
    return (
      [item.reference_eligibility.reason, item.reference_eligibility.next_step]
        .filter(Boolean)
        .join(' ') || 'Dieser Basiswert kann nicht verwendet werden. Bitte seine Stammdaten prüfen.'
    );
  }
  // Older read contracts expose the lifecycle but no explanation. Keep their
  // inactive references disabled while both API versions are in use.
  return item.lifecycle_status === 'INACTIVE'
    ? 'Der Basiswert ist deaktiviert. In den Stammdaten prüfen und bei Bedarf ausdrücklich reaktivieren.'
    : null;
}

export function underlyingIdentityLabel(item: UnderlyingSummaryResponse): string {
  const identity = [
    item.isin ? `ISIN ${item.isin}` : '',
    item.wkn ? `WKN ${item.wkn}` : '',
    item.primary_listing
      ? `${item.primary_listing.ticker} · ${item.primary_listing.trading_venue_mic}`
      : '',
  ].filter(Boolean);
  return `${item.name} · ${identity.length ? identity.join(' · ') : `ID ${item.id}`}`;
}

/** Only the server's unique, compatible identity conflict may offer reuse. */
export function duplicateUnderlyingId(error: unknown): string | null {
  if (
    !(error instanceof MarketApiError) ||
    error.status !== 409 ||
    ![
      'UNDERLYING_DUPLICATE_ISIN',
      'UNDERLYING_DUPLICATE_WKN',
      'LISTING_DUPLICATE_MARKET_TICKER',
    ].includes(error.response.code)
  )
    return null;
  const contexts = error.response.details.map((detail) => detail.context);
  if (contexts.some((context) => context?.identity_conflict === true)) return null;
  const ids = new Set(
    contexts
      .map((context) => context?.existing_underlying_id)
      .filter((id): id is string => typeof id === 'string'),
  );
  return ids.size === 1 ? [...ids][0] : null;
}
