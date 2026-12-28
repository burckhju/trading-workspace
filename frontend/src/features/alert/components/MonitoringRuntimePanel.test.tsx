import { act, cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { alertApiClient } from "../services/client";
import type { MonitoringRuntimeStatusResponse } from "../types/api";
import { MonitoringRuntimePanel } from "./MonitoringRuntimePanel";

vi.mock("../services/client", () => ({
  alertApiClient: { monitoringRuntime: vi.fn() },
}));

const value: MonitoringRuntimeStatusResponse = {
  enabled: true,
  running: true,
  cycle_running: false,
  interval_seconds: 900,
  scope: "PROCESS_LOCAL_ALL_WORKSPACES",
  price_basis: "COMPLETED_UNDERLYING_DAILY_LOW_HIGH",
  last_cycle_started_at: "2026-09-14T13:00:00Z",
  last_cycle_completed_at: "2026-09-14T13:00:10Z",
  next_run_at: "2026-09-14T13:15:10Z",
  last_error: null,
  last_error_at: null,
  last_result: {
    positions_seen: 52,
    positions_checked: 50,
    subject_errors: 2,
    rules_evaluated: 100,
  },
};

describe("MonitoringRuntimePanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(alertApiClient.monitoringRuntime).mockReset();
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
  });

  it("keeps an unconfirmed override separate from plan evidence and closed trading", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...value,
      last_rule_checks: [
        {
          trade_id: "x",
          rule_key: "CURRENT_STOP",
          status: "BLOCKED",
          reason: "RULE_PRICE_BASIS_UNCONFIRMED",
          threshold: "2",
          plan_version_id: "plan-a",
          plan_basis: "WARRANT",
          plan_currency: "EUR",
          management_event_id: "change-b",
        },
        {
          trade_id: "x",
          rule_key: "CURRENT_TARGET",
          status: "DEFERRED",
          reason: "WARRANT_TRADING_CLOSED",
          threshold: "4",
          currency: "EUR",
          basis: "WARRANT",
        },
      ],
    });
    render(<MonitoringRuntimePanel tradeId="x" />);
    expect(await screen.findByText(/fehlt die Bestätigung/)).toBeVisible();
    expect(screen.getByText(/Ziel-Prüfung · Optionsschein/)).toBeVisible();
    expect(
      screen.getByText(/Nicht geprüft · Handel geschlossen/),
    ).toBeVisible();
    expect(
      screen.getByText(/Wirksame Änderung · change-b/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Planversion · plan-a/)).toBeInTheDocument();
    expect(screen.queryByText(/Geprüft · Beobachtet/)).toBeNull();
  });

  it("distinguishes an unevaluated rule from a checked price", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...value,
      last_rule_checks: [
        {
          trade_id: "target-trade",
          rule_key: "CURRENT_STOP",
          basis: "WARRANT",
          threshold: "1",
          currency: "EUR",
          status: "STALE",
          reason: "WARRANT_QUOTE_STALE",
          observed_value: "0.5",
        },
        {
          trade_id: "target-trade",
          rule_key: "CURRENT_TARGET",
          basis: "WARRANT",
          threshold: "3",
          currency: "EUR",
          status: "AVAILABLE",
          reason: "WARRANT_BID_CHECKED",
          observed_value: "2",
        },
      ],
    });
    render(<MonitoringRuntimePanel tradeId="target-trade" />);
    expect(
      await screen.findByText(/Schwelle: 1 EUR · Nicht geprüft/),
    ).toBeVisible();
    expect(
      screen.getByText(/Schwelle: 3 EUR · Geprüft · Beobachtet: 2/),
    ).toBeVisible();
    expect(screen.queryByText(/Beobachtet: 0.5/)).not.toBeInTheDocument();
  });

  it("shows scheduled closure as a paused rule, not a checked price or data failure", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...value,
      last_result: {
        positions_seen: 1,
        positions_checked: 0,
        rules_evaluated: 0,
        deferred_market_closed: 1,
      },
      last_rule_checks: [
        {
          trade_id: "target-trade",
          rule_key: "CURRENT_STOP",
          basis: "WARRANT",
          threshold: "1",
          currency: "EUR",
          status: "DEFERRED",
          reason: "GETTEX_SCHEDULED_CLOSURE_LAST_AVAILABLE_QUOTE",
        },
      ],
    });
    render(<MonitoringRuntimePanel tradeId="target-trade" />);
    expect(
      await screen.findByText(
        "Prüfung aktiv · Kursregeln am handelsfreien Tag zurückgestellt",
      ),
    ).toBeVisible();
    expect(screen.getByText(/Nicht geprüft · Handelsfreier Tag/)).toBeVisible();
    expect(
      screen.queryByText(/Daten- oder Regelfehler im letzten Durchlauf/),
    ).not.toBeInTheDocument();
  });

  it("updates the saved monitoring result without a click or an activation command", async () => {
    vi.useFakeTimers();
    vi.mocked(alertApiClient.monitoringRuntime)
      .mockResolvedValueOnce(value)
      .mockResolvedValue({
        ...value,
        last_cycle_completed_at: "2026-09-14T13:15:20Z",
        last_result: {
          positions_seen: 52,
          positions_checked: 52,
          subject_errors: 0,
          rules_evaluated: 104,
        },
      });
    render(<MonitoringRuntimePanel />);
    await act(async () => Promise.resolve());
    expect(
      screen.getByText(
        "Prüfung aktiv · Daten- oder Regelfehler im letzten Durchlauf",
      ),
    ).toBeInTheDocument();

    await act(async () => vi.advanceTimersByTimeAsync(15_000));

    expect(screen.getByText("Automatische Prüfung aktiv")).toBeInTheDocument();
    expect(
      screen.getByText(
        /52 von 52 Positionen mit Kursdaten geprüft; 104 Regeln/,
      ),
    ).toBeVisible();
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledTimes(2);
    expect(alertApiClient.monitoringRuntime).toHaveBeenNthCalledWith(
      2,
      expect.any(AbortSignal),
    );
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("waits for a slow read to finish before scheduling another read", async () => {
    vi.useFakeTimers();
    let finish: ((result: MonitoringRuntimeStatusResponse) => void) | undefined;
    vi.mocked(alertApiClient.monitoringRuntime)
      .mockReturnValueOnce(
        new Promise((resolve) => {
          finish = resolve;
        }),
      )
      .mockResolvedValue(value);
    const view = render(<MonitoringRuntimePanel />);
    await act(async () => vi.advanceTimersByTimeAsync(9_000));
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledOnce();
    await act(async () => {
      finish?.(value);
      await Promise.resolve();
    });
    await act(async () => vi.advanceTimersByTimeAsync(14_999));
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledOnce();
    await act(async () => vi.advanceTimersByTimeAsync(1));
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledTimes(2);

    view.unmount();
    await act(async () => vi.advanceTimersByTimeAsync(30_000));
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledTimes(2);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("removes an earlier status after a read failure and automatically recovers", async () => {
    vi.useFakeTimers();
    vi.mocked(alertApiClient.monitoringRuntime)
      .mockResolvedValueOnce(value)
      .mockRejectedValueOnce(new Error("synthetic status read failure"))
      .mockResolvedValue(value);
    render(<MonitoringRuntimePanel />);
    await act(async () => Promise.resolve());
    expect(
      screen.getByText(/50 von 52 Positionen mit Kursdaten geprüft/),
    ).toBeInTheDocument();
    await act(async () => vi.advanceTimersByTimeAsync(15_000));

    expect(screen.getByText("Laufstatus nicht verfügbar")).toBeInTheDocument();
    expect(
      screen.queryByText(/50 von 52 Positionen mit Kursdaten geprüft/),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("region", { name: "Indikative Einstandsbeobachtung" }),
    ).not.toBeInTheDocument();

    await act(async () => vi.advanceTimersByTimeAsync(15_000));
    expect(
      screen.queryByText("Laufstatus nicht verfügbar"),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(/50 von 52 Positionen mit Kursdaten geprüft/),
    ).toBeInTheDocument();
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledTimes(3);
  });

  it("bounds a stalled status read and retries after the passive polling interval", async () => {
    vi.useFakeTimers();
    vi.mocked(alertApiClient.monitoringRuntime)
      .mockImplementationOnce(
        (signal) =>
          new Promise((_resolve, reject) => {
            signal?.addEventListener("abort", () =>
              reject(new DOMException("Aborted", "AbortError")),
            );
          }),
      )
      .mockResolvedValue(value);
    render(<MonitoringRuntimePanel />);
    await act(async () => vi.advanceTimersByTimeAsync(10_000));

    expect(screen.getByText("Laufstatus nicht verfügbar")).toBeInTheDocument();
    expect(
      vi.mocked(alertApiClient.monitoringRuntime).mock.calls[0][0]?.aborted,
    ).toBe(true);
    await act(async () => vi.advanceTimersByTimeAsync(14_999));
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledOnce();
    await act(async () => vi.advanceTimersByTimeAsync(1));
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledTimes(2);
    expect(
      screen.queryByText("Laufstatus nicht verfügbar"),
    ).not.toBeInTheDocument();
  });

  it("aborts on unmount and ignores a late result without leaving a timer", async () => {
    vi.useFakeTimers();
    let finish: ((result: MonitoringRuntimeStatusResponse) => void) | undefined;
    vi.mocked(alertApiClient.monitoringRuntime).mockReturnValueOnce(
      new Promise((resolve) => {
        finish = resolve;
      }),
    );
    const view = render(<MonitoringRuntimePanel />);
    const signal = vi.mocked(alertApiClient.monitoringRuntime).mock.calls[0][0];

    view.unmount();
    expect(signal?.aborted).toBe(true);
    await act(async () => {
      finish?.(value);
      await Promise.resolve();
    });
    await act(async () => vi.advanceTimersByTimeAsync(60_000));

    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledOnce();
    expect(vi.getTimerCount()).toBe(0);
  });

  it("makes incomplete coverage visible despite a running scheduler", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue(value);
    render(<MonitoringRuntimePanel />);
    expect(
      await screen.findByText(
        "Prüfung aktiv · Daten- oder Regelfehler im letzten Durchlauf",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /50 von 52 Positionen mit Kursdaten geprüft; 100 Regeln/,
      ),
    ).toBeInTheDocument();
  });

  it("does not show an earlier completed cycle as recovery from a current failure", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...value,
      last_error: "MONITORING_CYCLE_FAILED",
      last_error_at: "2026-09-14T13:15:11Z",
    });
    render(<MonitoringRuntimePanel />);
    expect(
      await screen.findByText("Letzter Prüfdurchlauf fehlgeschlagen"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Zähler zeigen, soweit vorhanden, den vorherigen abgeschlossenen/,
      ),
    ).toBeInTheDocument();
  });

  it("does not interpret enabled configuration as a started runner", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...value,
      running: false,
      last_result: null,
    });
    render(<MonitoringRuntimePanel />);
    expect(
      await screen.findByText(
        "Automatische Prüfung nicht gestartet oder beendet",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Automatische Prüfung aktiv"),
    ).not.toBeInTheDocument();
  });

  const reviewValue: MonitoringRuntimeStatusResponse = {
    ...value,
    review_scope: "INDICATIVE_ENTRY_V1",
    review_rule_version: "indicative-entry-review-v1",
    review_notifications_enabled: false,
    last_result: {
      ...value.last_result,
      review_positions_evaluated: 2,
      review_alerts_created: 1,
      review_data_problems: 0,
      review_position_errors: 0,
    },
  };

  it.each<[string, Partial<MonitoringRuntimeStatusResponse>, string]>([
    [
      "missing scope",
      { review_scope: undefined },
      "Aktivierung dieses Teilumfangs nicht belegt",
    ],
    [
      "disabled",
      { review_scope: "DISABLED" },
      "Indikative Beobachtung deaktiviert",
    ],
    [
      "unknown version",
      { review_rule_version: undefined },
      "Teilumfang gewählt · Regelversion nicht belegt",
    ],
    [
      "disabled runner",
      { enabled: false, running: false },
      "Teilumfang gewählt · Hintergrundprüfung deaktiviert",
    ],
    [
      "not started",
      { running: false },
      "Teilumfang gewählt · Hintergrundprüfung nicht gestartet",
    ],
    [
      "no completion",
      { last_cycle_completed_at: null },
      "Teilumfang eingeschaltet · erster Abschluss noch nicht belegt",
    ],
    [
      "missing results",
      { last_result: value.last_result },
      "Teilumfang eingeschaltet · Prüfergebnis nicht verfügbar",
    ],
    [
      "failed cycle",
      { last_error: "MONITORING_CYCLE_FAILED" },
      "Teilumfang eingeschaltet · letzter Prüfdurchlauf fehlgeschlagen",
    ],
    [
      "data problem",
      { last_result: { ...reviewValue.last_result, review_data_problems: 1 } },
      "Teilumfang eingeschaltet · Daten- oder Auswertungsprobleme",
    ],
    [
      "position error",
      {
        last_result: { ...reviewValue.last_result, review_position_errors: 1 },
      },
      "Teilumfang eingeschaltet · Daten- oder Auswertungsprobleme",
    ],
    [
      "no positions",
      {
        last_result: {
          ...reviewValue.last_result,
          review_positions_evaluated: 0,
        },
      },
      "Teilumfang eingeschaltet · keine Position ausgewertet",
    ],
  ])(
    "keeps indicative configuration and actual progress separate: %s",
    async (_name, overrides, label) => {
      vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
        ...reviewValue,
        ...overrides,
      });
      render(<MonitoringRuntimePanel />);

      expect(await screen.findByText(label)).toBeInTheDocument();
      expect(
        screen.queryByText("Letzter indikativer Prüfdurchlauf abgeschlossen"),
      ).not.toBeInTheDocument();
      expect(
        screen.getByText(
          /Dieser Teilumfang aktiviert keine qualifizierte B04\/B57/,
        ),
      ).toHaveTextContent("keine vollständige Hebeltrader-Baseline");
    },
  );

  it("shows a completed indicative cycle and disabled external delivery without another request or activation form", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue(reviewValue);
    render(<MonitoringRuntimePanel />);

    expect(
      await screen.findByText(
        "Letzter indikativer Prüfdurchlauf abgeschlossen",
      ),
    ).toBeInTheDocument();
    const scope = within(
      screen.getByRole("region", { name: "Indikative Einstandsbeobachtung" }),
    );
    expect(
      scope.getByText("Regelversion: indicative-entry-review-v1"),
    ).toBeInTheDocument();
    expect(
      scope.getByText(/externe Zustellung dieses Teilumfangs ausgeschaltet/),
    ).toBeInTheDocument();
    expect(
      scope.getByText(
        "Positionen ausgewertet · letzter abgeschlossener Durchlauf",
      ),
    ).toBeInTheDocument();
    expect(scope.getByText("2")).toBeInTheDocument();
    expect(scope.queryByRole("button")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("region", { name: "Produkttermin-Erinnerungen" }),
    ).not.toBeInTheDocument();
    expect(
      vi.mocked(alertApiClient.monitoringRuntime),
    ).toHaveBeenCalledExactlyOnceWith(expect.any(AbortSignal));
  });

  it("does not turn enabled external delivery into an actual delivered notification", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...reviewValue,
      review_notifications_enabled: true,
    });
    render(<MonitoringRuntimePanel />);

    expect(
      await screen.findByText(
        /Externe Zustellung dieses Teilumfangs konfiguriert/,
      ),
    ).toHaveTextContent("tatsächlichen Versand am jeweiligen Hinweis prüfen");
    expect(screen.queryByText(/zugestellt/)).not.toBeInTheDocument();
  });

  it("recognizes the separate V2 scope without presenting assumptions as B58 or complete monitoring", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...reviewValue,
      review_scope: "INDICATIVE_ENTRY_V2",
      review_rule_version: "indicative-entry-review-v2",
    });
    render(<MonitoringRuntimePanel />);
    expect(
      await screen.findByText(
        "Letzter indikativer Prüfdurchlauf abgeschlossen",
      ),
    ).toBeInTheDocument();
    const scope = within(
      screen.getByRole("region", { name: "Indikative Einstandsbeobachtung" }),
    );
    expect(
      scope.getByText("Regelumfang: INDICATIVE_ENTRY_V2"),
    ).toBeInTheDocument();
    expect(
      scope.getByText(/Erweiterter indikativer Teilumfang/),
    ).toHaveTextContent("Bekannte Widersprüche sperren den Vergleich");
    expect(
      scope.getByText(/Erweiterter indikativer Teilumfang/),
    ).toHaveTextContent("Instrumentmarktstatus ist damit nicht bestätigt");
    expect(
      scope.getByText(
        "Positionen ausgewertet · letzter abgeschlossener Durchlauf",
      ),
    ).toBeInTheDocument();
    expect(scope.queryByRole("button")).not.toBeInTheDocument();
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledOnce();
  });

  it("does not describe a mismatched V2 scope and V1 version as an assessed operating scope", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...reviewValue,
      review_scope: "INDICATIVE_ENTRY_V2",
      review_rule_version: "indicative-entry-review-v1",
    });
    render(<MonitoringRuntimePanel />);
    expect(
      await screen.findByText("Teilumfang gewählt · Regelversion nicht belegt"),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Letzter indikativer Prüfdurchlauf abgeschlossen"),
    ).not.toBeInTheDocument();
  });

  it("keeps deadline coverage counters separate from entry comparisons and shows missing deadline evidence", async () => {
    vi.mocked(alertApiClient.monitoringRuntime).mockResolvedValue({
      ...reviewValue,
      review_scope: "INDICATIVE_ENTRY_V2",
      review_rule_version: "indicative-entry-review-v2",
      last_result: {
        ...reviewValue.last_result,
        deadline_positions_evaluated: 6,
        deadline_alerts_created: 3,
        deadline_data_problems: 3,
        deadline_position_errors: 0,
      },
    });
    render(<MonitoringRuntimePanel />);
    expect(
      await screen.findByText(
        "Produkttermin-Prüfung mit Daten- oder Auswertungsproblemen",
      ),
    ).toBeInTheDocument();
    const deadline = within(
      screen.getByRole("region", { name: "Produkttermin-Erinnerungen" }),
    );
    const entry = within(
      screen.getByRole("region", { name: "Indikative Einstandsbeobachtung" }),
    );
    expect(entry.getByText("2")).toBeInTheDocument();
    expect(deadline.getByText("6")).toBeInTheDocument();
    expect(
      entry.getByText("Letzter indikativer Prüfdurchlauf abgeschlossen"),
    ).toBeInTheDocument();
    expect(
      deadline.getByText(/vollständige B05-Qualifikation bleiben offen/),
    ).toBeInTheDocument();
    expect(
      deadline.queryByText("Letzter Produkttermin-Prüfdurchlauf abgeschlossen"),
    ).not.toBeInTheDocument();
    expect(alertApiClient.monitoringRuntime).toHaveBeenCalledOnce();
  });
});
