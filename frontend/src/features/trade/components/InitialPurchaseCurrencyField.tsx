import type { CaptureValidation } from '../services/useCaptureValidation';
import { useId } from 'react';

import type { useInitialPurchaseCurrency } from '../services/useInitialPurchaseCurrency';

export function InitialPurchaseCurrencyField({
  currency,
  validation,
  disabled = false,
}: {
  currency: ReturnType<typeof useInitialPurchaseCurrency>;
  validation?: CaptureValidation;
  disabled?: boolean;
}) {
  const id = useId();
  const issue = validation?.field('currency_confirmation');
  const evidence = currency.resolution?.evidence ?? [];
  return (
    <fieldset disabled={disabled} className="mt-4 space-y-3 rounded-lg border border-slate-700 p-3">
      <legend className="px-1 text-sm font-medium">Tatsächliche Ausführungswährung</legend>
      <div id={`${id}-help`} className="space-y-2 text-sm text-slate-400">
        {currency.loading && <p>Währungsquellen werden geprüft …</p>}
        {currency.suggestion && (
          <p>
            Vorschlag {currency.suggestion.code} aus{' '}
            {currency.suggestion.source === 'CURRENT_LISTING'
              ? 'der bekannten Produktnotierung'
              : currency.suggestion.source === 'PLAN_RULE'
                ? 'dem bestätigten Optionsschein-Kursbezug des Tradeplans'
                : 'den historischen Produktnotierungen'}
            . Prüfen und bei Bedarf ändern. Mit dem Buchen übernehmen Sie den angezeigten Code als
            tatsächliche Ausführungswährung.
          </p>
        )}
        {currency.documentCurrency && (
          <p>
            Belegte Ausführungswährung {currency.documentCurrency} aus dem zugeordneten
            Ausführungsbeleg. Diese Quelle hat Vorrang vor einer Produktnotierung.
          </p>
        )}
        {currency.hasUserEdits && <p>Ihre Angaben werden erst mit dem Buchen bestätigt.</p>}
        {currency.issue && <p className="text-amber-300">{currency.issue}</p>}
        {!currency.loading && !currency.suggestion && !currency.documentCurrency && (
          <p>Geben Sie die Währung des tatsächlichen Stückpreises laut Abrechnung an.</p>
        )}
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block text-sm" htmlFor={`${id}-code`}>
          Ausführungswährung (Code)
          <input
            id={`${id}-code`}
            aria-label="Ausführungswährung (Code)"
            value={currency.draft.code}
            onFocus={currency.beginCodeInput}
            onBlur={currency.endCodeInput}
            onInput={(event) => currency.setCode(event.currentTarget.value.toUpperCase())}
            maxLength={3}
            autoCapitalize="characters"
            autoComplete="off"
            spellCheck={false}
            aria-invalid={Boolean(issue?.message)}
            aria-describedby={issue?.message ? issue.errorId : `${id}-help`}
            placeholder="z. B. EUR"
            className="mt-1 block w-full rounded border border-slate-700 bg-slate-950 p-2"
          />
          {issue?.message}
        </label>
        <details>
          <summary className="cursor-pointer text-sm text-sky-200">
            {currency.draft.note ? 'Belegnotiz ändern' : 'Belegnotiz ergänzen'}
          </summary>
          <label className="block text-sm" htmlFor={`${id}-note`}>
            Beleg / Erläuterung (optional)
            <input
              id={`${id}-note`}
              value={currency.draft.note}
              maxLength={1000}
              onChange={(event) => currency.setNote(event.target.value)}
              className="mt-1 block w-full rounded border border-slate-700 bg-slate-950 p-2"
            />
          </label>
        </details>
      </div>
      {currency.issue && (
        <button
          type="button"
          disabled={disabled || currency.loading}
          onClick={currency.reload}
          className="rounded border border-slate-700 px-3 py-2 text-sm disabled:opacity-50"
        >
          Währungsquellen erneut lesen
        </button>
      )}
      {(evidence.length > 0 ||
        Boolean(currency.resolution?.evidence_ids?.length) ||
        Boolean(currency.suggestion?.listingIds.length)) && (
        <details className="text-xs text-slate-400">
          <summary className="cursor-pointer">Währungsquellen</summary>
          <ul className="mt-2 space-y-1 break-all">
            {evidence.map((item) => (
              <li key={item.id}>
                {item.source_reference} · Quelle {item.id}
              </li>
            ))}
            {currency.resolution?.evidence_ids
              ?.filter((sourceId) => !evidence.some((item) => item.id === sourceId))
              .map((sourceId) => <li key={sourceId}>Quelle {sourceId}</li>)}
            {currency.suggestion?.listingIds.map((listingId) => (
              <li key={listingId}>Produktnotierung {listingId}</li>
            ))}
          </ul>
        </details>
      )}
    </fieldset>
  );
}
