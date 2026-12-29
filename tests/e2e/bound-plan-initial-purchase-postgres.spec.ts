import { randomUUID } from "node:crypto";
import { expect, test, type APIResponse, type Request } from "@playwright/test";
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

test("real PostgreSQL: bound plans keep their warrant, adopt a reviewed currency and save only the actual purchase price", async ({
  page,
  request,
  baseURL,
}) => {
  test.setTimeout(120_000);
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
  for (const label of ["A", "B"]) {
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
      invalidation: { stop_price: "90", price_binding: { basis: "UNDERLYING", instrument_id: underlying.id, currency: "EUR" } },
      targets: [{ sequence: 1, price: "120", price_binding: { basis: "UNDERLYING", instrument_id: underlying.id, currency: "EUR" } }],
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
