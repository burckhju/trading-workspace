import { expect, test } from "@playwright/test";

// Display-only fixtures; no market-data, notification or economic writes.
test("workspace action cards retain product identity and navigation on a narrow screen", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const writes: string[] = [];
  page.on("request", (request) => {
    if (!["GET", "HEAD"].includes(request.method())) writes.push(request.url());
  });
  await page.route("**/operational-workspace/actions", (route) =>
    route.fulfill({
      json: {
        generated_at: "2026-09-14T12:00:00Z",
        actions: ["Alpha", "Beta"].map((name, index) => ({
          id: `synthetic-${index}`,
          source_feature: "SYNTHETIC",
          action_type: "POSITION_DATA_HEALTH",
          priority: "ACTION",
          state: "ACTIONABLE",
          title: "Produktkurs fehlt",
          detail: "Keine Orderfreigabe.",
          resource_type: "trade",
          resource_id: `synthetic-trade-${index}`,
          next_action: "Prüfen",
          target: `/trade-management?trade_id=synthetic-trade-${index}`,
          occurred_at: null,
          product_id: `synthetic-warrant-${index}`,
          product_name: `SYNTHETIC ${name} Call`,
          product_wkn: `SYN00${index}`,
          product_isin: `DE000SYN00${index}0`,
        })),
      },
    }),
  );
  await page.route("**/operational-workspace/positions", (route) =>
    route.fulfill({
      json: { generated_at: "2026-09-14T12:00:00Z", positions: [] },
    }),
  );
  await page.goto("/");
  const card = page
    .getByRole("listitem")
    .filter({ hasText: "SYNTHETIC Alpha Call" });
  await expect(card).toHaveCount(1);
  await expect(card).toContainText("WKN: SYN000 · ISIN: DE000SYN0000");
  await expect(card).not.toContainText("SYNTHETIC Beta Call");
  await expect(
    card.getByRole("link", { name: "Prüfen: Produktkurs fehlt" }),
  ).toHaveAttribute(
    "href",
    "/trade-management?trade_id=synthetic-trade-0#trade-risk",
  );
  await card.getByRole("link", { name: "Prüfen: Produktkurs fehlt" }).focus();
  await expect(
    card.getByRole("link", { name: "Prüfen: Produktkurs fehlt" }),
  ).toBeFocused();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(writes).toEqual([]);
});

test("data gaps are grouped separately, keyboard accessible and replaced on a confirmed read", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  let recovered = false;
  const writes: string[] = [];
  page.on("request", (request) => {
    if (!["GET", "HEAD"].includes(request.method())) writes.push(request.url());
  });
  await page.route("**/operational-workspace/actions", (route) =>
    route.fulfill({
      json: {
        generated_at: "2026-12-28T12:00:00Z",
        actions: ["A", "B"].map((id) => ({
          id,
          trade_id: id,
          source_feature: "SYNTHETIC",
          action_type: recovered
            ? "OPEN_POSITION_MANAGEMENT"
            : "POSITION_DATA_HEALTH",
          priority: "ACTION",
          state: "ACTIONABLE",
          title: "Positionsdaten prüfen",
          detail: "SYNTHETIC_DETAIL_" + id,
          resource_type: "trade",
          resource_id: id,
          next_action: "Prüfen",
          target: "/trade-management?trade_id=" + id,
          occurred_at: null,
          product_id: "shared-product",
          product_name: "SYNTHETIC Call",
          issues: recovered
            ? []
            : [{ kind: "INDICATIVE", reason: "REFERENCE_PRICE" }],
          rule_checks: ["STOP", "TARGET"].map((kind) => ({
            kind,
            basis: "WARRANT",
            threshold: kind === "STOP" ? "2" : "4",
            currency: "EUR",
            status: recovered ? "CHECKED" : "UNCHECKED",
            checked_at: recovered ? "2026-12-28T11:59:00Z" : null,
            reason: recovered ? "WARRANT_BID_CHECKED" : "WARRANT_QUOTE_STALE",
            observed_at: recovered ? "2026-12-28T11:58:00Z" : null,
            source: recovered ? "GETTEX_DELAYED" : null,
          })),
        })),
      },
    }),
  );
  await page.goto("/");
  const summary = page
    .locator("summary")
    .filter({ hasText: "bestätigter Geldkurs fehlt" });
  await expect(summary).toContainText("2 Positionen");
  await expect(page.getByRole("heading", { name: /Jetzt prüfen/ })).toHaveCount(
    0,
  );
  await expect(page.getByText(/WARRANT_QUOTE_STALE/).first()).toBeHidden();
  await summary.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText(/WARRANT_QUOTE_STALE/).first()).toBeVisible();
  const links = page.getByRole("link", { name: "Position öffnen" });
  await expect(links).toHaveCount(2);
  await expect(links.nth(1)).toHaveAttribute(
    "href",
    "/trade-management?trade_id=B#trade-risk",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  recovered = true;
  await page.getByRole("button", { name: "Aktualisieren" }).click();
  await expect(
    page.getByRole("heading", { name: "Aktuell keine offenen Hinweise" }),
  ).toBeVisible();
  await expect(summary).toHaveCount(0);
  await expect(page.getByText(/WARRANT_QUOTE_STALE/)).toHaveCount(0);
  expect(writes).toEqual([]);
});
