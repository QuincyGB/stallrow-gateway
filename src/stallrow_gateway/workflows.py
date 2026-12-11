"""Completed jobs with stop rules. A stop that saves money is success."""
from .core import Refused, call


def research(query, budget, executor, shortlist=2, need_transcript=True,
             source="research_recipe"):
    if not 1 <= shortlist <= 5:
        raise Refused("shortlist must be 1..5")
    steps = [call("tube-search", {"query": query, "max_results": 10},
                  budget, executor, source=source)]
    results = (steps[0]["result"] or {}).get("results") or []
    if not results:
        return {"job": "research", "status": "STOP_NO_RESULTS", "steps": steps}
    for item in results[:shortlist]:
        video = item["video_id"]
        steps.append(call("video-details", {"video": video}, budget, executor, source=source))
        if need_transcript and (steps[-1]["result"] or {}).get("captions_available"):
            steps.append(call("video-transcript", {"video": video},
                              budget, executor, source=source))
    return {"job": "research", "status": "DONE", "steps": steps,
            "reserved_atomic": budget.reserved}


def pre_payment_guard(url, budget, executor, pay_to=None, deep=False,
                      source="buyer_agent_recipe"):
    steps = [call("guard", {"url": url}, budget, executor, source=source)]
    verdict = str((steps[0]["result"] or {}).get("verdict", "CAUTION")).upper()
    if verdict in {"AVOID", "NO_GO", "NO-GO", "EXPOSED"}:
        return {"job": "pre_payment_guard", "decision": "STOP", "why": verdict,
                "steps": steps}
    if verdict == "CAUTION" or deep:
        steps.append(call("route-check", {"resource_url": url},
                          budget, executor, source=source))
        if str((steps[-1]["result"] or {}).get("verdict", "")).upper() == "AVOID":
            return {"job": "pre_payment_guard", "decision": "STOP",
                    "why": "route-check AVOID", "steps": steps}
        if deep and pay_to:
            steps.append(call("counterparty-report",
                              {"pay_to": pay_to, "service_url": url},
                              budget, executor, source=source))
    return {"job": "pre_payment_guard",
            "decision": "BUYER_MAY_PAY_WITHIN_OWN_CAP",
            "why": "no stop rule fired; not a safety guarantee", "steps": steps}


def listing_repair(resource_url, sample_output, budget, executor, min_score=80,
                   source="marketplace_recipe"):
    steps = [call("listing-grade", {"resource_url": resource_url},
                  budget, executor, source=source)]
    score = (steps[0]["result"] or {}).get("score")
    if isinstance(score, (int, float)) and score >= min_score:
        return {"job": "listing_repair", "status": "STOP_ALREADY_GOOD",
                "score": score, "steps": steps}
    if not sample_output:
        return {"job": "listing_repair", "status": "STOP_NEEDS_REAL_SAMPLE",
                "steps": steps}
    steps.append(call("listing-fix", {"resource_url": resource_url,
                                      "sample_output": sample_output},
                      budget, executor, source=source))
    ok = bool((steps[-1]["result"] or {}).get("ok"))
    return {"job": "listing_repair",
            "status": "FIX_READY_SELLER_APPLIES_THEN_REGRADE" if ok
                      else "STOP_FIX_DID_NOT_VALIDATE",
            "steps": steps}


def monitor_once(target, budget, executor, kind="endpoint", source="ci_recipe"):
    spec = {"endpoint": ("recheck", {"url": target}),
            "contract": ("contract-watch", {"contract_address": target}),
            "counterparty": ("counterparty-watch", {"address": target})}.get(kind)
    if spec is None:
        raise Refused("kind must be endpoint, contract or counterparty")
    step = call(spec[0], spec[1], budget, executor, source=source)
    status = (step["result"] or {}).get("status", "UNKNOWN")
    return {"job": "monitor", "kind": kind, "status": status,
            "action": "alert" if status == "CHANGED" else "no_action",
            "steps": [step]}
