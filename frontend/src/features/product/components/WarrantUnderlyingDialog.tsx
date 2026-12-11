import { useEffect, useRef } from 'react';
import {
  UnderlyingCreateForm,
  type UnderlyingFormGuard,
  type UnderlyingSummaryResponse,
} from '../../market';

export function WarrantUnderlyingDialog({
  onCreated,
  onCancel,
  onGuardChange,
}: {
  onCreated: (item: UnderlyingSummaryResponse) => void;
  onCancel: () => void;
  onGuardChange: (guard: UnderlyingFormGuard) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (typeof element.showModal === 'function') element.showModal();
    else element.setAttribute('open', '');
    return () => {
      if (element.open && typeof element.close === 'function') element.close();
    };
  }, []);
  return (
    <dialog
      ref={dialog}
      aria-label="Aktie anlegen"
      aria-modal="true"
      onCancel={(event) => {
        event.preventDefault();
        onCancel();
      }}
      className="m-auto max-h-[90vh] w-[calc(100%-2rem)] max-w-3xl overflow-y-auto rounded-xl border border-slate-700 bg-slate-950 p-5 text-slate-100 backdrop:bg-slate-950/80"
    >
      <p className="mb-4 text-sm text-slate-400">Ihre Optionsscheindaten bleiben erhalten.</p>
      <UnderlyingCreateForm
        onCreated={onCreated}
        onCancel={onCancel}
        onGuardChange={onGuardChange}
      />
    </dialog>
  );
}
