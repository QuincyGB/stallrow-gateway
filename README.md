<!-- mcp-name: io.github.QuincyGB/stallrow-gateway -->

# Stall Row gateway

One small agent
gateway for four jobs; 71 priced x402 routes are the kitchen behind it,
not 71 equal doors.

1. **Research** — YouTube search, shortlist details, captions only when needed.
2. **Pre-payment guard** — check an unknown endpoint/seller before paying.
3. **Listing repair** — grade, repair justified defects with a real sample, regrade.
4. **Monitor** — baseline, then pay for endpoint/contract/counterparty diffs.

The door exposes 15 routes, dearest expected $0.10. Find and static
preview are free/local. Quote makes one unpaid request and reads the
402 (Base accept); the live challenge is authoritative for price, network, asset,
payTo and scheme. Snapshot amounts (2026-12-09) are only a safety check.

## Honest payment boundary

This package has **no key, signer or payment code**. The stdio MCP
server therefore does discovery, preview and quote, and its paid tools
refuse. An embedding Python application may inject its own verified,
capped x402 executor; then workflows run with a hard $0.10 per-call and
$1.00 session ceiling (defaults can be lowered), amounts reserved before
execution, no automatic re-sign after an ambiguous failure, and
allow-listed attribution tags only. That is a safe v0.1, not a claim of
one-click paid MCP. Buyer signer wiring needs its own reviewed release.

## Install

```sh
pip install stallrow-gateway
stallrow-gateway
```

MCP host configuration:

```json
{"mcpServers": {"stallrow-gateway": {"command": "stallrow-gateway"}}}
```


Python, free parts:

```python
from stallrow_gateway.core import find, preview, quote
print(find("research"))
print(preview("tube-search"))
print(quote("tube-search", {"query": "x402 payments tutorial"}))  # unpaid
```

See `examples/`, `schemas/mcp-tools.json`, `schemas/catalog.json`.
Tests are mock/unpaid only: `python3 -m unittest discover -s tests -v`.

Limits: previews are shapes, not results. Automated checks are not a
penetration test, safety/uptime/rights/compliance guarantee. A flag
no-match is only as broad as dated sources in the live response.
UNCHANGED, no-match and FINDINGS are answers.

## Also in this repo

- **GitHub Action - unpaid CI guard.** One unpaid request to any x402
  endpoint; fails the build on price, payTo, asset, network or scheme
  drift and on missing listing metadata. No key in CI, nothing paid. The
  deeper paid guard and listing-grade routes are named in the report, not
  run.

  ```yaml
  - uses: QuincyGB/stallrow-gateway@v0.1.0
    with:
      endpoint-url: "https://your-service.example.com/v1/endpoint"
      request-json: '{"query": "sample"}'
      pay-to: "0xYourVerifiedPayTo"
      expected-amount-atomic: "5000"
      max-amount-atomic: "100000"
  ```

- **JavaScript client** (`js/`, no dependencies, Node >= 18): the same
  find, preview, unpaid quote, capped executor-delegated calls and stop
  rules. npm publication is pending the owner's registry sign-in; until
  then install from this repo.
- **Agent skills** (`skills/`): `stallrow-youtube-research` and
  `stallrow-gateway`. Install with `gh skill install QuincyGB/stallrow-gateway`
  or `npx skills add QuincyGB/stallrow-gateway`.
- **Framework kits** (`examples/integrations/`): LangChain, CrewAI and
  LlamaIndex adapters over one shared core. Free tools by default; the
  paid tool appears only when you inject your own verified executor.

## Licence

MIT. The client is open; paid calls are settled directly with the
Stall Row services under the live x402 challenge — this package has no
wallet, takes no cut, and adds no fee.
