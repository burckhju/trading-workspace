import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { expect, it, vi } from 'vitest';
import { scannerClient } from './client';
import { GD50Page } from './GD50Page';

vi.mock('./client', () => ({
  scannerClient: {
    datasets: vi.fn(() => Promise.resolve([])),
    runs: vi.fn(() => Promise.resolve([])),
    collection: vi.fn(() => Promise.resolve({ state: 'IDLE' })),
    telegramPreview: vi.fn(() =>
      Promise.resolve({
        enabled: false,
        preview: 'Kein belegter Scannerlauf für diesen Handelstag.',
        last: null,
      }),
    ),
    collect: vi.fn(),
    start: vi.fn(),
    import: vi.fn(),
  },
  scannerError: (_: unknown, fallback: string) => fallback,
}));

it('opens the read-only Telegram preview without running the scanner or sending', async () => {
  render(
    <MemoryRouter>
      <GD50Page />
    </MemoryRouter>,
  );
  expect(scannerClient.telegramPreview).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Telegram-Vorschau und Versandstatus' }));
  await waitFor(() => expect(scannerClient.telegramPreview).toHaveBeenCalledTimes(1));
  expect(await screen.findByText('Kein belegter Scannerlauf für diesen Handelstag.')).toBeVisible();
  expect(screen.getByText(/Aktienbericht nicht aktiviert/)).toBeVisible();
  expect(scannerClient.collect).not.toHaveBeenCalled();
  expect(scannerClient.start).not.toHaveBeenCalled();
  expect(scannerClient.import).not.toHaveBeenCalled();
});
