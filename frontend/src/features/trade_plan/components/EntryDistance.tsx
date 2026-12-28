import { useEffect, useState } from 'react';
import { warrantApiClient } from '../../product/services/client';
import type { WarrantTermsResponse } from '../../product/types/api';
import { executionTime } from '../../trade/services/capture';
import { axisProblem, entryDistance, type EntryAxis } from '../services/entryDistance';

export function EntryDistance({ axis, listing }: { axis: EntryAxis; listing: string }) {
  const [open, setOpen] = useState(false);
  const [terms, setTerms] = useState<WarrantTermsResponse[] | null>(null);
  const [values, setValues] = useState({ bid: '', ask: '', source: '', at: '', confirmed: false });
  const [now, setNow] = useState(Date.now);
  const problem = axisProblem(axis);
  useEffect(() => {
    if (!open || problem) return;
    const controller = new AbortController();
    setTerms(null);
    void warrantApiClient
      .terms(axis.warrantId, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setTerms(Array.isArray(result) ? result : []);
          setNow(Date.now());
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setTerms([]);
      });
    return () => controller.abort();
  }, [open, axis.warrantId, problem]);

  function evaluate() {
    if (!values.confirmed)
      return { reason: 'Die Originaltaxierung des Basiswerts ist noch nicht bestätigt.' };
    const [day, clock] = values.at.split('T');
    try {
      const result = executionTime(day, clock?.slice(0, 5));
      if (!result.executed_at) throw new Error();
      const observedAt = Date.parse(result.executed_at) + Number(clock.slice(6) || 0) * 1000;
      return entryDistance(
        axis,
        { ...values, observedAt, currency: axis.currency, underlyingId: axis.underlyingId },
        terms ?? [],
        now,
      );
    } catch {
      return { reason: 'Bitte eine eindeutige, bereits erreichte Ortszeit angeben.' };
    }
  }
  const result = evaluate();
  const through = 'validThrough' in result ? result.validThrough : undefined;
  useEffect(() => {
    if (through === undefined) return;
    const refresh = () => setNow(Date.now());
    const timer = setTimeout(refresh, Math.max(0, through - Date.now() + 1));
    window.addEventListener('focus', refresh);
    return () => {
      clearTimeout(timer);
      window.removeEventListener('focus', refresh);
    };
  }, [through]);
  return (
    <details
      className="rounded-lg border border-slate-700 p-4 text-sm"
      onToggle={(e) => {
        setOpen(e.currentTarget.open);
        setNow(Date.now());
      }}
    >
      <summary className="cursor-pointer font-semibold">
        B07 · Abstand zum Stop beim Neueinstieg
      </summary>
      {problem ? (
        <p className="mt-2">Nicht beurteilbar. {problem}</p>
      ) : (
        open && (
          <div className="mt-3 space-y-3">
            <p>
              Basiswert {listing} · Stop {axis.stop.stop_price} {axis.currency}. Maßgeblich ist der
              Abstand vom Geldkurs zum Stop, geteilt durch den Geldkurs. Genau 2 % genügen für diese
              Einzelprüfung.
            </p>
            <p>
              Übernimm beide Seiten derselben Taxierung und die angezeigte Zeit. Die Angaben bleiben
              nur in dieser Ansicht.
            </p>
            <div className="grid gap-3 sm:grid-cols-2">
              {(['bid', 'ask', 'source', 'at'] as const).map((key) => (
                <label key={key}>
                  {
                    {
                      bid: 'Geld',
                      ask: 'Brief',
                      source: 'Kursquelle',
                      at: 'Kurszeit (Ortszeit dieses Geräts)',
                    }[key]
                  }
                  <input
                    className="mt-1 block w-full rounded border border-slate-600 bg-slate-950 p-2"
                    type={key === 'at' ? 'datetime-local' : 'text'}
                    step={key === 'at' ? 1 : undefined}
                    inputMode={key === 'bid' || key === 'ask' ? 'decimal' : undefined}
                    value={values[key]}
                    onChange={(e) => {
                      setValues({ ...values, [key]: e.target.value, confirmed: false });
                      setNow(Date.now());
                    }}
                  />
                </label>
              ))}
            </div>
            <label className="block">
              <input
                type="checkbox"
                checked={values.confirmed}
                onChange={(e) => {
                  setValues({ ...values, confirmed: e.target.checked });
                  setNow(Date.now());
                }}
              />{' '}
              Beide Kurse gehören zu {listing} in {axis.currency} auf derselben Preisachse wie der
              Stop.
            </label>
            <p role="status">
              {terms === null
                ? 'Produktbedingungen werden geprüft.'
                : 'reason' in result
                  ? 'Nicht beurteilbar. ' + result.reason
                  : result.percent +
                    ' % · ' +
                    (result.passed
                      ? 'B07 bestanden. Keine allgemeine Einstiegsfreigabe.'
                      : 'Unter 2 %. Nach B07 keinen Neueinstieg vorsehen.')}
            </p>
          </div>
        )
      )}
    </details>
  );
}
