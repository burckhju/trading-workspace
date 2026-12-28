import { expect, test } from "@playwright/test";
import {
  onboardingField,
  onboardingPreview,
} from "../../frontend/src/features/product/test/onboardingFixture";

// Browser contract test with synthetic, intercepted owner responses; no provider or depot writes.
for (const width of [1280, 390]) {
  test(`exact ISIN preview hands one product to actual USD capture at ${width}px`, async ({
    page,
  }, testInfo) => {
    await page.setViewportSize({ width, height: 900 });
    const productId = "00000000-0000-4000-8000-000000000101";
    const underlyingId = "00000000-0000-4000-8000-000000000201";
    const issuerId = "00000000-0000-4000-8000-000000000301";
    const stamp = "2026-01-02T10:00:00Z";
    const proposal = onboardingPreview({
      fields: [
        onboardingField(),
        onboardingField({
          key: "underlying_currency",
          label: "Basiswertwährung",
          proposed_value: "USD",
          sources: [],
        }),
      ],
      listings: [
        {
          venue_mic: "MUND",
          quotation_currency: "EUR",
          symbol: null,
          source: {
            kind: "VENUE_LISTING",
            reference: "https://venue.example/synthetic-listing",
            label: "Synthetischer Handelsplatzbeleg",
            observed_at: stamp,
            sha256: null,
          },
        },
      ],
    });
    let confirmations = 0;
    let inactive = false;
    const writes: { path: string; body: Record<string, unknown> }[] = [];
    const unexpected: string[] = [];
    const product = () => ({
      id: productId,
      workspace_id: "workspace",
      issuer_id: issuerId,
      underlying_id: underlyingId,
      product_family: "WARRANT",
      display_name: "Synthetischer Optionsschein",
      isin: proposal.isin,
      wkn: "SYN001",
      lifecycle_status: inactive ? "INACTIVE" : "ACTIVE",
      version: inactive ? 2 : 1,
      created_at: stamp,
      updated_at: stamp,
    });
    const underlying = {
      id: underlyingId,
      name: "Synthetischer USD-Basiswert",
      isin: "US000SYN0001",
      wkn: "BAS001",
      type: "STOCK",
      lifecycle_status: "ACTIVE",
      quality_status: "COMPLETE",
      version: 1,
      created_at: stamp,
      updated_at: stamp,
      primary_listing: null,
    };
    await page.route("**/api/**", async (route) => {
      const request = route.request();
      // CI serves the same API through nginx's /api prefix; direct Vite uses /api/v1.
      const path = new URL(request.url()).pathname.replace(
        /^\/api\/api\/v1(?=\/|$)/,
        "/api/v1",
      );
      if (request.method() === "POST") {
        const body = request.postDataJSON() as Record<string, unknown>;
        writes.push({ path, body });
        if (path === "/api/v1/warrants/proposals") {
          expect(body).toEqual({ isin: proposal.isin });
          return route.fulfill({ json: proposal });
        }
        if (path === "/api/v1/warrants/proposals/proposal-1/confirm") {
          confirmations += 1;
          if (confirmations === 1) {
            expect(body).toEqual({
              expected_fingerprint: proposal.fingerprint,
            });
            return route.fulfill({
              json: {
                outcome: "REFRESHED",
                proposal: { ...proposal, fingerprint: "reviewed-basis-2" },
                product_id: null,
                underlying_id: null,
                replayed: false,
              },
            });
          }
          expect(body).toEqual({ expected_fingerprint: "reviewed-basis-2" });
          return route.fulfill({
            json: {
              outcome: "CONFIRMED",
              proposal: null,
              product_id: productId,
              underlying_id: underlyingId,
              replayed: false,
            },
          });
        }
        if (path === "/api/v1/trade-position/purchases/external") {
          expect(body).toMatchObject({
            product_id: productId,
            quantity: 11,
            price_per_unit: "2.35",
            currency_confirmation: {
              currency_code: "USD",
              source: "USER_CONFIRMED",
            },
          });
          expect(body).not.toHaveProperty("trade_plan_id");
          return route.fulfill({
            status: 201,
            json: {
              trade: {
                id: "synthetic-trade",
                product_id: productId,
                origin: "EXTERNAL",
                trade_plan_id: null,
                trade_plan_version_id: null,
              },
              execution: {
                id: "synthetic-execution",
                trade_id: "synthetic-trade",
                product_id: productId,
              },
              position: {
                id: "synthetic-position",
                trade_id: "synthetic-trade",
                product_id: productId,
              },
            },
          });
        }
      } else if (request.method() === "GET") {
        if (path === "/api/v1/warrants")
          return route.fulfill({ json: confirmations > 1 ? [product()] : [] });
        if (path === `/api/v1/warrants/${productId}`)
          return route.fulfill({ json: product() });
        if (path === `/api/v1/warrants/${productId}/terms`)
          return route.fulfill({
            json: [
              {
                id: "terms",
                warrant_id: productId,
                version_no: 1,
                effective_from: stamp,
                effective_to: null,
                option_direction: "CALL",
                strike: "100",
                strike_currency_code: "USD",
                maturity_date: "2099-12-31",
                ratio: "0.1",
                created_at: stamp,
              },
            ],
          });
        if (path === `/api/v1/warrants/${productId}/listings`)
          return route.fulfill({
            json: [
              {
                id: "listing",
                warrant_id: productId,
                quotation_currency_code: "EUR",
                lifecycle_status: "ACTIVE",
              },
            ],
          });
        if (path === `/api/v1/trade-position/products/${productId}/execution-currency-preview`)
          return route.fulfill({ json: {
            currency_code: null, source: "UNKNOWN", source_execution_ids: [], confirmation_ids: [], reason: "NO_HISTORICAL_EVIDENCE",
          } });
        if (path === "/api/v1/market-reference-data/issuers")
          return route.fulfill({
            json: {
              items: [{ id: issuerId, display_name: "Synthetischer Emittent" }],
            },
          });
        if (path === "/api/v1/market-reference-data/trading-venues")
          return route.fulfill({ json: { items: [] } });
        if (path === "/api/v1/underlyings")
          return route.fulfill({
            json: { items: [underlying], total: 1, offset: 0, limit: 100 },
          });
        if (path === `/api/v1/underlyings/${underlyingId}`)
          return route.fulfill({ json: underlying });
        if (path === "/api/v1/operational-workspace/actions")
          return route.fulfill({ json: { actions: [] } });
      }
      unexpected.push(`${request.method()} ${path}`);
      return route.fulfill({
        status: 405,
        json: { message: "Unexpected synthetic request" },
      });
    });

    await page.goto("/warrants-admin");
    await page
      .getByRole("button", { name: "Neues Produkt", exact: true })
      .click();
    await expect(page.getByLabel("Anzeigename *")).toHaveCount(0);
    await page.getByLabel("ISIN oder WKN des Optionsscheins").fill(proposal.isin);
    await page
      .getByRole("button", { name: "Daten zur ISIN vorbereiten" })
      .click();
    await expect(
      page.getByRole("heading", { name: "Vorschau der Produktdaten" }),
    ).toBeVisible();
    await expect(page.getByLabel("Kurs- und Prüfbereitschaft")).toContainText(
      "Kein geeigneter aktueller Geldkurs",
    );
    await expect(page.getByLabel("Belegte Notierungen")).toContainText("MUND");
    await expect(page.getByLabel("Belegte Notierungen")).toContainText("EUR");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    const previewScreenshot = testInfo.outputPath(
      `source-backed-preview-${width}.png`,
    );
    await page.screenshot({ path: previewScreenshot, fullPage: true });
    await testInfo.attach(`source-backed-preview-${width}`, {
      path: previewScreenshot,
      contentType: "image/png",
    });
    expect(writes).toHaveLength(1);
    await page
      .getByRole("button", { name: "Geprüften Vorschlag übernehmen" })
      .click();
    await expect(page.getByRole("status")).toContainText(
      "Grundlage hat sich geändert",
    );
    expect(confirmations).toBe(1);
    await page
      .getByRole("button", { name: "Geprüften Vorschlag übernehmen" })
      .click();
    const purchaseLink = page.getByRole("link", {
      name: "Tatsächlichen externen Kauf erfassen",
    });
    await expect(purchaseLink).toHaveAttribute(
      "href",
      `/executions?product_id=${productId}`,
    );
    await expect(
      page.getByRole("link", {
        name: "Tradeplan für diesen Optionsschein anlegen",
      }),
    ).toHaveAttribute("href", `/trade-plans?warrant_id=${productId}`);
    await purchaseLink.click();
    await expect(
      page.getByRole("heading", { name: "Synthetischer Optionsschein" }),
    ).toBeVisible();
    await expect(page.getByLabel("Kaufpreis", { exact: true })).toHaveValue("");
    await expect(page.getByLabel("Ausführungswährung (Code)")).toHaveValue("");
    await expect(
      page.getByLabel("Produktgebundener externer Kauf"),
    ).toContainText("EUR");
    await page.getByLabel("Kaufdatum", { exact: true }).fill("2026-01-02");
    await expect(page.getByLabel("Ausführungswährung (Code)")).toHaveValue("EUR");
    await expect(page.getByText(/Vorschlag EUR aus der bekannten Produktnotierung/)).toBeVisible();
    await page.getByLabel("Kaufmenge").fill("11");
    await page.getByLabel("Kaufpreis", { exact: true }).fill("2,35");
    await page.getByLabel("Ausführungswährung (Code)").fill("USD");
    inactive = true;
    await page
      .getByRole("button", { name: "Produktdaten aktualisieren" })
      .click();
    await expect(
      page.getByText("Inaktiv; vorhandene Produktidentität bleibt erhalten"),
    ).toBeVisible();
    await expect(page.getByLabel("Kaufpreis", { exact: true })).toHaveValue(
      "2,35",
    );
    await expect(page.getByLabel("Kaufmenge")).toHaveValue("11");
    await expect(page.getByLabel("Ausführungswährung (Code)")).toHaveValue(
      "USD",
    );
    await expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      )
      .toBe(true);
    const captureScreenshot = testInfo.outputPath(
      `confirmed-product-actual-capture-${width}.png`,
    );
    await page.screenshot({ path: captureScreenshot, fullPage: true });
    await testInfo.attach(`confirmed-product-actual-capture-${width}`, {
      path: captureScreenshot,
      contentType: "image/png",
    });
    await page
      .getByRole("button", { name: "Externen Kauf bestätigen und buchen" })
      .click();
    await expect(
      page.getByText(
        "Kauf gespeichert. Der bestätigte Optionsschein ist mit der Buchung verbunden.",
      ),
    ).toBeVisible();
    expect(writes.map((item) => item.path)).toEqual([
      "/api/v1/warrants/proposals",
      "/api/v1/warrants/proposals/proposal-1/confirm",
      "/api/v1/warrants/proposals/proposal-1/confirm",
      "/api/v1/trade-position/purchases/external",
    ]);
    await page.goto("/executions");
    await page.getByLabel("ISIN oder WKN des Optionsscheins").fill("SYN001");
    await page.getByRole("button", { name: "Optionsschein öffnen" }).click();
    await expect(page.getByLabel("Kaufmenge")).toBeVisible();
    await expect(page.getByLabel("ISIN oder WKN des Optionsscheins")).toHaveCount(0);
    await page.getByRole("button", { name: "Externen Kauf bestätigen und buchen" }).click();
    await expect(page.getByLabel("Kaufpreis", { exact: true })).toHaveAttribute("aria-invalid", "true");
    await expect(page.getByRole("alert")).toContainText("Stückzahl");
    expect(writes).toHaveLength(4);
    expect(unexpected).toEqual([]);
  });
}
