import { useEffect, useState } from 'react';

import { warrantApiClient } from '../../product/services/client';
import type { WarrantListingResponse } from '../../product/types/api';
import { readInitialPurchaseCurrency } from '../../trade';
import {
  executionCurrencyDeclaration,
  executionCurrencyReason,
  type ExecutionCurrencyDraft,
} from '../../trade/services/executionCurrency';
import type { ExecutionCurrencyResolution } from '../../trade/types/api';

interface Context {
  productId: string | null;
  date: string;
  time: string;
  listingId?: string | null;
  contextKey?: string;
}

interface CurrencySuggestion {
  code: string;
  source: 'CURRENT_LISTING' | 'HISTORICAL_LISTINGS';
  listingIds: string[];
}

interface ReadResult {
  key: string;
  resolution: ExecutionCurrencyResolution | null;
  suggestion: CurrencySuggestion | null;
  documentCurrency: string | null;
  issue: string | null;
}

const codePattern = /^[A-Z]{3}$/;

/** A catalogue code is only an editable proposal, never an execution fact. */
function listingSuggestion(
  productId: string,
  listingId: string | null | undefined,
  listings: WarrantListingResponse[],
): CurrencySuggestion | null {
  if (
    listings.some((item) => item.warrant_id !== productId) ||
    new Set(listings.map((item) => item.id)).size !== listings.length
  )
    return null;
  const relevant = listings.filter(
    (item) => item.lifecycle_status === 'ACTIVE' && (!listingId || item.id === listingId),
  );
  if (!relevant.length || relevant.some((item) => !codePattern.test(item.quotation_currency_code)))
    return null;
  const codes = new Set(relevant.map((item) => item.quotation_currency_code));
  if (codes.size !== 1) return null;
  return {
    code: relevant[0].quotation_currency_code,
    source: 'CURRENT_LISTING',
    listingIds: relevant.map((item) => item.id),
  };
}

function qualifiedResult(
  key: string,
  resolution: ExecutionCurrencyResolution,
  productId: string,
  listingId: string | null | undefined,
  listings: PromiseSettledResult<WarrantListingResponse[]>,
): ReadResult {
  const result: ReadResult = {
    key,
    resolution,
    suggestion: null,
    documentCurrency: null,
    issue: null,
  };
  const code = resolution.currency_code;
  const evidenced = Boolean(resolution.evidence_ids?.length || resolution.evidence?.length);
  if (code && codePattern.test(code) && evidenced) {
    if (resolution.source === 'EXECUTION_DOCUMENT') return { ...result, documentCurrency: code };
    if (resolution.source === 'HISTORICAL_LISTING' || resolution.source === 'HISTORICAL_LISTINGS')
      return {
        ...result,
        suggestion: { code, source: 'HISTORICAL_LISTINGS', listingIds: [] },
      };
  }
  // Only an empty owner result permits a current catalogue proposal.
  // An incomplete/conflicting source must remain visible instead of being overwritten.
  if (
    resolution.source === 'UNKNOWN' &&
    !code &&
    (!resolution.reason || resolution.reason === 'NO_HISTORICAL_EVIDENCE') &&
    !resolution.source_execution_ids.length &&
    !resolution.confirmation_ids.length &&
    !resolution.evidence_ids?.length &&
    !resolution.evidence?.length
  ) {
    const suggestion =
      listings.status === 'fulfilled'
        ? listingSuggestion(productId, listingId, listings.value)
        : null;
    return {
      ...result,
      suggestion,
      issue: suggestion
        ? null
        : listings.status === 'rejected'
          ? 'Die Notierungswährung konnte nicht gelesen werden. Bitte die tatsächliche Ausführungswährung angeben.'
          : 'Keine eindeutige Notierungswährung vorhanden. Bitte die tatsächliche Ausführungswährung angeben.',
    };
  }
  return {
    ...result,
    issue:
      executionCurrencyReason(resolution.reason) ??
      'Die vorhandenen Quellen belegen keine eindeutige Währung. Bitte die tatsächliche Ausführungswährung angeben.',
  };
}

/** UI proposal state; only the caller's explicit booking action requests a declaration. */
export function useInitialPurchaseCurrency({
  productId,
  date,
  time,
  listingId,
  contextKey = '',
}: Context) {
  const scope = JSON.stringify([contextKey, productId]);
  const [manual, setManual] = useState<{
    scope: string;
    draft: ExecutionCurrencyDraft;
    codeEdited: boolean;
  } | null>(null);
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<ReadResult | null>(null);
  const key = JSON.stringify([scope, listingId ?? null, date, time, revision]);
  // Invalidate immediately, including A → B → A before an old request settles.
  if (manual && manual.scope !== scope) setManual(null);
  if (result && result.key !== key) setResult(null);
  const current = result?.key === key ? result : null;
  const edited = manual?.scope === scope ? manual : null;

  useEffect(() => {
    if (!productId) return;
    const controller = new AbortController();
    async function read() {
      try {
        // Date validation happens before either read; no date means no currency proposal.
        const preview = readInitialPurchaseCurrency(productId!, date, time, controller.signal);
        const [ownerRead, listingRead] = await Promise.allSettled([
          preview,
          warrantApiClient.listings(productId!, controller.signal),
        ]);
        if (controller.signal.aborted) return;
        if (ownerRead.status === 'rejected') throw ownerRead.reason;
        const resolution = ownerRead.value;
        if (
          !resolution ||
          !Array.isArray(resolution.source_execution_ids) ||
          !Array.isArray(resolution.confirmation_ids)
        )
          throw new Error('Die Währungsherkunft konnte nicht vollständig gelesen werden.');
        setResult(qualifiedResult(key, resolution, productId!, listingId, listingRead));
      } catch (error: unknown) {
        if (!controller.signal.aborted)
          setResult({
            key,
            resolution: null,
            suggestion: null,
            documentCurrency: null,
            issue:
              error instanceof Error
                ? error.message
                : 'Die Währungsherkunft konnte nicht gelesen werden. Bitte die tatsächliche Ausführungswährung angeben.',
          });
      }
    }
    void read();
    return () => controller.abort();
  }, [key, productId, listingId, date, time]);

  const suggested = edited?.codeEdited ? null : (current?.suggestion ?? null);
  const documentCurrency = edited?.codeEdited ? null : (current?.documentCurrency ?? null);
  const draft = {
    code: edited?.codeEdited ? edited.draft.code : (documentCurrency ?? suggested?.code ?? ''),
    note: edited?.draft.note ?? '',
  };

  return {
    draft,
    setDraft: (next: ExecutionCurrencyDraft) =>
      setManual({
        scope,
        draft: next,
        codeEdited: Boolean(edited?.codeEdited) || next.code !== draft.code,
      }),
    hasUserEdits: Boolean(edited),
    loading: Boolean(productId) && !current,
    resolution: current?.resolution ?? null,
    suggestion: suggested,
    documentCurrency,
    issue: current?.issue ?? null,
    reload: () => setRevision((value) => value + 1),
    declaration: () =>
      // A real owner document remains its own provenance unless explicitly annotated.
      documentCurrency && !draft.note.trim() ? {} : executionCurrencyDeclaration(draft),
  };
}
