/** Optional presentation contract shared by the existing product and EOD charts. */
export interface PriceChartWindow {
  startDate: string;
  fullExitDate: string;
  endDate: string;
  timeZone: string;
}

/** Levels are already qualified by their owning backend for this exact axis. */
export interface PriceChartLevel {
  id: string;
  label: string;
  value: string;
  effectiveFrom: string;
  effectiveUntil?: string | null;
}

export interface PriceChartBookingDay {
  event_id: string;
  chart_date: string | null;
  plottable: boolean;
  reason: string | null;
}

// These numbers are calendar-day plot coordinates, never execution timestamps.
export function priceChartDay(date: string): number {
  return Date.parse(`${date}T00:00:00Z`) / 86_400_000;
}

/** Day plots end a superseded level before the replacement day, including on exit. */
export function priceChartLevelEnd(level: PriceChartLevel, window: PriceChartWindow): number {
  const exit = priceChartDay(window.fullExitDate);
  return level.effectiveUntil ? Math.min(exit, priceChartDay(level.effectiveUntil) - 1) : exit;
}

/** Keep the exit label towards the centre of either shared plot on narrow screens. */
export function priceChartExitLabelPosition(
  window: PriceChartWindow,
): 'insideTopLeft' | 'insideTopRight' {
  const centre = (priceChartDay(window.startDate) + priceChartDay(window.endDate)) / 2;
  return priceChartDay(window.fullExitDate) > centre ? 'insideTopRight' : 'insideTopLeft';
}

export function priceChartDate(date: string): string {
  const [year, month, day] = date.split('-');
  return `${day}.${month}.${year}`;
}

export function priceChartAxisDay(day: number): string {
  return priceChartDate(new Date(day * 86_400_000).toISOString().slice(0, 10));
}

export function priceChartObservedDay(timestamp: string, timeZone: string): number {
  const date = new Date(timestamp);
  if (!Number.isFinite(date.getTime())) return Number.NaN;
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(date);
  const part = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((item) => item.type === type)?.value;
  return priceChartDay(`${part('year')}-${part('month')}-${part('day')}`);
}
