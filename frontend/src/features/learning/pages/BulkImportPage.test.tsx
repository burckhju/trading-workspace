import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createMemoryRouter, Link, MemoryRouter, RouterProvider } from 'react-router-dom';

import { marketApiClient } from '../../market/services/client';
import { warrantApiClient } from '../../product/services/client';
import { warrantOnboardingClient } from '../../product/services/onboarding';
import { onboardingPreview } from '../../product/test/onboardingFixture';
import { bulkImportClient } from '../services/bulkImportClient';
import { BulkImportPage } from './BulkImportPage';

vi.mock('../../market/services/client', () => ({
  marketApiClient: { searchUnderlyings: vi.fn() },
}));
vi.mock('../../product/services/client', () => ({
  warrantApiClient: { list: vi.fn() },
}));
vi.mock('../../product/services/onboarding', () => ({
  warrantOnboardingClient: { prepare: vi.fn(), review: vi.fn(), confirm: vi.fn(), get: vi.fn() },
}));
vi.mock('../services/bulkImportClient', () => ({
  bulkImportClient: {
    upload: vi.fn(),
    getJob: vi.fn(),
    reviewRows: vi.fn(),
    resolve: vi.fn(),
    discard: vi.fn(),
    confirm: vi.fn(),
  },
}));

const marketClient = vi.mocked(marketApiClient);
const warrantClient = vi.mocked(warrantApiClient);
const importClient = vi.mocked(bulkImportClient);
const onboardingClient = vi.mocked(warrantOnboardingClient);

const parsedJob = {
  job_id: 'job-1',
  status: 'READY',
  files_total: 1,
  files_by_status: { PARSED: 1 },
  files: [
    {
      id: 'file-1',
      filename: '122-2026.pdf',
      status: 'PARSED',
      duplicate_of_file_id: null,
      failure_code: null,
      failure_detail: null,
    },
  ],
};

const reviewRow = {
  id: 'row-1',
  batch_id: 'batch-1',
  validation_status: 'UNRESOLVED',
  disposition: 'PENDING',
  underlying_id: null,
  product_id: null,
  payload: {
    recommendation_title: 'KI-Boom trifft Pipeline-Gigant!',
    underlying_name: 'Kinder Morgan',
    underlying_wkn: 'A1H6GK',
    derivative_wkn: 'JE85E1',
    issue_number: 122,
    issue_date: '2026-07-10',
  },
};

describe('BulkImportPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    marketClient.searchUnderlyings.mockResolvedValue({
      items: [{ id: 'u1', name: 'Kinder Morgan', wkn: 'A1H6GK' }],
    } as never);
    warrantClient.list.mockResolvedValue([
      {
        id: 'w1',
        underlying_id: 'u1',
        display_name: 'Kinder Morgan Call',
        wkn: 'JE85E1',
        lifecycle_status: 'ACTIVE',
      },
    ] as never);
    importClient.upload.mockResolvedValue(parsedJob);
    importClient.reviewRows.mockResolvedValue([]);
    importClient.getJob.mockResolvedValue(parsedJob);
    importClient.confirm.mockResolvedValue({
      job_id: 'job-1',
      status: 'COMPLETED',
      accepted_observation_version_ids: ['version-1'],
    });
    onboardingClient.prepare.mockResolvedValue(onboardingPreview({ import_row_id: 'row-1' }));
    onboardingClient.confirm.mockResolvedValue({
      outcome: 'CONFIRMED',
      product_id: 'confirmed-product',
      underlying_id: 'confirmed-underlying',
      proposal: null,
      replayed: false,
    });
  });

  it('uploads multiple-selection input and confirms a ready job', async () => {
    render(<BulkImportPage />);
    const file = new File(['pdf'], '122-2026.pdf', { type: 'application/pdf' });
    fireEvent.change(screen.getByLabelText('Hebeltrader PDFs'), { target: { files: [file] } });
    fireEvent.click(screen.getByRole('button', { name: '1 PDF importieren' }));

    await waitFor(() => expect(importClient.upload).toHaveBeenCalledWith([file]));
    expect(await screen.findByText('122-2026.pdf')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Import bestätigen' }));
    await waitFor(() => expect(importClient.confirm).toHaveBeenCalledWith('job-1'));
    expect(await screen.findByText(/Import abgeschlossen: 1 Beobachtungen/)).toBeInTheDocument();
  });

  it('resolves an exception with existing reference data', async () => {
    importClient.upload.mockResolvedValue({
      ...parsedJob,
      status: 'REVIEW_REQUIRED',
      files_by_status: { REVIEW_REQUIRED: 1 },
      files: [{ ...parsedJob.files[0], status: 'REVIEW_REQUIRED' }],
    });
    importClient.reviewRows.mockResolvedValueOnce([reviewRow]).mockResolvedValueOnce([]);

    render(<BulkImportPage />);
    const file = new File(['pdf'], '122-2026.pdf', { type: 'application/pdf' });
    fireEvent.change(screen.getByLabelText('Hebeltrader PDFs'), { target: { files: [file] } });
    fireEvent.click(screen.getByRole('button', { name: '1 PDF importieren' }));

    expect(await screen.findByText('Ausnahmen prüfen')).toBeInTheDocument();
    const selects = screen.getAllByRole('combobox');
    fireEvent.change(selects[0], { target: { value: 'u1' } });
    fireEvent.change(selects[1], { target: { value: 'w1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Zuordnen' }));

    await waitFor(() =>
      expect(importClient.resolve).toHaveBeenCalledWith('job-1', 'row-1', 'u1', 'w1'),
    );
  });

  it('prepares from the import identity and carries the confirmed product to assignment and downstream links', async () => {
    importClient.reviewRows.mockResolvedValueOnce([reviewRow]).mockResolvedValueOnce([]);
    render(
      <MemoryRouter>
        <BulkImportPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText('Hebeltrader PDFs'), {
      target: { files: [new File(['synthetic'], 'synthetic.pdf', { type: 'application/pdf' })] },
    });
    fireEvent.click(screen.getByRole('button', { name: '1 PDF importieren' }));
    fireEvent.click(
      await screen.findByRole('button', { name: 'Optionsschein aus Import vorbereiten' }),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Daten aus Import vorbereiten' }));
    await screen.findByRole('heading', { name: 'Vorschau der Produktdaten' });
    expect(onboardingClient.prepare).toHaveBeenCalledWith(
      { import_row_id: 'row-1' },
      expect.any(AbortSignal),
    );
    expect(screen.queryByLabelText('ISIN des Optionsscheins')).not.toBeInTheDocument();
    expect(importClient.resolve).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' }));
    expect(
      await screen.findByText('Bestätigter Optionsschein der Importzeile zugeordnet.'),
    ).toBeInTheDocument();
    expect(importClient.resolve).not.toHaveBeenCalled();
    expect(importClient.getJob).toHaveBeenCalledExactlyOnceWith('job-1');
    expect(importClient.reviewRows).toHaveBeenCalledTimes(2);
    expect(
      screen.getByRole('link', { name: 'Tradeplan für diesen Optionsschein anlegen' }),
    ).toHaveAttribute('href', '/trade-plans?warrant_id=confirmed-product');
    expect(
      screen.getByRole('link', { name: 'Tatsächlichen externen Kauf erfassen' }),
    ).toHaveAttribute('href', '/executions?product_id=confirmed-product');
    expect(onboardingClient.confirm).toHaveBeenCalledTimes(1);
    expect(importClient.confirm).not.toHaveBeenCalled();
  });

  it('retains the confirmed product when the import reload fails and retries only reads', async () => {
    importClient.reviewRows
      .mockResolvedValueOnce([reviewRow])
      .mockRejectedValueOnce(new Error('Importanzeige ist vorübergehend nicht verfügbar'))
      .mockResolvedValueOnce([]);
    render(
      <MemoryRouter>
        <BulkImportPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText('Hebeltrader PDFs'), {
      target: { files: [new File(['synthetic'], 'synthetic.pdf', { type: 'application/pdf' })] },
    });
    fireEvent.click(screen.getByRole('button', { name: '1 PDF importieren' }));
    fireEvent.click(
      await screen.findByRole('button', { name: 'Optionsschein aus Import vorbereiten' }),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Daten aus Import vorbereiten' }));
    await screen.findByRole('heading', { name: 'Vorschau der Produktdaten' });
    fireEvent.click(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Optionsschein und Importzuordnung sind bestätigt',
    );
    fireEvent.click(screen.getByRole('button', { name: 'Importanzeige erneut laden' }));
    expect(
      await screen.findByText('Bestätigter Optionsschein der Importzeile zugeordnet.'),
    ).toBeInTheDocument();
    expect(importClient.resolve).not.toHaveBeenCalled();
    expect(importClient.getJob).toHaveBeenCalledTimes(2);
    expect(importClient.reviewRows).toHaveBeenCalledTimes(3);
    expect(onboardingClient.confirm).toHaveBeenCalledTimes(1);
    expect(onboardingClient.prepare).toHaveBeenCalledTimes(1);
  });

  it('guards a pending file selection and releases navigation after its upload is stored', async () => {
    const router = createMemoryRouter(
      [
        {
          path: '/learning-imports',
          element: (
            <>
              <Link to="/away">Andere Seite</Link>
              <BulkImportPage />
            </>
          ),
        },
        { path: '/away', element: <h1>Andere Seite geöffnet</h1> },
      ],
      { initialEntries: ['/learning-imports'] },
    );
    render(<RouterProvider router={router} />);
    const file = new File(['synthetic pdf'], 'synthetic.pdf', { type: 'application/pdf' });
    fireEvent.change(screen.getByLabelText('Hebeltrader PDFs'), { target: { files: [file] } });
    fireEvent.click(screen.getByRole('link', { name: 'Andere Seite' }));
    expect(await screen.findByRole('alertdialog')).toHaveTextContent('Ungespeicherte Änderungen');
    fireEvent.click(screen.getByRole('button', { name: 'Hier bleiben' }));
    expect(importClient.upload).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: '1 PDF importieren' }));
    await screen.findByRole('heading', { name: 'Importauftrag' });
    await waitFor(() =>
      expect(screen.getByRole('button', { name: '1 PDF importieren' })).toBeEnabled(),
    );
    fireEvent.click(screen.getByRole('link', { name: 'Andere Seite' }));
    expect(await screen.findByRole('heading', { name: 'Andere Seite geöffnet' })).toBeVisible();
    expect(importClient.upload).toHaveBeenCalledExactlyOnceWith([file]);
    expect(importClient.confirm).not.toHaveBeenCalled();
    router.dispose();
  });

  it('keeps unsaved assignment choices when navigation is cancelled', async () => {
    importClient.reviewRows.mockResolvedValue([reviewRow]);
    const router = createMemoryRouter(
      [
        {
          path: '/learning-imports',
          element: (
            <>
              <Link to="/away">Andere Seite</Link>
              <BulkImportPage />
            </>
          ),
        },
        { path: '/away', element: <h1>Andere Seite geöffnet</h1> },
      ],
      { initialEntries: ['/learning-imports'] },
    );
    render(<RouterProvider router={router} />);
    fireEvent.change(screen.getByLabelText('Hebeltrader PDFs'), {
      target: { files: [new File(['pdf'], 'synthetic.pdf', { type: 'application/pdf' })] },
    });
    fireEvent.click(screen.getByRole('button', { name: '1 PDF importieren' }));
    const underlying = await screen.findByRole('combobox', { name: 'Basiswert' });
    fireEvent.change(underlying, { target: { value: 'u1' } });
    fireEvent.click(screen.getByRole('link', { name: 'Andere Seite' }));
    expect(await screen.findByRole('alertdialog')).toHaveTextContent('Ungespeicherte Änderungen');
    fireEvent.click(screen.getByRole('button', { name: 'Hier bleiben' }));
    expect(underlying).toHaveValue('u1');
    expect(importClient.resolve).not.toHaveBeenCalled();
    expect(importClient.confirm).not.toHaveBeenCalled();
    router.dispose();
  });

  it.each([
    'Die Upload-Anfrage überschreitet das Größenlimit (HTTP 413). Bitte eine kleinere PDF-Auswahl treffen und den Import erneut starten.',
    'Keine verlässliche Antwort auf den PDF-Import erhalten (HTTP 504). Der Importstand ist unklar. Bitte vor einem erneuten Upload den Importstand prüfen.',
  ])(
    'shows an upload failure while preserving selection and avoiding other commands: %s',
    async (message) => {
      let rejectUpload: (failure: Error) => void = () => {};
      importClient.upload.mockImplementationOnce(
        () =>
          new Promise((_resolve, reject) => {
            rejectUpload = reject;
          }),
      );
      const files = Array.from(
        { length: 103 },
        (_, index) =>
          new File(['synthetic pdf'], `issue-${index}.pdf`, { type: 'application/pdf' }),
      );
      const { rerender } = render(<BulkImportPage />);
      const input = screen.getByLabelText<HTMLInputElement>('Hebeltrader PDFs');
      fireEvent.change(input, { target: { files } });
      fireEvent.click(screen.getByRole('button', { name: '103 PDFs importieren' }));

      expect(screen.getByRole('button', { name: 'Verarbeite …' })).toBeDisabled();
      expect(importClient.upload).toHaveBeenCalledExactlyOnceWith(files);
      await act(async () => {
        rejectUpload(new Error(message));
        await Promise.resolve();
      });

      expect(await screen.findByText(message)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: '103 PDFs importieren' })).toBeEnabled();
      expect(Array.from(input.files ?? [])).toEqual(files);
      rerender(<BulkImportPage />);
      expect(importClient.upload).toHaveBeenCalledOnce();
      expect(importClient.getJob).not.toHaveBeenCalled();
      expect(importClient.reviewRows).not.toHaveBeenCalled();
      expect(importClient.confirm).not.toHaveBeenCalled();
      expect(importClient.resolve).not.toHaveBeenCalled();
      expect(importClient.discard).not.toHaveBeenCalled();
      expect(screen.queryByText('Import-Job')).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: 'Import bestätigen' })).not.toBeInTheDocument();
    },
  );
});
