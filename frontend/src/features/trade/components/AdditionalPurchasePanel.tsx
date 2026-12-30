import { describeFormError } from '../../../shared/notices/formError';
import { useCaptureValidation } from '../services/useCaptureValidation';
import { ActionFeedback } from '../../../shared/notices/ActionFeedback';
import { useEffect, useRef, useState } from 'react';

import { captureRequest, executionTime, finishCapture, localToday } from '../services/capture';
import { tradeManagementApiClient } from '../services/client';
import {
  emptyExecutionCurrency,
  executionCurrencyDeclaration,
  type ExecutionCurrencyDraft,
} from '../services/executionCurrency';
import { ExecutionCurrencyPreview } from './ExecutionCurrencyPreview';
import { ExecutionDateInput } from './ExecutionDateInput';
import { useTradePendingChanges } from './TradePendingChanges';

interface Props {
  tradeId: string;
  onChanged: () => Promise<void>;
  isWriteBlocked?: () => boolean;
  reloadToken?: number;
}
interface Draft {
  quantity: string;
  price: string;
  date: string;
  time: string;
  currency: ExecutionCurrencyDraft;
}

export function AdditionalPurchasePanel(props: Props) {
  return <AdditionalPurchaseContext key={props.tradeId} {...props} />;
}

function AdditionalPurchaseContext({ tradeId, onChanged, isWriteBlocked, reloadToken }: Props) {
  const [draft, setDraft] = useState<Draft>(() => ({
    quantity: '',
    price: '',
    date: localToday(),
    time: '',
    currency: emptyExecutionCurrency(),
  }));
  const draftRef = useRef(draft);
  const initialDate = useRef(draft.date);
  const { quantity, price, date, time, currency } = draft;
  const validation = useCaptureValidation(() => setMessage(null));
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const active = useRef(true);
  const [message, setMessage] = useState<string | null>(null);
  const { notify, isBusy } = useTradePendingChanges('additional-purchase', {
    isBusy: () => lock.current,
    isDirty: () => {
      const value = draftRef.current;
      return Boolean(
        value.quantity ||
          value.price ||
          value.date !== initialDate.current ||
          value.time ||
          value.currency.code ||
          value.currency.note,
      );
    },
    onDiscard: () => resetDraft(),
  });

  useEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
    };
  }, []);

  function changeDraft(value: Partial<Draft>) {
    if (lock.current) return;
    draftRef.current = { ...draftRef.current, ...value };
    setDraft(draftRef.current);
    notify();
  }
  function resetDraft() {
    draftRef.current = {
      quantity: '',
      price: '',
      date: initialDate.current,
      time: '',
      currency: emptyExecutionCurrency(),
    };
    setDraft(draftRef.current);
  }

  async function submit() {
    if (lock.current || isBusy() || isWriteBlocked?.()) return;
    const submitted = draftRef.current;
    const problem = validation.validate(submitted);
    if (problem) {
      setMessage(problem);
      return;
    }
    lock.current = true;
    notify();
    setBusy(true);
    setMessage(null);
    const scope = `additional:${tradeId}`;
    let saved = false;
    try {
      const payload = {
        quantity: Number(submitted.quantity),
        price_per_unit: submitted.price.trim().replace(',', '.'),
        ...executionTime(submitted.date, submitted.time),
        ...executionCurrencyDeclaration(submitted.currency),
      };
      await tradeManagementApiClient.purchaseAdditional(tradeId, {
        ...payload,
        request_id: captureRequest(scope, payload),
      });
      if (!active.current) return;
      finishCapture(scope);
      saved = true;
      initialDate.current = submitted.date;
      resetDraft();
      await onChanged();
      if (active.current) setMessage('Nachkauf beim bestehenden Trade erfasst.');
    } catch (error) {
      if (active.current) {
        if (!saved) validation.report(error);
        const detail = error instanceof Error ? describeFormError(error) : 'Nachkauf bitte prüfen.';
        setMessage(
          saved
            ? `Nachkauf gespeichert, Ansicht noch nicht aktualisiert. Bitte neu laden. ${detail}`
            : detail,
        );
      }
    } finally {
      lock.current = false;
      if (active.current) {
        setBusy(false);
        notify();
      }
    }
  }
  return (
    <form
      noValidate
      onInput={validation.onInput}
      aria-label="Nachkauf erfassen"
      onSubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
      className="rounded-xl border border-slate-800 p-5"
    >
      <h2 className="text-lg font-semibold">Nachkauf erfassen</h2>
      <p className="mt-2 text-sm text-slate-400">
        Ein tatsächlicher weiterer Kauf wird diesem offenen Trade zugeordnet. Kein zweiter Trade und
        keine Broker-Order.
      </p>
      <fieldset disabled={busy} className="mt-4 grid min-w-0 gap-3 sm:grid-cols-3">
        <label>
          Nachkaufmenge
          <input
            aria-label="Nachkaufmenge"
            {...validation.field('quantity').input}
            required
            type="number"
            min="1"
            step="1"
            value={quantity}
            onChange={(e) => changeDraft({ quantity: e.target.value })}
            className="block w-full rounded border bg-slate-950 p-2"
          />
          {validation.field('quantity').message}
        </label>
        <label>
          Nachkaufpreis
          <input
            aria-label="Nachkaufpreis"
            {...validation.field('price_per_unit').input}
            required
            type="number"
            min="0"
            step="any"
            value={price}
            onChange={(e) => changeDraft({ price: e.target.value })}
            className="block w-full rounded border bg-slate-950 p-2"
          />
          {validation.field('price_per_unit').message}
        </label>
        <ExecutionDateInput
          validation={validation}
          label="Nachkaufdatum"
          date={date}
          time={time}
          onDate={(value) => changeDraft({ date: value })}
          onTime={(value) => changeDraft({ time: value })}
        />
      </fieldset>
      <ExecutionCurrencyPreview
        validation={validation}
        reloadToken={reloadToken}
        context={{ tradeId, side: 'BUY' }}
        date={date}
        time={time}
        value={currency}
        onChange={(value) => changeDraft({ currency: value })}
        disabled={busy}
      />
      <button disabled={busy || isBusy() || isWriteBlocked?.()} className="mt-3 rounded border p-2">
        Nachkauf speichern
      </button>
      {message && <ActionFeedback message={message} {...validation.feedback} />}
    </form>
  );
}
