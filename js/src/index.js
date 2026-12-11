// Stall Row gateway, JavaScript. No dependencies, Node >= 18 (fetch).
//
// Honest payment boundary, same as the Python client: this package has
// no key, signer or payment code. find/preview are free and local, quote
// makes one unpaid request and reads the 402, and a paid call happens
// only when the embedding application injects its own verified x402
// executor, inside a hard budget.
import { CATALOG, JOBS, ROUTES } from "./catalog.js";

export { CATALOG, JOBS, ROUTES };
export const MAX_PER_CALL_ATOMIC = 100_000; // $0.10
export const MAX_SESSION_ATOMIC = 1_000_000; // $1.00

export class Refused extends Error {}

function route(id) {
  const r = ROUTES[id];
  if (!r) throw new Refused(`route not in the small door: ${id}`);
  return r;
}

function requireInputs(r, payload) {
  const missing = r.required.filter((k) => !(k in (payload || {})));
  if (missing.length) throw new Refused(`missing required input: ${missing}`);
}

export function find(job = null, query = "") {
  if (job !== null && !(job in JOBS)) throw new Refused(`unknown job: ${job}`);
  const q = String(query || "").toLowerCase();
  const routes = CATALOG.routes.filter(
    (r) => (job === null || r.job === job) &&
      (!q || `${r.id} ${r.job} ${r.summary}`.toLowerCase().includes(q)));
  return { jobs: JOBS, routes,
    note: "15 gateway routes; 71 priced routes sit behind them. " +
          "Expected amounts are a safety check; the live 402 wins." };
}

export function preview(routeId) {
  const r = route(routeId);
  return { route: r.id, job: r.job, url: r.url, summary: r.summary,
    required: r.required, expectedAtomic: r.expectedAtomic,
    previewKind: "static shape only, no live upstream call",
    ...(CATALOG.previews[routeId] ||
        { previewStatus: "no static sample yet; use discovery schema and unpaid quote" }) };
}

export async function httpTransport(method, url, payload, headers = {}) {
  const res = await fetch(url, { method,
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(payload), signal: AbortSignal.timeout(20_000) });
  const text = await res.text();
  let body = {};
  try { body = text ? JSON.parse(text) : {}; } catch { body = {}; }
  return { status: res.status, headers: Object.fromEntries(res.headers), body };
}

function accepts(headers, body) {
  if (body && Array.isArray(body.accepts)) return body.accepts;
  const raw = Object.entries(headers || {})
    .find(([k]) => k.toLowerCase() === "payment-required")?.[1];
  if (!raw) return [];
  const json = typeof Buffer !== "undefined"
    ? Buffer.from(raw, "base64").toString("utf8") : atob(raw);
  return JSON.parse(json).accepts || [];
}

/** One unpaid request. Returns the Base accept's terms so the buyer's own
 *  client can pin them; refuses anything that is not a usable 402. */
export async function quote(routeId, payload,
                            { transport = httpTransport, maxAtomic = null } = {}) {
  const r = route(routeId);
  requireInputs(r, payload);
  const cap = maxAtomic === null ? r.expectedAtomic : Number(maxAtomic);
  if (!(cap > 0 && cap <= MAX_PER_CALL_ATOMIC))
    throw new Refused("cap must be within the $0.10 gateway per-call ceiling");
  const { status, headers, body } = await transport("POST", r.url, payload, {});
  if (status !== 402) throw new Refused(`expected an unpaid 402, got ${status}; do not pay`);
  const base = accepts(headers, body).filter((a) => a.network === "eip155:8453");
  if (base.length !== 1)
    throw new Refused(`expected exactly one Base (eip155:8453) accept, got ${base.length}; do not pay`);
  const a = base[0];
  const amount = Number(a.amount ?? a.maxAmountRequired);
  if (!Number.isInteger(amount)) throw new Refused("402 amount is not an integer; do not pay");
  return { route: r.id, amountAtomic: amount, expectedAtomic: r.expectedAtomic,
    capAtomic: cap, withinCap: amount > 0 && amount <= cap,
    matchesSnapshot: amount === r.expectedAtomic,
    network: a.network, scheme: a.scheme, asset: a.asset, payTo: a.payTo,
    instruction: "Verify network, asset, payTo, scheme and amount against " +
                 "your own pins before signing. Sign once." };
}

export class Budget {
  // Amounts reserve before execution, so an ambiguous signed failure
  // stays spent in the budget and is never auto-retried.
  constructor({ totalAtomic = 250_000, perCallAtomic = MAX_PER_CALL_ATOMIC } = {}) {
    if (!(perCallAtomic > 0 && perCallAtomic <= MAX_PER_CALL_ATOMIC))
      throw new Refused("per-call cap exceeds the $0.10 gateway ceiling");
    if (!(totalAtomic > 0 && totalAtomic <= MAX_SESSION_ATOMIC))
      throw new Refused("session cap exceeds the $1.00 gateway ceiling");
    this.total = totalAtomic; this.perCall = perCallAtomic;
    this.reserved = 0; this.calls = 0;
  }
  reserve(amount) {
    amount = Number(amount);
    if (!(amount > 0) || amount > this.perCall)
      throw new Refused(`per-call cap: ${amount} > ${this.perCall}`);
    if (this.reserved + amount > this.total)
      throw new Refused(`session cap: ${this.reserved}+${amount} > ${this.total}`);
    this.reserved += amount; this.calls += 1;
  }
}

/** executor(route, payload, maxAtomic, source) is the buyer's verified
 *  x402 client. Without one, this refuses: the package never pays. */
export async function call(routeId, payload, budget,
                           { executor = null, source = "buyer_agent_recipe",
                             quotedAtomic = null } = {}) {
  const r = route(routeId);
  if (!CATALOG.allowedSources.includes(source))
    throw new Refused("source must be an allow-listed tag; no free text or personal data");
  requireInputs(r, payload);
  if (!executor) throw new Refused("no buyer executor configured; this package never signs or pays");
  const amount = quotedAtomic === null ? r.expectedAtomic : Number(quotedAtomic);
  budget.reserve(amount);
  const result = await executor(r, payload, amount, source);
  return { route: r.id, job: r.job, source, reservedAtomic: amount,
           budgetReservedAtomic: budget.reserved, result };
}

/** Quote unpaid, refuse drift, then call. The default paid path. */
export async function quotedCall(routeId, payload, budget, options = {}) {
  const q = await quote(routeId, payload, options);
  if (!(q.withinCap && q.matchesSnapshot))
    throw new Refused(`live terms drifted or broke the cap, not paying: ${JSON.stringify(q)}`);
  return call(routeId, payload, budget, { ...options, quotedAtomic: q.amountAtomic });
}

export async function research(queryText, budget, executor,
                               { shortlist = 2, needTranscript = true,
                                 source = "research_recipe" } = {}) {
  if (!(shortlist >= 1 && shortlist <= 5)) throw new Refused("shortlist must be 1..5");
  const steps = [await call("tube-search", { query: queryText, max_results: 10 },
                            budget, { executor, source })];
  const results = steps[0].result?.results || [];
  if (!results.length) return { job: "research", status: "STOP_NO_RESULTS", steps };
  for (const item of results.slice(0, shortlist)) {
    steps.push(await call("video-details", { video: item.video_id }, budget, { executor, source }));
    if (needTranscript && steps.at(-1).result?.captions_available)
      steps.push(await call("video-transcript", { video: item.video_id }, budget, { executor, source }));
  }
  return { job: "research", status: "DONE", steps, reservedAtomic: budget.reserved };
}

export async function prePaymentGuard(url, budget, executor,
                                      { payTo = null, deep = false,
                                        source = "buyer_agent_recipe" } = {}) {
  const steps = [await call("guard", { url }, budget, { executor, source })];
  const verdict = String(steps[0].result?.verdict || "CAUTION").toUpperCase();
  if (["AVOID", "NO_GO", "NO-GO", "EXPOSED"].includes(verdict))
    return { job: "pre_payment_guard", decision: "STOP", why: verdict, steps };
  if (verdict === "CAUTION" || deep) {
    steps.push(await call("route-check", { resource_url: url }, budget, { executor, source }));
    if (String(steps.at(-1).result?.verdict || "").toUpperCase() === "AVOID")
      return { job: "pre_payment_guard", decision: "STOP", why: "route-check AVOID", steps };
    if (deep && payTo)
      steps.push(await call("counterparty-report", { pay_to: payTo, service_url: url },
                            budget, { executor, source }));
  }
  return { job: "pre_payment_guard", decision: "BUYER_MAY_PAY_WITHIN_OWN_CAP",
           why: "no stop rule fired; not a safety guarantee", steps };
}
