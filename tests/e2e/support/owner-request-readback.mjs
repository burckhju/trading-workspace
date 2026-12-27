import assert from "node:assert/strict";

/** Record terminal events before the owner action, including aborts after headers. */
export function captureOwnerRequestCompletions(page) {
  const requests = new Map();
  let disposed = false;

  function settle(sent, terminal) {
    const recorded = requests.get(sent);
    if (!recorded || recorded.settled) return;
    recorded.settled = true;
    recorded.resolve(terminal);
  }
  const finished = (sent) => settle(sent, { event: "requestfinished" });
  const failed = (sent) =>
    settle(sent, { event: "requestfailed", failure: sent.failure() });
  page.on("requestfinished", finished);
  page.on("requestfailed", failed);

  return {
    track(sent) {
      assert.equal(disposed, false, "Owner request observer is disposed");
      assert.equal(
        requests.has(sent),
        false,
        "Owner request was recorded twice",
      );
      let resolve;
      const promise = new Promise((complete) => {
        resolve = complete;
      });
      requests.set(sent, { promise, resolve, settled: false });
    },
    async read(sent, requestOrder, contextUrl) {
      const recorded = requests.get(sent);
      assert.ok(recorded, "Owner request was not observed from its start");
      const terminal = await recorded.promise;
      assert.notEqual(
        terminal.event,
        "disposed",
        "Owner request observer stopped before the request completed",
      );
      const identity = {
        request_order: requestOrder,
        url: sent.url(),
        started_at_ms: sent.timing().startTime,
      };
      if (terminal.event === "requestfailed") {
        assert.equal(
          sent.url(),
          contextUrl,
          "Only overview supersession may abort",
        );
        assert.deepEqual(terminal.failure, { errorText: "net::ERR_ABORTED" });
        // A failed request can already have a Response with HTTP 200 headers.
        // Playwright's Response.finished() does not settle on requestfailed.
        return {
          ...identity,
          status: null,
          failure: terminal.failure,
          body: null,
        };
      }
      const response = await sent.response();
      assert.ok(response, "Completed owner request has no response");
      assert.equal(sent.failure(), null);
      assert.equal(await response.finished(), null);
      assert.equal(response.status(), 200, await response.text());
      return {
        ...identity,
        status: response.status(),
        failure: null,
        body: await response.json(),
      };
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      page.off("requestfinished", finished);
      page.off("requestfailed", failed);
      for (const sent of requests.keys()) settle(sent, { event: "disposed" });
      requests.clear();
    },
  };
}

/** Preserve the overview's latest-success and completed-successor requirements. */
export function requireCompletedOverview(ownerReadbacks, contextUrl) {
  const contextReads = ownerReadbacks.filter(
    (readback) => readback.url === contextUrl,
  );
  assert.ok(contextReads.length > 0, "Overview must refresh with its owner");
  const latestContextRead = contextReads.at(-1);
  assert.equal(
    latestContextRead.status,
    200,
    "The latest overview must finish",
  );
  const supersessions = contextReads
    .filter((readback) => readback.status === null)
    .map((aborted) => {
      const successor = contextReads.find(
        (readback) =>
          readback.request_order > aborted.request_order &&
          readback.status === 200,
      );
      assert.ok(
        successor,
        `Aborted overview has no later completed successor: ${aborted.request_order}`,
      );
      assert.ok(successor.started_at_ms >= aborted.started_at_ms);
      return {
        aborted_request_order: aborted.request_order,
        successor_request_order: successor.request_order,
      };
    });
  return { latestContextRead, supersessions };
}
