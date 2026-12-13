import { randomUUID } from "node:crypto";
import {
  expect,
  test,
  type APIRequestContext,
  type APIResponse,
  type Page,
} from "@playwright/test";
import { syntheticIsin } from "./support/synthetic-isin";

test.use({ baseURL: process.env.TRADE_E2E_UI_URL ?? "http://localhost:8080" });
test.skip(
  process.env.TRADE_E2E_WRITES_ALLOWED !== "1",
  "Requires an explicitly disposable synthetic PostgreSQL stack",
);
test.describe.configure({ mode: "serial" });

const api = process.env.TRADE_E2E_API_URL ?? "http://127.0.0.1:8000/api/v1";
const prefix = `ZZ SYNTHSEL ${randomUUID().slice(0, 8)}`;
let issuerId: string;
let venueId: string;
let target: { id: string; name: string; isin: string; wkn: string };
let twin: typeof target;
let blocked: typeof target;
const total = 107;

async function body(response: APIResponse, status = 200) {
  expect(response.status(), await response.text()).toBe(status);
  return response.json();
}

async function stock(request: APIRequestContext, label: string) {
  return body(
    await request.post(`${api}/underlyings`, {
      data: {
        name: `${prefix} ${label}`,
        type: "STOCK",
        isin: syntheticIsin(),
        wkn: randomUUID().replaceAll("-", "").slice(0, 6).toUpperCase(),
        primary_listing: {
          trading_venue_id: venueId,
          ticker: `S${randomUUID().slice(0, 8)}`,
          currency_code: "EUR",
        },
      },
    }),
    201,
  );
}

test.beforeAll(async ({ request }) => {
  test.setTimeout(60_000);
  const venues = await body(
    await request.get(`${api}/market-reference-data/trading-venues`),
  );
  venueId = venues.items.find(
    (item: { mic: string }) => item.mic === "XETR",
  ).id;
  issuerId = (
    await body(
      await request.post(`${api}/market-reference-data/issuers`, {
        data: { legal_name: `${prefix} Bank`, display_name: `${prefix} Bank` },
      }),
      201,
    )
  ).id;
  // Real owner writes and real server pagination; no API response fixtures.
  for (let index = 0; index < 104; index++) {
    await stock(request, `A filler ${String(index).padStart(3, "0")}`);
  }
  target = await stock(request, "Z Identischer Name");
  twin = await stock(request, "Z Identischer Name");
  blocked = await stock(request, "B Gesperrte Aktie");
  await body(
    await request.post(`${api}/underlyings/${blocked.id}/deactivate`, {
      data: { version: 1 },
    }),
  );
  const first = await body(
    await request.get(`${api}/underlyings`, {
      params: { q: prefix, limit: 100 },
    }),
  );
  expect(first.total).toBe(total);
  expect(first.items).toHaveLength(100);
  expect(first.items.map((item: { id: string }) => item.id)).not.toContain(
    target.id,
  );
});

async function openForm(page: Page) {
  await page.goto("/warrants-admin");
  await page
    .getByRole("button", { name: "Neues Produkt", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Stammdaten manuell eingeben", exact: true })
    .click();
  await expect(
    page.getByLabel("Basiswert suchen", { exact: true }),
  ).toBeVisible();
}

async function fillWarrant(page: Page, name: string) {
  const isin = syntheticIsin();
  const form = page.getByRole("form", {
    name: "Optionsschein anlegen",
    exact: true,
  });
  await form.getByLabel("Anzeigename *", { exact: true }).fill(name);
  await form
    .getByRole("combobox", { name: "Emittent *", exact: true })
    .selectOption(issuerId);
  await form.getByLabel("ISIN", { exact: true }).fill(isin);
  await form
    .getByRole("combobox", { name: "Richtung *", exact: true })
    .selectOption("PUT");
  await form.getByLabel("Strike *", { exact: true }).fill("123.45");
  await form.getByLabel("Strike-Währung", { exact: true }).selectOption("USD");
  await form.getByLabel("Fälligkeit *", { exact: true }).fill("2099-12-31");
  await form.getByLabel(/Bezugsverhältnis/).fill("0.01");
  return { form, isin };
}

async function saveAndReadback(
  page: Page,
  request: APIRequestContext,
  name: string,
  owner: string,
) {
  const response = page.waitForResponse(
    (value) =>
      value.request().method() === "POST" &&
      new URL(value.url()).pathname.endsWith("/warrants"),
  );
  await page
    .getByRole("button", { name: "Optionsschein anlegen", exact: true })
    .click();
  const saved = await body(await response, 201);
  expect(saved.underlying_id).toBe(owner);
  await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
  await expect(
    page.getByText(target.name, { exact: false }).first(),
  ).toBeVisible();
  const reloaded = await body(await request.get(`${api}/warrants/${saved.id}`));
  expect(reloaded.underlying_id).toBe(owner);
  const stocks = await body(
    await request.get(`${api}/underlyings`, { params: { q: prefix } }),
  );
  expect(stocks.total).toBe(total);
  const exact = await body(
    await request.get(`${api}/underlyings`, { params: { q: target.isin } }),
  );
  expect(exact.items.map((item: { id: string }) => item.id)).toEqual([
    target.id,
  ]);
  return saved;
}

test("name, ISIN and WKN find the original beyond 100; equal names require an explicit ID choice", async ({
  page,
  request,
}) => {
  await openForm(page);
  const search = page.getByLabel("Basiswert suchen", { exact: true });
  const selection = page.getByRole("combobox", {
    name: "Basiswert *",
    exact: true,
  });
  await search.fill(target.name);
  await expect(selection.locator("option")).toHaveCount(3);
  await expect(selection).toHaveValue("");
  await expect(selection.locator(`option[value="${target.id}"]`)).toContainText(
    target.isin,
  );
  await expect(selection.locator(`option[value="${twin.id}"]`)).toContainText(
    twin.isin,
  );
  for (const identifier of [
    target.isin.toLowerCase(),
    target.wkn.toLowerCase(),
  ]) {
    await search.fill(identifier);
    await expect(selection.locator("option")).toHaveCount(2);
    await expect(
      selection.locator(`option[value="${target.id}"]`),
    ).toBeAttached();
    await expect(selection).toHaveValue("");
  }
  await selection.selectOption(target.id);
  const name = `${prefix} name lookup warrant`;
  await fillWarrant(page, name);
  await saveAndReadback(page, request, name, target.id);
});

test("the next results page remains reachable and preserves the warrant draft", async ({
  page,
  request,
}) => {
  await openForm(page);
  const name = `${prefix} paged warrant`;
  const { form, isin } = await fillWarrant(page, name);
  await page.getByLabel("Basiswert suchen", { exact: true }).fill(prefix);
  await expect(
    page.getByText(`1–100 von ${total} Basiswerten`, { exact: true }),
  ).toBeVisible();
  await expect(page.locator(`select option[value="${target.id}"]`)).toHaveCount(
    0,
  );
  await page
    .getByRole("button", { name: "Weitere Basiswerte", exact: true })
    .click();
  await expect(
    page.getByText(`101–107 von ${total} Basiswerten`, { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("combobox", { name: "Basiswert *", exact: true })
    .selectOption(target.id);
  await expect(form.getByLabel("ISIN", { exact: true })).toHaveValue(isin);
  await expect(form.getByLabel("Anzeigename *", { exact: true })).toHaveValue(
    name,
  );
  await saveAndReadback(page, request, name, target.id);
});

test("an exact duplicate offers reuse and keeps product terms and listing inputs", async ({
  page,
  request,
}) => {
  await openForm(page);
  const name = `${prefix} duplicate recovery warrant`;
  const { form, isin } = await fillWarrant(page, name);
  await form.getByLabel("Bekannte Notierung selbst angeben").check();
  await form
    .getByLabel("Handelsplatz des Optionsscheins", { exact: true })
    .selectOption(venueId);
  await form
    .getByLabel("Handelswährung des Optionsscheins", { exact: true })
    .fill("EUR");
  await form
    .getByLabel("Börsensymbol des Optionsscheins", { exact: true })
    .fill(`P${randomUUID().slice(0, 8)}`);
  await page
    .getByRole("button", { name: "Aktie anlegen", exact: true })
    .click();
  const dialog = page.getByRole("dialog", {
    name: "Aktie anlegen",
    exact: true,
  });
  await dialog.getByLabel("Name *", { exact: true }).fill(target.name);
  await dialog.getByLabel("ISIN", { exact: true }).fill(target.isin);
  await dialog.getByLabel("WKN", { exact: true }).fill(target.wkn);
  await dialog
    .getByLabel("Ticker *", { exact: true })
    .fill(`D${randomUUID().slice(0, 8)}`);
  const response = page.waitForResponse(
    (value) =>
      value.request().method() === "POST" &&
      new URL(value.url()).pathname.endsWith("/underlyings"),
  );
  await dialog.getByRole("button", { name: "Speichern", exact: true }).click();
  const duplicate = await body(await response, 409);
  expect(duplicate.details[0].context.existing_underlying_id).toBe(target.id);
  await dialog
    .getByRole("button", { name: "Vorhandene Aktie verwenden", exact: true })
    .click();
  await expect(dialog).toHaveCount(0);
  await expect(
    page.getByRole("combobox", { name: "Basiswert *", exact: true }),
  ).toHaveValue(target.id);
  await expect(form.getByLabel("ISIN", { exact: true })).toHaveValue(isin);
  await expect(
    form.getByRole("combobox", { name: "Richtung *", exact: true }),
  ).toHaveValue("PUT");
  await expect(form.getByLabel("Strike *", { exact: true })).toHaveValue(
    "123.45",
  );
  await expect(form.getByLabel("Strike-Währung", { exact: true })).toHaveValue(
    "USD",
  );
  await expect(form.getByLabel("Fälligkeit *", { exact: true })).toHaveValue(
    "2099-12-31",
  );
  await expect(form.getByLabel(/Bezugsverhältnis/)).toHaveValue("0.01");
  await expect(
    form.getByLabel("Handelswährung des Optionsscheins", { exact: true }),
  ).toHaveValue("EUR");
  const saved = await saveAndReadback(page, request, name, target.id);
  const terms = await body(
    await request.get(`${api}/warrants/${saved.id}/terms`),
  );
  expect(terms[0].option_direction).toBe("PUT");
  expect(Number(terms[0].strike)).toBe(123.45);
  expect(terms[0].strike_currency_code).toBe("USD");
  const listings = await body(
    await request.get(`${api}/warrants/${saved.id}/listings`),
  );
  expect(listings).toHaveLength(1);
  expect(listings[0].quotation_currency_code).toBe("EUR");
});

test("an inactive stock explains the block and duplicate recovery cannot reactivate it", async ({
  page,
  request,
}) => {
  await openForm(page);
  const name = `${prefix} retained blocked draft`;
  const { form } = await fillWarrant(page, name);
  await page.getByLabel("Basiswert suchen", { exact: true }).fill(blocked.isin);
  await expect(
    page.locator(`select option[value="${blocked.id}"]`),
  ).toHaveJSProperty("disabled", true);
  const selection = page.getByRole("combobox", {
    name: "Basiswert *",
    exact: true,
  });
  await selection.focus();
  await selection.press("ArrowDown");
  await expect(selection).toHaveValue("");
  await expect(
    page.getByText(/Der Basiswert ist deaktiviert.*Stammdaten prüfen/),
  ).toBeVisible();
  await expect(
    page.getByRole("combobox", { name: "Basiswert *", exact: true }),
  ).toHaveValue("");
  await page
    .getByRole("button", { name: "Aktie anlegen", exact: true })
    .click();
  const dialog = page.getByRole("dialog", {
    name: "Aktie anlegen",
    exact: true,
  });
  await dialog.getByLabel("Name *", { exact: true }).fill(blocked.name);
  await dialog.getByLabel("ISIN", { exact: true }).fill(blocked.isin);
  await dialog
    .getByLabel("Ticker *", { exact: true })
    .fill(`B${randomUUID().slice(0, 8)}`);
  await dialog.getByRole("button", { name: "Speichern", exact: true }).click();
  await expect(
    dialog.getByRole("region", { name: "Vorhandene Aktie" }),
  ).toContainText("deaktiviert");
  await expect(
    dialog.getByRole("button", { name: "Vorhandene Aktie verwenden" }),
  ).toHaveCount(0);
  page.once("dialog", (confirmation) => confirmation.accept());
  await dialog.getByRole("button", { name: "Abbrechen", exact: true }).click();
  await expect(form.getByLabel("Anzeigename *", { exact: true })).toHaveValue(
    name,
  );
  const persisted = await body(
    await request.get(`${api}/underlyings/${blocked.id}`),
  );
  expect(persisted.lifecycle_status).toBe("INACTIVE");
  expect(persisted.version).toBe(2);
  const stocks = await body(
    await request.get(`${api}/underlyings`, { params: { q: prefix } }),
  );
  expect(stocks.total).toBe(total);
});
