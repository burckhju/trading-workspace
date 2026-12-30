import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import { requestJson } from '../../market/services/http';
import { LeewayClosePanel } from './LeewayClosePanel';

vi.mock('../../market/services/http', () => ({ requestJson: vi.fn() }));
const request = vi.mocked(requestJson);

describe('Leeway close reference diagnostics', () => {
  it('only reads passive status on request and shows the unconfirmed free-access gate', async () => {
    request.mockResolvedValue({ configured: false, references: [] });
    render(<LeewayClosePanel />);
    expect(request).not.toHaveBeenCalled();
    fireEvent.click(screen.getByText('Leeway · Tagesreferenz nach gettex-Handelsschluss'));
    fireEvent.click(screen.getByRole('button', { name: 'Leeway-Status laden' }));
    expect(await screen.findByText(/Kostenloser Derivatezugang/)).toBeInTheDocument();
    expect(request).toHaveBeenCalledTimes(1);
    expect(request.mock.calls[0][0]).toContain('/api/v1/market-data/leeway/close-status');
  });

  it('labels current-session last-price reference without claiming a quote or official close', async () => {
    request.mockReset();
    request.mockResolvedValue({
      configured: true,
      trading_date: '2026-12-30',
      session_close: '2026-12-30T13:00:00Z',
      requested: 2,
      attempted: 2,
      limit: 40,
      observed: 1,
      status: 'PARTIAL',
      references: [
        {
          isin: 'DE000ZZZZZZ5',
          mic: 'MUND',
          price: '0.51',
          currency: 'EUR',
          observed_at: '2026-12-30T12:55:00Z',
          retrieved_at: '2026-12-30T13:20:00Z',
          trading_date: '2026-12-30',
          delayed: true,
          stale: null,
          price_kind: 'LAST_PROVIDER_PRICE_REFERENCE_ONLY',
        },
      ],
    });
    render(<LeewayClosePanel />);
    fireEvent.click(screen.getByText('Leeway · Tagesreferenz nach gettex-Handelsschluss'));
    fireEvent.click(screen.getByRole('button', { name: 'Leeway-Status laden' }));
    expect(await screen.findByText(/Nicht alle Referenzen verfügbar/)).toBeInTheDocument();
    expect(
      screen.getByText(/Kein offizieller Schlusskurs, Geldkurs oder Regelvergleich/),
    ).toBeInTheDocument();
    expect(screen.getByText(/1 von 2 Referenzen/)).toBeInTheDocument();
    fireEvent.click(screen.getByText('Gespeicherte Einzelreferenzen'));
    expect(screen.getByText(/DE000ZZZZZZ5 · 0.51 EUR · MUND/)).toHaveTextContent(
      'Letzter Anbieterpreis',
    );
    expect(screen.getByText(/Feed-Aktualität unbekannt/)).toBeInTheDocument();
  });
});
