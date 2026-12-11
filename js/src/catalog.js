// The small door: 15 routes for four jobs. Generated from the Python
// catalog in this repo so the two clients cannot drift apart silently.
// Amounts are a dated snapshot in atomic USDC, a safety check only; the
// unpaid 402 at call time is authoritative.
export const CATALOG = {
  "jobs": {
    "research": "YouTube search, shortlist details, captions only when needed.",
    "pre_payment_guard": "Check an unknown x402 endpoint or seller before paying.",
    "listing_repair": "Grade a discovery listing, repair only justified defects, regrade.",
    "monitor": "Baseline an endpoint, contract or counterparty, then pay for diffs."
  },
  "routes": [
    {
      "id": "tube-search",
      "job": "research",
      "url": "https://stall-row.verdictrow.com/v1/tube-search",
      "expectedAtomic": 5000,
      "required": [
        "query"
      ],
      "summary": "YouTube search as clean JSON, no Google API key."
    },
    {
      "id": "video-details",
      "job": "research",
      "url": "https://stall-row.verdictrow.com/v1/video-details",
      "expectedAtomic": 5000,
      "required": [
        "video"
      ],
      "summary": "One video's metadata and caption availability."
    },
    {
      "id": "video-transcript",
      "job": "research",
      "url": "https://stall-row.verdictrow.com/v1/video-transcript",
      "expectedAtomic": 5000,
      "required": [
        "video"
      ],
      "summary": "Caption text with timed segments, if a track exists."
    },
    {
      "id": "guard",
      "job": "pre_payment_guard",
      "url": "https://stall-row.verdictrow.com/v1/guard",
      "expectedAtomic": 10000,
      "required": [
        "url"
      ],
      "summary": "Pay, caution or avoid verdict for one x402 endpoint."
    },
    {
      "id": "route-check",
      "job": "pre_payment_guard",
      "url": "https://route-verdict.verdictrow.com/v1/check",
      "expectedAtomic": 30000,
      "required": [
        "resource_url"
      ],
      "summary": "Trust and liveness check for one x402 resource."
    },
    {
      "id": "counterparty-report",
      "job": "pre_payment_guard",
      "url": "https://stall-row.verdictrow.com/v1/counterparty-report",
      "expectedAtomic": 100000,
      "required": [
        "pay_to"
      ],
      "summary": "Seller snapshot, dated flag screen and index history."
    },
    {
      "id": "endpoint-audit",
      "job": "pre_payment_guard",
      "url": "https://lock-smith.verdictrow.com/v1/audit",
      "expectedAtomic": 100000,
      "required": [
        "endpoint_url"
      ],
      "summary": "Eight automated, non-destructive x402 security checks."
    },
    {
      "id": "receipt-verify",
      "job": "pre_payment_guard",
      "url": "https://stall-row.verdictrow.com/v1/receipt-verify",
      "expectedAtomic": 2000,
      "required": [
        "tx_hash"
      ],
      "summary": "Chain receipt for a claimed Base USDC payment."
    },
    {
      "id": "listing-grade",
      "job": "listing_repair",
      "url": "https://list-smith.verdictrow.com/v1/grade",
      "expectedAtomic": 30000,
      "required": [
        "resource_url"
      ],
      "summary": "Grade discovery metadata with itemised defects."
    },
    {
      "id": "listing-fix",
      "job": "listing_repair",
      "url": "https://list-smith.verdictrow.com/v1/fix",
      "expectedAtomic": 100000,
      "required": [
        "resource_url",
        "sample_output"
      ],
      "summary": "Repaired listing material, returned only if validators pass."
    },
    {
      "id": "recheck",
      "job": "monitor",
      "url": "https://stall-row.verdictrow.com/v1/recheck",
      "expectedAtomic": 5000,
      "required": [
        "url"
      ],
      "summary": "BASELINE, UNCHANGED or CHANGED against the last check."
    },
    {
      "id": "recheck-pack",
      "job": "monitor",
      "url": "https://stall-row.verdictrow.com/v1/recheck/pack",
      "expectedAtomic": 100000,
      "required": [
        "url"
      ],
      "summary": "Existing prepaid recheck pack for one endpoint; re-read live terms first."
    },
    {
      "id": "fleet-check",
      "job": "monitor",
      "url": "https://stall-row.verdictrow.com/v1/fleet-check",
      "expectedAtomic": 30000,
      "required": [],
      "summary": "Health sweep of named x402 resources or origins, unpaid probes only."
    },
    {
      "id": "contract-watch",
      "job": "monitor",
      "url": "https://lock-smith.verdictrow.com/v1/contract-watch",
      "expectedAtomic": 30000,
      "required": [
        "contract_address"
      ],
      "summary": "Proxy, owner and verification deltas."
    },
    {
      "id": "counterparty-watch",
      "job": "monitor",
      "url": "https://stall-row.verdictrow.com/v1/counterparty-watch",
      "expectedAtomic": 30000,
      "required": [
        "address"
      ],
      "summary": "Counterparty and flag deltas against the previous snapshot."
    }
  ],
  "previews": {
    "tube-search": {
      "sample_input": {
        "query": "x402 payments tutorial",
        "max_results": 5
      },
      "illustrative_output": {
        "query": "<query>",
        "count": 1,
        "results": [
          {
            "video_id": "<VIDEO_ID>",
            "title": "<title>",
            "channel": null
          }
        ]
      },
      "limits": "Public results can change; unavailable fields may be null.",
      "attribution_source": "preview_tube_search"
    },
    "counterparty-report": {
      "sample_input": {
        "pay_to": "<seller payTo from its live 402>",
        "chain": "base"
      },
      "illustrative_output": {
        "pay_to": "<payTo>",
        "generated_at": "<ISO-8601>",
        "legs_ok": [],
        "legs": {}
      },
      "limits": "A no-match is only as broad as the dated sources in the response.",
      "attribution_source": "preview_counterparty"
    },
    "endpoint-audit": {
      "sample_input": {
        "endpoint_url": "https://service.example.com/v1/endpoint"
      },
      "illustrative_output": {
        "verdict": "<SECURE|FINDINGS|EXPOSED>",
        "checks": []
      },
      "limits": "Automated non-destructive checks, not a penetration test.",
      "attribution_source": "preview_audit"
    }
  },
  "allowedSources": [
    "buyer_agent_recipe",
    "ci_recipe",
    "marketplace_recipe",
    "mcp_frontdoor",
    "preview_audit",
    "preview_counterparty",
    "preview_tube_search",
    "research_recipe",
    "skill_frontdoor"
  ]
};

export const ROUTES = Object.fromEntries(CATALOG.routes.map((r) => [r.id, r]));
export const JOBS = CATALOG.jobs;
