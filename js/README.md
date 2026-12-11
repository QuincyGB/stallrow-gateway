# stallrow-gateway (JavaScript)

One small x402 front door for four jobs; 71 priced routes are the kitchen
behind it, not 71 equal doors.

1. **Research** - YouTube search, shortlist details, captions only when needed.
2. **Pre-payment guard** - check an unknown endpoint/seller before paying.
3. **Listing repair** - grade, repair justified defects with a real sample, regrade.
4. **Monitor** - baseline, then pay for endpoint/contract/counterparty diffs.

No dependencies, Node >= 18. **This package has no key, signer or payment
code.** Find and preview are free and local; quote makes one unpaid request
and reads the live 402; a paid call happens only through an executor your
application injects, inside a hard $0.10 per-call / $1.00 session ceiling
that can only be lowered.

```sh
npm install stallrow-gateway
```

```js
import { find, preview, quote, quotedCall, Budget } from "stallrow-gateway";

console.log(find("research"));
console.log(preview("tube-search"));                       // static shape
console.log(await quote("tube-search", { query: "x402 tutorial" }));  // unpaid

// Paid: your verified x402 client re-reads the 402 for route.url, pins
// network/asset/payTo/scheme/amount, signs once, returns the JSON.
const executor = async (route, payload, maxAtomic, source) => { /* yours */ };
const out = await quotedCall("tube-search", { query: "x402 tutorial" },
  new Budget({ totalAtomic: 50_000 }), { executor });  // refuses price drift
```

`research()` and `prePaymentGuard()` ship the stop rules: no results buys
nothing more, captions only when a track exists, AVOID stops the guard.
A typical research run is $0.02 at snapshot prices; the live 402 wins.

Limits: previews are shapes, not results. Automated checks are not a
penetration test or a safety/uptime/rights/compliance guarantee. MIT; paid
calls settle directly with the Stall Row services under the live x402
challenge - this package has no wallet, takes no cut, and adds no fee.

Python client, MCP server, CI action, skills and framework kits:
https://github.com/QuincyGB/stallrow-gateway
