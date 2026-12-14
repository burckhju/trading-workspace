import { warrantApiClient } from '../services/client';
import type { WarrantListingResponse, WarrantTermsResponse } from '../types/api';

/** Read existing warrant facts without exposing product administration writes. */
export function readWarrantTerms(
  productId: string,
  signal?: AbortSignal,
): Promise<WarrantTermsResponse[]> {
  return warrantApiClient.terms(productId, signal);
}

export function readWarrantListings(
  productId: string,
  signal?: AbortSignal,
): Promise<WarrantListingResponse[]> {
  return warrantApiClient.listings(productId, signal);
}
