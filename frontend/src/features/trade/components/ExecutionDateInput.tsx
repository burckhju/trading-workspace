import type { CaptureValidation } from '../services/useCaptureValidation';
import { localToday } from '../services/capture';

export function ExecutionDateInput({
  validation,
  label,
  date,
  time,
  onDate,
  onTime,
}: {
  validation?: CaptureValidation;
  label: string;
  date: string;
  time: string;
  onDate: (value: string) => void;
  onTime: (value: string) => void;
}) {
  return (
    <div className="space-y-2">
      <label className="block text-sm">
        {label}
        <input
          aria-label={label}
          {...validation?.field('executed_on').input}
          type="date"
          required
          max={localToday()}
          value={date}
          onChange={(event) => onDate(event.target.value)}
          className="mt-1 block w-full rounded border border-slate-700 bg-slate-950 p-2"
        />
      </label>
      {validation?.field('executed_on').message}
      <details>
        <summary className="cursor-pointer text-sm text-sky-200">
          {label} · Uhrzeit {time || '(optional)'}
        </summary>
        <label className="block text-sm">
          Uhrzeit, falls bekannt
          <input
            aria-label={`${label} Uhrzeit`}
            {...validation?.field('executed_at').input}
            type="time"
            value={time}
            onChange={(event) => onTime(event.target.value)}
            className="mt-1 block w-full rounded border border-slate-700 bg-slate-950 p-2"
          />
        </label>
        <p className="text-xs text-slate-400">
          Tatsächliche Ausführung, nicht Erfassung. Ohne Uhrzeit wird nur das Datum gespeichert.
          Zeitzone: {Intl.DateTimeFormat().resolvedOptions().timeZone}.
        </p>
      </details>
      {validation?.field('executed_at').message}
    </div>
  );
}
