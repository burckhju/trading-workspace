import { expect, test, type Page } from "@playwright/test";
import {
  planContextFixture,
  underlyingContextFixture,
} from "./support/plan-context-fixtures";

test.use({ timezoneId: "Europe/Berlin" });

const planId = "10000000-0000-4000-8000-000000000001";
const versionId = "10000000-0000-4000-8000-000000000002";
const underlyingId = "10000000-0000-4000-8000-000000000003";
const warrantId = "10000000-0000-4000-8000-000000000004";

async function openCheck(page: Page, stop: string, bound = true) {
  const plan = planContextFixture(planId, versionId, underlyingId, {
    invalidation: {
      stop_price: stop,
      invalidation_rule: null,
      rationale: null,
      price_binding: bound
        ? { basis: "UNDERLYING", instrument_id: underlyingId, currency: "EUR" }
        : null,
    },
  });
  plan.plan.warrant_id = warrantId;
  // A plan price must not stand in for the observed bid.
  plan.latest_version.entry.price = "105";
  const stock = underlyingContextFixture(underlyingId);
  stock.listings = [
    {
      ...stock.primary_listing!,
      underlying_id: underlyingId,
      is_primary: true,
      lifecycle_status: "ACTIVE",
      version: 1,
      created_at: stock.created_at,
      updated_at: stock.updated_at,
    },
  ];
  const responses: Record<string, unknown> = {
    [`trade-plans/${planId}`]: plan,
    [`trade-plans/${planId}/versions`]: [plan.latest_version],
    [`trade-plans/${planId}/versions/${versionId}`]: plan.latest_version,
    [`underlyings/${underlyingId}`]: stock,
    [`warrants/${warrantId}`]: {
      id: warrantId,
      underlying_id: underlyingId,
      display_name: "Synthetischer Call",
      lifecycle_status: "ACTIVE",
    },
    [`warrants/${warrantId}/terms`]: [
      {
        id: "10000000-0000-4000-8000-000000000005",
        warrant_id: warrantId,
        option_direction: "CALL",
        version_no: 1,
        effective_from: stock.created_at,
        effective_to: null,
        created_at: stock.created_at,
        maturity_date: "2027-08-31",
        strike: "99",
        strike_currency_code: "EUR",
        ratio: "0.1",
      },
    ],
  };
  const writes: string[] = [];
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const key = new URL(request.url()).pathname.split("/api/v1/")[1];
    if (request.method() !== "GET") writes.push(request.method() + " " + key);
    await route.fulfill({ json: responses[key] ?? [] });
  });
  await page.clock.install({ time: new Date("2026-12-28T09:59:30Z") });
  await page.clock.pauseAt(new Date("2026-12-28T10:00:00Z"));
  await page.goto(`/trade-plans?trade_plan_id=${planId}`);
  const check = page
    .locator("details")
    .filter({ has: page.locator("summary", { hasText: "B07" }) });
  await check.locator("summary").click();
  return { check, writes };
}

for (const [stop, result] of [
  ["98.01", "1,99 % · Unter 2 %"],
  ["98.00", "2,00 % · B07 bestanden"],
  ["97.99", "2,01 % · B07 bestanden"],
]) {
  test(`B07 checks the confirmed underlying bid at stop ${stop} without writes`, async ({
    page,
  }) => {
    const { check, writes } = await openCheck(page, stop);
    const status = check.getByRole("status");
    await expect(status).toContainText("Nicht beurteilbar");
    await check.getByLabel("Geld", { exact: true }).fill("100,00");
    await check.getByLabel("Brief", { exact: true }).fill("101,00");
    await check.getByLabel("Kursquelle").fill("Synthetische Testtaxierung");
    await check.getByLabel(/Kurszeit/).fill("2026-12-28T10:59:59");
    const confirmation = check.getByRole("checkbox");
    await expect(confirmation).not.toBeChecked();
    await expect(status).toContainText("Nicht beurteilbar");
    await confirmation.check();
    await expect(status).toContainText(result);
    await check.getByLabel("Brief", { exact: true }).fill("101,02");
    await expect(confirmation).not.toBeChecked();
    await expect(status).toContainText("Nicht beurteilbar");
    await confirmation.check();
    await expect(status).toContainText(result);
    await page.clock.fastForward(3_600_000);
    await expect(status).toContainText("Nicht beurteilbar");
    await expect(check.getByRole("button")).toHaveCount(0);
    expect(writes).toEqual([]);
  });
}

test("B07 explains an unbound legacy stop without an entry result", async ({
  page,
}) => {
  const { check, writes } = await openCheck(page, "98", false);
  await expect(check).toContainText(
    "Ein bestätigter Stop für diesen Basiswert fehlt",
  );
  await expect(check.locator("input")).toHaveCount(0);
  await expect(check).not.toContainText("B07 bestanden");
  expect(writes).toEqual([]);
});
