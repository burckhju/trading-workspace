import type { PriceBinding } from '../types/api';

export function PriceBindingInput({
  label,
  value,
  warrantId,
  underlyingId,
  onChange,
  required = true,
  suggestedCurrencies,
  requestWarrantCurrency,
}: {
  label: string;
  value: PriceBinding | null;
  warrantId: string;
  underlyingId: string;
  onChange: (value: PriceBinding | null) => void;
  required?: boolean;
  suggestedCurrencies?: Partial<Record<PriceBinding['basis'], string>>;
  requestWarrantCurrency?: () => void;
}) {
  const warrantCurrency = suggestedCurrencies?.WARRANT;
  return (
    <fieldset className="space-y-2 rounded border border-slate-700 p-3">
      <legend>{label}: Kursbezug</legend>
      {!value && (
        <p className="text-sm text-amber-300">
          Kursbezug ungeklärt. Diese Regel wird erst nach ausdrücklicher Zuordnung geprüft.
        </p>
      )}
      <label className="block text-sm">
        Instrument für {label}
        <select
          aria-label={`Instrument für ${label}`}
          required={required}
          value={value?.basis ?? ''}
          onChange={(event) => {
            const basis = event.target.value as PriceBinding['basis'];
            onChange(
              basis
                ? {
                    basis,
                    instrument_id: basis === 'WARRANT' ? warrantId : underlyingId,
                    currency: suggestedCurrencies
                      ? (suggestedCurrencies[basis] ?? '')
                      : (value?.currency ?? ''),
                  }
                : null,
            );
            if (basis === 'WARRANT' && !warrantCurrency) requestWarrantCurrency?.();
          }}
          className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2"
        >
          <option value="">Bitte auswählen</option>
          <option value="WARRANT" disabled={!warrantId}>
            Optionsschein
          </option>
          <option value="UNDERLYING" disabled={!underlyingId}>
            Basiswert
          </option>
        </select>
      </label>
      <label className="block text-sm">
        Währung für {label}
        <input
          aria-label={`Währung für ${label}`}
          required={required || Boolean(value)}
          pattern="[A-Z]{3}"
          maxLength={3}
          placeholder="z. B. EUR"
          value={value?.currency ?? ''}
          disabled={!value}
          onChange={(event) =>
            value && onChange({ ...value, currency: event.target.value.toUpperCase() })
          }
          className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-2"
        />
      </label>
      {value?.basis === 'WARRANT' && !value.currency && warrantCurrency && (
        <button
          type="button"
          className="rounded border border-slate-700 px-3 py-1 text-sm"
          onClick={() => onChange({ ...value, currency: warrantCurrency })}
        >
          {warrantCurrency} für {label} übernehmen
        </button>
      )}
      <p className="text-xs text-slate-400">
        Die Schwelle wird nur mit einem Kurs desselben Instruments in derselben Währung verglichen.
        Indikative Kurse werden gekennzeichnet.
      </p>
    </fieldset>
  );
}
