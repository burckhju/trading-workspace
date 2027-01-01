import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SectorComparison } from './SectorComparison';
import type { SectorComparisonPeriod, SectorComparisonSeries } from './types';

const row = (
  sector: string | null,
  symbol: string,
  value: string | null,
  relative: string | null,
): SectorComparisonSeries => ({
  sector,
  symbol,
  source: 'Test',
  valid_sessions: value === null ? 2 : 3,
  return_pct: value,
  relative_pp: relative,
  points: ['0', value === null ? null : '1', value],
});
const periods: SectorComparisonPeriod[] = [
  {
    sessions: 5,
    dates: ['2026-12-28', '2026-12-29', '2026-12-30'],
    series: [
      row('35', 'XLV', '-3', '-5'),
      row('45', 'XLK', '4', '2'),
      row('10', 'XLE', null, null),
      row(null, 'SPY', '2', null),
    ],
  },
  {
    sessions: 20,
    dates: ['2026-12-01', '2026-12-02', '2026-12-30'],
    series: [
      row('35', 'XLV', '6', '5'),
      row('45', 'XLK', '-2', '-3'),
      row('10', 'XLE', null, null),
      row(null, 'SPY', '1', null),
    ],
  },
];
describe('Sektorvergleich', () => {
  it('updates ranks, summary and benchmark with period; keeps gaps out of ranking', () => {
    render(<SectorComparison periods={periods} />);
    expect(screen.getByText('Gesundheit +6 %')).toBeVisible();
    expect(screen.getByText('Informationstechnologie -2 %')).toBeVisible();
    expect(screen.getByText(/Ohne Rang bei Datenlücken: XLE/)).toBeVisible();
    expect(screen.getByText('1/2 stärker als SPY')).toBeVisible();
    const table = screen.getByRole('table', { name: 'Sektorrangliste im gewählten Zeitraum' });
    expect(within(table).getAllByRole('row')[1]).toHaveTextContent('XLV');
    fireEvent.click(screen.getByRole('button', { name: '5 Handelstage' }));
    expect(screen.getByText('Informationstechnologie +4 %')).toBeVisible();
    expect(screen.getByText('Gesundheit -3 %')).toBeVisible();
    expect(within(table).getAllByRole('row')[1]).toHaveTextContent('XLK');
    expect(screen.getByRole('button', { name: '120 Handelstage' })).toBeDisabled();
  });
  it('toggles a colored line without changing the rank and resets all', () => {
    render(<SectorComparison periods={periods} />);
    const toggle = screen.getByRole('button', { name: /Gesundheit XLV/ });
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText('Gesundheit +6 %')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Alle Kurven' }));
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
  });
});
