"""Free find/preview/quote plus capped delegation to a buyer executor.

This package contains no key, no signer and no payment code. A paid
call happens only when an embedding application injects its own
executor -- in real use, the buyer's verified x402 client. The stdio
MCP entry point injects none, so its paid tools refuse.
"""
import base64
import json
import urllib.error
import urllib.request

from .catalog import ALLOWED_SOURCES, JOBS, PREVIEWS, ROUTES

MAX_PER_CALL_ATOMIC = 100_000      # $0.10: the dearest gateway route
MAX_SESSION_ATOMIC = 1_000_000     # $1.00 hard session ceiling, v0.1


class Refused(Exception):
    pass


def _route(route_id):
    try:
        return ROUTES[route_id]
    except KeyError:
        raise Refused(f"route not in the small door: {route_id}") from None


def find(job=None, query=""):
    if job is not None and job not in JOBS:
        raise Refused(f"unknown job: {job}")
    q = (query or "").lower()
    routes = [
        {"route": r.id, "job": r.job, "url": r.url,
         "expected_atomic_usdc": r.expected_atomic,
         "required": list(r.required), "summary": r.summary}
        for r in ROUTES.values()
        if (job is None or r.job == job)
        and (not q or q in f"{r.id} {r.job} {r.summary}".lower())
    ]
    return {"jobs": JOBS, "routes": routes,
            "note": "15 gateway routes; 71 priced routes sit behind them. "
                    "Expected amounts are a safety check; the live 402 wins."}


def preview(route_id):
    r = _route(route_id)
    out = {"route": r.id, "job": r.job, "url": r.url, "summary": r.summary,
           "required": list(r.required), "expected_atomic_usdc": r.expected_atomic,
           "preview_kind": "static shape only, no live upstream call"}
    out.update(PREVIEWS.get(route_id, {
        "preview_status": "no static sample yet; use discovery schema and unpaid quote"}))
    return out


def http_transport(method, url, payload, headers):
    """One unpaid JSON request. Callers pass no payment header."""
    req = urllib.request.Request(
        url, method=method, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, dict(resp.headers), json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read() or b"{}"
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        return e.code, dict(e.headers), body


def _accepts(headers, body):
    if isinstance(body, dict) and body.get("accepts"):
        return body["accepts"]
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    raw = headers.get("payment-required")
    if raw:
        return json.loads(base64.b64decode(raw)).get("accepts", [])
    return []


def quote(route_id, payload, transport=http_transport, max_atomic=None):
    r = _route(route_id)
    missing = [k for k in r.required if k not in (payload or {})]
    if missing:
        raise Refused(f"missing required input: {missing}")
    cap = r.expected_atomic if max_atomic is None else int(max_atomic)
    if not 0 < cap <= MAX_PER_CALL_ATOMIC:
        raise Refused("cap must be within the $0.10 gateway per-call ceiling")
    status, headers, body = transport("POST", r.url, payload, {})
    if status != 402:
        raise Refused(f"expected an unpaid 402, got {status}; do not pay")
    accepts = _accepts(headers, body)
    if not accepts:
        raise Refused("402 without accepts; do not pay")
    base = [x for x in accepts if x.get("network") == "eip155:8453"]
    if not base:
        raise Refused("402 without a Base (eip155:8453) accept; do not pay")
    a = base[0]
    amount = int(a.get("amount", a.get("maxAmountRequired", -1)))
    return {"route": r.id, "amount_atomic": amount,
            "expected_atomic": r.expected_atomic, "cap_atomic": cap,
            "within_cap": 0 < amount <= cap,
            "matches_snapshot": amount == r.expected_atomic,
            "network": a.get("network"), "scheme": a.get("scheme"),
            "asset_present": bool(a.get("asset")),
            "pay_to_present": bool(a.get("payTo") or a.get("pay_to")),
            "instruction": "Verify network, asset, payTo, scheme and amount "
                           "against your own pins before signing. Sign once."}


class Budget:
    """Hard caps. Amounts reserve before execution, so an ambiguous
    signed failure stays spent in the budget and is never auto-retried."""

    def __init__(self, total_atomic=250_000, per_call_atomic=MAX_PER_CALL_ATOMIC):
        if not 0 < per_call_atomic <= MAX_PER_CALL_ATOMIC:
            raise Refused("per-call cap exceeds the $0.10 gateway ceiling")
        if not 0 < total_atomic <= MAX_SESSION_ATOMIC:
            raise Refused("session cap exceeds the $1.00 gateway ceiling")
        self.total, self.per_call = int(total_atomic), int(per_call_atomic)
        self.reserved, self.calls = 0, 0

    def reserve(self, amount):
        amount = int(amount)
        if amount <= 0 or amount > self.per_call:
            raise Refused(f"per-call cap: {amount} > {self.per_call}")
        if self.reserved + amount > self.total:
            raise Refused(f"session cap: {self.reserved}+{amount} > {self.total}")
        self.reserved += amount
        self.calls += 1


def call(route_id, payload, budget, executor=None, source="mcp_frontdoor",
         quoted_atomic=None):
    r = _route(route_id)
    if source not in ALLOWED_SOURCES:
        raise Refused("source must be an allow-listed tag; no free text or personal data")
    missing = [k for k in r.required if k not in (payload or {})]
    if missing:
        raise Refused(f"missing required input: {missing}")
    if executor is None:
        raise Refused("no buyer executor configured; this package never signs or pays")
    amount = r.expected_atomic if quoted_atomic is None else int(quoted_atomic)
    budget.reserve(amount)
    result = executor(r, payload, amount, source)
    return {"route": r.id, "job": r.job, "source": source,
            "reserved_atomic": amount,
            "budget_reserved_atomic": budget.reserved, "result": result}
