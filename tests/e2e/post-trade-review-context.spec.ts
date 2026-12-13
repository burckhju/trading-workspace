import { expect, test, type Page } from "@playwright/test";
import { postTradeReviewContextFixture } from "../../frontend/src/test/postTradeReviewContextFixture";
import type { PostTradeReviewContextResponse } from "../../frontend/src/features/post_trade/types/reviewContext";

// Browser presentation qualification using synthetic intercepted responses only.
// Real owner writes and persistence stay in the original guarded journal journey.
async function setup(
  page: Page,
  context: PostTradeReviewContextResponse,
  initiallyUnavailable = false,
) {
  const writes: string[] = [];
  const errors: string[] = [];
  const contextReads: string[] = [];
  let unavailable = initiallyUnavailable;
  page.on("pageerror", (error) => errors.push(error.message));
  const review = {
    exit_review_id: "c4000000-0000-4000-8000-000000000001",
    current_version_id: "c4000000-0000-4000-8000-000000000002",
    version: 1,
    status: "DRAFT",
    currentness: "CURRENT",
    timing: "NOT_ASSESSABLE",
    process_adherence: "NOT_ASSESSABLE",
    risk_decision: "NOT_ASSESSABLE",
    overall_exit_decision: "NOT_ASSESSABLE",
    rationale: "Gespeicherte Bewertung ohne Rückschluss aus späteren Kursen.",
    created_at: context.read_at,
    created_by: "synthetic-actor",
    finalized_at: null,
    finalized_by: null,
    supersedes_version_id: null,
    stale_at: null,
    stale_reason: null,
  };
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname.split("/api/v1")[1];
    const json = (value: unknown, status = 200) =>
      route.fulfill({ status, json: value });
    if (request.method() !== "GET") {
      writes.push(`${request.method()} ${path}`);
      return json(
        { code: "UNEXPECTED_WRITE", message: "Keine Schreibaktion erwartet." },
        409,
      );
    }
    if (path === `/post-trade/trades/${context.trade_id}/review-context`) {
      contextReads.push(path);
      return unavailable
        ? json(
            { code: "READ_UNAVAILABLE", message: "Synthetischer Lesefehler." },
            503,
          )
        : json(context);
    }
    if (path.endsWith("/exit-review/history")) return json([review]);
    if (path.endsWith("/exit-review")) return json(review);
    if (path.endsWith("/observation"))
      return json({
        id: "synthetic-observation",
        trade_id: context.trade_id,
        status: "COMPLETED",
        underlying_listing_id: "synthetic-listing",
        target_observation_count: 20,
        available_observation_count: 20,
        missing_observation_count: 0,
        is_complete: true,
        full_exit_at: "2026-01-07T12:00:00Z",
        observation_start_at: "2026-01-08T12:00:00Z",
        completed_at: context.read_at,
        input_fingerprint: "synthetic-observation-source",
      });
    if (path.endsWith("/observation/evidence"))
      return json({
        observation_id: "synthetic-observation",
        trade_id: context.trade_id,
        product_context: null,
        planning_context: {
          trade_plan_id: context.planning.trade_plan_id,
          trade_plan_version_id: context.planning.bound_version_id,
          original_stop: null,
          original_targets: [],
        },
        management_levels: [],
        actual_exit: {
          full_exit_at: "2026-01-07T12:00:00Z",
          realized_gross_pnl: null,
          executions: [],
        },
        counterfactual: null,
      });
    const handoff = {
      ready: false,
      reason: "EXIT_REVIEW_NOT_FINALIZED",
      post_trade_observation_id: "synthetic-observation",
      exit_review_id: review.exit_review_id,
      exit_review_version_id: review.current_version_id,
    };
    if (path.endsWith("/handoff")) return json(handoff);
    if (path.endsWith("/materialization-status"))
      return json({
        ...handoff,
        materialized: false,
        learning_evidence_id: null,
      });
    if (path.endsWith("/ft011-evidence/history")) return json([]);
    if (path.endsWith("/journal"))
      return json({
        trade_id: context.trade_id,
        journal_id: null,
        handoff,
        versions: [],
      });
    if (path === `/trade-position/trades/${context.trade_id}`)
      return json({
        id: context.trade_id,
        product_id: context.product_id,
        origin: context.origin,
        trade_plan_id: context.planning.trade_plan_id,
        trade_plan_version_id: context.planning.bound_version_id,
        created_at: context.read_at,
      });
    return json(
      { code: "NOT_FOUND", message: "Keine weitere synthetische Quelle." },
      404,
    );
  });
  await page.goto(`/post-trade?trade_id=${context.trade_id}`);
  return {
    writes,
    errors,
    contextReads,
    makeAvailable: () => {
      unavailable = false;
    },
  };
}

test("synthetic post-trade review keeps plan, year-boundary result and separate price axes before assessments", async ({
  page,
}) => {
  const context = postTradeReviewContextFixture();
  const audit = await setup(page, context);
  const overview = page.getByRole("region", {
    name: "Plan, Verlauf und Ergebnis",
    exact: true,
  });
  const warrant = overview.getByRole("region", {
    name: "Optionsschein · EUR",
    exact: true,
  });
  const underlying = overview.getByRole("region", {
    name: "Basiswert · USD",
    exact: true,
  });
  const bookings = overview.getByRole("table", {
    name: "Tatsächliche Buchungen des gesamten Trades",
    exact: true,
  });
  await expect(warrant.locator(".recharts-scatter-symbol")).toHaveCount(5);
  await expect(
    warrant.locator(".recharts-line-curve, .recharts-scatter-line"),
  ).toHaveCount(0);
  await expect(
    warrant.getByText("Ursprünglicher Stop", { exact: true }),
  ).toHaveCount(0);
  await expect(
    underlying.getByText("Ursprünglicher Stop", { exact: true }),
  ).toBeVisible();
  await expect(
    underlying.getByText("Ursprüngliches Ziel 1", { exact: true }),
  ).toBeVisible();
  for (const chart of [warrant, underlying]) {
    await expect(chart.locator(".recharts-reference-area")).toHaveCount(2);
    await expect(
      chart.getByText("Vollausstieg", { exact: true }),
    ).toBeVisible();
  }
  await expect(bookings.getByRole("row")).toHaveCount(6);
  await expect(
    bookings.getByRole("row").filter({ hasText: "20.12.2025" }),
  ).not.toContainText(/\d{2}:\d{2}/);
  await expect(
    bookings.getByRole("row").filter({ hasText: "22.12.2025" }),
  ).toContainText("10:30");
  await expect(overview.getByText("600,00 EUR", { exact: true })).toBeVisible();
  await expect(overview.getByText("650,00 EUR", { exact: true })).toBeVisible();
  await expect(overview.getByText("50,00 EUR", { exact: true })).toBeVisible();
  await expect(
    overview.getByText(/Ergebnis nach Gebühren nicht verfügbar/),
  ).toBeVisible();
  await overview
    .getByText("Spätere Planänderungen (1)", { exact: true })
    .click();
  await expect(
    overview.getByText(context.planning.original!.thesis, { exact: true }),
  ).toBeVisible();
  await expect(
    overview.getByText(context.planning.amendments[0].thesis, { exact: true }),
  ).toBeVisible();
  const firstAssessment = page.getByRole("combobox", {
    name: "Zeitpunkt des Ausstiegs",
    exact: true,
  });
  for (const label of [
    "Zeitpunkt des Ausstiegs",
    "Planbefolgung",
    "Risikoentscheidung",
    "Gesamtbewertung",
  ]) {
    const assessment = page.getByRole("combobox", { name: label, exact: true });
    await expect(assessment).toHaveValue("NOT_ASSESSABLE");
    await expect(
      assessment.getByRole("option", {
        name: "Nicht beurteilbar",
        exact: true,
      }),
    ).toHaveCount(1);
  }
  expect(
    await overview.evaluate((node) => {
      const assessment = [...document.querySelectorAll("select")].find((item) =>
        item.closest("label")?.textContent?.includes("Zeitpunkt des Ausstiegs"),
      );
      return Boolean(
        assessment &&
          node.compareDocumentPosition(assessment) &
            Node.DOCUMENT_POSITION_FOLLOWING,
      );
    }),
  ).toBe(true);
  await overview
    .getByText("Gespeicherte Kurswerte und Quellen", { exact: true })
    .click();
  await expect(
    overview
      .getByRole("table", {
        name: "Basiswert · belegte Tagesschlusskurse",
        exact: true,
      })
      .getByRole("row"),
  ).toHaveCount(6);
  for (const width of [1280, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(bookings).toBeVisible();
    // ResponsiveContainer applies ResizeObserver updates after the viewport change.
    // Keep the strict no-overflow condition while awaiting the rendered layout.
    await expect
      .poll(
        () =>
          page.evaluate(
            () => document.documentElement.scrollWidth - window.innerWidth,
          ),
        { message: `Kein horizontaler Überlauf bei ${width}px` },
      )
      .toBeLessThanOrEqual(0);
  }
  await expect(firstAssessment).toHaveValue("NOT_ASSESSABLE");
  expect(audit.contextReads).toHaveLength(1);
  expect(audit.writes).toEqual([]);
  expect(audit.errors).toEqual([]);
});

test("synthetic context read failure and unknown currency preserve an external trade assessment draft", async ({
  page,
}) => {
  const context = postTradeReviewContextFixture();
  context.origin = "EXTERNAL";
  context.planning = {
    ...context.planning,
    status: "EXTERNAL",
    original: null,
    amendments: [],
    trade_plan_id: null,
    bound_version_id: null,
  };
  context.levels = [];
  context.executions = context.executions.map((source) => ({
    ...source,
    currency_resolution: {
      ...source.currency_resolution!,
      currency_code: null,
      source: "UNKNOWN",
      reason: "CURRENCY_UNKNOWN",
    },
  }));
  context.booking_days = context.booking_days.map((day) => ({
    ...day,
    plottable: false,
    reason: "CURRENCY_UNKNOWN",
  }));
  context.result = {
    ...context.result,
    status: "MONETARY_UNRESOLVED",
    reasons: ["CURRENCY_UNKNOWN"],
    currency_code: null,
    total_buy_costs: null,
    total_buy_costs_display: null,
    total_sale_proceeds: null,
    total_sale_proceeds_display: null,
    realized_gross_pnl: null,
    realized_gross_pnl_display: null,
  };
  const audit = await setup(page, context, true);
  const rationale = page.getByLabel("Begründung der Ausstiegsbewertung");
  await expect(rationale).toBeEditable();
  await rationale.fill("Mein unveränderter lokaler Bewertungsentwurf.");
  await page
    .getByRole("combobox", { name: "Planbefolgung", exact: true })
    .selectOption("GOOD");
  await expect(
    page.getByText(/Die Übersicht konnte nicht geladen werden/),
  ).toBeVisible();
  audit.makeAvailable();
  await page
    .getByRole("button", { name: "Übersicht erneut laden", exact: true })
    .click();
  const overview = page.getByRole("region", {
    name: "Plan, Verlauf und Ergebnis",
    exact: true,
  });
  await expect(
    overview.getByText("Externer Trade ohne ursprünglichen Plan", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    overview
      .getByRole("table", {
        name: "Tatsächliche Buchungen des gesamten Trades",
        exact: true,
      })
      .getByRole("row"),
  ).toHaveCount(6);
  await expect(
    overview
      .getByRole("region", { name: "Tatsächliches Ergebnis", exact: true })
      .getByRole("definition"),
  ).toHaveText(["Nicht berechenbar", "Nicht berechenbar", "Nicht berechenbar"]);
  await expect(overview.getByTestId("position-price-chart")).toHaveCount(0);
  await expect(rationale).toHaveValue(
    "Mein unveränderter lokaler Bewertungsentwurf.",
  );
  await expect(
    page.getByRole("combobox", { name: "Planbefolgung", exact: true }),
  ).toHaveValue("GOOD");
  expect(audit.contextReads).toHaveLength(2);
  expect(audit.writes).toEqual([]);
  expect(audit.errors).toEqual([]);
});
