import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

import { operationalWorkspaceApiClient } from '../services/client';
import type { OperationalAction } from '../types';
import { TodayPage } from './TodayPage';

vi.mock('../services/client', () => ({
  operationalWorkspaceApiClient: { getActions: vi.fn(), getPositions: vi.fn() },
}));

function action(id: string, changes: Partial<OperationalAction> = {}): OperationalAction {
  return {
    id,
    source_feature: 'SYNTHETIC',
    action_type: 'POSITION_DATA_HEALTH',
    priority: 'ACTION',
    state: 'ACTIONABLE',
    title: 'Produktkurs fehlt',
    detail: 'Kein Kurs. Keine Orderfreigabe.',
    resource_type: 'trade',
    resource_id: id,
    next_action: 'Prüfen',
    target: `/trade-management?trade_id=${id}`,
    occurred_at: null,
    ...changes,
  };
}

function show(actions: OperationalAction[]) {
  vi.mocked(operationalWorkspaceApiClient.getActions).mockResolvedValue({
    generated_at: '2026-09-14T12:00:00Z',
    actions,
  });
  vi.mocked(operationalWorkspaceApiClient.getPositions).mockResolvedValue({
    generated_at: '2026-09-14T12:00:00Z',
    positions: [],
  });
  render(
    <MemoryRouter>
      <TodayPage />
    </MemoryRouter>,
  );
}

describe('workspace action product identity', () => {
  it.each([
    'POSITION_ALERT',
    'POSITION_DATA_HEALTH',
    'NOTIFICATION_DELIVERY_FAILURE',
    'INITIAL_PURCHASE',
    'OPEN_POSITION_MANAGEMENT',
    'POST_TRADE_OBSERVATION',
    'EXIT_REVIEW',
  ])('shows the exact product on %s even without open positions', async (action_type) => {
    show([
      action('alpha', {
        action_type,
        product_id: 'warrant-a',
        product_name: 'SYNTHETIC Alpha Call',
        product_isin: 'DE000SYN0010',
        product_wkn: 'SYN001',
      }),
      action('beta', {
        action_type,
        product_id: 'warrant-b',
        product_name: 'SYNTHETIC Beta Call',
        product_isin: 'DE000SYN0020',
        product_wkn: 'SYN002',
      }),
    ]);
    const alpha = (await screen.findByText('SYNTHETIC Alpha Call')).closest('li')!;
    expect(within(alpha).getByText('WKN: SYN001 · ISIN: DE000SYN0010')).toBeInTheDocument();
    expect(within(alpha).getByRole('heading', { name: 'Produktkurs fehlt' })).toBeVisible();
    expect(within(alpha).queryByText(/Beta/)).not.toBeInTheDocument();
    expect(within(alpha).getByRole('link', { name: 'Prüfen: Produktkurs fehlt' })).toHaveAttribute(
      'href',
      ['POSITION_ALERT', 'POSITION_DATA_HEALTH', 'NOTIFICATION_DELIVERY_FAILURE'].includes(
        action_type,
      )
        ? '/trade-management?trade_id=alpha#trade-risk'
        : '/trade-management?trade_id=alpha',
    );
    expect(await screen.findByText('SYNTHETIC Beta Call')).toBeInTheDocument();
    expect(operationalWorkspaceApiClient.getPositions).not.toHaveBeenCalled();
    expect(operationalWorkspaceApiClient.getActions).toHaveBeenCalledTimes(1);
  });

  it('keeps missing product identity explicit and does not infer from the target', async () => {
    show([action('old-backend')]);
    expect(await screen.findByText('Optionsschein: Name nicht verfügbar')).toBeInTheDocument();
    expect(screen.getByText('WKN: — · ISIN: —')).toBeInTheDocument();
  });

  it('does not invent a warrant before product selection', async () => {
    show([
      action('unselected', {
        action_type: 'PRODUCT_SELECTION_CHOICE',
        resource_type: 'product_selection_run',
        title: 'Produkt auswählen',
      }),
    ]);
    await screen.findByText('Produkt auswählen');
    expect(screen.queryByText(/Optionsschein:/)).not.toBeInTheDocument();
  });

  it('renders special characters as text and normalizes blank names', async () => {
    show([
      action('markup', { product_id: 'a', product_name: 'SYNTHETIC <img src=x> & Call' }),
      action('blank', { product_id: 'b', product_name: '  \n  ' }),
    ]);
    expect(await screen.findByText('SYNTHETIC <img src=x> & Call')).toBeInTheDocument();
    expect(screen.queryByRole('img')).not.toBeInTheDocument();
    expect(screen.getByText('Optionsschein: Name nicht verfügbar')).toBeInTheDocument();
  });
});

describe('personal steps and supply issues', () => {
  const bid = {
    kind: 'STOP',
    basis: 'WARRANT',
    currency: 'EUR',
    threshold: '1.50',
    status: 'UNCHECKED',
    reason: 'WARRANT_RULE_BID_REQUIRED',
    checked_at: null,
  } as const;

  it('condenses 73 facts, counts positions once per cause and keeps the original evidence', async () => {
    const facts = Array.from({ length: 18 }, (_, i) => {
      const current = {
        trade_id: 'p' + i,
        product_id: 'same-product',
        product_name: 'Beispiel ' + i,
        target: '/trade-management?trade_id=p' + i,
      };
      return [
        action('health-' + i, {
          ...current,
          issues: [{ kind: 'INDICATIVE', reason: 'REFERENCE_PRICE' }],
          rule_checks: [bid, { ...bid, kind: 'TARGET', threshold: '3.50' }],
        }),
        ...['ENTRY_DATA', 'DEADLINE_DATA'].map((kind) =>
          action(kind + i, {
            ...current,
            action_type: 'POSITION_ALERT',
            alert_type: 'POSITION_DATA_UNAVAILABLE',
            issues: [{ kind, reason: 'SYNTHETIC_PROOF_' + i }],
          }),
        ),
        action('failure-' + i, { ...current, action_type: 'NOTIFICATION_DELIVERY_FAILURE' }),
      ];
    }).flat();
    show([
      ...facts,
      action('alert', {
        action_type: 'POSITION_ALERT',
        alert_type: 'STOP_REACHED',
        trade_id: 'p1',
        target: '/trade-management?trade_id=p1',
      }),
    ]);
    const current = await screen.findByRole('region', { name: 'Jetzt prüfen · 1' });
    expect(within(current).getByRole('heading', { name: 'Offener Stop-Hinweis' })).toBeVisible();
    expect(within(current).getByRole('link')).toHaveAttribute(
      'href',
      '/trade-management?trade_id=p1#trade-risk',
    );
    const supplies = screen.getByRole('region', { name: 'Datenversorgung und Hinweise' });
    expect(supplies.querySelectorAll('summary')).toHaveLength(5);
    expect(within(supplies).getAllByText('· 18 Positionen')).toHaveLength(5);
    const summary = within(supplies)
      .getByText(/bestätigter Geldkurs fehlt/)
      .closest('summary')!;
    const evidence = within(summary.parentElement!);
    expect(evidence.getAllByText(/WARRANT_RULE_BID_REQUIRED/)[0]).not.toBeVisible();
    await userEvent.click(summary);
    expect(evidence.getAllByText(/WARRANT_RULE_BID_REQUIRED/)).toHaveLength(36);
    expect(evidence.getAllByRole('link')).toHaveLength(18);
    expect(evidence.getAllByRole('link')[1]).toHaveAttribute(
      'href',
      '/trade-management?trade_id=p1#trade-risk',
    );
    expect(operationalWorkspaceApiClient.getPositions).not.toHaveBeenCalled();
  });

  it('keeps past delivery failures out of active notices without losing evidence', async () => {
    show([
      action('past', {
        action_type: 'NOTIFICATION_DELIVERY_FAILURE',
        trade_id: 'closed',
        issues: [{ kind: 'DELIVERY_HISTORY', reason: 'ALERT_NOT_CURRENT' }],
        detail: 'Historische Zustellung',
      }),
    ]);
    expect(await screen.findByText('Aktuell keine offenen Hinweise')).toBeVisible();
    expect(screen.queryByText('Datenversorgung und Hinweise')).not.toBeInTheDocument();
    expect(screen.getByText(/Historische Zustellung/)).not.toBeVisible();
    await userEvent.click(screen.getByText('Frühere Zustellfehler · 1'));
    expect(screen.getByText(/Historische Zustellung/)).toBeVisible();
  });

  it('only treats an actual checked stop as critical and preserves independent confirmations', async () => {
    const trade = { trade_id: 'trade1', target: '/trade-management?trade_id=trade1' };
    show([
      action('deadline', {
        ...trade,
        action_type: 'POSITION_ALERT',
        alert_type: 'PRODUCT_DEADLINE_REVIEW',
      }),
      action('risk', {
        ...trade,
        issues: [{ kind: 'PURCHASE_CURRENCY', reason: 'COST_BASIS_CURRENCY_UNKNOWN' }],
        rule_checks: [
          {
            ...bid,
            status: 'TRIGGERED',
            source: 'GETTEX_DELAYED',
            observed_at: '2026-09-14T11:59:00Z',
            reason: 'WARRANT_BID_CHECKED',
            checked_at: '2026-09-14T12:00:00Z',
          },
          {
            ...bid,
            kind: 'TARGET',
            status: 'UNCONFIRMED',
            reason: 'RULE_PRICE_BASIS_UNCONFIRMED',
            basis: null,
          },
        ],
      }),
    ]);
    const current = await screen.findByRole('region', { name: 'Jetzt prüfen · 1' });
    expect(
      within(current).getByRole('heading', { name: 'Stop bei der letzten Prüfung erreicht' }),
    ).toBeVisible();
    expect(within(current).getByRole('link', { name: /Überwachung öffnen/ })).toBeVisible();
    expect(
      within(current).getByRole('link', { name: 'Kursbezug für Ziel bestätigen' }),
    ).not.toBeVisible();
    expect(within(current).getByRole('link', { name: 'Kaufwährung prüfen' })).not.toBeVisible();
    await userEvent.click(within(current).getByText(/weitere Schritte/));
    expect(
      within(current).getByRole('link', { name: 'Kursbezug für Ziel bestätigen' }),
    ).toHaveAttribute('href', trade.target + '#trade-management-state');
    expect(within(current).getByRole('link', { name: 'Kaufwährung prüfen' })).toHaveAttribute(
      'href',
      trade.target + '#execution-dates',
    );
    expect(within(current).getByText(/SYNTHETIC · trade · deadline/)).toBeVisible();
  });

  it('keeps trades in the same product separate and removes only resolved facts on refresh', async () => {
    const positions = ['one', 'two'].map((trade_id) =>
      action(trade_id, {
        trade_id,
        product_id: 'shared',
        target: '/trade-management?trade_id=' + trade_id,
        rule_checks: [{ ...bid, status: 'UNCONFIRMED', reason: 'RULE_PRICE_BASIS_UNCONFIRMED' }],
      }),
    );
    show(positions);
    expect(await screen.findByRole('region', { name: 'Jetzt prüfen · 2' })).toBeVisible();
    vi.mocked(operationalWorkspaceApiClient.getActions).mockResolvedValue({
      generated_at: '2026-09-14T12:02:00Z',
      actions: [
        positions[0],
        {
          ...positions[1],
          action_type: 'OPEN_POSITION_MANAGEMENT',
          rule_checks: [
            {
              ...bid,
              status: 'CHECKED',
              reason: 'WARRANT_BID_CHECKED',
              source: 'GETTEX_DELAYED',
              checked_at: '2026-09-14T12:02:00Z',
              observed_at: '2026-09-14T12:01:00Z',
            },
          ],
        },
      ],
    });
    await userEvent.click(screen.getByRole('button', { name: 'Aktualisieren' }));
    expect(await screen.findByRole('region', { name: 'Jetzt prüfen · 1' })).toBeVisible();
    expect(screen.getByRole('link', { name: /Regeln öffnen/ })).toHaveAttribute(
      'href',
      positions[0].target + '#trade-management-state',
    );
    expect(screen.queryByText(/bestätigter Geldkurs fehlt/)).not.toBeInTheDocument();
  });

  it('refreshes on return without treating a failed read as resolution', async () => {
    show([
      action('alert', { action_type: 'POSITION_ALERT', alert_type: 'STOP_REACHED', trade_id: 'p' }),
    ]);
    await screen.findByText('Offener Stop-Hinweis');
    vi.mocked(operationalWorkspaceApiClient.getActions).mockRejectedValueOnce(new Error('Offline'));
    fireEvent(document, new Event('visibilitychange'));
    expect(await screen.findByRole('alert')).toHaveTextContent('Die aktuelle Lage ist ungeprüft');
    expect(screen.getByText('Offener Stop-Hinweis')).toBeVisible();
    vi.mocked(operationalWorkspaceApiClient.getActions).mockResolvedValueOnce({
      generated_at: '2026-09-14T12:06:00Z',
      actions: [],
    });
    fireEvent(document, new Event('visibilitychange'));
    expect(await screen.findByText('Aktuell keine offenen Hinweise')).toBeVisible();
    expect(screen.queryByText('Offener Stop-Hinweis')).not.toBeInTheDocument();
  });

  it('does not infer a missing BID or a user task from an indicative price or a missing cycle', async () => {
    show([
      action('data', {
        trade_id: 'trade',
        issues: [
          { kind: 'INDICATIVE', reason: 'REFERENCE_PRICE' },
          { kind: 'PURCHASE_CURRENCY', reason: 'COST_BASIS_CURRENCY_MIXED' },
        ],
        rule_checks: [{ ...bid, reason: 'NO_MATCHING_CHECK' }],
      }),
    ]);
    expect(
      await screen.findByRole('heading', { name: 'Aktuell keine persönliche Aufgabe' }),
    ).toBeVisible();
    expect(screen.getByText(/fehlt eine bestätigte Prüfung/)).toBeVisible();
    expect(screen.getByText(/Unterschiedliche Währungen/)).toBeVisible();
    expect(screen.queryByText(/bestätigter Geldkurs fehlt/)).not.toBeInTheDocument();
    expect(screen.queryByRole('region', { name: /Jetzt prüfen/ })).not.toBeInTheDocument();
  });
});
