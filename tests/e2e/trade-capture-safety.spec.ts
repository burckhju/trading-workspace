import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test.use({
  baseURL: process.env.TRADE_E2E_UI_URL ?? "http://localhost:8080",
  timezoneId: "Europe/Berlin",
});
test.skip(
  process.env.TRADE_E2E_WRITES_ALLOWED !== "1",
  "Requires an explicitly disposable test stack",
);

test("backdated purchase, duplicate prevention, explicit additional purchase and cancellation", async ({
  page,
  request,
}) => {
  test.setTimeout(60_000);
  const root = process.env.TRADE_E2E_API_URL ?? "http://127.0.0.1:8000/api/v1";
  const productName = `Trade safety browser warrant ${randomUUID().slice(0, 8)}`;
  const issuer = await request.post(`${root}/market-reference-data/issuers`, {
    data: {
      legal_name: `Trade safety ${randomUUID()}`,
      display_name: "Trade safety browser",
    },
  });
  expect(issuer.status()).toBe(201);
  const venues = (
    await (
      await request.get(`${root}/market-reference-data/trading-venues`)
    ).json()
  ).items;
  const underlying = await request.post(`${root}/underlyings`, {
    data: {
      name: "Trade safety stock",
      type: "STOCK",
      primary_listing: {
        trading_venue_id: venues.find((v: { mic: string }) => v.mic === "XETR")
          .id,
        ticker: `TS${Date.now()}`,
        currency_code: "EUR",
      },
    },
  });
  expect(underlying.status()).toBe(201);
  const warrant = await request.post(`${root}/warrants`, {
    data: {
      issuer_id: (await issuer.json()).id,
      underlying_id: (await underlying.json()).id,
      display_name: productName,
      option_direction: "CALL",
      strike: "500",
      strike_currency_code: "USD",
      maturity_date: "2099-12-31",
      ratio: "0.1",
    },
  });
  expect(warrant.status()).toBe(201);
  const productId = (await warrant.json()).id;
  const payload = {
    product_id: productId,
    quantity: 10,
    price_per_unit: "0.55",
    executed_on: "2026-08-17",
    execution_timezone: "Europe/Berlin",
    request_id: randomUUID(),
  };
  const initial = await request.post(
    `${root}/trade-position/purchases/external`,
    { data: payload },
  );
  expect(initial.status()).toBe(201);
  const tradeId = (await initial.json()).trade.id;
  const retry = await request.post(
    `${root}/trade-position/purchases/external`,
    { data: payload },
  );
  expect((await retry.json()).trade.id).toBe(tradeId);
  const duplicate = await request.post(
    `${root}/trade-position/purchases/external`,
    { data: { ...payload, request_id: randomUUID() } },
  );
  expect(duplicate.status()).toBe(409);
  expect((await duplicate.json()).code).toBe("OPEN_TRADE_EXISTS");
  // The direct form must preserve the proposed purchase and link only the confirmed trade.
  await page.goto(`/executions?product_id=${productId}`);
  const direct = page.getByRole("form", { name: "Externen Kauf buchen" });
  await direct.getByLabel("Kaufdatum", { exact: true }).fill("2026-08-18");
  await direct.getByLabel("Kaufmenge").fill("5");
  await direct.getByLabel("Kaufpreis").fill("2,90");
  await direct.getByLabel("Ausführungswährung (Code)").fill("EUR");
  const conflict = page.waitForResponse(
    (r) =>
      r.request().method() === "POST" &&
      r.url().endsWith("/purchases/external"),
  );
  await direct
    .getByRole("button", { name: "Externen Kauf bestätigen und buchen" })
    .click();
  expect((await conflict).status()).toBe(409);
  await expect(
    page.getByRole("alert").filter({ hasText: "offener Trade" }),
  ).toBeFocused();
  await expect(direct.getByLabel("Kaufmenge")).toHaveValue("5");
  await expect(direct.getByLabel("Kaufpreis")).toHaveValue("2,90");
  await expect(direct.getByLabel("Ausführungswährung (Code)")).toHaveValue(
    "EUR",
  );
  const existing = page.getByRole("link", {
    name: /Bestehende Buchungen prüfen/,
  });
  await expect(existing).toHaveAttribute(
    "href",
    `/trade-management?trade_id=${tradeId}#execution-dates`,
  );
  await page
    .getByRole("button", { name: "Eingaben zum Nachkauf mitnehmen" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Nachkauf erfassen" }),
  ).toBeVisible();
  await expect(
    page.getByText(/Eingaben übernommen, noch nicht gebucht/),
  ).toBeVisible();
  await expect(page.getByLabel("Nachkaufmenge")).toHaveValue("5");
  await expect(page.getByLabel("Nachkaufpreis")).toHaveValue("2.90");
  await expect(page.getByLabel("Nachkaufdatum", { exact: true })).toHaveValue(
    "2026-08-18",
  );
  const additionalForm = page.getByRole("form", { name: "Nachkauf erfassen" });
  await expect(
    additionalForm.getByLabel("Ausführungswährung (Code)"),
  ).toHaveValue("EUR");
  const before = await (
    await request.get(`${root}/trade-position/trades/${tradeId}/position`)
  ).json();
  expect(before.open_quantity).toBe(10);
  // An unknown three-letter currency passes syntax checks but is rejected by
  // the real owner. The transaction must not change the position or lose inputs.
  const currencyInput = additionalForm.getByLabel("Ausführungswährung (Code)");
  await currencyInput.fill("ZZQ");
  const rejected = page.waitForResponse(
    (r) =>
      r.request().method() === "POST" &&
      r.url().endsWith(`/trades/${tradeId}/purchases`),
  );
  await additionalForm
    .getByRole("button", { name: "Nachkauf speichern" })
    .click();
  const rejection = await rejected;
  expect(rejection.status()).toBe(422);
  expect((await rejection.json()).code).toBe("CURRENCY_NOT_FOUND");
  await expect(currencyInput).toBeFocused();
  await expect(additionalForm.getByRole("alert")).toContainText(
    "Währungskatalog",
  );
  await expect(currencyInput).toHaveValue("ZZQ");
  await expect(additionalForm.getByLabel("Nachkaufmenge")).toHaveValue("5");
  await expect(additionalForm.getByLabel("Nachkaufpreis")).toHaveValue("2.90");
  await expect(
    additionalForm.getByLabel("Nachkaufdatum", { exact: true }),
  ).toHaveValue("2026-08-18");
  const afterRejected = await (
    await request.get(`${root}/trade-position/trades/${tradeId}/position`)
  ).json();
  expect(afterRejected).toEqual(before);
  await currencyInput.fill("EUR");
  const additional = page.waitForRequest(
    (r) =>
      r.method() === "POST" && r.url().endsWith(`/trades/${tradeId}/purchases`),
  );
  await page.getByRole("button", { name: "Nachkauf speichern" }).click();
  const correctedRequest = (await additional).postDataJSON();
  expect(correctedRequest.request_id).not.toBe(
    rejection.request().postDataJSON().request_id,
  );
  expect(correctedRequest).toMatchObject({
    quantity: 5,
    price_per_unit: "2.90",
    executed_on: "2026-08-18",
    currency_confirmation: {
      currency_code: "EUR",
      source: "USER_CONFIRMED",
      note: null,
    },
  });
  await expect(
    page.getByText("Nachkauf beim bestehenden Trade erfasst."),
  ).toBeVisible();
  const position = await (
    await request.get(`${root}/trade-position/trades/${tradeId}/position`)
  ).json();
  expect(position.open_quantity).toBe(15);
  expect(position.opened_on).toBe("2026-08-17");
  await expect(page.getByLabel("Verkaufsdatum", { exact: true })).toBeVisible();
  // (10 × 0.55 + 5 × 2.90) / 15 = 4/3. The first BUY still lacks currency; the later BUY retains its explicitly entered EUR.
  await page
    .getByRole("navigation", { name: "Hauptnavigation", exact: true })
    .getByRole("link", { name: "Depot", exact: true })
    .click();
  await page.getByLabel("Position suchen").fill(productName);
  const row = page.getByRole("row").filter({ hasText: productName });
  await expect(row).toContainText("≈ 1,3333 · Währung offen");
  await row.getByRole("link", { name: "Trade öffnen" }).click();
  const valuation = page.getByRole("region", { name: "Produktbewertung" });
  await expect(valuation).toContainText("≈ 1,3333 · Währung offen");
  await expect(valuation).toContainText("1.333333333333333333333333333");
  await page.getByRole("link", { name: "Bearbeiten", exact: true }).click();
  await page.getByRole("button", { name: "Stornierung prüfen" }).click();
  const confirm = page.getByRole("button", {
    name: "Fehleingabe verbindlich stornieren",
  });
  await expect(confirm).toBeDisabled();
  await page.getByLabel("Stornogrund").fill("Browser test entry mistake");
  await page
    .getByRole("checkbox", { name: /genau dieser Trade eine Fehleingabe/ })
    .check();
  await confirm.click();
  await expect(page.getByText(/STORNIERT am/)).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Nachkauf erfassen" }),
  ).toHaveCount(0);
  const timeline = await (
    await request.get(`${root}/trade-position/trades/${tradeId}/timeline`)
  ).json();
  expect(
    timeline.filter((r: { kind: string }) => r.kind === "CANCELLATION"),
  ).toHaveLength(1);
  expect(
    timeline.filter(
      (r: { execution_side: string }) => r.execution_side === "SELL",
    ),
  ).toHaveLength(0);
  const workspace = await (
    await request.get(`${root}/operational-workspace/positions`)
  ).json();
  expect(
    workspace.positions.some(
      (p: { trade_id: string }) => p.trade_id === tradeId,
    ),
  ).toBe(false);
  // The old retry must not resurrect a cancelled trade; an explicit NEW request can open one.
  expect(
    (
      await request.post(`${root}/trade-position/purchases/external`, {
        data: payload,
      })
    ).status(),
  ).toBe(409);
  expect(
    (
      await request.post(`${root}/trade-position/purchases/external`, {
        data: { ...payload, request_id: randomUUID() },
      })
    ).status(),
  ).toBe(201);
});
