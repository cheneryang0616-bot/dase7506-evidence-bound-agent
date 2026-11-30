"""C: structured evidence needs + up to two candidate plans + verifier."""
from __future__ import annotations

from ..llm import chat
from . import rule
from .common import VALID_METRICS, VALID_STAGES, normalize_plan, parse_json, planner_prompt
from .evidence import normalize_needs
from .verifier import check

SYSTEM = f"""You plan tool use for a wear-degradation dataset. Do not answer the question.
Return ONE JSON object:
{{"evidence_needs":[
  {{"kind":"data","stage":8,"metric":"p99","why":"..."}},
  {{"kind":"doc","query":"short search query","why":"..."}}
 ],
 "candidates":[{{"plan":[{{"tool":"query_depth","args":{{"stage":8,"metric":"p99"}}}}],"refuse":false,"why":"..."}}]}}

Tools:
- query_depth(stage, metric): stage in {list(VALID_STAGES)}; metric in {list(VALID_METRICS)}.
- search_docs(query, k): BM25 over 24 evidence cards; returns chunk_id, doc, section, page, scope.

Rules:
- evidence_needs must be typed: data needs carry stage and metric; document needs carry a short query.
- A document query must include the specific stage number and/or hour from the question
  (e.g. "stage 15 test hour", "326 h end of test"), not a generic label such as
  "stage to hour mapping" or "regime boundary card".
- Issue one distinct search_docs call per document need. Two document needs require two
  different queries, even if one broad query might return both cards.
- Use one need per requested fact. If a question asks for a regime and whether the end was a
  failure, use three needs: regime boundary, stage-to-hour, end-of-test. Do not combine two
  facts in one need, and do not invent stages or quantities that the question does not mention.
- Stage-to-hour is returned by query_depth(stage, "p99"). Do not search documents for a stage time
  that the depth tool already returns.
- For a regime question, use one data need for the stage (query_depth) and one document need for
  the regime boundaries ("wear regime boundaries 95 245"). If the stage is not one of the five
  frozen stages, use the release table instead of query_depth.
- For pointwise subtraction or wear-volume questions, use two needs: axial alignment between
  stages, and distribution-level comparison.
- At most two candidate plans. Every data need needs a matching query_depth call. Every document
  need needs a search_docs call. Mixed questions need both.
- Regime questions need the regime-boundary card and the stage-to-hour card. Failure questions need
  the end-of-test card. Volume or unit questions need the field-definition card and the volume card.
- If the evidence cannot support the request, set refuse=true and still retrieve the card that
  explains the gap. Never invent values."""


def plan(question: str, live: bool = False) -> dict:
    failure_kind = "request_error"
    try:
        text = chat(
            [{"role": "system", "content": planner_prompt(SYSTEM, candidates=True)}, {"role": "user", "content": question}],
            live=live,
            max_tokens=700,
        )
        failure_kind = "empty_content" if not text else "invalid_json"
        obj = parse_json(text)
        failure_kind = "invalid_plan"
        needs = normalize_needs(obj.get("evidence_needs", []))
        candidates = obj.get("candidates", [])
        if not isinstance(candidates, list):
            raise ValueError("candidates must be a list")
        checked = []
        for cand in candidates[:2]:
            calls = normalize_plan(cand.get("plan", []))
            refuse = bool(cand.get("refuse", False))
            errors = check(question, calls, refuse=refuse, needs=needs)
            checked.append({"plan": calls, "errors": errors, "why": cand.get("why", ""), "refuse": refuse})
        for cand in checked:
            if not cand["errors"]:
                return {
                    "plan": cand["plan"],
                    "refuse": cand["refuse"],
                    "missing": [],
                    "evidence_needs": needs,
                    "source": "plan_verify",
                    "candidates": checked,
                }
        fallback = rule.plan(question)
        fallback.update({
            "source": "plan_verify_fallback",
            "candidates": checked,
            "evidence_needs": [],
            "error": "no candidate passed the verifier",
            "failure_kind": "verifier_reject",
        })
        return fallback
    except Exception as exc:
        fallback = rule.plan(question)
        fallback.update({"source": "plan_verify_fallback", "evidence_needs": [], "error": str(exc)[:200],
                         "failure_kind": failure_kind})
        return fallback
