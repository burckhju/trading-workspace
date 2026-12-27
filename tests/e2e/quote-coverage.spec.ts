import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

// Match the deployment origin, as in the other real backend browser tests.
test.use({ baseURL: "http://localhost:8080" });

test("held warrant quote sources are visible from workspace without extra writes or invented coverage", async ({
  page,
  request,
}) => {
  test.skip(
    process.env.TRADE_E2E_WRITES_ALLOWED !== "1",
    "Synthetic capture only in disposable CI database",
  );
  const root = "http://127.0.0.1:8000/api/v1";
  const marker = randomUUID();
  const issuer = await request.post(`${root}/market-reference-data/issuers`, {
    data: {
      legal_name: `Synthetic coverage ${marker}`,
      display_name: "Synthetic coverage issuer",
    },
  });
  expect(issuer.status()).toBe(201);
  const venues = await (
    await request.get(`${root}/market-reference-data/trading-venues`)
  ).json();
  const underlying = await request.post(`${root}/underlyings`, {
    data: {
      name: `Synthetic coverage ${marker}`,
      type: "STOCK",
      primary_listing: {
        trading_venue_id: venues.items.find(
          (v: { mic: string }) => v.mic === "XETR",
        ).id,
        ticker: `Q${marker.slice(0, 8)}`,
        currency_code: "EUR",
      },
    },
  });
  expect(underlying.status()).toBe(201);
  const name = `Synthetic coverage warrant ${marker}`;
  const warrant = await request.post(`${root}/warrants`, {
    data: {
      issuer_id: (await issuer.json()).id,
      underlying_id: (await underlying.json()).id,
      display_name: name,
      option_direction: "CALL",
      strike: "100",
      strike_currency_code: "EUR",
      maturity_date: "2099-12-31",
      ratio: "0.1",
    },
  });
  expect(warrant.status()).toBe(201);
  const buy = await request.post(`${root}/trade-position/purchases/external`, {
    data: {
      product_id: (await warrant.json()).id,
      quantity: 10,
      price_per_unit: "1.00",
      executed_on: "2026-08-17",
      execution_timezone: "Europe/Berlin",
      request_id: randomUUID(),
    },
  });
  expect(buy.status()).toBe(201);
  const trade = (await buy.json()).trade;
  const before = await (
    await request.get(`${root}/trade-position/trades/${trade.id}/timeline`)
  ).json();
  const writes: string[] = [];
  page.on("request", (req) => {
    if (req.method() !== "GET") writes.push(req.url());
  });
  await page.goto("/data-sources");
  await page.getByText("Automatischer Kursabruf", { exact: true }).click();
  const panel = page.getByRole("region", {
    name: "Kursquellen im Depot",
    exact: true,
  });
  await panel
    .getByRole("button", { name: "Kursquellen im Depot prüfen", exact: true })
    .click();
  const row = panel.getByRole("row").filter({ hasText: name });
  await expect(row).toBeVisible();
  await expect(
    row.getByText("Keine nutzbare Kurszuordnung", { exact: true }),
  ).toBeVisible();
  await row.getByText("Kurswege (0)", { exact: true }).click();
  await expect(
    row.getByText(/Keine passende gespeicherte Notierung/),
  ).toBeVisible();
  await panel.getByLabel("Nur Prüfbedarf", { exact: true }).check();
  await expect(row).toBeVisible();
  await expect(panel.getByText(/keine Orderfreigabe/)).toBeVisible();
  expect(writes).toEqual([]);
  expect(
    await (
      await request.get(`${root}/trade-position/trades/${trade.id}/timeline`)
    ).json(),
  ).toEqual(before);
});

test("issuer and exchange refresh evidence stays readable on mobile", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/v1/market-data/warrants/quote-coverage", (route) =>
    route.fulfill({
      json: {
        assessed_at: "2026-10-13T16:00:00Z",
        scheduler_enabled: true,
        scheduler_leader: true,
        configured_sources: ["MORGAN_STANLEY"],
        source_order: ["MORGAN_STANLEY"],
        items: [
          {
            warrant_id: "synthetic-issuer-diagnostics",
            name: "Synthetic issuer diagnostics",
            isin: null,
            wkn: null,
            issuer: "Synthetic issuer",
            coverage: "QUOTE_TIMESTAMP_UNKNOWN",
            routes: [],
            refresh_status: "MIXED",
            refresh_reason: null,
            checked_at: null,
            next_run_at: null,
            discovery_reasons: [],
            refresh_jobs: [
              {
                lane: "ISSUER_QUOTES",
                status: "AVAILABLE",
                reason: "QUOTE_OBSERVATIONS_AVAILABLE",
                checked_at: "2026-10-13T16:00:00Z",
                next_run_at: null,
              },
              {
                lane: "WARRANT_QUOTES",
                status: "ERROR",
                reason: "QUOTE_REFRESH_FAILED",
                checked_at: "2026-10-13T15:59:00Z",
                next_run_at: null,
              },
            ],
          },
        ],
      },
    }),
  );
  await page.goto("/data-sources");
  await page.getByText("Automatischer Kursabruf", { exact: true }).click();
  const panel = page.getByRole("region", {
    name: "Kursquellen im Depot",
    exact: true,
  });
  await panel
    .getByRole("button", { name: "Kursquellen im Depot prüfen", exact: true })
    .click();
  await expect(
    panel.getByText("Kurszeitpunkt nicht belegt", { exact: true }),
  ).toBeVisible();
  await expect(
    panel.getByText("Emittentenabruf: Schedulerlauf abgeschlossen", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    panel.getByText("Weitere Kursquellen: Letzter Abruf fehlgeschlagen", {
      exact: true,
    }),
  ).toBeVisible();
  await panel.getByLabel("Nur Prüfbedarf", { exact: true }).check();
  await expect(
    panel.getByText("Synthetic issuer diagnostics", { exact: true }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
});

test("provider pause keeps the original bid and recovery requires a new observation", async ({
  page,
}) => {
  // Synthetic UI contract, not a live provider or entitlement test.
  let state = 0;
  const observed = [
    "2026-10-13T10:00:00Z",
    "2026-10-13T10:00:00Z",
    "2026-10-13T12:05:00Z",
  ];
  const writes: string[] = [];
  page.on("request", (request) => {
    if (request.method() !== "GET") writes.push(request.url());
  });
  await page.route("**/api/v1/market-data/warrants/quote-coverage", (route) =>
    route.fulfill({
      json: {
        assessed_at: "2026-10-13T12:06:00Z",
        scheduler_enabled: true,
        scheduler_leader: true,
        source_order: ["BOERSE_STUTTGART_DELAYED"],
        configured_sources: ["BOERSE_STUTTGART_DELAYED"],
        items: [
          {
            warrant_id: "synthetic-provider-pause",
            name: "Synthetic provider pause",
            isin: null,
            wkn: null,
            issuer: "Synthetic issuer",
            coverage:
              state === 2 ? "BID_WITHIN_AGE_BUDGET" : "HISTORICAL_BID_ONLY",
            refresh_status: state === 2 ? "AVAILABLE" : "ERROR",
            discovery_reasons: [],
            routes: [
              {
                provider: "BOERSE_STUTTGART_DELAYED",
                listing_id: "synthetic-listing",
                mic: "XSTU",
                currency: "EUR",
                configured: true,
                route_reason: "ROUTE_IDENTITY_VERIFIED",
                observation_status:
                  state === 2 ? "BID_WITHIN_AGE_BUDGET" : "OLDER_BID",
                bid: state === 2 ? "1.25" : "1.20",
                ask: "1.30",
                observed_at: observed[state],
                retrieved_at: observed[state],
                age_seconds: state === 2 ? 60 : 7560,
                refresh_error: [
                  "STUTTGART_HTTP_403",
                  "STUTTGART_REQUEST_THROTTLED",
                  null,
                ][state],
              },
            ],
          },
        ],
      },
    }),
  );
  await page.goto("/data-sources");
  await page.getByText("Automatischer Kursabruf", { exact: true }).click();
  const panel = page.getByRole("region", {
    name: "Kursquellen im Depot",
    exact: true,
  });
  const reload = panel.getByRole("button", {
    name: "Kursquellen im Depot prüfen",
    exact: true,
  });
  for (state = 0; state < 3; state++) {
    await reload.click();
    await panel.getByText("Kurswege (1)", { exact: true }).click();
    const time = panel.getByText(/^Kurszeit:/).locator("time");
    await expect(time).toHaveAttribute("datetime", observed[state]);
    if (state < 2) {
      await expect(
        panel.getByText("Geld: 1.20 EUR", { exact: true }),
      ).toBeVisible();
      await expect(
        panel.getByText(/aktueller Providererfolg nicht bestätigt/),
      ).toBeVisible();
      await expect(
        panel.getByText(
          state === 0
            ? /Stuttgart verweigert den Zugriff/
            : /kein neuer HTTP-Abruf/,
        ),
      ).toBeVisible();
    } else {
      await expect(
        panel.getByText("Geld: 1.25 EUR", { exact: true }),
      ).toBeVisible();
      await expect(
        panel.getByText(/aktueller Providererfolg nicht bestätigt/),
      ).toHaveCount(0);
    }
  }
  expect(writes).toEqual([]);
});
