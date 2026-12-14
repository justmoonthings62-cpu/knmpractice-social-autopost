import assert from "node:assert/strict";
import test from "node:test";
import worker from "../src/index.ts";

function makeEnv() {
  return {
    GITHUB_REPO: "justmoonthings62-cpu/JMT_youtube_automation",
    GITHUB_REF: "main",
    GITHUB_PAT: "ghp_test_token",
  };
}

function makeCtx() {
  const promises = [];
  return {
    promises,
    waitUntil(p) {
      promises.push(p);
    },
    passThroughOnException() {},
  };
}

test("maps each cron expression to its exact GitHub Actions workflow_dispatch endpoint", async () => {
  const calls = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), init });
    return new Response(null, { status: 204 });
  };

  try {
    const cases = [
      ["0 7,11,15,19 * * *", "autopost_knmpractice_carousels.yml"],
      ["15 */3 * * *", "daily_instagram_reels.yml"],
      ["45 7,13,19 * * *", "first_30_days_instagram.yml"],
    ];

    for (const [cron, expectedWorkflow] of cases) {
      const ctx = makeCtx();
      await worker.scheduled({ cron, scheduledTime: Date.now(), noRetry() {} }, makeEnv(), ctx);
      await Promise.all(ctx.promises);
      const last = calls.at(-1);
      assert.ok(last, `Expected fetch call for cron ${cron}`);
      assert.equal(
        last.url,
        `https://api.github.com/repos/justmoonthings62-cpu/JMT_youtube_automation/actions/workflows/${expectedWorkflow}/dispatches`,
      );
      assert.equal(last.init.method, "POST");
      assert.equal(last.init.headers.Authorization, "Bearer ghp_test_token");
      assert.deepEqual(JSON.parse(last.init.body), { ref: "main" });
    }
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("retries transient GitHub 502/503 responses and succeeds on subsequent attempt", async () => {
  let attempts = 0;
  const origFetch = globalThis.fetch;
  globalThis.fetch = async () => {
    attempts += 1;
    if (attempts < 3) {
      return new Response("Bad Gateway", { status: 502 });
    }
    return new Response(null, { status: 204 });
  };

  try {
    const ctx = makeCtx();
    await worker.scheduled(
      { cron: "0 7,11,15,19 * * *", scheduledTime: Date.now(), noRetry() {} },
      makeEnv(),
      ctx,
    );
    await Promise.all(ctx.promises);
    assert.equal(attempts, 3);
  } finally {
    globalThis.fetch = origFetch;
  }
});
