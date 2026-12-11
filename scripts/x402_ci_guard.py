#!/usr/bin/env python3
"""Unpaid x402 pre-payment guard + listing check for CI.

Makes exactly one request, with no payment header, no key and no signer,
and reads the 402 challenge. It fails the build when the terms a buyer
would sign do not match the pins the workflow supplied, or when the
listing metadata in the challenge is missing the basics discovery needs.

This is the free, local half of the job. It cannot tell you whether the
seller delivers, whether the endpoint is safe, or how a discovery index
grades the listing. Stall Row's paid guard ($0.01 snapshot) and
listing-grade ($0.03 snapshot) routes do that; quote them unpaid first,
the live 402 always wins over any snapshot in this file.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEEPER = [
    {"route": "guard", "url": "https://stall-row.verdictrow.com/v1/guard",
     "snapshot_atomic_usdc": 10000,
     "why": "pay / caution / avoid verdict for one x402 endpoint"},
    {"route": "listing-grade",
     "url": "https://list-smith.verdictrow.com/v1/grade",
     "snapshot_atomic_usdc": 30000,
     "why": "itemised discovery-metadata defects, not just presence checks"},
]


def _norm(url):
    p = urllib.parse.urlsplit(str(url or ""))
    return (p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/") or "/")


def check(status, challenge, cfg):
    """Pure check, so tests need no network. Returns the report dict."""
    errors, warnings = [], []
    ch = challenge if isinstance(challenge, dict) else {}
    if status != 402:
        errors.append(f"expected an unpaid HTTP 402, got {status}; do not pay")
    if not ch.get("x402Version"):
        warnings.append("challenge has no x402Version")
    accepts = ch.get("accepts") or []
    if not accepts:
        errors.append("402 challenge has no accepts; do not pay")
    picked = [a for a in accepts if a.get("network") == cfg["network"]]
    if accepts and len(picked) != 1:
        errors.append(
            f"expected exactly one accept on {cfg['network']}, got {len(picked)}")
    a = picked[0] if len(picked) == 1 else {}
    amount = None
    if a:
        try:
            amount = int(a.get("amount", a.get("maxAmountRequired")))
        except (TypeError, ValueError):
            errors.append("accept amount is not an integer")
        if amount is not None:
            if amount <= 0:
                errors.append("accept amount is not positive")
            if cfg.get("max_amount_atomic") and amount > cfg["max_amount_atomic"]:
                errors.append(
                    f"amount {amount} exceeds the workflow cap "
                    f"{cfg['max_amount_atomic']} atomic units")
            if cfg.get("expected_amount_atomic") and \
                    amount != cfg["expected_amount_atomic"]:
                errors.append(
                    f"amount {amount} != pinned {cfg['expected_amount_atomic']}; "
                    "price drift is a decision, not something CI waves through")
        if a.get("scheme") != cfg["scheme"]:
            errors.append(f"scheme {a.get('scheme')!r} != pinned {cfg['scheme']!r}")
        for key, field, label in (("pay_to", "payTo", "payTo"),
                                  ("asset", "asset", "asset")):
            if not a.get(field):
                errors.append(f"accept has no {label}")
            elif cfg.get(key):
                if str(a[field]).lower() != str(cfg[key]).lower():
                    errors.append(f"{label} {a[field]} != pinned {cfg[key]}")
            else:
                warnings.append(
                    f"no {label} pin supplied; the challenge says {a[field]} "
                    "- pin it once a human has verified it")
    resource = ch.get("resource") or {}
    listing = errors if cfg["require_listing_metadata"] else warnings
    if not resource.get("url"):
        listing.append("listing: resource.url missing")
    elif _norm(resource["url"]) != _norm(cfg["endpoint_url"]):
        warnings.append(
            f"listing: resource.url {resource['url']} differs from the "
            f"checked URL {cfg['endpoint_url']} (canonical host drift "
            "splits discovery records)")
    desc = str(resource.get("description") or "")
    if len(desc) < 40:
        listing.append("listing: description missing or under 40 characters")
    if not resource.get("mimeType"):
        listing.append("listing: mimeType missing")
    if not resource.get("serviceName"):
        warnings.append("listing: serviceName missing")
    tags = resource.get("tags") or []
    if not tags:
        warnings.append("listing: no tags")
    elif len(tags) > 5:
        warnings.append(
            f"listing: {len(tags)} tags; some indexes keep only the first "
            "five, so put buyer-intent tags first")
    info = ((ch.get("extensions") or {}).get("bazaar") or {}).get("info") or {}
    if not info.get("input"):
        warnings.append("listing: no bazaar input example")
    out = info.get("output") or {}
    if not out.get("example"):
        warnings.append("listing: no bazaar output example")
    if not out.get("schema"):
        warnings.append("listing: no bazaar output schema")
    if cfg["fail_on_warnings"] and warnings:
        errors.append("fail-on-warnings is set and warnings exist")
    return {"verdict": "FAIL" if errors else "PASS",
            "endpoint_url": cfg["endpoint_url"], "http_status": status,
            "network": a.get("network"), "scheme": a.get("scheme"),
            "amount_atomic": amount, "pay_to": a.get("payTo"),
            "asset": a.get("asset"), "errors": errors, "warnings": warnings,
            "paid": False,
            "deeper_checks_not_run": DEEPER,
            "limits": "Unpaid terms and metadata presence only. Not a "
                      "delivery, safety, uptime or compliance guarantee."}


def fetch(cfg):
    url = cfg["endpoint_url"]
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" and parts.hostname not in ("localhost", "127.0.0.1"):
        raise SystemExit("endpoint-url must be https (localhost excepted)")
    if parts.username or parts.password:
        raise SystemExit("endpoint-url must not carry credentials")
    data = None if cfg["method"] == "GET" else json.dumps(cfg["request_json"]).encode()
    req = urllib.request.Request(
        url, data=data, method=cfg["method"],
        headers={"Content-Type": "application/json",
                 "User-Agent": "stallrow-gateway-ci-guard/0.1.0 (unpaid)"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            status, headers, raw = r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        status, headers, raw = e.code, dict(e.headers), e.read()
    try:
        body = json.loads(raw or b"{}")
    except ValueError:
        body = {}
    if isinstance(body, dict) and body.get("accepts"):
        return status, body
    raw_header = {k.lower(): v for k, v in headers.items()}.get("payment-required")
    if raw_header:
        return status, json.loads(base64.b64decode(raw_header))
    return status, body if isinstance(body, dict) else {}


def _int_or_none(v):
    v = (v or "").strip()
    return int(v) if v else None


def config_from_env(env=os.environ):
    return {
        "endpoint_url": env["STALLROW_ENDPOINT_URL"].strip(),
        "method": (env.get("STALLROW_METHOD") or "POST").strip().upper(),
        "request_json": json.loads(env.get("STALLROW_REQUEST_JSON") or "{}"),
        "network": (env.get("STALLROW_NETWORK") or "eip155:8453").strip(),
        "scheme": (env.get("STALLROW_SCHEME") or "exact").strip(),
        "pay_to": (env.get("STALLROW_PAY_TO") or "").strip() or None,
        "asset": (env.get("STALLROW_ASSET") or "").strip() or None,
        "expected_amount_atomic": _int_or_none(env.get("STALLROW_EXPECTED_AMOUNT")),
        "max_amount_atomic": _int_or_none(env.get("STALLROW_MAX_AMOUNT")),
        "require_listing_metadata":
            (env.get("STALLROW_REQUIRE_LISTING") or "true").lower() == "true",
        "fail_on_warnings":
            (env.get("STALLROW_FAIL_ON_WARNINGS") or "false").lower() == "true",
    }


def main():
    cfg = config_from_env()
    status, challenge = fetch(cfg)
    report = check(status, challenge, cfg)
    path = os.environ.get("STALLROW_REPORT_PATH") or "x402-ci-guard-report.json"
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            for k in ("verdict", "amount_atomic", "pay_to"):
                f.write(f"{k.replace('_', '-')}={report[k]}\n")
            f.write(f"report-path={path}\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"## x402 CI guard: {report['verdict']}\n\n"
                    f"`{report['endpoint_url']}` - unpaid 402, "
                    f"{report['amount_atomic']} atomic units on "
                    f"{report['network']}, nothing paid.\n")
            for label in ("errors", "warnings"):
                for item in report[label]:
                    f.write(f"- **{label[:-1]}:** {item}\n")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
