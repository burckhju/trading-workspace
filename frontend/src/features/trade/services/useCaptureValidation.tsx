import { useId, useState } from 'react';
import { MarketApiError } from '../../market/services/http';
import { executionTime, localToday } from './capture';
import { executionPrice, executionQuantity } from './executionAmountCorrection';
import type { ExecutionCurrencyDraft } from './executionCurrency';

interface CaptureDraft {
  quantity: string;
  price: string;
  date: string;
  time: string;
  currency: ExecutionCurrencyDraft;
  requireCurrency?: boolean;
  maximum?: number;
}

const fieldLabels = {
  quantity: 'Menge',
  price_per_unit: 'Preis je Einheit',
  executed_on: 'Ausführungsdatum',
  executed_at: 'Uhrzeit',
  currency_confirmation: 'Ausführungswährung',
};
type Field = keyof typeof fieldLabels;
type Issues = Partial<Record<Field, string>>;

export function useCaptureValidation() {
  const id = useId();
  const [issues, setIssues] = useState<Issues>({});

  function validate(draft: CaptureDraft): string | null {
    const next: Issues = {};
    try {
      // Check the typed digits before a Number conversion can round off a fraction.
      const quantity = executionQuantity(draft.quantity);
      if (draft.maximum !== undefined && quantity > draft.maximum)
        next.quantity = `Es sind nur ${draft.maximum} Stück offen.`;
    } catch {
      next.quantity = 'Bitte eine positive ganze Stückzahl bis 2147483647 eingeben.';
    }
    try {
      executionPrice(draft.price);
    } catch (error) {
      next.price_per_unit =
        error instanceof Error ? error.message : 'Bitte einen positiven Preis eingeben.';
    }
    let timeReason: string | null = null;
    try {
      executionTime(draft.date, draft.time);
    } catch (error) {
      timeReason =
        error instanceof Error ? error.message : 'Bitte den Ausführungszeitpunkt prüfen.';
      if (draft.time && draft.date && draft.date <= localToday())
        next.executed_at = 'Bitte die genaue Uhrzeit laut Beleg prüfen.';
      else next.executed_on = 'Bitte ein gültiges Ausführungsdatum bis heute angeben.';
    }
    const code = draft.currency.code.trim();
    if ((draft.requireCurrency || code || draft.currency.note.trim()) && !/^[A-Z]{3}$/.test(code))
      next.currency_confirmation = 'Erwartet werden drei Buchstaben, z. B. EUR.';
    setIssues(next);
    if (!Object.keys(next).length) return null;
    return [
      timeReason,
      next.currency_confirmation &&
        (code
          ? 'Bitte den dreistelligen Währungscode der tatsächlichen Ausführung angeben.'
          : 'Bitte die tatsächliche Ausführungswährung laut Abrechnung angeben.'),
      next.quantity && 'Die Stückzahl ist ungültig.',
      next.price_per_unit && 'Der Preis je Einheit ist ungültig.',
    ]
      .filter(Boolean)
      .join('\n');
  }

  function report(error: unknown) {
    if (!(error instanceof MarketApiError) || error.status !== 422) return;
    const next: Issues = {};
    for (const detail of error.response.details) {
      if (typeof detail?.field !== 'string') continue;
      const field = detail.field.replace(/^body\./, '').split('.')[0] as Field;
      if (Object.hasOwn(fieldLabels, field))
        next[field] = `${fieldLabels[field]} laut Beleg prüfen.`;
    }
    setIssues(next);
  }
  function field(name: Field) {
    const message = issues[name];
    const errorId = id + name;
    return {
      input: {
        'aria-invalid': Boolean(message),
        'aria-describedby': message ? errorId : undefined,
      },
      errorId,
      message: message ? (
        <span id={errorId} className="block text-sm font-semibold text-rose-300">
          {message}
        </span>
      ) : null,
    };
  }
  return { validate, report, field, clear: () => setIssues({}) };
}

export type CaptureValidation = ReturnType<typeof useCaptureValidation>;
