import { environment } from '../../../services/environment';
import { requestJson } from '../../market/services/http';
import type { OnboardingPreview, OnboardingResult } from '../types/onboarding';

const proposalsUrl = `${environment.apiBaseUrl}/api/v1/warrants/proposals`;

export const warrantOnboardingClient = {
  prepare: (
    request: { isin?: string; wkn?: string; import_row_id?: string },
    signal?: AbortSignal,
  ) => requestJson<OnboardingPreview>(proposalsUrl, { method: 'POST', body: request, signal }),
  get: (proposalId: string, signal?: AbortSignal) =>
    requestJson<OnboardingPreview>(`${proposalsUrl}/${proposalId}`, { signal }),
  review: (
    proposalId: string,
    expectedFingerprint: string,
    decisions: Record<string, string>,
    signal?: AbortSignal,
  ) =>
    requestJson<OnboardingPreview>(`${proposalsUrl}/${proposalId}/review`, {
      method: 'POST',
      body: { expected_fingerprint: expectedFingerprint, decisions },
      signal,
    }),
  confirm: (proposalId: string, expectedFingerprint: string) =>
    requestJson<OnboardingResult>(`${proposalsUrl}/${proposalId}/confirm`, {
      method: 'POST',
      body: { expected_fingerprint: expectedFingerprint },
    }),
};
