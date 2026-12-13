import { useState, type ComponentProps } from 'react';
import { DISCARD_PRODUCT_DRAFT, type ProductFormGuard } from '../hooks/useProductNavigationGuard';
import type { ConfirmedWarrant } from '../types/onboarding';
import { WarrantCreateForm } from './WarrantCreateForm';
import { WarrantProposalForm } from './WarrantProposalForm';

/** The existing manual editor remains an explicit alternative to exact-ISIN preparation. */
export function WarrantCreateEntry({
  onProposalConfirmed,
  ...props
}: ComponentProps<typeof WarrantCreateForm> & {
  onProposalConfirmed?: (product: ConfirmedWarrant) => void;
}) {
  const [manual, setManual] = useState(false);
  const [guard, setGuard] = useState<ProductFormGuard>({ dirty: false, busy: false });
  const [completed, setCompleted] = useState(false);

  if (manual) return <WarrantCreateForm {...props} />;
  return (
    <div className="min-w-0 space-y-3">
      <WarrantProposalForm
        expectedUnderlyingId={props.selectionContext?.underlying.id}
        onCancel={props.onCancel}
        onConfirmed={(product) => {
          setCompleted(true);
          onProposalConfirmed?.(product);
        }}
        onGuardChange={(next) => {
          setGuard(next);
          props.onGuardChange(next);
        }}
      />
      {!completed && (
        <button
          type="button"
          disabled={guard.busy}
          onClick={() => {
            if (guard.dirty && !window.confirm(DISCARD_PRODUCT_DRAFT)) return;
            props.onGuardChange({ dirty: false, busy: false });
            setManual(true);
          }}
          className="rounded px-3 py-2 text-sm text-slate-400 underline disabled:opacity-50"
        >
          Stammdaten manuell eingeben
        </button>
      )}
    </div>
  );
}
