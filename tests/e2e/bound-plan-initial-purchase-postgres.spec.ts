import { randomUUID } from "node:crypto";
import {
  expect,
  test,
  type APIRequestContext,
  type APIResponse,
  type Request,
} from "@playwright/test";
import type { WarrantResponse } from "../../frontend/src/features/product/types/api";
import type {
  InitialPurchaseResponse,
  PlanPurchaseRequest,
  TradeTimelineEntryResponse,
} from "../../frontend/src/features/trade/types/api";
import type { TradePlanDetailResponse } from "../../frontend/src/features/trade_plan/types/api";
import { syntheticIsin } from "./support/synthetic-isin";

test.use({
  baseURL: process.env.TRADE_E2E_UI_URL ?? "http://localhost:8080",
  timezoneId: "Europe/Berlin",
});
test.skip(
  process.env.TRADE_E2E_WRITES_ALLOWED !== "1",
  "Requires the explicitly disposable synthetic trade stack; never enable on a user depot",
);

async function body<T>(response: APIResponse, status = 201): Promise<T> {
  expect(response.status(), await response.text()).toBe(status);
  return response.json();
}

function exactDecimal(value: string) {
  const [whole, fraction = ""] = value.split(".");
  const significant = fraction.replace(/0+$/, "");
  return significant ? `${whole}.${significant}` : whole;
}

async function approvedPlans(
  request: APIRequestContext,
  baseURL: string,
  labels: string[],
) {
  const api = process.env.TRADE_E2E_API_URL ?? "http://127.0.0.1:8000/api/v1";
  for (const address of [api, baseURL!]) {
    const url = new URL(address);
    expect(["127.0.0.1", "localhost", "[::1]"]).toContain(url.hostname);
    expect(url.username + url.password).toBe("");
  }
  const token = randomUUID().slice(0, 8);
  const post = <T>(path: string, data?: object, status = 201) =>
    request
      .post(api + path, { data })
      .then((response) => body<T>(response, status));
  const get = <T>(path: string) =>
    request.get(api + path).then((response) => body<T>(response, 200));
  const venues = await get<{ items: { id: string; mic: string }[] }>(
    "/market-reference-data/trading-venues",
  );
  const venue = venues.items.find((item) => item.mic === "XETR")!;
  expect(venue).toBeDefined();
  const issuer = await post<{ id: string; display_name: string }>(
    "/market-reference-data/issuers",
    {
      legal_name: `TEST ONLY bound-plan issuer ${token}`,
      display_name: `Synthetic plan issuer ${token}`,
    },
  );
  const underlying = await post<{ id: string; name: string }>("/underlyings", {
    name: `TEST ONLY shared underlying ${token}`,
    type: "STOCK",
    primary_listing: {
      trading_venue_id: venue.id,
      ticker: `BP${token}`,
      currency_code: "USD",
    },
  });
  const warrants: WarrantResponse[] = [];
  const plans: TradePlanDetailResponse[] = [];
  for (const label of labels) {
    const warrant = await post<WarrantResponse>("/warrants", {
      issuer_id: issuer.id,
      underlying_id: underlying.id,
      display_name: `TEST ONLY bound warrant ${label} ${token}`,
      isin: syntheticIsin(),
      wkn: `${label}${token.slice(0, 5).toUpperCase()}`,
      option_direction: "CALL",
      strike: "150.25",
      strike_currency_code: "CHF",
      maturity_date: "2099-12-31",
      ratio: "0.1",
    });
    warrants.push(warrant);
    const plan = await post<TradePlanDetailResponse>("/trade-plans", {
      origin_type: "MANUAL",
      underlying_id: underlying.id,
      warrant_id: warrant.id,
      thesis: `Synthetic plan for ${warrant.display_name}`,
      entry: { type: "PRICE", currency: "USD", price: "100.11" },
      invalidation: {
        stop_price: "90",
        price_binding: {
          basis: "UNDERLYING",
          instrument_id: underlying.id,
          currency: "EUR",
        },
      },
      targets: [
        {
          sequence: 1,
          price: "120",
          price_binding: {
            basis: "UNDERLYING",
            instrument_id: underlying.id,
            currency: "EUR",
          },
        },
      ],
      risk_assumptions: { thesis_risk: "Synthetic acceptance fixture only" },
    });
    const versionPath = `/trade-plans/${plan.plan.id}/versions/${plan.latest_version.id}`;
    await post(versionPath + "/submit-review", undefined, 200);
    await post(versionPath + "/approve", undefined, 200);
    plans.push(
      await get<TradePlanDetailResponse>(`/trade-plans/${plan.plan.id}`),
    );
    expect(
      await get(
        `/product-selection-runs?trade_plan_version_id=${plan.latest_version.id}`,
      ),
    ).toEqual([]);
  }
  const listing = (productId: string) =>
    post(`/warrants/${productId}/listings`, {
      trading_venue_id: venue.id,
      quotation_currency_code: "EUR",
    });
  return {
    api,
    get,
    post,
    plans,
    warrants,
    listing,
    venue,
    venues,
    issuer,
    underlying,
    token,
  };
}

test("real PostgreSQL: bound plans keep their warrant, adopt a reviewed currency and save only the actual purchase price", async ({
  page,
  request,
  baseURL,
}) => {
  test.setTimeout(120_000);
  const {
    get,
    post,
    plans,
    warrants,
    listing,
    venue,
    issuer,
    underlying,
    token,
  } = await approvedPlans(request, baseURL!, ["A", "B"]);
  await listing(warrants[1].id);

  const writes: Request[] = [];
  const unexpected: string[] = [];
  page.on("pageerror", (error) => unexpected.push(error.message));
  page.on("request", (sent) => {
    if (["POST", "PUT", "PATCH", "DELETE"].includes(sent.method()))
      writes.push(sent);
  });
  await page.route("**/*", (route) => {
    if (new URL(route.request().url()).origin === new URL(baseURL!).origin)
      return route.continue();
    unexpected.push(
      `Unexpected external browser request: ${route.request().url()}`,
    );
    return route.abort();
  });

  const purchases: InitialPurchaseResponse[] = [];
  const timelines: TradeTimelineEntryResponse[][] = [];
  for (const [index, warrant] of warrants.entries()) {
    const plan = plans[index];
    const pending = async () => {
      const { actions } = await get<{
        actions: { resource_id: string; product_id: string; target: string }[];
      }>("/operational-workspace/actions");
      return actions.filter((action) => action.resource_id === plan.plan.id);
    };
    expect(await pending()).toMatchObject([
      {
        product_id: warrant.id,
        target: `/product-selection?trade_plan_id=${plan.plan.id}&trade_plan_version_id=${plan.latest_version.id}#purchase`,
      },
    ]);
    if (index === 0) {
      await page.goto(`/trade-plans?trade_plan_id=${plan.plan.id}`);
      await page
        .getByRole("link", {
          name: "Kauf für diesen Optionsschein erfassen",
          exact: true,
        })
        .click();
    } else {
      await page.goto("/trade-plans/overview");
      await page
        .locator(`#plan-${plan.plan.id}`)
        .getByRole("link", { name: "Kauf erfassen", exact: true })
        .click();
    }
    await expect(page).toHaveURL(/#purchase$/);
    const identity = page.getByRole("region", {
      name: "Optionsschein für diesen Kauf",
    });
    await expect(identity).toContainText(warrant.display_name);
    await expect(identity).toContainText(warrant.isin!);
    await expect(identity).toContainText(warrant.wkn!);
    await expect(identity).not.toContainText(warrants[1 - index].isin!);
    await expect(identity).toContainText(underlying.name);
    await expect(identity).toContainText(issuer.display_name);
    await expect(identity).toContainText("CALL");
    await expect(identity).toContainText("CHF");
    await expect(identity).toContainText("2099-12-31");
    await expect(identity.locator("input,select,textarea")).toHaveCount(0);
    await expect(page.getByLabel("Kaufmenge", { exact: true })).toHaveValue("");
    await expect(page.getByLabel("Kaufpreis", { exact: true })).toHaveValue("");
    await page.getByLabel("Kaufdatum", { exact: true }).fill("2026-08-17");
    const currency = page.getByLabel("Ausführungswährung (Code)", {
      exact: true,
    });
    const price = index === 0 ? "2.35" : "3.45";
    await page.getByLabel("Kaufmenge", { exact: true }).fill("7");
    await page.getByLabel("Kaufpreis", { exact: true }).fill(price);
    if (index === 0) {
      // No source: neither the USD underlying/plan nor the CHF strike supplies currency.
      await expect(
        page.getByText(/Keine eindeutige Notierungswährung vorhanden/),
      ).toBeVisible();
      await expect(currency).toHaveValue("");
      expect(writes).toHaveLength(0);
      // Add only the missing synthetic listing, keeping all actual inputs in the form.
      await listing(warrant.id);
      await page
        .getByRole("button", { name: "Währungsquellen erneut lesen" })
        .click();
      await expect(currency).toHaveValue("EUR");
      await expect(
        page.getByText(/Vorschlag EUR aus der bekannten Produktnotierung/),
      ).toBeVisible();
      // The clear proposal is deliberately left unchanged and never retyped.
    } else {
      await expect(currency).toHaveValue("EUR");
      await expect(
        page.getByText(/Vorschlag EUR aus der bekannten Produktnotierung/),
      ).toBeVisible();
      // Real reviewed-source commands make the currency contradictory for this same product.
      for (const code of ["EUR", "USD"]) {
        await post(`/warrants/${warrant.id}/currency-evidence`, {
          kind: "HISTORICAL_LISTINGS",
          request_id: randomUUID(),
          confirmation: "CONFIRM_SOURCE_REVIEW",
          source_reference: `TEST ONLY conflicting archived listing ${token} ${code}`,
          valid_from: "2026-08-01T00:00:00Z",
          valid_to: "2026-09-01T00:00:00Z",
          complete_listing_set: true,
          listings: [{ trading_venue_id: venue.id, currency_code: code }],
        });
      }
      // A time-context read picks up the real changed evidence; no API response is mocked.
      await page.getByLabel("Kaufdatum", { exact: true }).fill("2026-08-18");
      await expect(
        page.getByText(/historischen Quellen widersprechen sich/),
      ).toBeVisible();
      await expect(currency).toHaveValue("");
      await page.getByLabel("Kaufdatum", { exact: true }).fill("2026-08-17");
      await expect(
        page.getByText(/historischen Quellen widersprechen sich/),
      ).toBeVisible();
      await expect(currency).toHaveValue("");
      // The actual synthetic receipt states USD, so the user enters the unresolved fact only.
      await currency.fill("USD");
      await page.getByText("Belegnotiz ergänzen", { exact: true }).click();
      await page
        .getByLabel("Beleg / Erläuterung (optional)")
        .fill(`TEST ONLY actual USD receipt ${token}`);
    }
    await expect(page.getByLabel("Kaufmenge", { exact: true })).toHaveValue(
      "7",
    );
    await expect(page.getByLabel("Kaufpreis", { exact: true })).toHaveValue(
      price,
    );
    await expect(page.getByLabel("Kaufdatum", { exact: true })).toHaveValue(
      "2026-08-17",
    );
    await expect(
      page.getByRole("checkbox", { name: /Währung|EUR|USD/ }),
    ).toHaveCount(0);
    expect(writes).toHaveLength(index);
    const captureResponse = page.waitForResponse(
      (response) =>
        response.request().method() === "POST" &&
        response.url().endsWith("/purchases/from-plan"),
    );
    await page
      .getByRole("button", {
        name: "Kauf erfassen und Position eröffnen",
        exact: true,
      })
      .click();
    const response = await captureResponse;
    expect(response.status(), await response.text()).toBe(201);
    const captured: InitialPurchaseResponse = await response.json();
    expect(await pending()).toEqual([]);
    const sent: PlanPurchaseRequest = response.request().postDataJSON();
    expect(sent).toMatchObject({
      product_id: warrant.id,
      trade_plan_id: plan.plan.id,
      trade_plan_version_id: plan.latest_version.id,
      quantity: 7,
      price_per_unit: price,
      executed_on: "2026-08-17",
      execution_timezone: "Europe/Berlin",
      currency_confirmation: {
        currency_code: index === 0 ? "EUR" : "USD",
        source: "USER_CONFIRMED",
      },
    });
    expect(sent).not.toHaveProperty("product_selection_id");
    expect(captured.trade).toMatchObject({
      product_id: warrant.id,
      origin: "WORKSPACE_PLAN",
      trade_plan_id: plan.plan.id,
      trade_plan_version_id: plan.latest_version.id,
      product_selection_id: null,
      product_evaluation_id: null,
    });
    expect(captured.execution.product_id).toBe(warrant.id);
    expect(exactDecimal(captured.execution.price_per_unit)).toBe(price);
    expect(exactDecimal(captured.position.cost_basis)).toBe(
      index === 0 ? "16.45" : "24.15",
    );
    expect(captured.execution.currency_confirmation?.currency_code).toBe(
      index === 0 ? "EUR" : "USD",
    );
    expect(captured.execution.currency_resolution?.source).toBe(
      "USER_CONFIRMED",
    );
    await expect(page.getByText(/Kauf wurde erfasst/)).toBeVisible();
    const timeline = await get<TradeTimelineEntryResponse[]>(
      `/trade-position/trades/${captured.trade.id}/timeline`,
    );
    expect(timeline).toHaveLength(1);
    expect(timeline[0]).toMatchObject({
      id: captured.execution.id,
      kind: "EXECUTION",
      execution_side: "BUY",
      quantity: 7,
      executed_on: "2026-08-17",
      execution_timezone: "Europe/Berlin",
      currency_confirmation: { currency_code: index === 0 ? "EUR" : "USD" },
    });
    expect(exactDecimal(timeline[0].price_per_unit!)).toBe(price);
    expect(exactDecimal(timeline[0].price_per_unit!)).not.toBe("100.11");
    expect(await get(`/trade-plans/${plan.plan.id}`)).toEqual(plan);
    expect(
      await get(
        `/product-selection-runs?trade_plan_version_id=${plan.latest_version.id}`,
      ),
    ).toEqual([]);
    purchases.push(captured);
    timelines.push(timeline);
  }
  expect(writes).toHaveLength(2);
  expect(
    writes.every((sent) => sent.url().endsWith("/purchases/from-plan")),
  ).toBe(true);
  expect(purchases[0].trade.id).not.toBe(purchases[1].trade.id);
  expect(
    await get(`/trade-position/trades/${purchases[0].trade.id}/timeline`),
  ).toEqual(timelines[0]);
  await page.goto("/trade-plans/overview");
  for (const [index, plan] of plans.entries()) {
    const card = page.locator(`#plan-${plan.plan.id}`);
    await expect(card).toContainText(warrants[index].isin!);
    await expect(card).toContainText("Offene Stückzahl: 7");
    await expect(
      card.getByRole("link", { name: "Trade verwalten / Nachkauf" }),
    ).toHaveAttribute(
      "href",
      `/trade-management?trade_id=${purchases[index].trade.id}`,
    );
  }
  expect(unexpected).toEqual([]);
});

test("Jetzt prüfen → Kauf → Teilverkauf nach Antwortverlust → Belegkorrektur → Depot → Vollverkauf", async ({
  page,
  request,
  baseURL,
}) => {
  test.setTimeout(120_000);
  const {
    get,
    post,
    plans: [plan],
    warrants: [product],
    venue,
    venues,
    listing,
  } = await approvedPlans(request, baseURL!, ["C"]);
  await listing(product.id);
  const purchasePath = `/product-selection?trade_plan_id=${plan.plan.id}&trade_plan_version_id=${plan.latest_version.id}#purchase`;
  await page.goto("/");
  await page
    .getByRole("region", { name: /Jetzt prüfen/ })
    .locator(`a[href="${purchasePath}"]`)
    .click();
  await expect(
    page.getByRole("region", { name: "Optionsschein für diesen Kauf" }),
  ).toContainText(product.isin!);
  const currency = page.getByLabel("Ausführungswährung (Code)", {
    exact: true,
  });
  await expect(currency).toHaveValue("EUR");
  const quantity = page.getByLabel("Kaufmenge", { exact: true });
  const price = page.getByLabel("Kaufpreis", { exact: true });
  await quantity.fill("7");
  await price.fill("2,35");
  const capture = page.getByRole("button", {
    name: "Kauf erfassen und Position eröffnen",
  });
  const result = (suffix: string) =>
    page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().endsWith(suffix),
    );
  // An invalid override must be rejected by the real currency catalogue.
  await currency.fill("ZZZ");
  const rejected = result("/purchases/from-plan");
  await capture.click();
  expect((await rejected).status()).toBe(422);
  await expect(page.getByRole("alert")).toContainText("Währungskatalog");
  await expect(currency).toBeFocused();
  await expect(price).toHaveValue("2,35");
  await expect(quantity).toHaveValue("7");
  await currency.fill("EUR");
  const booked = result("/purchases/from-plan");
  await capture.click();
  const response = await booked;
  expect(response.status()).toBe(201);
  const buy: InitialPurchaseResponse = await response.json();
  expect(buy.trade.trade_plan_version_id).toBe(plan.latest_version.id);
  const trade = `/trade-position/trades/${buy.trade.id}`;
  const timeline = () => get<TradeTimelineEntryResponse[]>(trade + "/timeline");
  expect(await timeline()).toHaveLength(1);
  await page
    .getByRole("link", { name: "Position und Überwachung öffnen" })
    .click();
  await expect(
    page.getByRole("region", { name: "Trade und Position", exact: true }),
  ).toContainText(product.display_name);
  await page
    .getByRole("link", { name: "Verkauf erfassen", exact: true })
    .click();
  const sale = page.getByRole("form", { name: "Verkauf erfassen" });
  const partial = sale.getByRole("button", { name: "Teilverkauf erfassen" });
  async function fillSale() {
    await expect(sale).toContainText("EUR · aus vorherigen Käufen übernommen");
    await expect(sale.getByLabel(/Handelsplatz/)).toHaveCount(0);
    await sale.getByLabel("Verkaufsmenge").fill("2");
    await sale.getByLabel("Verkaufspreis").fill("3.45");
  }
  await fillSale();
  // Only the transport is interrupted. The server commits and returns its real receipt.
  const sales: Request[] = [];
  let originalSaleId = "";
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().endsWith(trade + "/sales"))
      sales.push(r);
  });
  await page.route(
    "**" + trade + "/sales",
    async (route) => {
      const receipt = await route.fetch();
      expect(receipt.status()).toBe(201);
      originalSaleId = (await receipt.json()).execution.id;
      await route.abort("failed");
    },
    { times: 1 },
  );
  await partial.dblclick();
  await expect(
    page.getByRole("alert").filter({ hasText: "Die Antwort fehlt" }),
  ).toBeFocused();
  await expect(sale.getByLabel("Verkaufspreis")).toHaveValue("3.45");
  expect(sales).toHaveLength(1);
  expect(await timeline()).toHaveLength(2);
  page.once("dialog", (dialog) => dialog.accept());
  await page.reload();
  await fillSale();
  const replay = result(trade + "/sales");
  await partial.click();
  expect((await (await replay).json()).execution.id).toBe(originalSaleId);
  expect(sales).toHaveLength(2);
  expect(sales[1].postDataJSON()).toEqual(sales[0].postDataJSON());
  await expect(page.getByText(/Teilverkauf wurde erfasst/)).toBeVisible();
  expect(await timeline()).toHaveLength(2);

  const row = page.getByRole("article", { name: "Buchung " + originalSaleId });
  await expect(row).not.toContainText("Ausführungsplatz laut Verkaufsbeleg");
  await row.getByRole("button", { name: "Ausführungsbeleg zuordnen" }).click();
  const load = row.getByRole("button", { name: "Währungsquellen laden" });
  await load.click();
  const source = row.getByLabel("Quelle und Fundstelle");
  const mic = row.getByLabel(/Handelsplatz laut Ausführungsbeleg/);
  const save = row.getByRole("button", {
    name: "Geprüfte Quellenversion speichern",
  });
  const confirm = row.getByRole("checkbox", { name: /Originalquelle/ });
  const path = `/warrants/${product.id}/currency-evidence`;
  const other = venues.items.find((v) => v.mic === "MUND")!;
  await source.fill("TEST ONLY receipt 1");
  await mic.selectOption(other.id);
  await confirm.check();
  const first = result(path);
  await save.click();
  const receipt = await (await first).json();
  expect(receipt).toMatchObject({
    execution_id: originalSaleId,
    trading_venue_id: other.id,
    currency_code: null,
  });
  const revise = row.getByRole("button", { name: "Quelle korrigieren" });
  await revise.click();
  await source.fill("TEST ONLY corrected receipt");
  await mic.selectOption(venue.id);
  await confirm.check();
  // A concurrent revision must cause a real 409 rather than overwrite its predecessor.
  const concurrent = await post<{ id: string }>(path, {
    ...firstRequest(receipt),
    supersedes_evidence_id: receipt.id,
    source_reference: "TEST ONLY competing correction",
  });
  const conflict = result(path);
  await save.click();
  expect((await conflict).status()).toBe(409);
  await expect(row.getByRole("alert")).toBeFocused();
  await expect(row.getByRole("alert")).toContainText("inzwischen geändert");
  await expect(source).toHaveValue("TEST ONLY corrected receipt");
  await expect(mic).toHaveValue(venue.id);
  await expect(save).toBeDisabled();
  await load.click();
  await expect(row).toContainText("TEST ONLY competing correction");
  await expect(save).toBeDisabled();
  await row
    .getByRole("button", {
      name: "Meine Eingaben für diese Quellenversion prüfen",
    })
    .click();
  await expect(source).toHaveValue("TEST ONLY corrected receipt");
  await expect(mic).toHaveValue(venue.id);
  await expect(confirm).not.toBeChecked();
  await confirm.check();
  const corrected = result(path);
  await save.click();
  const revision = await (await corrected).json();
  expect(revision).toMatchObject({
    supersedes_evidence_id: concurrent.id,
    execution_id: originalSaleId,
    trading_venue_id: venue.id,
  });
  await expect(row).toContainText("TEST ONLY receipt 1 · ersetzt");
  await row
    .getByRole("button", { name: "Quellenbearbeitung schließen" })
    .click();
  await expect(row).toContainText("Ausführungsplatz laut Verkaufsbeleg · XETR");
  const history = await timeline();
  expect(history).toHaveLength(2);
  expect(history[1]).toMatchObject({
    id: originalSaleId,
    execution_venue_mic: "XETR",
    quantity: 2,
  });
  const evidence = await get<{ history: { id: string }[] }>(path);
  expect(evidence.history.map((item) => item.id).sort()).toEqual(
    [receipt.id, concurrent.id, revision.id].sort(),
  );
  await page
    .getByRole("navigation", { name: "Hauptnavigation", exact: true })
    .getByRole("link", { name: "Depot", exact: true })
    .click();
  await page.getByLabel("Position suchen").fill(product.isin!);
  await page
    .getByRole("row")
    .filter({ hasText: product.display_name })
    .getByRole("link", { name: "Verkauf erfassen" })
    .click();
  await expect(sale).toContainText("Maximal 5 Stück offen");
  await sale.getByLabel("Verkaufspreis").fill("4.10");
  const closing = result(trade + "/sales");
  await sale
    .getByRole("button", { name: "Position vollständig schließen" })
    .click();
  expect((await closing).status()).toBe(201);
  await expect(
    page.getByText(/Vollständiger Verkauf wurde erfasst/),
  ).toBeVisible();
  const closed = await timeline();
  expect(closed.map((item) => [item.execution_side, item.quantity])).toEqual([
    ["BUY", 7],
    ["SELL", 2],
    ["SELL", 5],
  ]);
  expect(closed[2].execution_venue_mic).toBeNull();
  expect(await get(trade + "/position")).toMatchObject({
    is_closed: true,
    open_quantity: 0,
  });
  expect(await get(`/trade-plans/${plan.plan.id}`)).toEqual(plan);

  function firstRequest(original: {
    trade_id: string;
    execution_id: string;
    trading_venue_id: string;
  }) {
    return {
      kind: "EXECUTION_DOCUMENT",
      request_id: randomUUID(),
      confirmation: "CONFIRM_SOURCE_REVIEW",
      trade_id: original.trade_id,
      execution_id: original.execution_id,
      trading_venue_id: original.trading_venue_id,
    };
  }
});
