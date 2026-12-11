---
name: x402-endpoint-watch
description: "Use when an agent must check an x402 endpoint before paying it, verify payment terms or payTo, detect whether an endpoint or web page changed, recheck a listing on a schedule, or guard a CI job against a drifted paid API. Pay-per-call x402 on Base (USDC); free discovery first."
license: MIT
---

# Check before you pay, then watch for drift (Verdict Row)

Origins: `https://stall-row.verdictrow.com`, `https://route-verdict.verdictrow.com`
Payment: x402 v2, `exact`, USDC on Base (`eip155:8453`), payTo
`0xb33552AD6a8Db13Da464674C40b90A82f80C79D5`. Prices read live 2026-12-10;
the live 402 challenge always wins.

## Flow

1. **Discover (free):** `npx agentcash discover <origin>` if AgentCash is set
   up, else `GET /openapi.json` / `/.well-known/x402` / `/quote` / `/samples`.
2. **Check (free):** `npx agentcash check <endpoint-url>` for exact fields;
   verify the unpaid 402 (scheme, network, asset, amount, payTo) yourself.
3. **Fetch (paid):** capped, e.g. `--max-amount` at the listed price, plus
   `-H 'X-VerdictRow-Source: skill-x402-endpoint-watch'`. Sign once; never
   re-sign after an ambiguous signed failure.

## Endpoints (exact fields)

| Job | Endpoint | Price | Required | Optional |
|---|---|---|---|---|
| Pre-payment guard | `POST https://stall-row.verdictrow.com/v1/guard` | $0.01 | `url` (the x402 endpoint you are about to pay) | `pack_id` |
| Route verdict | `POST https://route-verdict.verdictrow.com/v1/check` | $0.03 | `resource_url` (full x402 resource URL) | — |
| Drift recheck | `POST https://stall-row.verdictrow.com/v1/recheck` | $0.005 | `url` | `watch_id` (defaults to a URL hash), `pack_id`, `comeback_code` |

## Rules

- AVOID / challenge mismatch = stop. Do not pay the target to "see".
- Baseline once with a stable `watch_id`, then recheck on your schedule
  (CI cron is fine). UNCHANGED is a real answer, not a failure.
- Pay for the guard only for unfamiliar or high-value targets; a known,
  pinned endpoint you already verified does not need it every call.
- Automated checks are observation-only and are not a penetration test,
  safety guarantee, or uptime promise.
- No personal data in `watch_id` or source tags.

This skill holds no keys and creates no wallet. Contact: patrol@verdictrow.com
