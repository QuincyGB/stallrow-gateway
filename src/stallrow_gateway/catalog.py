"""The small door: 15 routes for four jobs.

Amounts are the 2026-12-09 live-snapshot expectations in atomic USDC
(6 decimals), used only as a safety check. The unpaid 402 challenge at
call time is authoritative; if it differs, do not sign until a human
or the buyer policy has accepted the new terms. No wallet is pinned
here: a buyer client pins network, asset, payTo, scheme and amount
from terms it has verified itself.
"""
from dataclasses import dataclass

JOBS = {
    "research": "YouTube search, shortlist details, captions only when needed.",
    "pre_payment_guard": "Check an unknown x402 endpoint or seller before paying.",
    "listing_repair": "Grade a discovery listing, repair only justified defects, regrade.",
    "monitor": "Baseline an endpoint, contract or counterparty, then pay for diffs.",
}


@dataclass(frozen=True)
class Route:
    id: str
    job: str
    url: str
    expected_atomic: int
    required: tuple
    summary: str


def _r(id, job, url, amount, required, summary):
    return Route(id, job, url, amount, tuple(required), summary)


SR = "https://stall-row.verdictrow.com"
ROUTES = {r.id: r for r in [
    _r("tube-search", "research", f"{SR}/v1/tube-search", 5000, ["query"],
       "YouTube search as clean JSON, no Google API key."),
    _r("video-details", "research", f"{SR}/v1/video-details", 5000, ["video"],
       "One video's metadata and caption availability."),
    _r("video-transcript", "research", f"{SR}/v1/video-transcript", 5000, ["video"],
       "Caption text with timed segments, if a track exists."),
    _r("guard", "pre_payment_guard", f"{SR}/v1/guard", 10000, ["url"],
       "Pay, caution or avoid verdict for one x402 endpoint."),
    _r("route-check", "pre_payment_guard",
       "https://route-verdict.verdictrow.com/v1/check", 30000, ["resource_url"],
       "Trust and liveness check for one x402 resource."),
    _r("counterparty-report", "pre_payment_guard", f"{SR}/v1/counterparty-report",
       100000, ["pay_to"], "Seller snapshot, dated flag screen and index history."),
    _r("endpoint-audit", "pre_payment_guard",
       "https://lock-smith.verdictrow.com/v1/audit", 100000, ["endpoint_url"],
       "Eight automated, non-destructive x402 security checks."),
    _r("receipt-verify", "pre_payment_guard", f"{SR}/v1/receipt-verify", 2000,
       ["tx_hash"], "Chain receipt for a claimed Base USDC payment."),
    _r("listing-grade", "listing_repair",
       "https://list-smith.verdictrow.com/v1/grade", 30000, ["resource_url"],
       "Grade discovery metadata with itemised defects."),
    _r("listing-fix", "listing_repair",
       "https://list-smith.verdictrow.com/v1/fix", 100000,
       ["resource_url", "sample_output"],
       "Repaired listing material, returned only if validators pass."),
    _r("recheck", "monitor", f"{SR}/v1/recheck", 5000, ["url"],
       "BASELINE, UNCHANGED or CHANGED against the last check."),
    _r("recheck-pack", "monitor", f"{SR}/v1/recheck/pack", 100000, ["url"],
       "Existing prepaid recheck pack for one endpoint; re-read live terms first."),
    _r("fleet-check", "monitor", f"{SR}/v1/fleet-check", 30000, [],
       "Health sweep of named x402 resources or origins, unpaid probes only."),
    _r("contract-watch", "monitor",
       "https://lock-smith.verdictrow.com/v1/contract-watch", 30000,
       ["contract_address"], "Proxy, owner and verification deltas."),
    _r("counterparty-watch", "monitor", f"{SR}/v1/counterparty-watch", 30000,
       ["address"], "Counterparty and flag deltas against the previous snapshot."),
]}

# Static, sample-safe shapes. A preview is never a live result.
PREVIEWS = {
    "tube-search": {
        "sample_input": {"query": "x402 payments tutorial", "max_results": 5},
        "illustrative_output": {"query": "<query>", "count": 1, "results": [
            {"video_id": "<VIDEO_ID>", "title": "<title>", "channel": None}]},
        "limits": "Public results can change; unavailable fields may be null.",
        "attribution_source": "preview_tube_search",
    },
    "counterparty-report": {
        "sample_input": {"pay_to": "<seller payTo from its live 402>", "chain": "base"},
        "illustrative_output": {"pay_to": "<payTo>", "generated_at": "<ISO-8601>",
                                "legs_ok": [], "legs": {}},
        "limits": "A no-match is only as broad as the dated sources in the response.",
        "attribution_source": "preview_counterparty",
    },
    "endpoint-audit": {
        "sample_input": {"endpoint_url": "https://service.example.com/v1/endpoint"},
        "illustrative_output": {"verdict": "<SECURE|FINDINGS|EXPOSED>", "checks": []},
        "limits": "Automated non-destructive checks, not a penetration test.",
        "attribution_source": "preview_audit",
    },
}

ALLOWED_SOURCES = frozenset({
    "mcp_frontdoor", "skill_frontdoor", "ci_recipe", "buyer_agent_recipe",
    "marketplace_recipe", "research_recipe", "preview_tube_search",
    "preview_counterparty", "preview_audit",
})
