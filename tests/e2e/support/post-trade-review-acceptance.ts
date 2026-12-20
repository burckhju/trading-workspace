import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { expect, type APIRequestContext, type Page } from "@playwright/test";
import type {
  ClosedTradeReport,
  RealizedGrossReport,
} from "../../../frontend/src/features/performance/types/api";
import type { PostTradeReviewContextResponse } from "../../../frontend/src/features/post_trade/types/reviewContext";
import type { prepareLearningQualification } from "./journal-evidence";

/** Additional assertions inside the original guarded native journal journey. */
export async function qualifyPostTradeReviewContext({
  page,
  request,
  qualification,
  api,
  productId,
  underlyingId,
  venueId,
  externalTradeId,
}: {
  page: Page;
  request: Pick<APIRequestContext, "get" | "post">;
  qualification: Awaited<ReturnType<typeof prepareLearningQualification>>;
  api: string;
  productId: string;
  underlyingId: string;
  venueId: string;
  externalTradeId: string;
}) {
  const post = async (path: string, data?: object) => {
    const response = await request.post(api + path, { data });
    expect(response.ok(), await response.text()).toBe(true);
    return response.json();
  };
  const readContext = async (tradeId: string) => {
    const response = await request.get(
      `${api}/post-trade/trades/${tradeId}/review-context`,
    );
    expect(response.status(), await response.text()).toBe(200);
    return (await response.json()) as PostTradeReviewContextResponse;
  };
  const external = await qualification.readWindow(
    "review-context-external-without-plan-or-currency",
    () => readContext(externalTradeId),
  );
  expect(external.planning.status).toBe("EXTERNAL");
  expect(external.planning.original).toBeNull();
  expect(external.result.status).toBe("MONETARY_UNRESOLVED");
  expect(external.result.realized_gross_pnl).toBeNull();
  expect(external.result.net_pnl).toBeNull();
  expect(external.result.net_reason).toBe("FEES_NOT_RECORDED");
  await page.goto(`/post-trade?trade_id=${externalTradeId}`);
  const overview = page.getByRole("region", {
    name: "Plan, Verlauf und Ergebnis",
    exact: true,
  });
  await expect(
    overview.getByText("Externer Trade ohne ursprünglichen Plan", {
      exact: true,
    }),
  ).toBeVisible();

  // Reuse this journey's existing product and issuer. The original trade is
  // closed; no issuer-count/owner guard or one-open-trade rule is relaxed.
  await post(`/warrants/${productId}/listings`, {
    trading_venue_id: venueId,
    quotation_currency_code: "EUR",
  });
  const underlyingBinding = { basis: "UNDERLYING", instrument_id: underlyingId, currency: "EUR" };
  const content = {
    thesis: "Ursprüngliche synthetische These: Ausbruch nach Konsolidierung.",
    entry: { type: "PRICE", currency: "EUR", price: "100" },
    invalidation: {
      stop_price: "95",
      price_binding: underlyingBinding,
      rationale: "Ursprüngliche Invalidierung am Basiswert.",
    },
    targets: [
      {
        sequence: 1,
        price: "110",
        price_binding: underlyingBinding,
        rationale: "Dokumentierte Regel: am ersten Ziel 50 Stück verkaufen.",
      },
      {
        sequence: 2,
        price: "120",
        price_binding: underlyingBinding,
        rationale: "Dokumentierte Regel: am zweiten Ziel den Rest prüfen.",
      },
    ],
    risk_assumptions: {
      thesis_risk: "Synthetische Abnahme, keine Handelsentscheidung.",
      notes: "Teilverkäufe nur nach bewusster Entscheidung dokumentieren.",
    },
  };
  const plan = await post("/trade-plans", {
    ...content,
    origin_type: "MANUAL",
    underlying_id: underlyingId,
    warrant_id: productId,
  });
  const originalVersion = plan.latest_version;
  const originalPath = `/trade-plans/${plan.plan.id}/versions/${originalVersion.id}`;
  await post(`${originalPath}/submit-review`);
  await post(`${originalPath}/approve`);
  const run = await post("/product-selection-runs", {
    trade_plan_id: plan.plan.id,
    trade_plan_version_id: originalVersion.id,
  });
  expect(run.evaluations).toHaveLength(1);
  expect(run.evaluations[0].warrant_id).toBe(productId);
  const selected = await post(
    `/product-selection-runs/${run.run.id}/selection`,
    {
      product_evaluation_id: run.evaluations[0].id,
      rationale: "Synthetisch bestätigte Ausführung ohne erfundene Kurse.",
    },
  );
  const confirmed = {
    currency_code: "EUR",
    source: "USER_CONFIRMED",
    note: "Synthetischer Originalbeleg für die tatsächliche Ausführungswährung.",
  };
  const capture = (quantity: number, price: string, day: string) => ({
    quantity,
    price_per_unit: price,
    executed_on: day,
    execution_timezone: "Europe/Berlin",
    currency_confirmation: confirmed,
    request_id: crypto.randomUUID(),
  });
  const purchase = await post("/trade-position/purchases/from-selection", {
    ...capture(100, "2.00", "2025-12-20"),
    product_selection_id: selected.selection.id,
  });
  const tradeId = purchase.trade.id;
  const tradePath = `/trade-position/trades/${tradeId}`;
  expect(purchase.trade.trade_plan_version_id).toBe(originalVersion.id);
  const additional = await post(`${tradePath}/purchases`, {
    quantity: 100,
    price_per_unit: "4.00",
    executed_at: "2025-12-22T09:30:00Z",
    currency_confirmation: confirmed,
    request_id: crypto.randomUUID(),
  });
  const firstSale = await post(
    `${tradePath}/sales`,
    capture(50, "4.00", "2025-12-29"),
  );
  const laterPlan = await post(`${originalPath}/amendments`, {
    ...content,
    thesis: "Spätere synthetische Anpassung nach neuer Information.",
    entry: { type: "PRICE", currency: "EUR", price: "104" },
    invalidation: { stop_price: "98", price_binding: underlyingBinding },
    targets: [
      { sequence: 1, price: "115", price_binding: underlyingBinding },
      { sequence: 2, price: "130", price_binding: underlyingBinding },
    ],
    change_reason:
      "Spätere Änderung separat von der gebundenen Originalversion.",
  });
  const secondSale = await post(
    `${tradePath}/sales`,
    capture(50, "5.00", "2026-01-03"),
  );
  const finalSale = await post(
    `${tradePath}/sales`,
    capture(100, "2.00", "2026-01-07"),
  );
  expect(finalSale.position.is_closed).toBe(true);
  expect(Number(finalSale.position.realized_gross_pnl)).toBe(50);
  const observation = await post(`/post-trade/trades/${tradeId}/observation`);
  const root = resolve(process.cwd(), "..");
  execFileSync(
    process.env.JOURNAL_E2E_PYTHON ?? "python",
    [
      resolve(root, "tests/e2e/support/seed_review_context_prices.py"),
      observation.underlying_listing_id,
      tradeId,
      originalVersion.id,
      laterPlan.id,
    ],
    {
      cwd: root,
      env: { ...process.env, PYTHONPATH: `${root}/backend:${root}` },
      stdio: "pipe",
    },
  );
  // The financial and planning read is passive, including when observations
  // have been added. Its original evidence is not rewritten by the new view.
  const context = await qualification.readWindow(
    "review-context-year-boundary-plan-and-lifetime-result",
    () => readContext(tradeId),
  );
  expect(context.range).toMatchObject({
    start_date: "2025-12-20",
    full_exit_date: "2026-01-07",
  });
  expect(context.result.status).toBe("QUALIFIED");
  expect(context.result.currency_code).toBe("EUR");
  expect(Number(context.result.total_buy_costs)).toBe(600);
  expect(Number(context.result.total_sale_proceeds)).toBe(650);
  expect(Number(context.result.realized_gross_pnl)).toBe(50);
  expect(context.result.net_pnl).toBeNull();
  expect(context.result.net_reason).toBe("FEES_NOT_RECORDED");
  expect(context.result.closing_execution_id).toBe(finalSale.execution.id);
  expect(context.planning.original).toMatchObject({
    id: originalVersion.id,
    thesis: content.thesis,
  });
  expect(Number(context.planning.original?.entry.price)).toBe(100);
  expect(Number(context.planning.original?.invalidation.stop_price)).toBe(95);
  expect(new Date(context.planning.original!.created_at).toISOString()).toBe(
    "2025-12-01T09:00:00.000Z",
  );
  expect(context.planning.amendments).toEqual([
    expect.objectContaining({ id: laterPlan.id, version: 2 }),
  ]);
  expect(
    context.executions.map((execution) => execution.execution_id).sort(),
  ).toEqual(
    [purchase, additional, firstSale, secondSale, finalSale]
      .map((response) => response.execution.id)
      .sort(),
  );
  expect(context.booking_days).toHaveLength(5);
  expect(context.booking_days.every((day) => day.plottable)).toBe(true);
  expect(context.warrant_history?.series ?? []).toEqual([]);
  expect(
    context.levels.every((level) => level.price_basis === "UNDERLYING"),
  ).toBe(true);
  expect(context.underlying_history).not.toBeNull();
  await qualification.readWindow(
    "review-context-reuses-full-close-owner",
    async () => {
      const query = new URLSearchParams({
        from_date: "2026-01-01",
        to_date: "2026-01-31",
        report_currency: "EUR",
        report_timezone: "Europe/Berlin",
      });
      const closedResponse = await request.get(
        `${api}/performance/closed-trades?${query}`,
      );
      expect(closedResponse.status(), await closedResponse.text()).toBe(200);
      const closed = (await closedResponse.json()) as ClosedTradeReport;
      const row = closed.items.find((item) => item.trade_id === tradeId);
      expect(row?.group).toBe("QUALIFIED");
      expect(Number(row?.realized_gross_pnl)).toBe(50);
      expect(row?.sell_contributions).toHaveLength(3);
      expect(context.result.definition_version).toBe(closed.definition_version);
      const sellsResponse = await request.get(
        `${api}/performance/realized-gross?${query}`,
      );
      expect(sellsResponse.status(), await sellsResponse.text()).toBe(200);
      const sells = (await sellsResponse.json()) as RealizedGrossReport;
      const january = sells.items.filter(
        (item) =>
          item.trade_id === tradeId && item.period_status === "IN_PERIOD",
      );
      expect(january).toHaveLength(2);
      expect(january.every((item) => item.status === "USABLE")).toBe(true);
      expect(
        january
          .map((item) => Number(item.realized_gross_pnl_delta))
          .sort((a, b) => a - b),
      ).toEqual([-100, 100]);
      const december = sells.items.find(
        (item) => item.execution_id === firstSale.execution.id,
      );
      expect(december).toMatchObject({
        trade_id: tradeId,
        period_status: "OUTSIDE_PERIOD",
        status: "EXCLUDED",
        reasons: expect.arrayContaining(["OUTSIDE_PERIOD"]),
      });
      return {
        full_trade: row,
        january_sells: january,
        december_sell: december,
      };
    },
  );

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(`/post-trade?trade_id=${tradeId}`);
  await expect(
    overview.getByText(content.thesis, { exact: true }),
  ).toBeVisible();
  await overview
    .getByText("Spätere Planänderungen (1)", { exact: true })
    .click();
  await expect(
    overview.getByText(
      "Spätere synthetische Anpassung nach neuer Information.",
      {
        exact: true,
      },
    ),
  ).toBeVisible();
  await expect(overview.getByText("600,00 EUR", { exact: true })).toBeVisible();
  await expect(overview.getByText("650,00 EUR", { exact: true })).toBeVisible();
  await expect(overview.getByText("50,00 EUR", { exact: true })).toBeVisible();
  await expect(
    overview.getByText(/Ergebnis nach Gebühren nicht verfügbar/),
  ).toBeVisible();
  const warrantChart = overview.getByRole("region", {
    name: "Optionsschein · EUR",
    exact: true,
  });
  const underlyingChart = overview.getByRole("region", {
    name: "Basiswert · EUR",
    exact: true,
  });
  await expect(warrantChart.getByTestId("position-price-chart")).toBeVisible();
  await expect(underlyingChart.getByTestId("time-series-chart")).toBeVisible();
  await expect(warrantChart.locator(".recharts-scatter-symbol")).toHaveCount(5);
  await expect(
    warrantChart.locator(".recharts-line-curve, .recharts-scatter-line"),
  ).toHaveCount(0);
  await expect(warrantChart.locator(".recharts-reference-area")).toHaveCount(2);
  await expect(underlyingChart.locator(".recharts-reference-area")).toHaveCount(
    2,
  );
  await expect(
    warrantChart.getByText("Vollausstieg", { exact: true }),
  ).toBeVisible();
  await expect(
    underlyingChart.getByText("Vollausstieg", { exact: true }),
  ).toBeVisible();
  for (const label of [
    "Geplanter Einstieg",
    "Ursprünglicher Stop",
    "Ursprüngliches Ziel 1",
    "Ursprüngliches Ziel 2",
  ]) {
    await expect(
      underlyingChart.getByText(label, { exact: true }),
    ).toBeVisible();
    await expect(warrantChart.getByText(label, { exact: true })).toHaveCount(0);
  }
  const bookings = overview.getByRole("table", {
    name: "Tatsächliche Buchungen des gesamten Trades",
    exact: true,
  });
  await expect(bookings.getByRole("row")).toHaveCount(6);
  const firstRow = bookings.getByRole("row").filter({ hasText: "20.12.2025" });
  await expect(firstRow).toContainText("100");
  await expect(firstRow).toContainText("2");
  await expect(firstRow).toContainText("EUR");
  await expect(firstRow).not.toContainText(/\d{2}:\d{2}/);
  await expect(
    bookings.getByRole("row").filter({ hasText: "22.12.2025" }),
  ).toContainText("10:30");
  for (const date of ["29.12.2025", "03.01.2026", "07.01.2026"])
    await expect(
      bookings.getByRole("row").filter({ hasText: date }),
    ).toBeVisible();
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await expect(bookings).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBe(true);
  }
}
