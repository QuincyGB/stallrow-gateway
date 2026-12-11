// Mock/unpaid only. No network, key, signer or paid call.
import assert from "node:assert/strict";
import test from "node:test";
import { Budget, CATALOG, Refused, call, find, prePaymentGuard, preview,
         quote, quotedCall, research } from "../src/index.js";

const transport402 = (amount = "5000") => async (method, url, payload, headers) => {
  assert.deepEqual(headers, {});
  return { status: 402, headers: {}, body: { accepts: [
    { amount, network: "eip155:8453", scheme: "exact", asset: "USDC", payTo: "0xmock" }] } };
};

test("small door", () => {
  assert.equal(CATALOG.routes.length, 15);
  assert.equal(Object.keys(CATALOG.jobs).length, 4);
  assert.ok(Math.max(...CATALOG.routes.map((r) => r.expectedAtomic)) <= 100_000);
  assert.equal(find("research").routes.length, 3);
  assert.match(preview("tube-search").previewKind, /static/);
});

test("quote unpaid, refuses non-402 and big caps", async () => {
  const q = await quote("tube-search", { query: "x" }, { transport: transport402() });
  assert.ok(q.withinCap && q.matchesSnapshot && q.payTo === "0xmock");
  await assert.rejects(quote("tube-search", { query: "x" },
    { transport: async () => ({ status: 200, headers: {}, body: {} }) }), Refused);
  await assert.rejects(quote("tube-search", { query: "x" },
    { transport: transport402(), maxAtomic: 100_001 }), Refused);
});

test("caps, attribution, no executor never pays", async () => {
  assert.throws(() => new Budget({ totalAtomic: 1_000_001 }), Refused);
  await assert.rejects(call("recheck", { url: "https://e.example" }, new Budget()), Refused);
  const b = new Budget({ totalAtomic: 10_000 });
  await assert.rejects(call("tube-search", { query: "x" }, b,
    { executor: async () => ({}), source: "someone@example.com" }), Refused);
  await call("tube-search", { query: "x" }, b, { executor: async () => ({ ok: true }) });
  await call("tube-search", { query: "x" }, b, { executor: async () => ({ ok: true }) });
  await assert.rejects(call("tube-search", { query: "x" }, b,
    { executor: async () => ({}) }), Refused);
});

test("quotedCall refuses price drift before the executor runs", async () => {
  let ran = false;
  await assert.rejects(quotedCall("tube-search", { query: "x" }, new Budget(),
    { transport: transport402("6000"), executor: async () => { ran = true; } }), Refused);
  assert.equal(ran, false);
});

test("research and guard stop rules", async () => {
  const seen = [];
  const ex = (replies) => async (r) => { seen.push(r.id); return replies[r.id]; };
  const out = await research("q", new Budget(), ex({
    "tube-search": { results: [{ video_id: "a" }] },
    "video-details": { captions_available: false } }));
  assert.equal(out.status, "DONE");
  assert.deepEqual(seen, ["tube-search", "video-details"]);
  seen.length = 0;
  const g = await prePaymentGuard("https://e.example", new Budget(),
                                  ex({ guard: { verdict: "AVOID" } }));
  assert.equal(g.decision, "STOP");
  assert.equal(seen.length, 1);
});
