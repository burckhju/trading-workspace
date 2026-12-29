import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { alertApiClient } from '../services/client';
import type { AlertResponse } from '../types/api';
import { TradeAlertsPanel } from './TradeAlertsPanel';

vi.mock('../services/client', () => ({
  alertApiClient: {
    forTrade: vi.fn(),
    react: vi.fn(),
    monitoringHealth: vi.fn(),
    monitoringRuntime: vi.fn(),
  },
}));

const api = vi.mocked(alertApiClient);

function entryObservation(overrides: Partial<AlertResponse> = {}): AlertResponse {
  return {
    id: 'synthetic-entry-alert',
    position_id: 'position-1',
    trade_id: 'trade-1',
    alert_type: 'INDICATIVE_ENTRY_LOSS',
    severity: 'WARNING',
    rule_key: 'synthetic-entry-episode',
    reason: 'Der beobachtete Geldkurs liegt unter dem persönlichen Bruttoeinstand.',
    observed_value: '0.48',
    threshold_value: '0.55',
    market_data_observed_at: null,
    detected_at: '2026-11-17T10:05:00Z',
    status: 'OPEN',
    resolved_at: null,
    notifications: [],
    price_context: {
      scope: 'INDICATIVE_ENTRY_V1',
      rule_version: 'indicative-entry-review-v1',
      qualified_b04: 'false',
      evaluation_mode: 'INDICATIVE_ISSUER',
      basis: 'WARRANT',
      price_type: 'BID',
      currency: 'EUR',
      provider: 'SYNTHETIC',
      provider_identity: 'SYNTHETIC-INSTRUMENT',
      observed_at: null,
      retrieved_at: '2026-11-17T10:04:00Z',
      quote_time_text: '11:03:00',
      quote_time_basis: 'DATE_AND_TIMEZONE_UNKNOWN',
      completed_sessions: '19',
      session_count_at: '2026-11-17T10:05:00Z',
      session_count_basis: 'EVALUATION_TIME',
      remaining_quantity: '2300',
    },
    ...overrides,
  };
}

describe('TradeAlertsPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.monitoringRuntime.mockResolvedValue({
      enabled: false,
      running: false,
      cycle_running: false,
      interval_seconds: 900,
      scope: 'PROCESS_LOCAL_ALL_WORKSPACES',
      price_basis: 'COMPLETED_UNDERLYING_DAILY_LOW_HIGH',
      last_cycle_started_at: null,
      last_cycle_completed_at: null,
      next_run_at: null,
      last_error: null,
      last_error_at: null,
      last_result: null,
    });
    api.monitoringHealth.mockResolvedValue({
      trade_id: 'trade-1',
      position_id: 'position-1',
      status: 'OK',
      reason: 'COMPLETED_DAILY_PRICE_FRESH',
      symbol: 'DAX.INDX',
      trading_date: '2026-09-03',
      market_data_observed_at: '2026-09-03T10:00:00Z',
      age_days: 0,
    });
  });

  it('keeps old alerts readable when reaction storage is unavailable', async () => {
    api.forTrade.mockResolvedValueOnce([entryObservation({ can_react: false, reactions: null })]);
    render(<TradeAlertsPanel tradeId="trade-1" />);
    expect(
      await screen.findByText(/Persönliche Rückmeldungen sind auf diesem Datenbankstand/),
    ).toBeInTheDocument();
    expect(screen.getByText('OPEN')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Hinweis ablehnen' })).not.toBeInTheDocument();
    expect(api.react).not.toHaveBeenCalled();
  });

  it('records only explicit reactions and keeps the alert open across reloads', async () => {
    const user = userEvent.setup();
    const seen = { kind: 'SEEN', recorded_at: '2026-11-17T10:06:00Z' } as const;
    const declined = { kind: 'DECLINED', recorded_at: '2026-11-17T10:07:00Z' } as const;
    const item = entryObservation({ can_react: true, reactions: [] });
    api.forTrade.mockResolvedValueOnce([item]);
    api.react.mockResolvedValueOnce(seen).mockResolvedValueOnce(declined);
    const first = render(<TradeAlertsPanel tradeId="trade-1" />);
    const mark = await screen.findByRole('button', { name: 'Als gesehen markieren' });
    expect(api.react).not.toHaveBeenCalled();
    await user.click(mark);
    expect(api.react).toHaveBeenCalledWith(item.trade_id, item.id, 'SEEN');
    await user.click(screen.getByRole('button', { name: 'Hinweis ablehnen' }));
    expect(api.react).toHaveBeenCalledWith(item.trade_id, item.id, 'DECLINED');
    expect(screen.getByText('OPEN')).toBeInTheDocument();
    expect(screen.getByText(/Hinweis abgelehnt ·/)).toBeInTheDocument();
    first.unmount();

    api.forTrade.mockResolvedValueOnce([
      { ...item, reactions: [seen, declined], can_react: false },
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);
    expect(await screen.findByText(/Gesehen ·/)).toBeInTheDocument();
    expect(screen.getByText(/Hinweis abgelehnt ·/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Hinweis ablehnen' })).not.toBeInTheDocument();
    expect(api.react).toHaveBeenCalledTimes(2);
  });

  it('does not imply a saved reaction after a failed request', async () => {
    api.forTrade.mockResolvedValueOnce([entryObservation({ can_react: true })]);
    api.react.mockRejectedValueOnce(new Error('synthetic'));
    const user = userEvent.setup();
    render(<TradeAlertsPanel tradeId="trade-1" />);
    const decline = await screen.findByRole('button', { name: 'Hinweis ablehnen' });
    await user.click(decline);
    expect(await screen.findByText(/Rückmeldung nicht bestätigt/)).toBeInTheDocument();
    expect(screen.queryByText(/Hinweis abgelehnt ·/)).not.toBeInTheDocument();
    expect(decline).toBeEnabled();
    expect(screen.getByText('OPEN')).toBeInTheDocument();
  });

  it('shows stock and warrant coverage separately without asserting a divergence check', async () => {
    api.forTrade.mockResolvedValue([]);
    render(<TradeAlertsPanel tradeId="trade-1" warrantQuote={<div>Produktkurs veraltet</div>} />);

    expect(await screen.findByText('Daten aktuell')).toBeInTheDocument();
    expect(screen.getByText('Produktkurs veraltet')).toBeInTheDocument();
    expect(screen.getByText(/Verlaufsabweichung: nicht beurteilbar/)).toBeInTheDocument();
    expect(api.monitoringHealth).toHaveBeenCalledOnce();
  });

  it('shows persisted alert and delivery state separately', async () => {
    api.forTrade.mockResolvedValue([
      {
        id: 'alert-1',
        position_id: 'position-1',
        trade_id: 'trade-1',
        alert_type: 'TARGET_REACHED',
        severity: 'INFO',
        rule_key: 'target-1',
        reason: 'Target 1 wurde erreicht.',
        observed_value: '125',
        threshold_value: '120',
        market_data_observed_at: '2026-09-03T10:00:00Z',
        detected_at: '2026-09-03T10:01:00Z',
        status: 'OPEN',
        resolved_at: null,
        notifications: [
          {
            id: 'notification-1',
            channel: 'TELEGRAM',
            destination_key: 'telegram_default',
            status: 'DELIVERED',
            created_at: '2026-09-03T10:01:01Z',
            last_delivery: {
              status: 'DELIVERED',
              attempted_at: '2026-09-03T10:01:02Z',
              completed_at: '2026-09-03T10:01:03Z',
              retryable: false,
              error_code: null,
              error_message: null,
            },
          },
        ],
      },
    ]);

    render(<TradeAlertsPanel tradeId="trade-1" />);

    expect(await screen.findByText('Target erreicht')).toBeInTheDocument();
    expect(screen.getByText('Target 1 wurde erreicht.')).toBeInTheDocument();
    expect(screen.getByText('TELEGRAM: zugestellt')).toBeInTheDocument();
    expect(screen.getByText('1 offen')).toBeInTheDocument();
    expect(
      screen.getByText('Kursbezug ungeklärt · historische Meldung nicht belastbar'),
    ).toBeInTheDocument();
    expect(screen.getByText('Automatische Prüfung deaktiviert')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Trade Timeline' })).not.toBeInTheDocument();
  });

  it('renders delivery failure without changing the alert state', async () => {
    api.forTrade.mockResolvedValue([
      {
        id: 'alert-1',
        position_id: 'position-1',
        trade_id: 'trade-1',
        alert_type: 'STOP_REACHED',
        severity: 'WARNING',
        rule_key: 'stop',
        reason: 'Stop wurde erreicht.',
        observed_value: '95',
        threshold_value: '100',
        market_data_observed_at: '2026-09-03T10:00:00Z',
        detected_at: '2026-09-03T10:01:00Z',
        status: 'OPEN',
        resolved_at: null,
        notifications: [
          {
            id: 'notification-1',
            channel: 'TELEGRAM',
            destination_key: 'telegram_default',
            status: 'FAILED',
            created_at: '2026-09-03T10:01:01Z',
            last_delivery: {
              status: 'FAILED',
              attempted_at: '2026-09-03T10:01:02Z',
              completed_at: '2026-09-03T10:01:03Z',
              retryable: true,
              error_code: 'TELEGRAM_TIMEOUT',
              error_message: 'timeout',
            },
          },
        ],
      },
    ]);

    render(<TradeAlertsPanel tradeId="trade-1" />);

    expect(await screen.findByText('Stop erreicht')).toBeInTheDocument();
    expect(screen.getByText('OPEN')).toBeInTheDocument();
    expect(screen.getByText('TELEGRAM: fehlgeschlagen')).toBeInTheDocument();
    expect(screen.getByText('(TELEGRAM_TIMEOUT)')).toBeInTheDocument();
    expect(
      screen.getByText('Kursbezug ungeklärt · historische Meldung nicht belastbar'),
    ).toBeInTheDocument();
  });

  it('shows Frankfurt basis prices separately from disabled automatic evaluation', async () => {
    api.forTrade.mockResolvedValue([]);
    api.monitoringHealth.mockResolvedValue({
      trade_id: 'trade-1',
      position_id: 'position-1',
      status: 'OK',
      reason: 'COMPLETED_DAILY_PRICE_CURRENT',
      symbol: 'APC',
      trading_date: '2026-09-11',
      market_data_observed_at: '2026-09-14T13:00:00Z',
      age_days: 3,
      basis: {
        underlying_id: 'basis-1',
        name: 'Example basis',
        isin: 'US0378331005',
        listing_id: 'frankfurt-listing',
        venue_mic: 'XFRA',
        currency: 'EUR',
      },
      daily_price: {
        listing_id: 'frankfurt-listing',
        trading_date: '2026-09-11',
        close: '120.12',
        low: '119.01',
        high: '122.34',
        currency: 'EUR',
        provider: 'EODHD',
        provider_symbol: 'APC',
        source_updated_at: null,
        retrieved_at: '2026-09-14T13:00:00Z',
      },
    });
    render(<TradeAlertsPanel tradeId="trade-1" />);
    expect(await screen.findByText('120,12 EUR')).toBeInTheDocument();
    expect(screen.getByText('119,01 EUR')).toBeInTheDocument();
    expect(screen.getByText('122,34 EUR')).toBeInTheDocument();
    expect(screen.getByText(/Example basis · US0378331005 · XFRA · EUR/)).toBeInTheDocument();
    expect(screen.getByText('Daten aktuell')).toBeInTheDocument();
    expect(screen.getByText('Automatische Prüfung deaktiviert')).toBeInTheDocument();
    expect(screen.getByText(/Quellenzeitpunkt: — · Abgerufen:/)).toBeInTheDocument();
  });

  it('keeps data and alerts visible if runtime diagnostics fail', async () => {
    api.forTrade.mockResolvedValue([]);
    api.monitoringRuntime.mockRejectedValue(new Error('unavailable'));
    render(<TradeAlertsPanel tradeId="trade-1" />);
    expect(await screen.findByText('Laufstatus nicht verfügbar')).toBeInTheDocument();
    expect(screen.getByText('Daten aktuell')).toBeInTheDocument();
  });
  it('keeps an issuer source clock separate from receipt and detection time', async () => {
    api.forTrade.mockResolvedValue([
      {
        id: 'issuer-alert',
        position_id: 'position-1',
        trade_id: 'trade-1',
        alert_type: 'STOP_REACHED',
        severity: 'WARNING',
        rule_key: 'CURRENT_STOP',
        reason: 'Indikativer Geldkurs unter Stop',
        observed_value: '0.94',
        threshold_value: '1.00',
        market_data_observed_at: null,
        detected_at: '2026-09-22T18:20:08Z',
        status: 'OPEN',
        resolved_at: null,
        notifications: [],
        price_context: {
          basis: 'WARRANT',
          currency: 'EUR',
          price_type: 'BID',
          provider: 'JPMORGAN',
          provider_identity: 'DE000JE7KTY8',
          observed_at: null,
          retrieved_at: '2026-09-22T18:20:04Z',
          quote_time_text: '20:18:16',
          quote_time_basis: 'DATE_AND_TIMEZONE_UNKNOWN',
          evaluation_mode: 'INDICATIVE_ISSUER',
          warning: 'QUOTE_TIMESTAMP_UNKNOWN_INDICATIVE_ANALYSIS_ONLY',
        },
      },
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);
    expect(await screen.findByText('Stop erreicht (indikative Prüfung)')).toBeInTheDocument();
    expect(screen.getByText(/Zeitangabe der Quelle: 20:18:16/)).toHaveTextContent(
      'Kursdatum und Zeitzone unbekannt',
    );
    expect(screen.getByText(/Kurszeitpunkt: nicht bekannt/)).toHaveTextContent(
      'Abgerufen: 2026-09-22T18:20:04Z',
    );
    expect(screen.getByText(/Indikative Prüfung · QUOTE_TIMESTAMP/)).toHaveTextContent(
      'Keine Orderfreigabe',
    );
  });

  it('renders B04 scope and quantity while keeping data problems and suppression separate', async () => {
    api.monitoringHealth.mockResolvedValue({
      trade_id: 'trade-1',
      position_id: 'position-1',
      status: 'MISSING',
      reason: 'SYNTHETIC_DATA_GAP',
      symbol: null,
      trading_date: null,
      market_data_observed_at: null,
      age_days: null,
    });
    api.forTrade.mockResolvedValue([
      {
        id: 'b04-alert',
        position_id: 'position-1',
        trade_id: 'trade-1',
        alert_type: 'HEBELTRADER_B04_LOSS',
        severity: 'WARNING',
        rule_key: 'synthetic-b04-episode',
        reason: 'Original-Geldkurs liegt unter dem persönlichen Bruttoeinstand.',
        observed_value: '0.48',
        threshold_value: '0.55',
        market_data_observed_at: '2026-11-17T10:00:00Z',
        detected_at: '2026-11-17T10:00:05Z',
        status: 'RESOLVED',
        resolved_at: '2026-11-17T10:01:00Z',
        price_context: {
          basis: 'WARRANT',
          currency: 'EUR',
          price_type: 'BID',
          provider: 'SYNTHETIC',
          observed_at: '2026-11-17T10:00:00Z',
          rule_version: 'hebeltrader-b04-b57-v1',
          remaining_quantity: '2300',
          completed_sessions_at_bid: '20',
        },
        notifications: [
          {
            id: 'b04-notification',
            channel: 'TELEGRAM',
            destination_key: 'synthetic',
            status: 'FAILED',
            created_at: '2026-11-17T10:00:05Z',
            last_delivery: {
              status: 'FAILED',
              attempted_at: '2026-11-17T10:01:00Z',
              completed_at: '2026-11-17T10:01:00Z',
              retryable: false,
              error_code: 'B04_POSITION_CLOSED',
              error_message:
                'Effektive Ausführungen belegen Vollverkauf; B04-Zustellung unterdrückt.',
            },
          },
        ],
      },
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);
    expect(
      await screen.findByText('Hebeltrader · Verlust nach 20 Basiswertsitzungen'),
    ).toBeInTheDocument();
    expect(screen.getByText('Regel: B04/B57 · hebeltrader-b04-b57-v1')).toBeInTheDocument();
    expect(screen.getByText(/Restmenge bei Auslösung: 2300/)).toHaveTextContent(
      'Abgeschlossene Basiswertsitzungen zur Geldkurszeit: 20',
    );
    expect(screen.getByText('Original-Geldkurs')).toBeInTheDocument();
    expect(screen.getByText('Persönlicher Bruttoeinstand je Stück')).toBeInTheDocument();
    expect(screen.getByText('Daten fehlen')).toBeInTheDocument();
    expect(screen.getByText(/TELEGRAM: Versand unterdrückt/)).toHaveTextContent('Vollverkauf');
    expect(screen.queryByText('TELEGRAM: zugestellt')).not.toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /kaufen|verkaufen|ausführen/i }),
    ).not.toBeInTheDocument();
    expect(api.forTrade).toHaveBeenCalledTimes(1);
  });

  it.each(['SOURCE_BID', 'INDICATIVE_ISSUER'])(
    'keeps %s entry observations separate from qualified B04 and original time evidence',
    async (evaluationMode) => {
      const alert = entryObservation();
      api.forTrade.mockResolvedValue([
        { ...alert, price_context: { ...alert.price_context, evaluation_mode: evaluationMode } },
      ]);

      render(<TradeAlertsPanel tradeId="trade-1" />);

      expect(
        await screen.findByText('Indikativ · Kurs unter persönlichem Bruttoeinstand'),
      ).toBeInTheDocument();
      expect(screen.getByText(/Teilumfang: Indikative Einstandsbeobachtung/)).toHaveTextContent(
        'indicative-entry-review-v1',
      );
      expect(screen.getByText(/B58-Qualifikation nicht belegt/)).toHaveTextContent(
        'keine B04/B57-Verlustepisode',
      );
      expect(screen.getByText('Beobachteter Geldkurs · indikativ')).toBeInTheDocument();
      expect(screen.getByText('0,48')).toBeInTheDocument();
      expect(screen.getByText('Persönlicher Bruttoeinstand je Stück')).toBeInTheDocument();
      expect(screen.getByText('0,55')).toBeInTheDocument();
      expect(screen.getByText(/Abgeschlossene Basiswertsitzungen: 19/)).toHaveTextContent(
        'zum Prüfzeitpunkt',
      );
      expect(screen.getByText(/Kurszeitpunkt: nicht bekannt/)).toHaveTextContent(
        'Abgerufen: 2026-11-17T10:04:00Z',
      );
      expect(screen.getByText(/Zeitangabe der Quelle: 11:03:00/)).toHaveTextContent(
        'Kursdatum und Zeitzone unbekannt',
      );
      expect(screen.queryByText('Original-Geldkurs')).not.toBeInTheDocument();
      expect(screen.queryByText(/^Regel: B04\/B57/)).not.toBeInTheDocument();
      expect(screen.queryByText(/zur Original-Geldkurszeit/)).not.toBeInTheDocument();
    },
  );

  it('uses the declared BID session time without replacing it by the reminder session count', async () => {
    const alert = entryObservation();
    api.forTrade.mockResolvedValue([
      {
        ...alert,
        price_context: {
          ...alert.price_context,
          evaluation_mode: 'SOURCE_BID',
          observed_at: '2026-11-17T10:00:00Z',
          session_count_at: '2026-11-17T10:00:00Z',
          session_count_basis: 'ORIGINAL_BID',
          review_completed_sessions: '20',
          review_session_count_at: '2026-11-17T10:05:00Z',
        },
      },
    ]);

    render(<TradeAlertsPanel tradeId="trade-1" />);

    expect(await screen.findByText(/Abgeschlossene Basiswertsitzungen: 19/)).toHaveTextContent(
      'zur Original-Geldkurszeit · Stand: 2026-11-17T10:00:00Z',
    );
    expect(screen.queryByText(/Abgeschlossene Basiswertsitzungen: 20/)).not.toBeInTheDocument();
  });

  it('does not extend an old suspended status point from a recent capture time', async () => {
    const alert = entryObservation();
    api.forTrade.mockResolvedValue([
      {
        ...alert,
        price_context: {
          ...alert.price_context,
          source_status_point: 'SUSPENDED',
          source_status_observed_at: '2026-11-16T09:00:00Z',
          source_status_captured_at: '2026-11-17T10:04:00Z',
          status_validity: 'NOT_ESTABLISHED',
        },
      },
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);

    expect(await screen.findByText('Letzter belegter Statuspunkt: SUSPENDED')).toBeInTheDocument();
    expect(screen.getByText(/Originalstatuszeit: 2026-11-16T09:00:00Z/)).toHaveTextContent(
      'Erfasst: 2026-11-17T10:04:00Z',
    );
    expect(screen.getByText('Fortgeltung nicht belegt.')).toBeInTheDocument();
    expect(
      screen.queryByText(/Aktueller Marktstatus|aktuell SUSPENDED|aktuell gesperrt/),
    ).not.toBeInTheDocument();
  });

  it.each(['POSITION_REVIEW_DUE', 'POSITION_DATA_UNAVAILABLE'] as const)(
    'renders %s as a price-free persisted notice and only uses existing reads',
    async (alertType) => {
      const alert = entryObservation();
      api.forTrade.mockResolvedValue([
        {
          ...alert,
          alert_type: alertType,
          observed_value: null,
          threshold_value: null,
          reason: 'Synthetischer Anlass des gespeicherten Hinweises.',
          price_context: {
            ...alert.price_context,
            price_type: null,
            review_completed_sessions: '20',
            review_session_count_at: '2026-11-17T10:05:00Z',
            data_problem_reasons:
              alertType === 'POSITION_DATA_UNAVAILABLE' ? 'QUOTE_MISSING,CURRENCY_MISSING' : null,
          },
        },
      ]);

      render(<TradeAlertsPanel tradeId="trade-1" />);

      expect(
        await screen.findByText(
          alertType === 'POSITION_REVIEW_DUE'
            ? 'Prüfhinweis · 20 Basiswertsitzungen abgeschlossen'
            : 'Datenproblem · Einstandsbeobachtung nicht auswertbar',
        ),
      ).toBeInTheDocument();
      if (alertType === 'POSITION_REVIEW_DUE') {
        expect(
          screen.getByText(/Abgeschlossene Basiswertsitzungen zum Prüfzeitpunkt: 20/),
        ).toHaveTextContent('Stand: 2026-11-17T10:05:00Z');
        expect(screen.getByText(/Kalenderbasierter Prüfhinweis/)).toHaveTextContent(
          'keinen Verlust',
        );
      } else {
        expect(screen.getByText(/Ein bestehender Verlusthinweis bleibt/)).toBeInTheDocument();
        expect(screen.getByText('QUOTE_MISSING,CURRENCY_MISSING')).toBeInTheDocument();
      }
      expect(screen.queryByText('Beobachtet')).not.toBeInTheDocument();
      expect(screen.queryByText('Schwelle')).not.toBeInTheDocument();
      expect(screen.queryByText('Original-Geldkurs')).not.toBeInTheDocument();
      expect(screen.queryByText('Persönlicher Bruttoeinstand je Stück')).not.toBeInTheDocument();
      expect(screen.queryByText('Marktdaten')).not.toBeInTheDocument();
      expect(screen.queryByText('0')).not.toBeInTheDocument();
      expect(screen.queryByText('NaN')).not.toBeInTheDocument();
      expect(screen.queryByText(/Kursbezug ungeklärt/)).not.toBeInTheDocument();
      expect(screen.queryByRole('button')).not.toBeInTheDocument();
      expect(api.forTrade).toHaveBeenCalledExactlyOnceWith('trade-1', expect.any(AbortSignal));
      expect(api.monitoringHealth).toHaveBeenCalledExactlyOnceWith(
        'trade-1',
        expect.any(AbortSignal),
      );
      expect(api.monitoringRuntime).toHaveBeenCalledExactlyOnceWith(expect.any(AbortSignal));
    },
  );

  it('keeps an existing entry observation visible next to a separate data problem', async () => {
    api.forTrade.mockResolvedValue([
      entryObservation(),
      entryObservation({
        id: 'synthetic-data-alert',
        alert_type: 'POSITION_DATA_UNAVAILABLE',
        observed_value: null,
        threshold_value: null,
        reason: 'Eine spätere Kurslieferung fehlt.',
        detected_at: '2026-11-17T10:10:00Z',
      }),
    ]);

    render(<TradeAlertsPanel tradeId="trade-1" />);

    const loss = await screen.findByText('Indikativ · Kurs unter persönlichem Bruttoeinstand');
    const data = screen.getByText('Datenproblem · Einstandsbeobachtung nicht auswertbar');
    expect(screen.getByText('2 offen')).toBeInTheDocument();
    expect(within(loss.closest('li')!).getByText('0,48')).toBeInTheDocument();
    expect(within(loss.closest('li')!).getByText('OPEN')).toBeInTheDocument();
    expect(within(data.closest('li')!).queryByText('0,48')).not.toBeInTheDocument();
    expect(
      within(data.closest('li')!).getByText('Eine spätere Kurslieferung fehlt.'),
    ).toBeInTheDocument();
  });

  it('does not convert a missing numeric value into a zero price', async () => {
    api.forTrade.mockResolvedValue([
      entryObservation({ observed_value: null, threshold_value: null }),
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);

    const loss = await screen.findByText('Indikativ · Kurs unter persönlichem Bruttoeinstand');
    const row = within(loss.closest('li')!);
    expect(row.queryByText('0')).not.toBeInTheDocument();
    expect(row.getAllByText('—')).toHaveLength(3);
  });

  it.each([
    ['RULE_POSITION_CLOSED', true],
    ['RULE_ALERT_RESOLVED', true],
    ['RULE_TRADE_MISSING', true],
    ['RULE_TRANSPORT_ERROR', false],
    ['REVIEW_POSITION_CLOSED', true],
    ['REVIEW_ALERT_RESOLVED', true],
    ['REVIEW_ALERT_INVALIDATED', true],
    ['REVIEW_TRADE_CANCELLED', true],
    ['REVIEW_TRADE_MISSING', true],
    ['REVIEW_DEADLINE_INPUTS_UNAVAILABLE', true],
    ['REVIEW_TRANSPORT_ERROR', false],
  ] as const)(
    'renders delivery outcome %s without inventing recovery',
    async (errorCode, suppressed) => {
      api.forTrade.mockResolvedValue([
        entryObservation({
          notifications: [
            {
              id: 'synthetic-notification',
              channel: 'TELEGRAM',
              destination_key: 'synthetic',
              status: 'FAILED',
              created_at: '2026-11-17T10:05:00Z',
              last_delivery: {
                status: 'FAILED',
                attempted_at: '2026-11-17T10:06:00Z',
                completed_at: '2026-11-17T10:06:00Z',
                retryable: !suppressed,
                error_code: errorCode,
                error_message: 'Synthetischer Zustellgrund.',
              },
            },
          ],
        }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);

      expect(
        await screen.findByText(
          suppressed
            ? 'TELEGRAM: Versand unterdrückt · Synthetischer Zustellgrund.'
            : 'TELEGRAM: fehlgeschlagen',
        ),
      ).toBeInTheDocument();
      expect(screen.getByText('OPEN')).toBeInTheDocument();
      expect(screen.queryByText('TELEGRAM: zugestellt')).not.toBeInTheDocument();
    },
  );

  it.each([
    [
      'LEGACY_RULE_PRICE_BASIS_UNCONFIRMED',
      'Der historische Regelkursbezug wurde nicht bestätigt',
      'Die bisherige Risikokonfiguration oder Identität wurde abgelöst',
    ],
    [
      'RISK_CONFIGURATION_OR_IDENTITY_SUPERSEDED',
      'Die bisherige Risikokonfiguration oder Identität wurde abgelöst',
      'Der historische Regelkursbezug wurde nicht bestätigt',
    ],
  ])(
    'explains the supplied invalidation reason %s and preserves its evidence',
    async (reason, explanation, unrelatedExplanation) => {
      const user = userEvent.setup();
      api.forTrade.mockResolvedValue([
        entryObservation({
          alert_type: 'RISK_TREND_CHANGED',
          status: 'INVALIDATED',
          invalidation_reason: reason,
        }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);

      expect(await screen.findByText(new RegExp(explanation))).toHaveTextContent(
        'Ursprüngliche Angaben bleiben zur Nachvollziehbarkeit erhalten.',
      );
      expect(screen.queryByText(new RegExp(unrelatedExplanation))).not.toBeInTheDocument();
      expect(screen.queryByText(/durch (eine )?neue Bewertung ungültig/)).not.toBeInTheDocument();
      expect(screen.getByText('Ungültig')).toBeInTheDocument();
      expect(screen.getByText('0 offen')).toBeInTheDocument();
      expect(screen.getByText('0,48')).toBeInTheDocument();
      expect(screen.getByText('0,55')).toBeInTheDocument();
      expect(screen.getByText(/Quelle: SYNTHETIC · SYNTHETIC-INSTRUMENT/)).toBeInTheDocument();
      expect(screen.getByText(/Kurszeitpunkt: nicht bekannt/)).toHaveTextContent(
        'Abgerufen: 2026-11-17T10:04:00Z',
      );
      expect(
        screen.getByText('Der beobachtete Geldkurs liegt unter dem persönlichen Bruttoeinstand.'),
      ).toBeInTheDocument();
      const summary = screen.getByText('Invalidierungsgrund anzeigen');
      expect(summary.closest('details')).not.toHaveAttribute('open');
      await user.click(summary);
      expect(summary.closest('details')).toHaveAttribute('open');
      expect(screen.getByText(reason)).toBeVisible();
      expect(api.forTrade).toHaveBeenCalledTimes(1);
      expect(api.monitoringHealth).toHaveBeenCalledTimes(1);
      expect(api.monitoringRuntime).toHaveBeenCalledTimes(1);
    },
  );

  it.each<AlertResponse['alert_type']>([
    'STOP_REACHED',
    'HEBELTRADER_B04_LOSS',
    'INDICATIVE_ENTRY_LOSS',
    'PRODUCT_DEADLINE_REVIEW',
  ])('keeps an unknown invalidation reason neutral for %s', async (alertType) => {
    api.forTrade.mockResolvedValue([
      entryObservation({
        alert_type: alertType,
        status: 'INVALIDATED',
        invalidation_reason: 'OWNER_BASIS_CHANGED',
      }),
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);

    expect(
      await screen.findByText(
        /Diese Meldung ist ungültig. Ein näherer Invalidierungsgrund ist nicht belegt./,
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/durch (eine )?neue Bewertung ungültig/)).not.toBeInTheDocument();
    expect(
      screen.queryByText(/historische Regelkursbezug wurde nicht bestätigt/),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Risikokonfiguration oder Identität wurde abgelöst/),
    ).not.toBeInTheDocument();
    expect(screen.getByText('OWNER_BASIS_CHANGED')).toBeInTheDocument();
  });

  it.each([undefined, null, ''])(
    'explains INVALIDATED without inventing a missing reason (%s)',
    async (reason) => {
      api.forTrade.mockResolvedValue([
        entryObservation({ status: 'INVALIDATED', invalidation_reason: reason }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);

      expect(
        await screen.findByText(/Ein näherer Invalidierungsgrund ist nicht belegt/),
      ).toBeInTheDocument();
      expect(screen.queryByText('Invalidierungsgrund anzeigen')).not.toBeInTheDocument();
      expect(screen.getByText('Ungültig')).toBeInTheDocument();
      expect(screen.getByText('0 offen')).toBeInTheDocument();
    },
  );

  it.each(['OPEN', 'RESOLVED'] as const)(
    'does not infer invalidation from a reason on a %s alert',
    async (status) => {
      api.forTrade.mockResolvedValue([
        entryObservation({
          status,
          resolved_at: status === 'RESOLVED' ? '2026-11-17T10:10:00Z' : null,
          invalidation_reason: 'LEGACY_RULE_PRICE_BASIS_UNCONFIRMED',
        }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);

      expect(await screen.findByText(status)).toBeInTheDocument();
      expect(screen.getByText(status === 'OPEN' ? '1 offen' : '0 offen')).toBeInTheDocument();
      expect(screen.queryByText('Ungültig')).not.toBeInTheDocument();
      expect(screen.queryByText('Invalidierungsgrund anzeigen')).not.toBeInTheDocument();
      expect(
        screen.queryByText(/historische Regelkursbezug wurde nicht bestätigt/),
      ).not.toBeInTheDocument();
      expect(
        screen.queryByText(/Kurserholung|vollständig verkauft|quittiert/i),
      ).not.toBeInTheDocument();
    },
  );

  it.each([
    ['PENDING', 'Versand unterdrückt: Meldung ungültig'],
    ['DELIVERED', 'TELEGRAM: zugestellt'],
    ['FAILED', 'TELEGRAM: fehlgeschlagen'],
  ] as const)('keeps %s delivery independent of invalidation', async (status, label) => {
    api.forTrade.mockResolvedValue([
      entryObservation({
        status: 'INVALIDATED',
        invalidation_reason: 'RISK_CONFIGURATION_OR_IDENTITY_SUPERSEDED',
        notifications: [
          {
            id: 'synthetic-notification',
            channel: 'TELEGRAM',
            destination_key: 'synthetic',
            status,
            created_at: '2026-11-17T10:05:00Z',
            last_delivery: null,
          },
        ],
      }),
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);

    expect(await screen.findByText(label)).toBeInTheDocument();
    expect(screen.getByText('Ungültig')).toBeInTheDocument();
    expect(screen.getByText('0 offen')).toBeInTheDocument();
    expect(screen.queryByText('TELEGRAM: ausstehend')).not.toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /erneut|quittieren|senden/i }),
    ).not.toBeInTheDocument();
  });

  it('shows a V2 delayed shared clock and assumed unit history without calling it an original BID clock', async () => {
    const alert = entryObservation();
    api.forTrade.mockResolvedValue([
      {
        ...alert,
        price_context: {
          ...alert.price_context,
          scope: 'INDICATIVE_ENTRY_V2',
          rule_version: 'indicative-entry-review-v2',
          evaluation_mode: 'DELAYED_SOURCE_BID',
          source_quote_at: '2026-11-17T09:45:00Z',
          source_time_basis: 'SHARED_QUOTE_TIME',
          source_freshness: 'WITHIN_1800_SECONDS',
          product_scale_quality: 'CURRENT_UNIT_HISTORY_ASSUMED',
          history_continuity_assumed: 'true',
          session_count_basis: 'SHARED_QUOTE_TIME',
          session_count_at: '2026-11-17T09:45:00Z',
        },
      },
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);
    const title = await screen.findByText('Indikativ · Kurs unter persönlichem Bruttoeinstand');
    const row = within(title.closest('li')!);
    expect(
      row.getByText('Gemeinsame Kurszeit der Quelle; keine eigene BID-Zeit'),
    ).toBeInTheDocument();
    expect(row.getByText('Verzögert · bis 1.800 Sekunden bei Bewertung')).toBeInTheDocument();
    expect(
      row.getByText(/Aktuelle Produkteinheit; historische Kontinuität angenommen/),
    ).toBeInTheDocument();
    expect(row.getByText(/Abgeschlossene Basiswertsitzungen: 19/)).toHaveTextContent(
      'zur gemeinsamen Kurszeit der Quelle',
    );
    expect(row.getByText(/Original-Geldkurszeit: nicht bekannt/)).toBeInTheDocument();
    expect(row.queryByText('Original-Geldkurs')).not.toBeInTheDocument();
  });

  it.each(['REVIEW_RECOVERY_EVIDENCE_WEAKER', 'REVIEW_RECOVERY_SOURCE_NOT_COMPARABLE'])(
    'preserves the loss alongside the explicit recovery blocker %s',
    async (reason) => {
      const alert = entryObservation();
      api.forTrade.mockResolvedValue([
        alert,
        entryObservation({
          id: 'synthetic-blocked-recovery',
          alert_type: 'POSITION_DATA_UNAVAILABLE',
          observed_value: null,
          threshold_value: null,
          price_context: {
            ...alert.price_context,
            scope: 'INDICATIVE_ENTRY_V2',
            data_problem_reasons: reason,
          },
        }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);
      expect(await screen.findByText('2 offen')).toBeInTheDocument();
      expect(
        screen.getByText(
          reason === 'REVIEW_RECOVERY_EVIDENCE_WEAKER'
            ? 'Der spätere Kurs hat eine schwächere Belegqualität und beendet den bestehenden Verlusthinweis nicht.'
            : 'Die spätere Kursquelle ist für eine Entwarnung nicht vergleichbar. Der Verlusthinweis bleibt offen.',
        ),
      ).toBeInTheDocument();
      expect(screen.getAllByText('OPEN')).toHaveLength(2);
      expect(screen.queryByText('RESOLVED')).not.toBeInTheDocument();
    },
  );

  it.each([
    ['WARNING_DUE', 'Vorwarnung zur dokumentierten Sitzung vor dem Produkttermin'],
    ['EXIT_SESSION_STARTED', 'Dokumentierter Termintag hat begonnen'],
    ['CALENDAR_SESSION_ENDED', 'Dokumentierte Kalendersitzung am Termintag ist beendet'],
  ])(
    'shows %s as a price-free day reminder with an unverified product cutoff',
    async (stage, label) => {
      api.forTrade.mockResolvedValue([
        entryObservation({
          alert_type: 'PRODUCT_DEADLINE_REVIEW',
          reason: 'Synthetische Kalendererinnerung.',
          observed_value: null,
          threshold_value: null,
          price_context: {
            scope: 'DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1',
            rule_version: 'product-deadline-review-v1',
            deadline_stage: stage,
            relevant_product_date: '2027-01-15',
            last_trading_on: '2027-01-15',
            exit_venue_mic: 'XSYN',
            exit_session_date: '2027-01-15',
            exit_session_opens_at: '2027-01-15T08:00:00Z',
            calendar_session_closes_at: '2027-01-15T21:00:00Z',
            product_cutoff_status: 'UNVERIFIED',
            qualified_b05: 'false',
          },
        }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);
      const title = await screen.findByText('Produkttermin · Kalendererinnerung');
      const row = within(title.closest('li')!);
      expect(row.getByText(label)).toBeInTheDocument();
      expect(
        row.getByText(/Produktbezogene letzte Handelsuhrzeit nicht verifiziert/),
      ).toHaveTextContent('keine ausführbare Produktfrist');
      expect(row.getByText(/Unabhängig von einer aktuellen BID-Verfügbarkeit/)).toBeInTheDocument();
      expect(row.queryByText('Beobachtet')).not.toBeInTheDocument();
      expect(row.queryByText('Marktdaten')).not.toBeInTheDocument();
      expect(row.queryByText(/Kurszeitpunkt:/)).not.toBeInTheDocument();
      expect(row.queryByText('0')).not.toBeInTheDocument();
      expect(row.queryByRole('button')).not.toBeInTheDocument();
      expect(api.forTrade).toHaveBeenCalledOnce();
    },
  );

  it('keeps a product deadline data gap distinct from a missing entry quote', async () => {
    api.forTrade.mockResolvedValue([
      entryObservation({
        alert_type: 'POSITION_DATA_UNAVAILABLE',
        reason: 'Synthetischer fehlender Produkttermin.',
        observed_value: null,
        threshold_value: null,
        price_context: {
          scope: 'DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1',
          rule_version: 'product-deadline-review-v1',
          data_problem_reasons: 'SYNTHETIC_PRODUCT_DATE_MISSING',
        },
      }),
    ]);
    render(<TradeAlertsPanel tradeId="trade-1" />);
    const title = await screen.findByText(
      'Datenproblem · Produkttermin-Erinnerung nicht auswertbar',
    );
    const row = within(title.closest('li')!);
    expect(
      row.getByText('Datenlage: Produkttermin-Erinnerung nicht beurteilbar'),
    ).toBeInTheDocument();
    expect(row.getByText('SYNTHETIC_PRODUCT_DATE_MISSING')).toBeInTheDocument();
    expect(row.queryByText(/Teilumfang: Indikative Einstandsbeobachtung/)).not.toBeInTheDocument();
    expect(row.queryByText(/Quelle:/)).not.toBeInTheDocument();
  });

  it.each([
    ['WARNING_DAY_REACHED', 'Lokaler Kalendertag der Vorwarnung erreicht'],
    ['DEADLINE_DAY_REACHED', 'Dokumentierter Produkttermin erreicht · tagesgenau'],
    ['DEADLINE_DAY_PASSED', 'Dokumentierter Produkttermin liegt in der Vergangenheit · tagesgenau'],
  ])(
    'keeps %s as a calendar date without inventing opening, close or midnight',
    async (stage, label) => {
      api.forTrade.mockResolvedValue([
        entryObservation({
          alert_type: 'PRODUCT_DEADLINE_REVIEW',
          reason: 'Synthetische tagesgenaue Erinnerung.',
          observed_value: null,
          threshold_value: null,
          price_context: {
            scope: 'DOCUMENTED_PRODUCT_DEADLINE_REVIEW_V1',
            rule_version: 'product-deadline-review-v1',
            deadline_stage: stage,
            calendar_precision: 'DAY_ONLY',
            calendar_calculation_scope: 'DAY_ONLY_CALENDAR_REVIEW',
            scheduled_on: '2027-01-15',
            warning_session_date: '2027-01-14',
            exit_session_date: '2027-01-15',
            exit_venue_mic: 'XSYN',
          },
        }),
      ]);
      render(<TradeAlertsPanel tradeId="trade-1" />);
      const title = await screen.findByText('Produkttermin · Kalendererinnerung');
      const row = within(title.closest('li')!);
      expect(row.getByText(label)).toBeInTheDocument();
      expect(row.getByText('Lokaler Kalendertag des Anlasses: 2027-01-15')).toBeInTheDocument();
      expect(
        row.getByText(/Der Tageskalender belegt keine Eröffnungs- oder Schlussuhrzeit/),
      ).toBeInTheDocument();
      expect(row.queryByText('Dokumentierter Sitzungsbeginn')).not.toBeInTheDocument();
      expect(row.queryByText('Dokumentiertes Sitzungsende')).not.toBeInTheDocument();
      expect(row.queryByText(/00:00/)).not.toBeInTheDocument();
      expect(row.queryByText('Marktdaten')).not.toBeInTheDocument();
    },
  );
});
