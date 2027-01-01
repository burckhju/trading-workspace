import type { SectorComparison, SectorComparisonPeriod } from '../features/scanner/types';

const items = [
  ['10', 'XLE', -1.5],
  ['15', 'XLB', -4.5],
  ['20', 'XLI', 0.3],
  ['25', 'XLY', -2.7],
  ['30', 'XLP', -1.9],
  ['35', 'XLV', 4.1],
  ['40', 'XLF', -0.8],
  ['45', 'XLK', 2.8],
  ['50', 'XLC', 6.4],
  ['55', 'XLU', 1.8],
  ['60', 'XLRE', 3.2],
  [null, 'SPY', 0.9],
] as const;

export const syntheticSectorComparison: SectorComparison = {
  version: 'sector-comparison-1.0.0',
  periods: [5, 20, 60, 120].map((sessions): SectorComparisonPeriod => {
    const dates: string[] = [];
    const day = new Date('2026-12-30T00:00:00Z');
    while (dates.length <= sessions) {
      if (day.getUTCDay() !== 0 && day.getUTCDay() !== 6)
        dates.unshift(day.toISOString().slice(0, 10));
      day.setUTCDate(day.getUTCDate() - 1);
    }
    const scale = sessions / 20;
    return {
      sessions,
      dates,
      series: items.map(([sector, symbol, ret], idx) => {
        const deviation = ((idx % 3) - 1) * 0.5;
        const change = ret * scale;
        return {
          sector,
          symbol,
          source: 'Synthetische Beispieldaten',
          valid_sessions: dates.length,
          return_pct: String(change),
          relative_pp: sector === null ? null : String(change - 0.9 * scale),
          points: dates.map((_, i) =>
            String(
              i === 0
                ? 0
                : i === sessions
                  ? change
                  : (change * i) / sessions +
                    Math.sin(i * 0.65 + idx) * deviation +
                    Math.sin(i * 0.2) * (idx % 4) * 0.3,
            ),
          ),
        };
      }),
    };
  }),
};
