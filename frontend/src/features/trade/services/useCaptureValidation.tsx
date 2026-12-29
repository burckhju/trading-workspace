import { useCallback, useId, useState } from 'react';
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

export function useCaptureValidation(clearMessage: () => void) {
  const id = useId();
  const [issues, setIssues] = useState<Issues | null>(null);
  const clear = useCallback(() => setIssues(null), []);

  function onInput() {
    if (!issues) return;
    clear();
    clearMessage();
  }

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
    if (!Object.keys(next).length) {
      setIssues(null);
      return null;
    }
    setIssues(next);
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

  function report(error: unknown): string | null {
    if (!(error instanceof MarketApiError) || error.status !== 422) {
      setIssues({});
      if (
        error instanceof MarketApiError &&
        error.status === 409 &&
        error.response.code === 'OPEN_TRADE_EXISTS'
      ) {
        const ids = error.response.details
          .map((item) => item?.context?.existing_trade_id)
          .filter((id): id is string => typeof id === 'string' && id.trim().length > 0);
        if (new Set(ids).size === 1) return ids[0];
      }
      return null;
    }
    const next: Issues = {};
    if (error.response.code === 'CURRENCY_NOT_FOUND')
      next.currency_confirmation = 'Bitte die Währung der Ausführung prüfen.';
    for (const detail of error.response.details) {
      if (typeof detail?.field !== 'string') continue;
      const field = detail.field.replace(/^body\./, '').split('.')[0] as Field;
      if (Object.hasOwn(fieldLabels, field))
        next[field] = `${fieldLabels[field]} laut Beleg prüfen.`;
    }
    setIssues(next);
    return null;
  }
  function field(name: Field) {
    const message = issues?.[name];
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
  const first = issues && Object.keys(issues)[0];
  const feedback = issues
    ? { kind: 'error' as const, focusError: first ? id + first : (true as const) }
    : {};
  return { validate, report, field, feedback, clear, onInput };
}

export type CaptureValidation = ReturnType<typeof useCaptureValidation>;
