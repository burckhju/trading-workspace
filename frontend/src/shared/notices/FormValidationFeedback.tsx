import { useEffect, useRef, useState } from 'react';

type Field = HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement;
type ValidationIssue = { field: Field; label: string; message: string };

function isField(element: unknown): element is Field {
  return (
    element instanceof HTMLInputElement ||
    element instanceof HTMLSelectElement ||
    element instanceof HTMLTextAreaElement
  );
}

function labelFor(field: Field): string {
  const direct = field.getAttribute('aria-label');
  if (direct) return direct;
  const labelledBy = field.getAttribute('aria-labelledby');
  if (labelledBy) {
    const text = labelledBy
      .split(/\s+/u)
      .map((id) => document.getElementById(id)?.textContent ?? '')
      .join(' ')
      .trim();
    if (text) return text;
  }
  const label = field.labels?.[0]?.cloneNode(true);
  if (label instanceof HTMLElement) {
    label
      .querySelectorAll('input, select, textarea, button')
      .forEach((control) => control.remove());
    const text = label.textContent?.trim().replace(/\s+/gu, ' ');
    if (text) return text;
  }
  return field.name || 'Eingabefeld';
}

function issuesFor(form: HTMLFormElement): ValidationIssue[] {
  return Array.from(form.elements)
    .filter(isField)
    .filter((field) => field.willValidate && !field.validity.valid)
    .map((field) => {
      const label = labelFor(field);
      const validity = field.validity;
      const message = validity.customError
        ? field.validationMessage
        : validity.valueMissing
          ? 'Bitte ausfüllen oder auswählen.'
          : validity.patternMismatch
            ? 'Bitte das vorgegebene Format verwenden.'
            : validity.rangeUnderflow
              ? `Der Wert muss mindestens ${field.getAttribute('min')} betragen.`
              : validity.rangeOverflow
                ? `Der Wert darf höchstens ${field.getAttribute('max')} betragen.`
                : validity.stepMismatch
                  ? 'Bitte eine zulässige Schrittgröße eingeben.'
                  : 'Bitte den eingegebenen Wert prüfen.';
      return { field, label, message };
    });
}

/** Native constraint validation still owns submission and first-field focus. */
export function FormValidationFeedback() {
  const [issues, setIssues] = useState<ValidationIssue[]>([]);
  const formRef = useRef<HTMLFormElement | null>(null);

  useEffect(() => {
    const refresh = () => {
      if (!formRef.current || !formRef.current.isConnected) {
        formRef.current = null;
        setIssues([]);
        return;
      }
      const next = issuesFor(formRef.current);
      setIssues(next);
      if (!next.length) formRef.current = null;
    };
    const invalid = (event: Event) => {
      if (!isField(event.target) || !event.target.form) return;
      formRef.current = event.target.form;
      refresh();
    };
    const edit = (event: Event) => {
      if (isField(event.target) && event.target.form === formRef.current) refresh();
    };
    const submit = (event: Event) => {
      if (event.target === formRef.current) {
        formRef.current = null;
        setIssues([]);
      }
    };
    document.addEventListener('invalid', invalid, true);
    document.addEventListener('input', edit);
    document.addEventListener('change', edit);
    document.addEventListener('submit', submit, true);
    // A canceled/removed form must not leave a stale message over a different screen.
    const observer = new MutationObserver((records) => {
      const form = formRef.current;
      if (form && (!form.isConnected || records.some((record) => form.contains(record.target))))
        refresh();
    });
    observer.observe(document.body, { childList: true, subtree: true });
    return () => {
      document.removeEventListener('invalid', invalid, true);
      document.removeEventListener('input', edit);
      document.removeEventListener('change', edit);
      document.removeEventListener('submit', submit, true);
      observer.disconnect();
    };
  }, []);

  if (!issues.length) return null;
  return (
    <section
      aria-label="Eingabeprüfung"
      className="fixed left-1/2 top-4 z-[60] max-h-[45dvh] w-[calc(100%_-_2rem)] max-w-xl -translate-x-1/2 overflow-auto rounded-xl border-2 border-l-8 border-rose-400 bg-rose-950 p-4 text-rose-100 shadow-2xl"
    >
      <div role="alert" className="validation-feedback space-y-2">
        <p className="font-bold">Eingabe unvollständig oder ungültig</p>
        <p className="text-sm">Bitte korrigieren. Es wurde nichts gespeichert.</p>
        <ul className="list-disc space-y-1 pl-5 text-sm">
          {issues.slice(0, 5).map(({ label, message }, index) => (
            <li key={index}>
              <strong>{label}:</strong> {message}
            </li>
          ))}
        </ul>
        {issues.length > 5 && (
          <p className="text-sm">Weitere betroffene Felder: {issues.length - 5}</p>
        )}
      </div>
      <div className="mt-3 flex flex-wrap gap-3">
        <button
          type="button"
          className="rounded border border-rose-300 px-3 py-1.5 text-sm"
          onClick={() => {
            const field = issues[0]?.field;
            if (field?.isConnected) {
              field.focus({ preventScroll: true });
              field.scrollIntoView?.({ block: 'center', inline: 'nearest' });
            }
          }}
        >
          Zum ersten Feld
        </button>
        <button
          type="button"
          className="rounded border border-rose-300 px-3 py-1.5 text-sm"
          onClick={() => {
            formRef.current = null;
            setIssues([]);
          }}
        >
          Hinweis schließen
        </button>
      </div>
    </section>
  );
}
