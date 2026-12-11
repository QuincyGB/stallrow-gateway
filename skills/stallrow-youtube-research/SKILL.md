---
name: stallrow-youtube-research
description: "Research YouTube videos for an agent task without a Google API key - search, shortlist video details, fetch captions or transcripts only when available - using pay-per-call x402 routes with an unpaid quote, hard budget caps and stop rules. Use when a task needs current videos, a transcript, or evidence from video content."
license: MIT
---

# YouTube research with Stall Row

Three pay-per-call x402 routes, no Google API key and no browser:

| Route | Input | Snapshot price |
|---|---|---|
| `POST https://stall-row.verdictrow.com/v1/tube-search` | `query`, optional `max_results` | $0.005 |
| `POST https://stall-row.verdictrow.com/v1/video-details` | `video` | $0.005 |
| `POST https://stall-row.verdictrow.com/v1/video-transcript` | `video` | $0.005 |

Snapshot prices are a safety check only. The live unpaid 402 challenge is
authoritative for amount, network, asset, payTo and scheme.

## Before spending anything

1. Only pay when the person or system that owns the wallet has authorised
   a budget for this task. A skill is not spending authority.
2. Make the unpaid request first and read the 402. Verify network, asset,
   payTo, scheme and amount against pins the buyer verified, and against
   a hard per-call and per-task cap. If terms drifted, stop and report.
3. Sign once with the buyer's own x402 client. Never put a key in a repo,
   prompt or log, and never re-sign after an ambiguous signed failure -
   reconcile the payment response or transaction first.

The MIT client at https://github.com/QuincyGB/stallrow-gateway does the
free find, preview and unpaid quote, enforces caps, and ships no signer;
the embedding application injects its own verified executor.

## Workflow

1. **Search once, well.** One specific query beats five vague ones. Ask for
   enough results to shortlist (10 is a good default).
2. **Stop on no results.** Report that the search returned nothing rather
   than paying for near-miss queries in a loop. One deliberate rephrase is
   reasonable; an open-ended loop is not.
3. **Shortlist before details.** Pick at most 2-5 videos by title, channel
   and age, and say why. Details are per video, so the shortlist is where
   the money is saved.
4. **Details, then captions only if they exist.** Fetch a transcript only
   when details say a caption track is available and the task actually
   needs the words, not just the metadata.
5. **Cite what you used.** Video id, title, channel and the timestamped
   caption segment behind each claim. A transcript is what the video said,
   not proof that it is true.

Typical cost at snapshot prices: one search, two details and one transcript
is $0.02. State the reserved total when you report.

## Limits

Public results change and some fields can be null. Captions may be
auto-generated, wrong, or absent. This finds and reads public video
metadata and captions; it grants no rights to the content and no guarantee
of accuracy, availability or compliance.

## Exact fields, free first, and AgentCash

Trigger words: YouTube search, find videos, video details, captions,
transcript, what a video says, summarize or quote a video. Optional fields
(live OpenAPI, 2026-12-10): tube-search `duration` (`short`/`medium`/`long`),
`uploaded_within` (`day`/`week`/`month`/`year`), `channel`, `pack_id`;
video-transcript `lang` (a language the video does not carry is refused 422
with available languages named), `pack_id`; video-details `pack_id`.
`POST /v1/page-to-markdown` ($0.005, required `url`) reads a public page when
the task needs the linked source, not the video.

Mandatory order — discover, check, then fetch; never guess field names:

1. Free discovery: `GET /openapi.json`, `/.well-known/x402`, `/quote`,
   `/samples` (samples show shape, not live results), or, if AgentCash is
   already set up, `npx agentcash discover https://stall-row.verdictrow.com`.
2. Free check: `npx agentcash check <endpoint-url>` returns exact fields
   from the OpenAPI spec; an unpaid POST returns the 402 challenge itself.
   Verify POST, fields, scheme `exact`, Base `eip155:8453`, USDC asset,
   amount, and payTo `0xb33552AD6a8Db13Da464674C40b90A82f80C79D5`.
3. Paid fetch only with wallet-owner budget authority and a hard cap, e.g.
   `npx agentcash fetch https://stall-row.verdictrow.com/v1/tube-search -m POST -b '{"query":"x402 tutorial","max_results":5}' --max-amount 0.005 -H 'X-VerdictRow-Source: skill-youtube-research'`

Cost rules: check balance before a chain; one search often suffices; details
for finalists only; confirm a caption track before buying a transcript;
narrow with filters instead of re-buying big lists. Fallbacks: no results =
one rephrase then stop; no captions = report it, never invent the words;
422 language = retry once with a named language; challenge mismatch or
unreachable endpoint = do not pay, report it. This skill creates no wallet
and holds no keys.
