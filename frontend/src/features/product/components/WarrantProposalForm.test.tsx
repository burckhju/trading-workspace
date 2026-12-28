import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MarketApiError, MarketTransportError } from '../../market/services/http';
import { warrantOnboardingClient } from '../services/onboarding';
import { onboardingField, onboardingPreview } from '../test/onboardingFixture';
import type { OnboardingField, OnboardingResult } from '../types/onboarding';
import { WarrantProposalForm } from './WarrantProposalForm';

vi.mock('../services/onboarding', () => ({
  warrantOnboardingClient: { prepare: vi.fn(), review: vi.fn(), confirm: vi.fn(), get: vi.fn() },
}));
const client = vi.mocked(warrantOnboardingClient);
const confirmed: OnboardingResult = {
  outcome: 'CONFIRMED',
  product_id: 'product-1',
  underlying_id: 'underlying-1',
  proposal: null,
  replayed: false,
};

beforeEach(() => {
  vi.resetAllMocks();
  client.prepare.mockResolvedValue(onboardingPreview());
  client.confirm.mockResolvedValue(confirmed);
});

async function prepareIsin() {
  fireEvent.change(screen.getByLabelText('ISIN oder WKN des Optionsscheins'), {
    target: { value: 'de000syn0013' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Daten zur ISIN vorbereiten' }));
  await screen.findByRole('heading', { name: 'Vorschau der Produktdaten' });
}

function underlyingIsinField(overrides: Partial<OnboardingField> = {}): OnboardingField {
  const value = overrides.proposed_value ?? 'DE000SYN9998';
  return onboardingField({
    key: 'underlying_isin',
    label: 'ISIN des Basiswerts',
    proposed_value: value,
    required: false,
    sources: [
      {
        ...onboardingField().sources[0],
        key: 'underlying_isin',
        value,
      },
    ],
    ...overrides,
  });
}

describe('shared exact-ISIN product proposal', () => {
  it('submits a WKN on its own and keeps the entry when the proposed identity is not proven', async () => {
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    const field = screen.getByLabelText('ISIN oder WKN des Optionsscheins');
    fireEvent.change(field, { target: { value: 'tst001' } });
    fireEvent.click(screen.getByRole('button', { name: 'Daten zur WKN vorbereiten' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('ISIN vom Beleg');
    expect(field).toHaveValue('TST001');
    expect(field).toHaveAttribute('aria-invalid', 'true');
    expect(client.prepare).toHaveBeenCalledWith({ wkn: 'TST001' }, expect.any(AbortSignal));
    expect(client.confirm).not.toHaveBeenCalled();
  });

  it('prepares from one ISIN, separates the three readiness states and saves once without a quote', async () => {
    const onConfirmed = vi.fn();
    let accept!: (result: OnboardingResult) => void;
    client.confirm.mockReturnValue(
      new Promise((resolve) => {
        accept = resolve;
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm onConfirmed={onConfirmed} />
      </MemoryRouter>,
    );
    expect(screen.getAllByRole('textbox')).toHaveLength(1);
    await prepareIsin();
    expect(client.prepare).toHaveBeenCalledWith({ isin: 'DE000SYN0013' }, expect.any(AbortSignal));
    expect(client.confirm).not.toHaveBeenCalled();
    expect(screen.getByRole('link', { name: 'Synthetisches Emittentendokument' })).toHaveAttribute(
      'href',
      'https://issuer.example/synthetic-kid.pdf',
    );
    expect(screen.getByLabelText('Kurs- und Prüfbereitschaft')).toHaveTextContent(
      'Kursweg bestätigt',
    );
    expect(screen.getByLabelText('Kurs- und Prüfbereitschaft')).toHaveTextContent(
      'Geeigneter Geldkurs vorhanden',
    );
    expect(screen.getByLabelText('Kurs- und Prüfbereitschaft')).toHaveTextContent(
      'Einstandsvergleich auswertbar',
    );
    const button = screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' });
    expect(button).toBeEnabled();
    act(() => {
      fireEvent.click(button);
      fireEvent.click(button);
    });
    expect(client.confirm).toHaveBeenCalledExactlyOnceWith('proposal-1', 'reviewed-basis-1');
    await act(async () => {
      accept(confirmed);
      await Promise.resolve();
    });
    expect(await screen.findByRole('status')).toHaveTextContent('Optionsschein bestätigt');
    expect(onConfirmed).toHaveBeenCalledExactlyOnceWith({
      product_id: 'product-1',
      underlying_id: 'underlying-1',
    });
    expect(
      screen.getByRole('link', { name: 'Tradeplan für diesen Optionsschein anlegen' }),
    ).toHaveAttribute('href', '/trade-plans?warrant_id=product-1');
    expect(
      screen.getByRole('link', { name: 'Tatsächlichen externen Kauf erfassen' }),
    ).toHaveAttribute('href', '/executions?product_id=product-1');
    expect(screen.getByRole('link', { name: 'Produktdetails öffnen' })).toHaveAttribute(
      'href',
      '/warrants-admin?product_id=product-1',
    );
    expect(
      screen.queryByRole('button', { name: 'Geprüften Vorschlag übernehmen' }),
    ).not.toBeInTheDocument();
  });

  it('shows only existing-product changes and conflicts and collects the genuine decisions', async () => {
    const conflict = onboardingField({
      key: 'strike',
      label: 'Basispreis',
      current_value: '100',
      proposed_value: null,
      status: 'CONFLICT',
      input_kind: 'decimal',
      sources: [
        {
          key: 'strike',
          value: '100',
          source: {
            kind: 'ISSUER_DOCUMENT',
            reference: 'doc-a',
            label: 'Dokument A',
            observed_at: '2026-12-11T12:00:00Z',
            sha256: null,
          },
        },
        {
          key: 'strike',
          value: '105',
          source: {
            kind: 'ISSUER_DOCUMENT',
            reference: 'doc-b',
            label: 'Dokument B',
            observed_at: '2026-12-11T12:00:00Z',
            sha256: null,
          },
        },
      ],
      options: [
        { value: '100', label: '100 aus Dokument A' },
        { value: '105', label: '105 aus Dokument B' },
      ],
    });
    const initial = onboardingPreview({
      existing_product_id: 'product-1',
      fields: [
        onboardingField({ status: 'UNCHANGED' }),
        conflict,
        onboardingField({
          key: 'ratio',
          label: 'Bezugsverhältnis',
          status: 'MISSING',
          input_kind: 'decimal',
          proposed_value: null,
          sources: [],
        }),
      ],
      conflicts: ['strike'],
      missing_required: ['ratio'],
      can_confirm: false,
    });
    client.prepare.mockResolvedValue(initial);
    client.review.mockResolvedValue(
      onboardingPreview({
        existing_product_id: 'product-1',
        fingerprint: 'decided-basis',
        fields: [onboardingField({ ...conflict, proposed_value: '105', status: 'DECIDED' })],
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm initialIsin="DE000SYN0013" />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Daten zur ISIN vorbereiten' }));
    await screen.findByRole('heading', { name: 'Vorgeschlagene Änderungen' });
    expect(screen.queryByRole('heading', { name: 'Produktname' })).not.toBeInTheDocument();
    const conflictPanel = screen.getByRole('region', { name: 'Basispreis' });
    expect(conflictPanel).toHaveTextContent('Dokument A');
    expect(conflictPanel).toHaveTextContent('Dokument B');
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeDisabled();
    fireEvent.change(screen.getByRole('combobox', { name: 'Basispreis' }), {
      target: { value: '105' },
    });
    fireEvent.change(screen.getByRole('textbox', { name: 'Bezugsverhältnis' }), {
      target: { value: '0,1' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Angaben gemeinsam prüfen' }));
    await waitFor(() =>
      expect(client.review).toHaveBeenCalledWith(
        'proposal-1',
        'reviewed-basis-1',
        { strike: '105', ratio: '0,1' },
        expect.any(AbortSignal),
      ),
    );
    expect(await screen.findByText('Entscheidung geprüft', { exact: false })).toBeInTheDocument();
    expect(client.confirm).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeEnabled();
  });

  it('replaces a stale basis with a fresh preview and requires a separate confirmation', async () => {
    const next = onboardingPreview({
      fingerprint: 'basis-2',
      fields: [onboardingField({ proposed_value: 'Aktualisierter synthetischer Schein' })],
    });
    client.confirm.mockResolvedValueOnce({
      outcome: 'REFRESHED',
      product_id: null,
      underlying_id: null,
      proposal: next,
      replayed: false,
    });
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    await prepareIsin();
    fireEvent.click(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Grundlage hat sich geändert');
    expect(screen.getByRole('region', { name: 'Produktname' })).toHaveTextContent(
      'Aktualisierter synthetischer Schein',
    );
    expect(client.confirm).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' }));
    await waitFor(() => expect(client.confirm).toHaveBeenLastCalledWith('proposal-1', 'basis-2'));
    expect(await screen.findByRole('status')).toHaveTextContent('Optionsschein bestätigt');
    expect(client.prepare).toHaveBeenCalledTimes(1);
  });

  it('retains the proposal after an uncertain confirmation and replays its same identity', async () => {
    client.confirm
      .mockRejectedValueOnce(new MarketTransportError('Network interrupted'))
      .mockResolvedValueOnce({ ...confirmed, replayed: true });
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    await prepareIsin();
    fireEvent.click(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('nur einmal übernommen');
    fireEvent.click(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Optionsschein bestätigt');
    expect(client.confirm.mock.calls).toEqual([
      ['proposal-1', 'reviewed-basis-1'],
      ['proposal-1', 'reviewed-basis-1'],
    ]);
    expect(client.prepare).toHaveBeenCalledTimes(1);
  });

  it('uses the import row as the source identity without asking for an available ISIN again', async () => {
    render(
      <MemoryRouter>
        <WarrantProposalForm importRowId="row-1" />
      </MemoryRouter>,
    );
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Daten aus Import vorbereiten' }));
    await screen.findByRole('heading', { name: 'Vorschau der Produktdaten' });
    expect(client.prepare).toHaveBeenCalledWith(
      { import_row_id: 'row-1' },
      expect.any(AbortSignal),
    );
    expect(screen.getByText('ISIN DE000SYN0013')).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Produktname' })).toHaveTextContent(
      'Synthetischer Optionsschein',
    );
  });

  it('asks once for the exact ISIN only when the import cannot provide it', async () => {
    client.prepare.mockRejectedValueOnce(
      new MarketApiError(422, {
        code: 'IMPORT_ISIN_REQUIRED',
        message: 'ISIN fehlt',
        details: [],
        timestamp: '2026-12-11T12:00:00Z',
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm importRowId="row-1" />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Daten aus Import vorbereiten' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('einmal angeben');
    fireEvent.change(screen.getByLabelText('ISIN des Optionsscheins'), {
      target: { value: 'DE000SYN0013' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Daten aus Import vorbereiten' }));
    await screen.findByRole('heading', { name: 'Vorschau der Produktdaten' });
    expect(client.prepare).toHaveBeenLastCalledWith(
      { import_row_id: 'row-1', isin: 'DE000SYN0013' },
      expect.any(AbortSignal),
    );
  });

  it('does not turn optional evidence into user inputs or use unsafe source links', async () => {
    client.prepare.mockResolvedValue(
      onboardingPreview({
        fields: [
          onboardingField({
            key: 'payment_date',
            label: 'Zahlungstag',
            required: false,
            status: 'MISSING',
            proposed_value: null,
            sources: [
              {
                key: 'payment_date',
                value: 'Offen',
                source: {
                  kind: 'REFERENCE',
                  reference: 'javascript:alert(1)',
                  label: 'Ungeprüfte Referenz',
                  observed_at: '2026-12-11T12:00:00Z',
                  sha256: null,
                },
              },
            ],
          }),
        ],
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    await prepareIsin();
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Ungeprüfte Referenz' })).not.toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Zahlungstag' })).toHaveTextContent('Beleg fehlt');
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeEnabled();
  });

  it('leaves optional contradictory evidence open without requiring an extra decision', async () => {
    client.prepare.mockResolvedValue(
      onboardingPreview({
        existing_product_id: 'product-1',
        fields: [
          onboardingField({
            key: 'product_currency',
            label: 'Produktwährung',
            required: false,
            status: 'CONFLICT',
            proposed_value: null,
          }),
          onboardingField({
            key: 'payment_date',
            label: 'Zahlungstag',
            required: false,
            status: 'MISSING',
            proposed_value: null,
            sources: [],
          }),
        ],
        conflicts: ['product_currency'],
        open_evidence: ['Produktwährung ist widersprüchlich.', 'Zahlungstag ist nicht belegt.'],
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm initialIsin="DE000SYN0013" />
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Daten zur ISIN vorbereiten' }));
    await screen.findByRole('heading', { name: 'Vorgeschlagene Änderungen' });
    expect(screen.getByRole('region', { name: 'Produktwährung' })).toHaveTextContent(
      'Widersprüchliche Belege – bleibt offen',
    );
    expect(screen.queryByRole('heading', { name: 'Zahlungstag' })).not.toBeInTheDocument();
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Angaben gemeinsam prüfen' }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeEnabled();
  });

  it('shows independently evidenced listing currencies without asking for an exit venue', async () => {
    client.prepare.mockResolvedValue(
      onboardingPreview({
        listings: ['EUR', 'USD'].map((currency) => ({
          venue_mic: currency === 'EUR' ? 'MUND' : 'XNAS',
          quotation_currency: currency,
          symbol: null,
          source: {
            kind: 'VENUE_LISTING',
            reference: `https://venue.example/${currency}`,
            label: `Synthetischer ${currency}-Notierungsbeleg`,
            observed_at: '2026-12-11T12:00:00Z',
            sha256: null,
          },
        })),
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    await prepareIsin();
    const listings = screen.getByRole('region', { name: 'Belegte Notierungen' });
    expect(within(listings).getAllByRole('row')).toHaveLength(3);
    expect(listings).toHaveTextContent('Belegte Notierungen (keine Ausstiegswahl)');
    expect(listings).toHaveTextContent('MUND');
    expect(listings).toHaveTextContent('XNAS');
    expect(
      within(listings).getByRole('link', { name: 'Synthetischer USD-Notierungsbeleg' }),
    ).toHaveAttribute('href', 'https://venue.example/USD');
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeEnabled();
  });

  it.each([
    {
      label: 'a single exact identity with a valid checksum',
      fields: [underlyingIsinField()],
      expected: '/underlyings?query=DE000SYN9998',
    },
    { label: 'missing identity evidence', fields: [], expected: '/underlyings' },
    {
      label: 'an invalid checksum',
      fields: [underlyingIsinField({ proposed_value: 'DE000SYN9999' })],
      expected: '/underlyings',
    },
    {
      label: 'a noncanonical identity',
      fields: [underlyingIsinField({ proposed_value: 'de000syn9998' })],
      expected: '/underlyings',
    },
    {
      label: 'an unresolved conflict',
      fields: [underlyingIsinField({ status: 'CONFLICT' })],
      expected: '/underlyings',
    },
    {
      label: 'contradictory original identities despite a proposed value',
      fields: [
        underlyingIsinField({
          sources: [
            ...underlyingIsinField().sources,
            ...underlyingIsinField({ proposed_value: 'DE000SYN9980' }).sources,
          ],
        }),
      ],
      expected: '/underlyings',
    },
    {
      label: 'a proposed identity without sources',
      fields: [underlyingIsinField({ sources: [] })],
      expected: '/underlyings',
    },
    {
      label: 'a manually decided identity',
      fields: [underlyingIsinField({ status: 'DECIDED' })],
      expected: '/underlyings',
    },
  ])('links reference management safely with $label', async ({ fields, expected }) => {
    client.prepare.mockResolvedValue(
      onboardingPreview({
        fields: [
          onboardingField({
            key: 'underlying_id',
            label: 'Basiswert',
            status: 'MISSING',
            input_kind: 'choice',
            proposed_value: null,
            sources: [],
          }),
          ...fields,
        ],
        missing_required: ['underlying_id'],
        can_confirm: false,
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    await prepareIsin();
    expect(screen.getByRole('link', { name: 'Basiswerte verwalten (neuer Tab)' })).toHaveAttribute(
      'href',
      expected,
    );
    expect(client.prepare).toHaveBeenCalledTimes(1);
    expect(client.review).not.toHaveBeenCalled();
    expect(client.confirm).not.toHaveBeenCalled();
  });

  it('uses existing reference management without UUID inputs and keeps other decisions on refresh', async () => {
    const underlying = onboardingField({
      key: 'underlying_id',
      label: 'Basiswert',
      status: 'MISSING',
      input_kind: 'choice',
      proposed_value: null,
      options: [],
      sources: [],
    });
    const ratio = onboardingField({
      key: 'ratio',
      label: 'Bezugsverhältnis',
      status: 'MISSING',
      input_kind: 'decimal',
      proposed_value: null,
      sources: [],
    });
    client.prepare.mockResolvedValue(
      onboardingPreview({
        fields: [underlying, underlyingIsinField(), ratio],
        missing_required: ['underlying_id', 'ratio'],
        can_confirm: false,
      }),
    );
    client.review
      .mockResolvedValueOnce(
        onboardingPreview({
          fingerprint: 'reference-basis-2',
          fields: [
            onboardingField({
              ...underlying,
              status: 'FOUND',
              proposed_value: 'underlying-1',
              options: [{ value: 'underlying-1', label: 'Synthetischer Basiswert · US000SYN0001' }],
            }),
            ratio,
          ],
          missing_required: ['ratio'],
          can_confirm: false,
        }),
      )
      .mockResolvedValueOnce(onboardingPreview());
    render(
      <MemoryRouter>
        <WarrantProposalForm />
      </MemoryRouter>,
    );
    await prepareIsin();
    expect(screen.queryByRole('textbox', { name: 'Basiswert' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Basiswerte verwalten (neuer Tab)' })).toHaveAttribute(
      'href',
      '/underlyings?query=DE000SYN9998',
    );
    fireEvent.change(screen.getByRole('textbox', { name: 'Bezugsverhältnis' }), {
      target: { value: '0,1' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Referenzdaten erneut prüfen' }));
    await waitFor(() =>
      expect(client.review).toHaveBeenCalledWith(
        'proposal-1',
        'reviewed-basis-1',
        {},
        expect.any(AbortSignal),
      ),
    );
    await screen.findByText('Synthetischer Basiswert · US000SYN0001', { exact: false });
    expect(screen.getByRole('textbox', { name: 'Bezugsverhältnis' })).toHaveValue('0,1');
    expect(
      screen.queryByRole('button', { name: 'Referenzdaten erneut prüfen' }),
    ).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Angaben gemeinsam prüfen' }));
    await waitFor(() =>
      expect(client.review).toHaveBeenLastCalledWith(
        'proposal-1',
        'reference-basis-2',
        { ratio: '0,1' },
        expect.any(AbortSignal),
      ),
    );
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeEnabled();
    expect(client.prepare).toHaveBeenCalledTimes(1);
  });

  it('keeps entered ISIN after a provider failure and reports dirty/busy guards', async () => {
    const guard = vi.fn();
    const cancel = vi.fn();
    client.prepare.mockRejectedValueOnce(new Error('Quelle vorübergehend nicht verfügbar'));
    render(
      <MemoryRouter>
        <WarrantProposalForm onGuardChange={guard} onCancel={cancel} />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText('ISIN oder WKN des Optionsscheins'), {
      target: { value: 'DE000SYN0013' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Daten zur ISIN vorbereiten' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Quelle vorübergehend nicht verfügbar',
    );
    expect(screen.getByLabelText('ISIN oder WKN des Optionsscheins')).toHaveValue('DE000SYN0013');
    expect(guard).toHaveBeenCalledWith({ dirty: true, busy: true });
    fireEvent.click(screen.getByRole('button', { name: 'Vorbereitung abbrechen' }));
    expect(cancel).toHaveBeenCalledTimes(1);
  });

  it('ignores a late response from an abandoned product context', async () => {
    let resolve!: (value: ReturnType<typeof onboardingPreview>) => void;
    client.prepare.mockReturnValueOnce(
      new Promise((accept) => {
        resolve = accept;
      }),
    );
    const mounted = render(
      <MemoryRouter>
        <WarrantProposalForm key="first" />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText('ISIN oder WKN des Optionsscheins'), {
      target: { value: 'DE000SYN0013' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Daten zur ISIN vorbereiten' }));
    mounted.rerender(
      <MemoryRouter>
        <WarrantProposalForm key="second" initialIsin="DE000SYN0021" />
      </MemoryRouter>,
    );
    await act(async () => {
      resolve(onboardingPreview());
      await Promise.resolve();
    });
    expect(screen.getByText('ISIN DE000SYN0021')).toBeInTheDocument();
    expect(
      screen.queryByRole('heading', { name: 'Vorschau der Produktdaten' }),
    ).not.toBeInTheDocument();
  });

  it('does not confirm a product outside the incoming selection underlying', async () => {
    client.prepare.mockResolvedValue(
      onboardingPreview({
        fields: [
          onboardingField({
            key: 'underlying_id',
            label: 'Basiswert',
            proposed_value: 'other-underlying',
            options: [{ value: 'other-underlying', label: 'Anderer Basiswert' }],
          }),
        ],
      }),
    );
    render(
      <MemoryRouter>
        <WarrantProposalForm expectedUnderlyingId="underlying-1" />
      </MemoryRouter>,
    );
    await prepareIsin();
    expect(screen.getByRole('alert')).toHaveTextContent('passt nicht');
    expect(
      within(screen.getByRole('region', { name: 'Basiswert' })).getByText(/Anderer Basiswert/),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Geprüften Vorschlag übernehmen' })).toBeDisabled();
  });
});
