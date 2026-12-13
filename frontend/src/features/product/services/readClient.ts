import { warrantApiClient } from './client';

/** Read-only public reference port for product-bound consumers. */
export const warrantReadClient = {
  get: warrantApiClient.get,
  terms: warrantApiClient.terms,
  listings: warrantApiClient.listings,
};
