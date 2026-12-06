import type { DecimalValue, StockStatus, Trend } from './types';

export const control =
  'min-w-0 w-full max-w-full rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-sm';
export const action =
  'rounded-lg border border-sky-700 px-3 py-2 text-sm text-sky-200 hover:bg-sky-950 disabled:opacity-40';
export const panel = 'space-y-4 rounded-xl border border-slate-700 p-4 sm:p-5';
export const stockStatuses: Record<StockStatus, string> = {
  PLANNING_SCENARIO: 'Planungsszenario',
  WATCH: 'Beobachten',
  EXCLUDED: 'Ausgeschlossen',
  NOT_EVALUABLE: 'Nicht auswertbar',
};
const trends: Record<Trend, string> = {
  POSITIVE: 'Positiv',
  NEGATIVE: 'Negativ',
  NEUTRAL: 'Neutral',
  NOT_EVALUABLE: 'Nicht auswertbar',
};
export function trend(value: Trend | null) {
  return value ? trends[value] : '—';
}

const numberFormat = new Intl.NumberFormat('de-DE', { maximumFractionDigits: 2 });
const amountFormat = new Intl.NumberFormat('de-DE', {
  notation: 'compact',
  maximumFractionDigits: 2,
  signDisplay: 'exceptZero',
});
export function number(value: DecimalValue, unit = '') {
  if (value == null) return '—';
  return numberFormat.format(Number(value)) + (unit ? ' ' + unit : '');
}
export function flow(value: DecimalValue) {
  return value == null ? '—' : amountFormat.format(Number(value));
}
export function date(value: string) {
  const [year, month, day] = value.slice(0, 10).split('-');
  return [day, month, year].join('.');
}
export function timestamp(value: string) {
  return new Date(value).toLocaleString('de-DE', { dateStyle: 'medium', timeStyle: 'short' });
}
export function kind(value: 'SYNTHETIC' | 'MARKET') {
  return value === 'SYNTHETIC' ? 'Synthetische Beispieldaten' : 'Marktdaten';
}

const sectors: Record<string, string> = {
  '10': 'Energie',
  '15': 'Grundstoffe',
  '20': 'Industrie',
  '25': 'Zyklischer Konsum',
  '30': 'Basiskonsum',
  '35': 'Gesundheit',
  '40': 'Finanzen',
  '45': 'Informationstechnologie',
  '50': 'Kommunikationsdienste',
  '55': 'Versorger',
  '60': 'Immobilien',
};
export function sectorName(code: string) {
  return sectors[code] ?? code;
}
