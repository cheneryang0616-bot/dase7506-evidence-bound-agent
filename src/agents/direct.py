"""B: one LLM call that proposes a tool plan, with no candidate search."""
from __future__ import annotations

from ..llm import chat
from .common import VALID_METRICS, VALID_STAGES, normalize_plan, parse_json, planner_prompt
from . import rule

SYSTEM = f"""You are a tool planner for a wear-degradation dataset. Do not answer the question.
Return ONE JSON object with this shape:
{{"plan":[{{"tool":"query_depth","args":{{"stage":8,"metric":"p99"}}}}],"refuse":false,"missing":[]}}

Tools:
- query_depth(stage, metric): stage in {list(VALID_STAGES)}; metric in {list(VALID_METRICS)}. Returns value, unit and test hour.
- search_docs(query, k): BM25 over 23 evidence cards; returns chunk_id, doc, section, page, text, scope.

Rules:
- Use only these tools.
- Numeric comparison: call query_depth for each stage involved.
- Document question (why, how, can, according to, guide, paper, regime, units, failure, alignment): call search_docs.
- Both: call both.
- If the evidence cannot support the request, set refuse=true and list what is missing; still call search_docs if a card explains the gap.
- Never invent values and never write a final answer."""


def plan(question: str, live: bool = False) -> dict:
    try:
        text = chat(
            [{"role": "system", "content": planner_prompt(SYSTEM)}, {"role": "user", "content": question}],
            live=live,
            max_tokens=500,
        )
        obj = parse_json(text)
        calls = normalize_plan(obj)
        return {
            "plan": calls,
            "refuse": bool(obj.get("refuse", False)),
            "missing": list(obj.get("missing", [])),
            "source": "direct",
        }
    except Exception as exc:  # keep the run alive; record the failure
        fallback = rule.plan(question)
        fallback.update({"source": "direct_fallback", "error": str(exc)[:200]})
        return fallback
