import { randomUUID } from "node:crypto";
import { syntheticIsin } from "./support/synthetic-isin";
import { expect, test, type APIResponse } from "@playwright/test";

test.use({ baseURL: process.env.TRADE_E2E_UI_URL ?? "http://localhost:8080" });
test.skip(
  process.env.TRADE_E2E_WRITES_ALLOWED !== "1",
  "Requires a disposable synthetic database",
);

async function body(response: APIResponse, status = 201) {
  expect(response.status(), await response.text()).toBe(status);
  return response.json();
}

test("two warrants on one underlying retain independent plans through purchase capture", async ({
  page,
  request,
}) => {
  test.setTimeout(90_000);
  const api = process.env.TRADE_E2E_API_URL ?? "http://127.0.0.1:8000/api/v1";
  const token = randomUUID().slice(0, 8);
  const post = async (path: string, data?: object, status = 201) =>
    body(await request.post(api + path, { data }), status);
  const get = async (path: string) => body(await request.get(api + path), 200);
  const venues = await get("/market-reference-data/trading-venues");
  const venue = venues.items.find((v: { mic: string }) => v.mic === "XETR").id;
  const issuer = await post("/market-reference-data/issuers", {
    legal_name: `Synthetic issuer ${token}`,
    display_name: "Synthetic issuer",
  });
  const underlying = await post("/underlyings", {
    name: `Synthetic stock ${token}`,
    type: "STOCK",
    primary_listing: {
      trading_venue_id: venue,
      ticker: `AB${token}`,
      currency_code: "EUR",
    },
  });
  const warrants = [];
  for (const label of ["A", "B"]) {
    const warrant = await post("/warrants", {
      issuer_id: issuer.id,
      underlying_id: underlying.id,
      display_name: `Synthetic call ${label} ${token}`,
      isin: syntheticIsin(),
      wkn: label + token.slice(0, 5).toUpperCase(),
      option_direction: "CALL",
      strike: "100",
      strike_currency_code: "EUR",
      maturity_date: "2099-12-31",
      ratio: "0.1",
      initial_listing: {
        trading_venue_id: venue,
        quotation_currency_code: "EUR",
      },
    });
    warrants.push(warrant);
  }
  // Both entry points must reuse the exact existing product without another proposal.
  const proposalWrites: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/warrants/proposals"))
      proposalWrites.push(r.url());
  });
  const identifier = page.getByLabel("ISIN oder WKN des Optionsscheins");
  const open = page.getByRole("button", { name: "Optionsschein öffnen" });
  await page.goto("/executions");
  await identifier.fill(warrants[0].isin);
  await open.click();
  await expect(page).toHaveURL(`/executions?product_id=${warrants[0].id}`);
  await expect(page.getByLabel("Kaufmenge")).toBeVisible();
  await expect(identifier).toHaveCount(0);
  const purchaseDate = page.getByLabel("Kaufdatum", { exact: true });
  await purchaseDate.fill("2026-08-17");
  await expect(page.getByLabel("Ausführungswährung (Code)")).toHaveValue("EUR");
  await purchaseDate.clear();
  const plans = [];
  for (const [index, warrant] of warrants.entries()) {
    const product = page.getByLabel("Optionsschein für diesen Tradeplan");
    if (index === 0) {
      await page.goto(`/trade-plans?underlying_id=${underlying.id}`);
      await expect(product).toHaveValue("");
      await product.selectOption(warrant.id);
    } else {
      await page.goto("/trade-plans");
      await identifier.fill(warrant.wkn);
      await open.click();
      await expect(page).toHaveURL(`/trade-plans?warrant_id=${warrant.id}`);
      await expect(identifier).toHaveCount(0);
      await expect(product).toBeDisabled();
    }
    await expect(product).toHaveValue(warrant.id);
    await expect(product.locator("option:checked")).toContainText(warrant.isin);
    await page
      .getByLabel("Handelsidee und Begründung")
      .fill(warrant.display_name);
    await expect(page.getByLabel("Währung", { exact: true })).toHaveValue("EUR");
    await page.getByLabel("Einstiegspreis").fill(String(4 + index));
    await page.getByLabel("Technischer Stop").fill("3");
    await page.getByLabel("Kursziel 1", { exact: true }).fill("8");
    await expect(page.getByLabel("Instrument für Stop und Ziele", { exact: true })).toHaveValue("WARRANT");
    await expect(page.getByLabel("Währung für Stop und Ziele", { exact: true })).toHaveValue("EUR");
    await expect(page.getByLabel("Instrument für Stop", { exact: true })).toHaveCount(0);
    await expect(page.getByLabel("Währung für Kursziel 1", { exact: true })).toHaveCount(0);
    await page.getByLabel("Risikoannahme").fill("Synthetic risk");
    const result = page.waitForResponse(
      (r) =>
        r.request().method() === "POST" && r.url().endsWith("/trade-plans"),
    );
    await page
      .getByRole("button", { name: "Tradeplan als Entwurf speichern" })
      .click();
    const saved = await result;
    expect(saved.status(), await saved.text()).toBe(201);
    const plan = await saved.json();
    expect(plan.plan.warrant_id).toBe(warrant.id);
    const binding = { basis: "WARRANT", instrument_id: warrant.id, currency: "EUR" };
    expect(plan.latest_version.invalidation.price_binding).toEqual(binding);
    expect(plan.latest_version.targets[0].price_binding).toEqual(binding);
    expect(Number(plan.latest_version.entry.price)).toBe(4 + index);
    plans.push(plan);
    await expect(
      page.getByRole("heading", { name: "Version 1 · Entwurf" }),
    ).toBeVisible();
  }
  await page.goto("/trade-plans/overview");
  await page.reload();
  for (const [index, warrant] of warrants.entries()) {
    const card = page.locator(`#plan-${plans[index].plan.id}`);
    await expect(card).toContainText(warrant.display_name);
    await expect(card).toContainText(warrant.isin);
    await expect(card).not.toContainText(warrants[1 - index].isin);
  }
  const approve = async (planId: string, versionId: string) => {
    const path = `/trade-plans/${planId}/versions/${versionId}`;
    await post(path + "/submit-review", undefined, 200);
    await post(path + "/approve", undefined, 200);
  };
  for (const plan of plans) await approve(plan.plan.id, plan.latest_version.id);
  const beforeB = await get(`/trade-plans/${plans[1].plan.id}`);
  const a = plans[0].plan.id;
  await page
    .locator(`#plan-${a}`)
    .getByRole("link", { name: "Öffnen", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Neue Planversion erstellen" })
    .click();
  await page.getByLabel("Einstiegspreis").fill("6");
  await page.getByLabel("Änderungsgrund").fill("Synthetic re-evaluation A");
  const amendment = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().endsWith("/amendments"),
  );
  await page
    .getByRole("button", { name: "Neue Entwurfsversion speichern" })
    .click();
  const updated = await (await amendment).json();
  expect(Number(updated.entry.price)).toBe(6);
  await approve(a, updated.id);
  expect(await get(`/trade-plans/${plans[1].plan.id}`)).toEqual(beforeB);
  const captureWrites: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().includes("/purchases/"))
      captureWrites.push(r.url());
  });
  for (const [index, warrant] of warrants.entries()) {
    const plan = plans[index];
    const version = index === 0 ? updated : plan.latest_version;
    const run = await post("/product-selection-runs", {
      trade_plan_id: plan.plan.id,
      trade_plan_version_id: version.id,
    });
    expect(
      run.evaluations.map((e: { warrant_id: string }) => e.warrant_id),
    ).toEqual([warrant.id]);
    await post(`/product-selection-runs/${run.run.id}/selection`, {
      product_evaluation_id: run.evaluations[0].id,
      rationale: "Synthetic confirmation with missing quote",
    });
    await page.goto("/trade-plans/overview");
    await page
      .locator(`#plan-${plan.plan.id}`)
      .getByRole("link", { name: "Ausgewählten Optionsschein prüfen" })
      .click();
    await page
      .getByRole("link", { name: "Tatsächlichen Kauf erfassen", exact: true })
      .click();
    await expect(
      page.getByRole("region", { name: "Optionsschein für diesen Kauf" }).getByText(warrant.display_name, { exact: true }),
    ).toBeVisible();
    await expect(
      page
        .getByText(new RegExp(warrant.isin))
        .filter({ visible: true })
        .first(),
    ).toBeVisible();
    await expect(page.getByLabel("Kaufmenge")).toBeVisible();
  }
  expect(captureWrites).toEqual([]);
  expect(proposalWrites).toEqual([]);
});
