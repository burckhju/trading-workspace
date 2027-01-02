import { expect, test } from "@playwright/test";

test.use({
  baseURL: process.env.TRADE_E2E_UI_URL ?? "http://localhost:8080",
});

test.skip(
  process.env.TRADE_E2E_WRITES_ALLOWED !== "1",
  "Only on the explicitly disposable synthetic stack.",
);

test("synthetic US scanner freezes coverage without granting historical use", async ({
  page,
  request,
  baseURL,
}) => {
  const api = process.env.TRADE_E2E_API_URL ?? "http://127.0.0.1:8000/api/v1";
  for (const address of [api, baseURL!]) {
    const url = new URL(address);
    expect(["127.0.0.1", "localhost", "[::1]"]).toContain(url.hostname);
    expect(url.username + url.password).toBe("");
  }
  const template = await request.get(api + "/scanner/template");
  expect(template.ok()).toBe(true);
  expect((await template.json()).data_kind).toBe("SYNTHETIC");
  await page.goto("/scanner");
  await page.getByLabel("Datenstand importieren (JSON)").setInputFiles({
    name: "scanner.json",
    mimeType: "application/json",
    buffer: await template.body(),
  });
  await page.getByRole("button", { name: "Datei importieren" }).click();
  await expect(page.getByText(/Datenstand gespeichert/)).toBeVisible();
  const response = page.waitForResponse(
    (r) => r.url().endsWith("/scanner/runs") && r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Scannerlauf starten" }).click();
  const run = await (await response).json();
  expect(run.result.study.denominator).toEqual(run.expected_member_count);
  expect(run.result.study.gaps).toContain("SYNTHETIC");
  await expect(page.getByText(/Nutzungsrechte sind ungeklärt/)).toBeVisible();
  await page.reload();
  await expect(page.getByText(/von 503 Aktien technisch auswertbar/)).toBeVisible();
  await expect(page.getByText(/Historischer Vergleich gesperrt/)).toBeVisible();
  await page.getByText("Datenquelle und Modellversion").click();
  await expect(page.getByText(run.sha256, { exact: true })).toBeVisible();
  const reread = await request.get(api + "/scanner/runs/" + run.id);
  expect(await reread.json()).toEqual(run);
});
