import type { WarrantTermsResponse } from '../../product/types/api';
import type { InvalidationPlanResponse } from '../types/api';

export interface EntryAxis {
  underlyingId: string;
  warrantId: string;
  currency: string;
  direction: string;
  stop: InvalidationPlanResponse;
}

export interface UnderlyingQuote {
  bid: string;
  ask: string;
  currency: string;
  underlyingId: string;
  observedAt: number;
  source: string;
}

type Distance = { reason: string } | { passed: boolean; percent: string; validThrough: number };

export function axisProblem(axis: EntryAxis): string | null {
  const binding = axis.stop.price_binding;
  if (
    !binding ||
    binding.basis !== 'UNDERLYING' ||
    !axis.underlyingId ||
    binding.instrument_id !== axis.underlyingId ||
    !axis.stop.stop_price
  )
    return 'Ein bestätigter Stop für diesen Basiswert fehlt.';
  if (!/^[A-Z]{3}$/.test(axis.currency) || binding.currency !== axis.currency)
    return 'Die Währung der Basiswertnotierung und des Stops ist nicht eindeutig gleich.';
  if (axis.direction !== 'LONG' || !axis.warrantId)
    return 'Die LONG-Richtung oder die Produktbindung fehlt.';
  return null;
}

// B07 uses the stock bid in #187 assess_entry. Compare exact decimal integers
// before formatting. No plan, fill, last trade, warrant quote or late-entry fallback.
export function entryDistance(
  axis: EntryAxis,
  quote: UnderlyingQuote | null,
  terms: WarrantTermsResponse[],
  now: number,
): Distance {
  const reason = axisProblem(axis);
  if (reason) return { reason };
  if (!quote || !quote.source.trim() || !quote.bid || !quote.ask)
    return { reason: 'Eine vollständige Basiswerttaxierung mit Quelle fehlt.' };
  if (quote.underlyingId !== axis.underlyingId || quote.currency !== axis.currency)
    return { reason: 'Basiswert oder Währung der Taxierung passt nicht zum Stop.' };
  if (
    !Number.isFinite(now) ||
    !Number.isFinite(quote.observedAt) ||
    now < quote.observedAt ||
    now - quote.observedAt > 3600000
  )
    return { reason: 'Die Kurszeit fehlt, liegt in der Zukunft oder ist älter als eine Stunde.' };
  if (
    terms.some(
      (t) =>
        !t ||
        !Number.isFinite(Date.parse(t.effective_from)) ||
        (t.effective_to !== null && !Number.isFinite(Date.parse(t.effective_to))) ||
        t.warrant_id !== axis.warrantId,
    )
  )
    return { reason: 'Die Zeit- oder Produktbindung der Bedingungen ist unklar.' };
  const active = terms.filter(
    (t) =>
      Date.parse(t.effective_from) <= now &&
      (t.effective_to === null || Date.parse(t.effective_to) > now),
  );
  if (
    active.length !== 1 ||
    active[0].warrant_id !== axis.warrantId ||
    active[0].option_direction !== 'CALL' ||
    Date.parse(active[0].effective_from) > quote.observedAt
  )
    return { reason: 'Keine eindeutige CALL-Bedingung für diesen Zeitraum.' };
  const maturity = active[0].maturity_date;
  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(maturity) ||
    !Number.isFinite(Date.parse(maturity)) ||
    new Date(Date.parse(maturity)).toISOString().slice(0, 10) !== maturity ||
    maturity <= new Date(now).toISOString().slice(0, 10)
  )
    return { reason: 'Die Laufzeit ist abgelaufen oder am Prüftag nicht eindeutig belegt.' };
  const prices = [quote.bid, quote.ask, axis.stop.stop_price ?? ''].map((p) =>
    p.trim().replace(',', '.'),
  );
  if (!prices.every((p) => /^\d+(?:\.\d+)?$/.test(p) && p.length <= 64))
    return { reason: 'Geld, Brief und Stop müssen eindeutige Dezimalpreise sein.' };
  const digits = Math.max(...prices.map((p) => p.split('.')[1]?.length ?? 0));
  const [bid, ask, stop] = prices.map((p) => {
    const [whole, fraction = ''] = p.split('.');
    return BigInt(whole + fraction.padEnd(digits, '0'));
  });
  if (bid <= 0n || ask < bid || stop <= 0n)
    return { reason: 'Geld, Brief oder Stop sind nicht plausibel.' };
  const numerator = (bid - stop) * 100n;
  const magnitude = numerator < 0n ? -numerator : numerator;
  const units = (magnitude * 10000n) / bid;
  const fraction = String(units % 10000n)
    .padStart(4, '0')
    .replace(/0{1,2}$/, '');
  const percent =
    (numerator < 0n ? '-' : '') +
    String(units / 10000n) +
    ',' +
    fraction +
    ((magnitude * 10000n) % bid ? '…' : '');
  return {
    passed: numerator >= 2n * bid,
    percent,
    validThrough: Math.min(
      quote.observedAt + 3600000,
      Date.parse(maturity) - 1,
      ...terms
        .flatMap((t) => [t.effective_from, t.effective_to])
        .map((t) => (t ? Date.parse(t) : NaN))
        .filter((t) => t > now)
        .map((t) => t - 1),
    ),
  };
}
