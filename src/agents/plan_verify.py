"""C: propose evidence needs + up to two candidate plans, then verify."""
from __future__ import annotations

from ..llm import chat
from . import rule
from .common import VALID_METRICS, VALID_STAGES, normalize_plan, parse_json
from .verifier import check

SYSTEM = f"""You plan tool use for a wear-degradation dataset. Do not answer the question.
First list the evidence the answer needs, then propose at most two candidate plans.
Return ONE JSON object:
{{"evidence_needs":["..."],"candidates":[{{"plan":[{{"tool":"query_depth","args":{{"stage":8,"metric":"p99"}}}}],"why":"..."}}]}}

Tools:
- query_depth(stage, metric): stage in {list(VALID_STAGES)}; metric in {list(VALID_METRICS)}.
- search_docs(query, k): BM25 over 23 evidence cards; returns chunk_id, doc, section, page, scope.

A plan is valid only if every needed evidence type is covered. Numeric comparisons need one
query_depth call per stage. Document questions need search_docs. Mixed questions need both.
Regime questions need two searches: one for the regime boundaries and one for the stage-to-hour
table. Failure questions need the end-of-test card as well as any regime card. Volume or unit
questions need the field-definition card and the sampling-volume card. If the evidence cannot
support the request, include a candidate that calls search_docs for the gap and state the
missing evidence in evidence_needs. Never invent values."""


def plan(question: str, live: bool = False) -> dict:
    try:
        text = chat(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}],
            live=live,
            max_tokens=700,
        )
        obj = parse_json(text)
        candidates = obj.get("candidates", [])
        if not isinstance(candidates, list):
            raise ValueError("candidates must be a list")
        checked = []
        for cand in candidates[:2]:
            calls = normalize_plan(cand.get("plan", []))
            errors = check(question, calls, refuse=bool(cand.get("refuse", False)))
            checked.append({"plan": calls, "errors": errors, "why": cand.get("why", ""), "refuse": bool(cand.get("refuse", False))})
        for cand in checked:
            if not cand["errors"]:
                return {
                    "plan": cand["plan"],
                    "refuse": cand["refuse"],
                    "missing": list(obj.get("evidence_needs", [])),
                    "source": "plan_verify",
                    "candidates": checked,
                }
        fallback = rule.plan(question)
        fallback.update({
            "source": "plan_verify_fallback",
            "candidates": checked,
            "error": "no candidate passed the verifier",
        })
        return fallback
    except Exception as exc:
        fallback = rule.plan(question)
        fallback.update({"source": "plan_verify_fallback", "error": str(exc)[:200]})
        return fallback
