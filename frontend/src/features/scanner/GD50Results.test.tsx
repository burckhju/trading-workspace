import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { GD50Results } from './GD50Results';

import { detail } from '../../test/gd50Fixtures';
describe('GD50 results', () => {
  it('distinguishes partial coverage and renders interactive actual chart', () => {
    render(<GD50Results detail={detail} />);
    expect(screen.getByText('Auswahl teilweise / Datenlücken')).toBeVisible();
    expect(screen.getByText('Synthetische Beispieldaten', { exact: false })).toBeVisible();
    expect(
      screen.getByRole('img', { name: /Tages-Schlusskurs und GD50 für DEMO/ }),
    ).toBeInTheDocument();
    fireEvent.change(screen.getByRole('slider', { name: 'Handelstag im Kursverlauf' }), {
      target: { value: '0' },
    });
    expect(screen.getByText('28.12.2026 · Schluss 93 USD · GD50 99 USD')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: '20 T' }));
    expect(screen.getByRole('button', { name: '20 T' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByText(/Vollständige Prüfliste/));
    expect(screen.getByText('Kursbeleg fehlt.')).toBeVisible();
  });
  it('filters candidates without losing partial-data warning', () => {
    render(<GD50Results detail={detail} />);
    fireEvent.click(
      within(screen.getByRole('region', { name: 'Sektorentwicklung' })).getByRole('button', {
        name: /Informationstechnologie/,
      }),
    );
    expect(screen.getByText(/Keine belegten Signale im auswertbaren Teil/)).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Alle Kandidaten anzeigen' }));
    expect(screen.getByRole('img', { name: /Tages-Schlusskurs und GD50 für DEMO/ })).toBeVisible();
  });
});
