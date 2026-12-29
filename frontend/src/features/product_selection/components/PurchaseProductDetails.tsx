import { useEffect, useState } from 'react';

import { marketApiClient } from '../../market';
import { readWarrantTerms, type WarrantResponse, type WarrantTermsResponse } from '../../product';
import { SelectionProductIdentity } from './SelectionProductIdentity';

/** Display existing product facts; missing master data never becomes a purchase input. */
export function PurchaseProductDetails({
  productId,
  product,
  underlyingName,
  termsVersionId,
  loading,
}: {
  productId: string;
  product?: WarrantResponse;
  underlyingName?: string | null;
  termsVersionId?: string;
  loading: boolean;
}) {
  const [read, setRead] = useState<{
    key: string;
    terms: WarrantTermsResponse | null;
    issuer: string | null;
    error: boolean;
  } | null>(null);
  const key = `${productId}:${termsVersionId ?? 'current'}:${product?.issuer_id ?? ''}`;
  if (read && read.key !== key) setRead(null);
  const current = read?.key === key ? read : null;

  useEffect(() => {
    const controller = new AbortController();
    void Promise.allSettled([
      readWarrantTerms(productId, controller.signal),
      marketApiClient.listIssuers(controller.signal),
    ]).then(([terms, issuers]) => {
      if (controller.signal.aborted) return;
      const candidates =
        terms.status === 'fulfilled' && Array.isArray(terms.value)
          ? terms.value.filter(
              (item) =>
                item.warrant_id === productId &&
                (termsVersionId ? item.id === termsVersionId : item.effective_to === null),
            )
          : [];
      setRead({
        key,
        terms: candidates.length === 1 ? candidates[0] : null,
        issuer:
          issuers.status === 'fulfilled' && Array.isArray(issuers.value?.items)
            ? (issuers.value.items.find((item) => item.id === product?.issuer_id)?.display_name ??
              null)
            : null,
        error: terms.status === 'rejected' || issuers.status === 'rejected',
      });
    });
    return () => controller.abort();
  }, [productId, termsVersionId, product?.issuer_id, key]);

  return (
    <section aria-label="Optionsschein für diesen Kauf" className="space-y-3">
      <SelectionProductIdentity productId={productId} product={product} loading={loading} heading />
      <p className="text-sm text-slate-300">
        Dieser Optionsschein ist an den Plan gebunden. Für einen anderen Schein einen eigenen Plan
        verwenden.
      </p>
      <details>
        <summary className="cursor-pointer text-sm text-sky-200">
          Produktangaben und Bedingungen
        </summary>
        <dl className="grid gap-3 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-slate-400">Basiswert</dt>
            <dd>{underlyingName || 'Name nicht verfügbar'}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Emittent</dt>
            <dd>{current?.issuer ?? 'Name nicht verfügbar'}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Richtung</dt>
            <dd>{current?.terms?.option_direction ?? 'Nicht hinterlegt'}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Basispreis</dt>
            <dd>
              {current?.terms
                ? `${current.terms.strike} ${current.terms.strike_currency_code ?? '(Währung nicht hinterlegt)'}`
                : 'Nicht hinterlegt'}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Bezugsverhältnis</dt>
            <dd>{current?.terms?.ratio ?? 'Nicht hinterlegt'}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Fälligkeit laut Stammdaten</dt>
            <dd>{current?.terms?.maturity_date ?? 'Nicht hinterlegt'}</dd>
          </div>
        </dl>
        <p className="text-xs text-slate-400">
          {termsVersionId
            ? 'Produktbedingungen aus der gebundenen Bewertung; Name und Kennungen aus aktuellen Stammdaten.'
            : 'Aktuelle gespeicherte Stammdaten des gebundenen Optionsscheins.'}
        </p>
      </details>
      {current?.error && (
        <p role="status" className="text-sm text-amber-300">
          Ergänzende Stammdaten konnten nicht vollständig geladen werden. Die Produktbindung bleibt
          erhalten.
        </p>
      )}
    </section>
  );
}
