import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { expect, test, type Page, type Request } from "@playwright/test";
import type { PostTradeReviewContextResponse } from "../../frontend/src/features/post_trade/types/reviewContext";
import { prepareLearningQualification } from "./support/journal-evidence";
import { localLearningRequest } from "./support/journal-request-guard.mjs";

async function showLearningArea(
  page: Page,
  name: "Nachbeobachtung & Ausstiegsbewertung" | "Journal" | "Erkenntnisse",
) {
  await page
    .getByRole("navigation", { name: "Nachbereitung dieses Trades" })
    .getByRole("link", { name, exact: true })
    .click();
}

// Match the canonical origin used by the existing real-write browser cases.
test.use({ baseURL: "http://localhost:8080", serviceWorkers: "block" });

// Requires the separately identified CI Compose stack + Python fixtures. Never a user stack.
test("real PostgreSQL: FT011 history survives correction and opens the exact Lesson version", async ({
  page,
  request: rawRequest,
  baseURL,
}, testInfo) => {
  test.skip(
    process.env.FT011_E2E_WRITES_ALLOWED !== "1",
    "Explicit disposable PostgreSQL FT011 evidence browser qualification required",
  );
  test.setTimeout(120_000);
  expect(process.env.CI).toBe("true");
  expect(baseURL).toBe("http://localhost:8080");
  const qualification = await prepareLearningQualification(
    page,
    baseURL,
    testInfo,
  );
  const request = localLearningRequest(rawRequest);
  const api = `${baseURL}/api/api/v1`;
  const post = async (
    path: string,
    data?: object,
    headers?: Record<string, string>,
  ) => {
    const response = await request.post(api + path, { data, headers });
    expect(response.ok(), await response.text()).toBeTruthy();
    return response.json();
  };
  const verifyOwnerReadbacks = async (
    tradeId: string,
    ownerRequests: Request[],
  ) => {
    const contextUrl = `${api}/post-trade/trades/${tradeId}/review-context`;
    const ownerReadbacks = await Promise.all(
      ownerRequests.map(async (sent, requestOrder) => {
        const response = await sent.response();
        const identity = {
          request_order: requestOrder,
          url: sent.url(),
          started_at_ms: sent.timing().startTime,
        };
        if (response === null) {
          // Only the passive overview cancels superseded read generations.
          // Every other missing owner response, and every other failure, fails.
          expect(sent.url(), "Only overview supersession may abort").toBe(
            contextUrl,
          );
          expect(sent.failure()).toEqual({ errorText: "net::ERR_ABORTED" });
          return {
            ...identity,
            status: null,
            failure: sent.failure(),
            body: null,
          };
        }
        expect(await response.finished()).toBeNull();
        expect(response.status(), await response.text()).toBe(200);
        const body = await response.json();
        if (sent.url() === contextUrl)
          expect(body).toMatchObject({ trade_id: tradeId });
        return { ...identity, status: response.status(), failure: null, body };
      }),
    );
    const contextReads = ownerReadbacks.filter(
      (readback) => readback.url === contextUrl,
    );
    expect(
      contextReads.length,
      "Overview must refresh with its owner",
    ).toBeGreaterThan(0);
    const latestContextRead = contextReads.at(-1)!;
    expect(latestContextRead.status, "The latest overview must finish").toBe(
      200,
    );
    const supersessions = contextReads
      .filter((readback) => readback.status === null)
      .map((aborted) => {
        const successor = contextReads.find(
          (readback) =>
            readback.request_order > aborted.request_order &&
            readback.status === 200,
        );
        expect(
          successor,
          `Aborted overview has no later completed successor: ${aborted.request_order}`,
        ).toBeDefined();
        expect(successor!.started_at_ms).toBeGreaterThanOrEqual(
          aborted.started_at_ms,
        );
        return {
          aborted_request_order: aborted.request_order,
          successor_request_order: successor!.request_order,
        };
      });
    const context = latestContextRead.body as PostTradeReviewContextResponse;
    expect(context).toMatchObject({ trade_id: tradeId });
    expect(context.result.basis.id).toBeTruthy();
    const overview = page.getByRole("region", {
      name: "Plan, Verlauf und Ergebnis",
      exact: true,
    });
    const actualResult = overview.getByRole("region", {
      name: "Tatsächliches Ergebnis",
      exact: true,
    });
    await expect(actualResult).toBeVisible();
    // The source fingerprint is in a collapsed details element. The visible
    // financial basis must agree with the latest completed response. Generation
    // suppression is separately covered by the overview's unit contract; context
    // has no ExitReview current_version_id and unchanged sources share a basis ID.
    await expect(
      actualResult.getByText(`Quellenstand: ${context.result.basis.id}`, {
        exact: true,
      }),
    ).toHaveCount(1);
    const displayedAmounts = [
      context.result.total_buy_costs_display,
      context.result.total_sale_proceeds_display,
      context.result.realized_gross_pnl_display,
    ].map((value) =>
      value === null
        ? "Nicht berechenbar"
        : `${value.replace(".", ",")} ${context.result.currency_code ?? "(Währung unbekannt)"}`,
    );
    await expect(actualResult.locator(":scope > dl dd")).toHaveText(
      displayedAmounts,
    );
    expect(ownerRequests).toHaveLength(ownerReadbacks.length);
    expect(
      ownerRequests.filter((sent) => sent.url() === contextUrl).at(-1),
    ).toBe(ownerRequests[latestContextRead.request_order]);
    return {
      ownerReadbacks,
      overview: {
        supersessions,
        latest_request_order: latestContextRead.request_order,
        trade_id: context.trade_id,
        read_at: context.read_at,
        result_basis_id: context.result.basis.id,
        displayed_amounts: displayedAmounts,
        visible_result: await actualResult.innerText(),
      },
    };
  };
  const finalizeAndReadBack = async (tradeId: string, version: number) => {
    const reviewUrl = `${api}/post-trade/trades/${tradeId}/exit-review`;
    const ownerRequests: Request[] = [];
    const recordOwnerRequest = (request: Request) => {
      if (
        request.method() === "GET" &&
        [
          `${api}/post-trade/trades/${tradeId}/`,
          `${api}/learning/trades/${tradeId}/`,
        ].some((prefix) => request.url().startsWith(prefix))
      )
        ownerRequests.push(request);
    };
    page.on("request", recordOwnerRequest);
    try {
      // Register before the action. finalizeReview refreshes its child first,
      // then onLearningStateChanged triggers the parent's external child refresh.
      // Both end in this exact review GET, after their owner reads have finished.
      const finalized = page
        .waitForResponse(
          (response) =>
            response.url() === `${reviewUrl}/finalize` &&
            response.request().method() === "POST",
        )
        .then(async (response) => {
          expect(await response.finished()).toBeNull();
          expect(response.status(), await response.text()).toBe(200);
          const value = await response.json();
          expect(value).toMatchObject({
            version,
            status: "FINALIZED",
            currentness: "CURRENT",
          });
          return value;
        });
      const readbacks: object[] = [];
      const ownerReadsFinished = page.waitForResponse(async (response) => {
        if (
          response.url() !== reviewUrl ||
          response.request().method() !== "GET" ||
          !ownerRequests.includes(response.request())
        )
          return false;
        const pinned = await finalized;
        expect(await response.finished()).toBeNull();
        expect(response.status(), await response.text()).toBe(200);
        const value = await response.json();
        if (
          value.current_version_id !== pinned.current_version_id ||
          value.status !== "FINALIZED"
        )
          return false;
        expect(value).toMatchObject({ version, currentness: "CURRENT" });
        readbacks.push(value);
        return readbacks.length === 2;
      });
      const [review] = await Promise.all([
        finalized,
        ownerReadsFinished,
        page
          .getByRole("button", { name: "Bewertung finalisieren", exact: true })
          .click(),
      ]);
      // The sibling parent status, journal and evidence-history reads are not
      // part of the child's Promise.all. Finish their bodies as well before the
      // single materialization, since owner reads may briefly lock source rows.
      const { ownerReadbacks, overview } = await verifyOwnerReadbacks(
        tradeId,
        ownerRequests,
      );
      expect(ownerRequests).toHaveLength(ownerReadbacks.length);
      await expect(
        page.getByRole("button", {
          name: "Bewertungsquellen prüfen",
          exact: true,
        }),
      ).toBeEnabled();
      await testInfo.attach(`ft011-review-${version}-completed-owner-reads`, {
        body: JSON.stringify(
          { finalized: review, readbacks, ownerReadbacks, overview },
          null,
          2,
        ),
        contentType: "application/json",
      });
      return review;
    } finally {
      page.off("request", recordOwnerRequest);
    }
  };
  const transitionReviewAndReadBack = async (
    tradeId: string,
    predecessor: { exit_review_id: string; current_version_id: string },
    transition: "revalidate" | "new-draft",
  ) => {
    const reviewUrl = `${api}/post-trade/trades/${tradeId}/exit-review`;
    const commandUrl =
      transition === "revalidate" ? `${reviewUrl}/revalidate` : reviewUrl;
    const expected =
      transition === "revalidate"
        ? {
            exit_review_id: predecessor.exit_review_id,
            current_version_id: predecessor.current_version_id,
            version: 1,
            status: "FINALIZED",
            currentness: "STALE",
            supersedes_version_id: null,
          }
        : {
            exit_review_id: predecessor.exit_review_id,
            version: 2,
            status: "DRAFT",
            currentness: "CURRENT",
            supersedes_version_id: predecessor.current_version_id,
          };
    const commands: Request[] = [];
    const ownerRequests: Request[] = [];
    const recordOwnerRequest = (sent: Request) => {
      if (sent.method() === "POST" && sent.url() === commandUrl)
        commands.push(sent);
      if (
        commands.length > 0 &&
        sent.method() === "GET" &&
        [
          `${api}/post-trade/trades/${tradeId}/`,
          `${api}/learning/trades/${tradeId}/`,
        ].some((prefix) => sent.url().startsWith(prefix))
      )
        ownerRequests.push(sent);
    };
    page.on("request", recordOwnerRequest);
    try {
      // Bind the explicit action and both existing refresh passes before the
      // click. A completed POST alone does not complete its owner readbacks.
      const changed = page
        .waitForResponse(
          (response) =>
            response.url() === commandUrl &&
            response.request().method() === "POST",
        )
        .then(async (response) => {
          expect(await response.finished()).toBeNull();
          expect(response.status(), await response.text()).toBe(
            transition === "revalidate" ? 200 : 201,
          );
          const value = await response.json();
          expect(value).toMatchObject(expected);
          if (transition === "new-draft")
            expect(value.current_version_id).not.toBe(
              predecessor.current_version_id,
            );
          return value;
        });
      const readbacks: object[] = [];
      const ownerReadsFinished = page.waitForResponse(async (response) => {
        if (
          response.url() !== reviewUrl ||
          response.request().method() !== "GET" ||
          !ownerRequests.includes(response.request())
        )
          return false;
        const pinned = await changed;
        expect(await response.finished()).toBeNull();
        expect(response.status(), await response.text()).toBe(200);
        const value = await response.json();
        expect(value).toMatchObject({
          ...expected,
          current_version_id: pinned.current_version_id,
        });
        readbacks.push(value);
        return readbacks.length === 2;
      });
      const [review] = await Promise.all([
        changed,
        ownerReadsFinished,
        page
          .getByRole("button", {
            name:
              transition === "revalidate"
                ? "Bewertungsquellen prüfen"
                : "Neue Bewertungsversion vorbereiten",
            exact: true,
          })
          .click(),
      ]);
      const { ownerReadbacks, overview } = await verifyOwnerReadbacks(
        tradeId,
        ownerRequests,
      );
      expect(commands).toHaveLength(1);
      expect(readbacks).toHaveLength(2);
      expect(ownerRequests).toHaveLength(ownerReadbacks.length);
      if (transition === "revalidate")
        await expect(
          page.getByRole("button", {
            name: "Neue Bewertungsversion vorbereiten",
            exact: true,
          }),
        ).toBeEnabled();
      else
        await expect(
          page.getByLabel("Begründung der Ausstiegsbewertung"),
        ).toBeEditable();
      await testInfo.attach(`ft011-${transition}-completed-owner-reads`, {
        body: JSON.stringify(
          { predecessor, command: review, readbacks, ownerReadbacks, overview },
          null,
          2,
        ),
        contentType: "application/json",
      });
      return review;
    } finally {
      page.off("request", recordOwnerRequest);
    }
  };
  const materializeOnce = async (
    tradeId: string,
    review: { current_version_id: string },
  ) => {
    await showLearningArea(page, "Erkenntnisse");
    const button = page.getByRole("button", {
      name: "An Erkenntnisse übergeben",
      exact: true,
    });
    await expect(button).toBeEnabled();
    const [response] = await Promise.all([
      page.waitForResponse(
        (value) =>
          value.url() ===
            `${api}/learning/trades/${tradeId}/ft011-evidence/materialize` &&
          value.request().method() === "POST",
      ),
      button.click(),
    ]);
    expect(await response.finished()).toBeNull();
    expect(response.status(), await response.text()).toBe(200);
    const receipt = await response.json();
    expect(receipt).toMatchObject({
      created: true,
      replayed: false,
      exit_review_version_id: review.current_version_id,
    });
    return receipt;
  };
  const suffix = crypto.randomUUID();
  const runId = process.env.JOURNAL_E2E_RUN_ID!;
  const issuer = await post(
    "/market-reference-data/issuers",
    {
      legal_name: `Journal CI ${runId} ${suffix}`,
      display_name: "Synthetic journal CI",
    },
    {
      "X-Actor-ID": `journal-evidence:${runId}`,
      "X-Actor-Name": "Synthetic journal CI",
    },
  );
  const venue = (
    await (
      await request.get(api + "/market-reference-data/trading-venues")
    ).json()
  ).items.find((v: { mic: string }) => v.mic === "XETR");
  const underlying = await post("/underlyings", {
    name: `Synthetic journal ${suffix}`,
    type: "STOCK",
    primary_listing: {
      trading_venue_id: venue.id,
      ticker: `J${suffix.slice(0, 7)}`,
      currency_code: "EUR",
    },
  });
  const product = await post("/warrants", {
    issuer_id: issuer.id,
    underlying_id: underlying.id,
    display_name: `Synthetic Journal Call ${suffix}`,
    option_direction: "CALL",
    strike: "500",
    strike_currency_code: "EUR",
    maturity_date: "2099-12-31",
    ratio: "0.1",
  });
  const buy = await post("/trade-position/purchases/external", {
    product_id: product.id,
    quantity: 10,
    price_per_unit: "0.55",
    executed_on: "2026-08-17",
    execution_timezone: "Europe/Berlin",
    request_id: crypto.randomUUID(),
  });
  const tid = buy.trade.id;
  const rejected = await request.post(
    api + `/post-trade/trades/${tid}/observation`,
  );
  expect(rejected.status(), await rejected.text()).toBe(422);
  expect((await rejected.json()).code).toBe("POST_TRADE_NOT_ELIGIBLE");
  const sale = await post(`/trade-position/trades/${tid}/sales`, {
    quantity: 10,
    price_per_unit: "0.65",
    executed_on: "2026-08-18",
    execution_timezone: "Europe/Berlin",
    request_id: crypto.randomUUID(),
  });
  expect(sale.position.is_closed).toBe(true);
  expect(Number(sale.position.realized_gross_pnl)).toBe(1);
  const observation = await post(`/post-trade/trades/${tid}/observation`);
  const root = resolve(process.cwd(), "..");
  execFileSync(
    process.env.JOURNAL_E2E_PYTHON ?? "python",
    [
      resolve(root, "tests/e2e/support/seed_journal_prices.py"),
      observation.underlying_listing_id,
    ],
    {
      cwd: root,
      env: { ...process.env, PYTHONPATH: `${root}/backend:${root}` },
      stdio: "pipe",
    },
  );
  await page.goto(`/post-trade?trade_id=${tid}`);
  // FT-011 owner refresh completes only after 20 seeded completed sessions.
  await expect(page.getByText("Abgeschlossen", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "Ausstiegsbewertung anlegen", exact: true })
    .click();
  await page
    .getByLabel("Begründung der Ausstiegsbewertung")
    .fill(
      "Bewusstes synthetisches Review – kein handelbarer Underlying-Vergleich.",
    );
  const firstReview = await finalizeAndReadBack(tid, 1);
  await showLearningArea(page, "Erkenntnisse");
  const history = page.getByRole("region", {
    name: "Bisherige Review-Evidence",
    exact: true,
  });
  await expect(
    history.getByText(
      "Noch keine Review-Evidence für diesen Trade gespeichert.",
    ),
  ).toBeVisible();
  const firstMaterialization = await materializeOnce(tid, firstReview);
  await expect(
    history.getByText("Review-Evidence · Review-Version 1", { exact: true }),
  ).toBeVisible();
  await page
    .getByLabel("Lesson-Titel", { exact: true })
    .fill("Explicit FT011 history lesson");
  await page.getByLabel("Lesson-Kategorie", { exact: true }).fill("Process");
  await page
    .getByLabel("Lesson-Inhalt", { exact: true })
    .fill("My original interpretation of this exact exit review.");
  await page
    .getByRole("button", { name: "Lesson anlegen", exact: true })
    .click();
  const createdLesson = page.getByRole("link", {
    name: "Lesson öffnen",
    exact: true,
  });
  await expect(createdLesson).toHaveCount(1);
  const createdHref = (await createdLesson.getAttribute("href"))!;
  await createdLesson.click();
  await expect(page).toHaveURL(new URL(createdHref, baseURL).href);
  await expect(
    page.getByText("My original interpretation of this exact exit review.", {
      exact: true,
    }),
  ).toBeVisible();
  await page.goBack();
  await expect(
    page.getByText("Bereits interpretiert", { exact: true }),
  ).toBeVisible();
  await history
    .getByRole("button", { name: "Evidence-Historie neu laden", exact: true })
    .click();
  const oldLink = history.getByRole("link", {
    name: /Explicit FT011 history lesson · Version 1 · SUPPORTS/,
  });
  await expect(oldLink).toBeVisible();
  const oldHref = (await oldLink.getAttribute("href"))!;
  const lid = new URL(oldHref, baseURL).pathname.split("/").at(-1)!;
  const createdUrl = new URL(createdHref, baseURL);
  expect(createdUrl.pathname).toBe(`/lessons/${lid}`);
  expect(createdUrl.searchParams.get("trade_id")).toBe(tid);
  expect(createdUrl.searchParams.get("trade_return_view")).toBe("journal");
  const lvid = new URL(oldHref, baseURL).searchParams.get("lesson_version_id");
  const originalLesson = await (
    await request.get(api + `/learning/lessons/${lid}/review-context`)
  ).json();
  const getInventory = async () => {
    const result = await request.get(
      api + `/learning/trades/${tid}/ft011-evidence/history`,
    );
    expect(result.status(), await result.text()).toBe(200);
    return result.json();
  };
  const originalInventory = await getInventory();
  const oldEvidence = originalInventory[0].learning_evidence_id;
  const oldReview = originalInventory[0].exit_review_version_id;
  expect(oldEvidence).toBe(firstMaterialization.learning_evidence_id);
  expect(oldReview).toBe(firstReview.current_version_id);
  expect(originalInventory[0].lesson_links[0].lesson_version_id).toBe(lvid);
  await post(
    `/trade-position/trades/${tid}/executions/${sale.execution.id}/corrections`,
    {
      side: "SELL",
      quantity: 10,
      price_per_unit: "0.60",
      executed_on: "2026-08-18",
      execution_timezone: "Europe/Berlin",
    },
  );
  await page.reload();
  await expect(history.getByText(/Quellenprüfung: STALE/)).toBeVisible();
  await expect(
    page.getByText("Bereit für FT-012.", { exact: true }),
  ).toHaveCount(0);
  await showLearningArea(page, "Nachbeobachtung & Ausstiegsbewertung");
  await expect(
    page.getByText(
      "Die Quellen der Bewertung haben sich geändert. Bitte erneut prüfen.",
      { exact: true },
    ),
  ).toBeVisible();
  await showLearningArea(page, "Erkenntnisse");
  await expect(oldLink).toHaveAttribute("href", oldHref);
  expect(
    (
      await (
        await request.get(
          api + `/learning/trades/${tid}/ft011-evidence/materialization-status`,
        )
      ).json()
    ).ready,
  ).toBe(false);
  expect((await getInventory())[0].exit_review_version_id).toBe(oldReview);
  expect((await getInventory())[0].lesson_links).toEqual(
    originalInventory[0].lesson_links,
  );
  await page.screenshot({
    path: testInfo.outputPath("ft011-history-not-ready.png"),
    fullPage: true,
  });
  await oldLink.click();
  await expect(
    page.getByRole("article", {
      name: "Lesson-Snapshot Version 1",
      exact: true,
    }),
  ).toBeVisible();
  expect(
    (
      await (
        await request.get(api + `/learning/lessons/${lid}/review-context`)
      ).json()
    ).history,
  ).toEqual(originalLesson.history);
  // New review and materialization are explicit, never a side effect of history reads.
  await page.goto(`/post-trade?trade_id=${tid}`);
  const staleReview = await transitionReviewAndReadBack(
    tid,
    firstReview,
    "revalidate",
  );
  const successorDraft = await transitionReviewAndReadBack(
    tid,
    staleReview,
    "new-draft",
  );
  await page
    .getByLabel("Begründung der Ausstiegsbewertung")
    .fill("Explicit new review after confirmed execution correction.");
  const secondReview = await finalizeAndReadBack(tid, 2);
  expect(secondReview.current_version_id).toBe(
    successorDraft.current_version_id,
  );
  expect(secondReview.supersedes_version_id).toBe(
    firstReview.current_version_id,
  );
  const secondMaterialization = await materializeOnce(tid, secondReview);
  await expect(history.getByRole("article")).toHaveCount(2);
  const newInventory = await getInventory();
  const newEvidence = newInventory.find(
    (v: { learning_evidence_id: string }) =>
      v.learning_evidence_id !== oldEvidence,
  ).learning_evidence_id;
  expect(newEvidence).toBe(secondMaterialization.learning_evidence_id);
  // Explicit Lesson owner commands deliberately choose a different relation for V2.
  const commands = `/learning/lessons/${lid}/review-commands`;
  const command = async (data: object) => {
    const response = await request.post(api + commands, {
      data,
      headers: { "Idempotency-Key": crypto.randomUUID() },
    });
    expect(response.status(), await response.text()).toBe(200);
  };
  const getContext = async () => {
    const response = await request.get(
      api + `/learning/lessons/${lid}/review-context`,
    );
    expect(response.status(), await response.text()).toBe(200);
    return response.json();
  };
  const pinned = (c: {
    lesson: { current_version_id: string; current_state: string };
  }) => ({
    expected_current_version_id: c.lesson.current_version_id,
    expected_current_state: c.lesson.current_state,
    expected_open_signal_id: null,
    reason: "Explicit source correction with preserved V1.",
    confirmed: true,
  });
  await command({
    ...pinned(await getContext()),
    operation: "OPEN_SOURCE_REVIEW",
    reviewed_evidence_ids: [oldEvidence],
  });
  await command({
    ...pinned(await getContext()),
    operation: "NEW_VERSION",
    main_category: "Process",
    content: "My explicit successor interpretation.",
    evidence: [
      { learning_evidence_id: newEvidence, relation: "SUPPORTS" },
      { learning_evidence_id: oldEvidence, relation: "CONTRADICTS" },
    ],
  });
  await page.reload();
  const historicalLink = history.getByRole("link", {
    name: "Explicit FT011 history lesson · Version 1 · SUPPORTS · historisch",
    exact: true,
  });
  await expect(historicalLink).toHaveAttribute("href", oldHref);
  await expect(
    history.getByRole("link", { name: /Version 2 · CONTRADICTS/ }),
  ).toBeVisible();
  await historicalLink.click();
  await page.reload();
  const selected = page.getByRole("article", {
    name: "Lesson-Snapshot Version 1",
    exact: true,
  });
  await expect(
    selected.getByText(
      "My original interpretation of this exact exit review.",
      { exact: true },
    ),
  ).toBeVisible();
  await expect(page.getByLabel("Lesson-Version ansehen")).toHaveValue(lvid!);
  await expect(
    page.getByRole("button", {
      name: "Quellenbezogene Prüfung beginnen",
      exact: true,
    }),
  ).toHaveCount(0);
  expect((await getContext()).history[1]).toEqual(originalLesson.history[0]);
  await page.screenshot({
    path: testInfo.outputPath("ft011-exact-lesson-history.png"),
    fullPage: true,
  });
  await page.goto(
    `/lessons/${lid}?lesson_version_id=${crypto.randomUUID()}#lesson-history`,
  );
  await expect(
    page.getByText(/Die angeforderte Lesson-Version wurde nicht gefunden/),
  ).toBeVisible();
  await expect(
    page.getByRole("article", { name: /Lesson-Snapshot Version/ }),
  ).toHaveCount(0);
  await qualification.readWindow(
    "ft011-exact-history-read-only-sources",
    async () => ({
      trade_id: tid,
      initial_execution_ids: [buy.execution.id, sale.execution.id],
      evidence: await getInventory(),
      lesson: await getContext(),
    }),
  );
  qualification.assertNoUnexpectedRequests();
});
