"""Shared, framework-free half of the LangChain / CrewAI / LlamaIndex kits.

Free tools need nothing. The paid tool exists only when the embedding
application injects its own verified x402 executor and a Budget: this
repo ships no key, signer or payment code. A paid call quotes unpaid
first and refuses if the live amount drifted from the snapshot or broke
the cap, so price changes are a decision, never a surprise.
"""
import json

from stallrow_gateway.core import Budget, Refused, call, find, preview, quote

__all__ = ["Budget", "Refused", "stallrow_find", "stallrow_preview",
           "stallrow_quote", "make_paid_call", "DESCRIPTIONS"]

DESCRIPTIONS = {
    "find": "List Stall Row gateway routes for a job (research, "
            "pre_payment_guard, listing_repair, monitor). Free, local.",
    "preview": "Static shape and limits for one gateway route. Free; "
               "a preview is never a live result.",
    "quote": "One unpaid request to a gateway route; returns the live 402 "
             "amount and whether it matches the snapshot and cap. Pays nothing.",
    "call": "Pay for one gateway route through the buyer's own verified "
            "x402 executor, inside a hard budget. Quotes unpaid first and "
            "refuses on price drift.",
}


def stallrow_find(job: str = "") -> dict:
    return find(job or None)


def stallrow_preview(route: str) -> dict:
    return preview(route)


def stallrow_quote(route: str, payload_json: str = "{}") -> dict:
    return quote(route, json.loads(payload_json or "{}"))


def make_paid_call(executor, budget=None, source="buyer_agent_recipe"):
    """executor(route, payload, max_atomic, source) -> result dict.

    The executor is the buyer's verified x402 client: it re-reads the live
    402, pins network/asset/payTo/scheme/amount, signs once, and never
    auto-retries an ambiguous signed failure.
    """
    if executor is None:
        raise Refused("no buyer executor; these examples never sign or pay")
    budget = budget or Budget()

    def stallrow_call(route: str, payload_json: str = "{}") -> dict:
        payload = json.loads(payload_json or "{}")
        q = quote(route, payload)
        if not (q["within_cap"] and q["matches_snapshot"]):
            raise Refused(f"live terms drifted or broke the cap, not paying: {q}")
        return call(route, payload, budget, executor=executor,
                    source=source, quoted_atomic=q["amount_atomic"])

    return stallrow_call
