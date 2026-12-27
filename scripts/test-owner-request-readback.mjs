import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import test from "node:test";
import {
  captureOwnerRequestCompletions,
  requireCompletedOverview,
} from "../tests/e2e/support/owner-request-readback.mjs";

const contextUrl =
  "http://localhost:8080/api/api/v1/post-trade/trades/example/review-context";

function request({
  url = contextUrl,
  response = true,
  status = 200,
  start = 1,
} = {}) {
  let failure = null;
  const calls = [];
  const body = { trade_id: "example", result: { basis: { id: "current" } } };
  const headers = response
    ? {
        status: () => status,
        finished: async () => {
          calls.push("finished");
          return null;
        },
        text: async () => {
          calls.push("text");
          return JSON.stringify(body);
        },
        json: async () => {
          calls.push("json");
          return body;
        },
      }
    : null;
  const sent = {
    url: () => url,
    timing: () => ({ startTime: start }),
    failure: () => failure,
    response: async () => headers,
  };
  return {
    sent,
    headers,
    body,
    calls,
    fail(errorText = "net::ERR_ABORTED") {
      failure = { errorText };
    },
  };
}

function observer(t) {
  const page = new EventEmitter();
  const completions = captureOwnerRequestCompletions(page);
  t.after(() => completions.dispose());
  return { page, completions };
}

test("already completed owner reads retain full response and body checks", async (t) => {
  const { page, completions } = observer(t);
  const read = request();
  completions.track(read.sent);
  page.emit("requestfinished", read.sent);
  assert.deepEqual(await completions.read(read.sent, 0, contextUrl), {
    request_order: 0,
    url: contextUrl,
    started_at_ms: 1,
    status: 200,
    failure: null,
    body: read.body,
  });
  assert.deepEqual(read.calls, ["finished", "text", "json"]);
});

test("200 headers alone cannot complete a read or start reading its body", async (t) => {
  const { page, completions } = observer(t);
  const read = request();
  completions.track(read.sent);
  let settled = false;
  const pending = completions.read(read.sent, 0, contextUrl).then((value) => {
    settled = true;
    return value;
  });
  page.emit("requestfinished", request().sent);
  await Promise.resolve();
  assert.equal(settled, false);
  assert.deepEqual(read.calls, []);
  page.emit("requestfinished", read.sent);
  assert.equal((await pending).status, 200);
});

for (const afterHeaders of [false, true]) {
  for (const whileWaiting of [false, true]) {
    test(`overview abort ${afterHeaders ? "after" : "before"} headers ${whileWaiting ? "while verification waits" : "before verification"}`, async (t) => {
      const { page, completions } = observer(t);
      const read = request({ response: afterHeaders });
      if (read.headers) {
        // Match Playwright 1.55: requestfailed leaves this promise pending even
        // though Request.response() already returned the HTTP 200 response.
        read.headers.finished = () => {
          read.calls.push("finished");
          return new Promise(() => {});
        };
        assert.equal((await read.sent.response()).status(), 200);
      }
      completions.track(read.sent);
      const pending = whileWaiting
        ? completions.read(read.sent, 0, contextUrl)
        : null;
      await Promise.resolve();
      assert.deepEqual(read.calls, []);
      read.fail();
      page.emit("requestfailed", read.sent);
      const result = await (pending ??
        completions.read(read.sent, 0, contextUrl));
      assert.equal(result.status, null);
      assert.equal(result.body, null);
      assert.deepEqual(result.failure, { errorText: "net::ERR_ABORTED" });
      assert.deepEqual(read.calls, []);
    });
  }
}

for (const url of [
  contextUrl.replace("review-context", "exit-review"),
  `${contextUrl}?different=true`,
  contextUrl.replace("example", "another-trade"),
]) {
  test(`reject an aborted request outside the exact overview: ${url}`, async (t) => {
    const { page, completions } = observer(t);
    const read = request({ url });
    completions.track(read.sent);
    read.fail();
    page.emit("requestfailed", read.sent);
    await assert.rejects(
      completions.read(read.sent, 0, contextUrl),
      /Only overview supersession may abort/,
    );
    assert.deepEqual(read.calls, []);
  });
}

test("a genuine overview transport failure remains a failed gate", async (t) => {
  const { page, completions } = observer(t);
  const read = request();
  completions.track(read.sent);
  read.fail("net::ERR_CONNECTION_RESET");
  page.emit("requestfailed", read.sent);
  await assert.rejects(
    completions.read(read.sent, 0, contextUrl),
    /ERR_ABORTED/,
  );
  assert.deepEqual(read.calls, []);
});

test("a failed event without a recorded abort reason fails closed", async (t) => {
  const { page, completions } = observer(t);
  const read = request();
  completions.track(read.sent);
  page.emit("requestfailed", read.sent);
  await assert.rejects(
    completions.read(read.sent, 0, contextUrl),
    /ERR_ABORTED/,
  );
});

for (const options of [{ response: false }, { status: 503 }]) {
  test(`completed requests still reject missing/error responses: ${JSON.stringify(options)}`, async (t) => {
    const { page, completions } = observer(t);
    const read = request(options);
    completions.track(read.sent);
    page.emit("requestfinished", read.sent);
    await assert.rejects(completions.read(read.sent, 0, contextUrl));
  });
}

test("a completed but unreadable body still fails", async (t) => {
  const { page, completions } = observer(t);
  const read = request();
  read.headers.json = async () => {
    throw new SyntaxError("Incomplete JSON");
  };
  completions.track(read.sent);
  page.emit("requestfinished", read.sent);
  await assert.rejects(
    completions.read(read.sent, 0, contextUrl),
    /Incomplete JSON/,
  );
});

test("same-URL generations retain their own terminal states and require a completed successor", async (t) => {
  const { page, completions } = observer(t);
  const old = request();
  const current = request({ start: 2 });
  completions.track(old.sent);
  completions.track(current.sent);
  const pending = Promise.all([
    completions.read(old.sent, 0, contextUrl),
    completions.read(current.sent, 1, contextUrl),
  ]);
  page.emit("requestfinished", current.sent);
  old.fail();
  page.emit("requestfailed", old.sent);
  const readbacks = await pending;
  const { latestContextRead, supersessions } = requireCompletedOverview(
    readbacks,
    contextUrl,
  );
  assert.equal(latestContextRead, readbacks[1]);
  assert.deepEqual(supersessions, [
    { aborted_request_order: 0, successor_request_order: 1 },
  ]);
  assert.deepEqual(old.calls, []);
  assert.deepEqual(current.calls, ["finished", "text", "json"]);
});

test("a final aborted generation cannot reuse an earlier successful overview", async (t) => {
  const { page, completions } = observer(t);
  const old = request();
  const current = request({ start: 2 });
  completions.track(old.sent);
  completions.track(current.sent);
  page.emit("requestfinished", old.sent);
  current.fail();
  page.emit("requestfailed", current.sent);
  const readbacks = await Promise.all([
    completions.read(old.sent, 0, contextUrl),
    completions.read(current.sent, 1, contextUrl),
  ]);
  assert.throws(
    () => requireCompletedOverview(readbacks, contextUrl),
    /The latest overview must finish/,
  );
});

test("missing overview and a successor with an earlier request order or start fail", () => {
  assert.throws(
    () => requireCompletedOverview([], contextUrl),
    /Overview must refresh with its owner/,
  );
  const aborted = {
    url: contextUrl,
    status: null,
    request_order: 2,
    started_at_ms: 10,
  };
  for (const successor of [
    { request_order: 1, started_at_ms: 11 },
    { request_order: 3, started_at_ms: 9 },
  ]) {
    assert.throws(() =>
      requireCompletedOverview(
        [aborted, { url: contextUrl, status: 200, ...successor }],
        contextUrl,
      ),
    );
  }
});

test("cleanup removes only this observer's listeners and rejects incomplete reads", async () => {
  const page = new EventEmitter();
  const existing = () => {};
  page.on("requestfailed", existing);
  const completions = captureOwnerRequestCompletions(page);
  const read = request();
  completions.track(read.sent);
  const pending = completions.read(read.sent, 0, contextUrl);
  const rejected = assert.rejects(
    pending,
    /stopped before the request completed/,
  );
  completions.dispose();
  completions.dispose();
  await rejected;
  assert.equal(page.listenerCount("requestfinished"), 0);
  assert.deepEqual(page.listeners("requestfailed"), [existing]);
  assert.throws(() => completions.track(request().sent), /disposed/);
  assert.deepEqual(read.calls, []);
});

test("requests cannot be registered twice or verified without start observation", async (t) => {
  const { completions } = observer(t);
  const read = request();
  await assert.rejects(
    completions.read(read.sent, 0, contextUrl),
    /not observed from its start/,
  );
  completions.track(read.sent);
  assert.throws(() => completions.track(read.sent), /recorded twice/);
});
