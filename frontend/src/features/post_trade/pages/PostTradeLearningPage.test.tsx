import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Link, MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { journalClient } from '../../learning/services/journalClient';
import { lessonReadbackClient } from '../../learning/services/lessonReadbackClient';
import { ft011MaterializationClient } from '../../learning/services/materializationClient';
import { warrantApiClient } from '../../product/services/client';
import { tradeManagementApiClient } from '../../trade/services/client';
import { PostTradeLearningPage } from './PostTradeLearningPage';

vi.mock('../../learning/services/journalClient', () => ({
  journalClient: { history: vi.fn() },
}));

vi.mock('./PostTradeReviewPage', () => ({
  PostTradeReviewPage: ({
    onLearningStateChanged,
    showMaterializationAction,
  }: {
    onLearningStateChanged?: () => void;
    showMaterializationAction?: boolean;
  }) => (
    <div>
      <p>review</p>
      <button onClick={onLearningStateChanged}>Review-Änderung simulieren</button>
      {showMaterializationAction !== false && <button>Als Lernbeleg übernehmen</button>}
    </div>
  ),
}));

vi.mock('../../learning/components/LessonDraftFromEvidence', () => ({
  LessonDraftFromEvidence: () => <div>lesson-form</div>,
}));

vi.mock('../../learning/services/materializationClient', () => ({
  ft011MaterializationClient: { status: vi.fn(), materialize: vi.fn(), history: vi.fn() },
}));

vi.mock('../../learning/services/lessonReadbackClient', () => ({
  lessonReadbackClient: {
    listForEvidence: vi.fn(),
    getLesson: vi.fn(),
  },
}));

vi.mock('../../product/services/client', () => ({
  warrantApiClient: { get: vi.fn() },
}));

vi.mock('../../trade/services/client', () => ({
  tradeManagementApiClient: { trade: vi.fn() },
}));

const status = vi.mocked(ft011MaterializationClient.status);
const materialize = vi.mocked(ft011MaterializationClient.materialize);
const listForEvidence = vi.mocked(lessonReadbackClient.listForEvidence);
const warrantGet = vi.mocked(warrantApiClient.get);
const tradeGet = vi.mocked(tradeManagementApiClient.trade);

const trade = {
  id: 'trade-1',
  product_id: 'product-1',
  origin: 'WORKSPACE_SELECTION' as const,
  trade_plan_id: 'plan-12345678',
  trade_plan_version_id: 'plan-version-1',
  product_selection_id: 'selection-1',
  product_evaluation_id: 'evaluation-1',
  created_at: '2026-08-18T10:00:00Z',
};

const warrant = {
  id: 'product-1',
  workspace_id: 'workspace-1',
  issuer_id: 'issuer-1',
  underlying_id: 'underlying-1',
  product_family: 'WARRANT' as const,
  display_name: 'DAX Call 19000',
  isin: 'DE000TEST123',
  wkn: 'TEST12',
  lifecycle_status: 'ACTIVE' as const,
  version: 1,
  created_at: '2026-08-18T09:00:00Z',
  updated_at: '2026-08-18T09:00:00Z',
};

describe('PostTradeLearningPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(ft011MaterializationClient.history).mockResolvedValue([]);
    vi.mocked(journalClient.history).mockResolvedValue({
      trade_id: 'trade-1',
      journal_id: null,
      handoff: {
        ready: false,
        reason: 'POST_TRADE_OBSERVATION_MISSING',
        exit_review_version_id: null,
      },
      versions: [],
    });
    tradeGet.mockResolvedValue(trade);
    warrantGet.mockResolvedValue(warrant);
    status.mockResolvedValue({
      ready: true,
      reason: 'READY',
      materialized: true,
      learning_evidence_id: 'evidence-1',
      exit_review_version_id: 'version-1',
    });
    materialize.mockResolvedValue({
      learning_evidence_id: 'evidence-1',
      exit_review_version_id: 'version-1',
      created: true,
      replayed: false,
    });
  });

  it.each([
    ['WORKSPACE_SELECTION', 'Produktauswahl im Arbeitsbereich'],
    ['WORKSPACE_PLAN', 'Gebundener Tradeplan'],
  ] as const)(
    'keeps the %s origin, product and TradePlan context above the review',
    async (origin, label) => {
      listForEvidence.mockResolvedValue([]);
      tradeGet.mockResolvedValue({
        ...trade,
        origin,
        product_selection_id: origin === 'WORKSPACE_SELECTION' ? trade.product_selection_id : null,
        product_evaluation_id:
          origin === 'WORKSPACE_SELECTION' ? trade.product_evaluation_id : null,
      });

      render(
        <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1']}>
          <PostTradeLearningPage />
        </MemoryRouter>,
      );

      expect(
        await screen.findByRole('heading', { name: /TR-TRADE-1 · DAX Call 19000/ }),
      ).toBeInTheDocument();
      expect(screen.getByText(/ISIN DE000TEST123 · WKN TEST12/)).toBeInTheDocument();
      expect(screen.getByText(label)).toBeInTheDocument();
      expect(screen.getByText('TP-PLAN-123')).toBeInTheDocument();
      expect(screen.getByText('Bewertungsquelle übernommen')).toBeInTheDocument();
      expect(screen.getByText('review')).toBeInTheDocument();
      expect(tradeGet).toHaveBeenCalledWith('trade-1', expect.any(AbortSignal));
      expect(warrantGet).toHaveBeenCalledWith('product-1', expect.any(AbortSignal));
    },
  );

  it('distinguishes the current review editor from a historical source return pin', async () => {
    listForEvidence.mockResolvedValue([]);
    const query = new URLSearchParams({
      trade_id: 'trade-1',
      review_version_id: '20000000-0000-4000-8000-000000000001',
      report_context: 'realized-gross',
      from_date: '2026-10-01',
      to_date: '2026-10-31',
      report_currency: 'EUR',
      report_timezone: 'Europe/Vienna',
      report_view: 'usable',
      report_page: '3',
      report_basis: 'a'.repeat(64),
    });
    render(
      <MemoryRouter initialEntries={[`/post-trade?${query}`]}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    await screen.findByRole('heading', { name: /TR-TRADE-1 · DAX Call 19000/ });
    expect(screen.getByText(/Hier wird die aktuelle Ausstiegsbewertung bearbeitet/)).toBeVisible();
    expect(screen.getByText('review')).toBeInTheDocument();
    const link = screen.getByRole('link', { name: 'Historische Bewertungsquelle öffnen' });
    const destination = new URL(link.getAttribute('href')!, 'http://workspace.test');
    expect(destination.pathname).toBe('/trade-management');
    expect(destination.hash).toBe('#trade-review-sources');
    expect(destination.searchParams.get('view')).toBe('sources');
    for (const [key, value] of query) expect(destination.searchParams.get(key)).toBe(value);
    expect(materialize).not.toHaveBeenCalled();
  });

  it('hands a ready finalized review to FT-012 before showing the Lesson form', async () => {
    status
      .mockResolvedValueOnce({
        ready: true,
        reason: 'READY',
        materialized: false,
        learning_evidence_id: null,
        exit_review_version_id: 'version-1',
      })
      .mockResolvedValue({
        ready: true,
        reason: 'READY',
        materialized: true,
        learning_evidence_id: 'evidence-1',
        exit_review_version_id: 'version-1',
      });
    listForEvidence.mockResolvedValue([]);

    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );

    const handoff = await screen.findByRole('button', { name: 'An Erkenntnisse übergeben' });
    expect(screen.queryByText('lesson-form')).not.toBeInTheDocument();

    fireEvent.click(handoff);

    await waitFor(() =>
      expect(materialize).toHaveBeenCalledWith(
        'trade-1',
        'ft011-to-ft012:v2:trade-1:version-1',
        'version-1',
      ),
    );
    expect(await screen.findByText('lesson-form')).toBeInTheDocument();
    expect(status).toHaveBeenCalledTimes(2);
    expect(
      screen.queryByRole('button', { name: 'An Erkenntnisse übergeben' }),
    ).not.toBeInTheDocument();
  });

  it('shows existing Lessons and suppresses duplicate creation form', async () => {
    listForEvidence.mockResolvedValue([
      {
        lesson_id: 'lesson-1',
        current_version_id: 'lesson-version-1',
        current_state: 'CURRENT',
        title: 'Exit discipline',
      },
    ]);

    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Bereits interpretiert')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Exit discipline/ })).toHaveAttribute(
      'href',
      '/lessons/lesson-1?trade_id=trade-1&trade_return_view=journal&lesson_version_id=lesson-version-1#lesson-history',
    );
    expect(screen.queryByText('lesson-form')).not.toBeInTheDocument();
  });

  it('shows the create form when no Lesson references the Evidence', async () => {
    listForEvidence.mockResolvedValue([]);

    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(listForEvidence).toHaveBeenCalledWith('evidence-1', expect.anything()),
    );
    expect(await screen.findByText('lesson-form')).toBeInTheDocument();
  });

  it('does not block review or learning when optional visible context cannot be loaded', async () => {
    tradeGet.mockRejectedValue(new Error('trade context unavailable'));
    listForEvidence.mockResolvedValue([]);

    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );

    await waitFor(() => expect(tradeGet).toHaveBeenCalled());
    expect(screen.getByText('review')).toBeInTheDocument();
    expect(await screen.findByText('lesson-form')).toBeInTheDocument();
    expect(screen.queryByText('Post-Trade-Kontext')).not.toBeInTheDocument();
  });

  it('refreshes owner readiness after a child review change without auto-materialization', async () => {
    status.mockResolvedValue({
      ready: false,
      reason: 'EXIT_REVIEW_NOT_FINALIZED',
      materialized: false,
      learning_evidence_id: null,
      exit_review_version_id: 'version-1',
    });
    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    await waitFor(() => expect(status).toHaveBeenCalledTimes(1));
    expect(screen.queryByRole('button', { name: 'An Erkenntnisse übergeben' })).toBeNull();
    status.mockResolvedValue({
      ready: true,
      reason: 'READY',
      materialized: false,
      learning_evidence_id: null,
      exit_review_version_id: 'version-1',
    });
    fireEvent.click(screen.getByRole('link', { name: 'Nachbeobachtung & Ausstiegsbewertung' }));
    fireEvent.click(screen.getByRole('button', { name: 'Review-Änderung simulieren' }));
    fireEvent.click(screen.getByRole('link', { name: 'Erkenntnisse' }));
    expect(await screen.findByRole('button', { name: 'An Erkenntnisse übergeben' })).toBeEnabled();
    expect(screen.queryByRole('button', { name: 'Als Lernbeleg übernehmen' })).toBeNull();
    expect(materialize).not.toHaveBeenCalled();
  });

  it('does not confirm an unpinned READY response', async () => {
    status.mockResolvedValue({
      ready: true,
      reason: 'READY',
      materialized: false,
      learning_evidence_id: null,
      exit_review_version_id: null,
    });
    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    const button = await screen.findByRole('button', { name: 'An Erkenntnisse übergeben' });
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(materialize).not.toHaveBeenCalled();
  });

  it('uses the owner status after a successful command instead of inventing CURRENT', async () => {
    status
      .mockResolvedValueOnce({
        ready: true,
        reason: 'READY',
        materialized: false,
        learning_evidence_id: null,
        exit_review_version_id: 'version-1',
      })
      .mockResolvedValue({
        ready: false,
        reason: 'EXIT_REVIEW_STALE',
        materialized: false,
        learning_evidence_id: null,
        exit_review_version_id: 'version-1',
      });
    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole('button', { name: 'An Erkenntnisse übergeben' }));
    await waitFor(() => expect(status).toHaveBeenCalledTimes(2));
    expect(screen.queryByText('lesson-form')).toBeNull();
    expect(listForEvidence).not.toHaveBeenCalled();
    expect(screen.queryByText('Bewertungsquelle übernommen')).toBeNull();
  });

  it('does not treat a failed Lesson readback as an empty evidence relation', async () => {
    listForEvidence.mockRejectedValueOnce(new Error('synthetic read error'));
    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    expect(
      await screen.findByText('Erkenntnis-Verweise konnten nicht geladen werden.'),
    ).toBeInTheDocument();
    expect(screen.queryByText('lesson-form')).toBeNull();
    listForEvidence.mockResolvedValue([]);
    fireEvent.click(screen.getByRole('button', { name: 'Erkenntnis-Verweise erneut laden' }));
    expect(await screen.findByText('lesson-form')).toBeInTheDocument();
  });

  it('ignores a late status response after navigating to another trade', async () => {
    let finishOld!: (value: Awaited<ReturnType<typeof status>>) => void;
    const oldStatus = new Promise<Awaited<ReturnType<typeof status>>>((resolve) => {
      finishOld = resolve;
    });
    status.mockImplementation((id) =>
      id === 'trade-1'
        ? oldStatus
        : Promise.resolve({
            ready: false,
            reason: 'POST_TRADE_OBSERVATION_INCOMPLETE',
            materialized: false,
            learning_evidence_id: null,
            exit_review_version_id: null,
          }),
    );
    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <Link to="/post-trade?trade_id=trade-2">Anderer Trade</Link>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    await waitFor(() => expect(status).toHaveBeenCalledWith('trade-1', expect.any(AbortSignal)));
    fireEvent.click(screen.getByRole('link', { name: 'Anderer Trade' }));
    await waitFor(() => expect(status).toHaveBeenCalledWith('trade-2', expect.any(AbortSignal)));
    await act(async () => {
      finishOld({
        ready: true,
        reason: 'READY',
        materialized: true,
        learning_evidence_id: 'old-evidence',
        exit_review_version_id: 'old-version',
      });
      await oldStatus;
    });
    expect(screen.queryByText('lesson-form')).toBeNull();
    expect(listForEvidence).not.toHaveBeenCalled();
    expect(materialize).not.toHaveBeenCalled();
  });

  it('keeps historical evidence visible even when the current handoff cannot be read', async () => {
    vi.clearAllMocks();
    status.mockRejectedValueOnce(new Error('owner offline'));
    vi.mocked(ft011MaterializationClient.history).mockResolvedValue([
      {
        learning_evidence_id: 'old-e',
        evidence_type: 'FT011',
        materialized_at: '2026-09-01',
        trade_id: 'trade-1',
        post_trade_observation_id: 'obs',
        exit_review_id: 'review',
        exit_review_version_id: 'old-version',
        review_version: 1,
        review_status: 'FINALIZED',
        stored_review_currentness: 'CURRENT',
        source_currentness: 'STALE',
        superseded_by_version_id: null,
        checked_at: '2026-10-16',
        lesson_links: [],
      },
    ]);
    render(
      <MemoryRouter initialEntries={['/post-trade?trade_id=trade-1#trade-lessons']}>
        <PostTradeLearningPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText(/Quellenprüfung: STALE/)).toBeInTheDocument();
    expect(
      await screen.findByText('Der Learning-Übergabestatus konnte nicht geladen werden.'),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'An Erkenntnisse übergeben' }),
    ).not.toBeInTheDocument();
    expect(materialize).not.toHaveBeenCalled();
  });
});
