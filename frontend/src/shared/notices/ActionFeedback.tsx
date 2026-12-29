import { useEffect, useRef } from 'react';

/** A result of an explicit user action, not a passive monitoring/data-state notice. */
export function ActionFeedback({
  message,
  kind = 'notice',
  focusError,
}: {
  message: string;
  kind?: 'error' | 'notice' | 'success';
  /** Explicit failed submissions only. A field error ID targets its associated input. */
  focusError?: true | string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    if (kind === 'error' && focusError) {
      const field =
        typeof focusError === 'string'
          ? document.querySelector<HTMLElement>(`[aria-describedby~="${focusError}"]`)
          : null;
      if (field && !field.matches(':disabled')) {
        const details = field.closest('details');
        if (details) details.open = true;
        field.focus();
        if (document.activeElement === field) return;
      }
      element.focus({ preventScroll: true });
    }
    const rect = element.getBoundingClientRect();
    // Do not steal focus or move a user's viewport when the result is already visible.
    if (rect.top < 12 || rect.bottom > window.innerHeight - 12) {
      element.scrollIntoView?.({ block: 'center', inline: 'nearest', behavior: 'auto' });
    }
  }, [message, kind, focusError]);

  const presentation = {
    error: { title: 'Bitte prüfen', style: 'border-rose-400 bg-rose-950 text-rose-100' },
    notice: { title: 'Rückmeldung', style: 'border-amber-400 bg-amber-950 text-amber-100' },
    success: { title: 'Bestätigt', style: 'border-emerald-500 bg-emerald-950 text-emerald-100' },
  }[kind];

  return (
    <div
      ref={ref}
      tabIndex={focusError ? -1 : undefined}
      role={kind === 'error' ? 'alert' : 'status'}
      className={`action-feedback mx-auto my-3 w-full max-w-3xl space-y-1 rounded-lg border-2 border-l-8 p-4 text-sm shadow-lg [overflow-wrap:anywhere] ${presentation.style}`}
    >
      <p className="font-bold">{presentation.title}</p>
      <p className="whitespace-pre-line">{message}</p>
    </div>
  );
}
