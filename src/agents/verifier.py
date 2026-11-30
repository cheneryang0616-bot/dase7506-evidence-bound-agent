"""Deterministic checks for a proposed tool plan (R1-R6 in the report)."""
from __future__ import annotations

import re

from ..tools import ToolError, bracket_inspections, lookup_inspection, query_depth, search_docs
from ..tools.depth import valid_stages
from ..tools.profiles import using_v4
from .common import TIME_TOOLS

NUMERIC = re.compile(
    r"p99|p99\.9|depth|micromet|micrometer|\bum\b|value|increase|difference|"
    r"maximum|highest|fraction|ratio|how much|how deep|worn"
)
DOC = re.compile(
    r"\b(why|how|can|could|according|paper|guide|nsk|regime|failure|fail|align|"
    r"pointwise|subtract|concentration|sampling|volume|units?|licen[cs]e|citation|"
    r"specimen|ball-ring|vibration|debris|roughness|rq|rmse|correlation|stated|"
    r"document|dataset|remaining|frequency|cause|countermeasure|transition|onset)\b"
)
UNSUPPORTED = (
    "remaining life", "remaining useful life", "particles per millilitre",
    "particles per ml", "sampling frequency", "sample rate", "duration in seconds",
    "exact physical failure time", "exact failure time",
)


def _tool_names(plan: list[dict]) -> set[str]:
    return {c["tool"] for c in plan}


def check(question: str, plan: list[dict], refuse: bool = False, needs: list[dict] | None = None) -> list[str]:
    """Return a list of rule violations; empty means the plan is acceptable."""
    errors: list[str] = []
    names = _tool_names(plan)
    q = question.lower()
    q_without_how_much = q.replace("how much", "")

    if not plan and not refuse:
        errors.append("R1 empty plan without refusal")

    for call in plan:
        try:
            if call["tool"] == "query_depth":
                query_depth(call["args"].get("stage"), call["args"].get("metric"))
            elif call["tool"] == "search_docs":
                search_docs(call["args"].get("query", ""), call["args"].get("k", 3))
            elif using_v4() and call["tool"] in TIME_TOOLS:
                tool = lookup_inspection if call["tool"] == "lookup_inspection" else bracket_inspections
                tool(**call["args"])
        except (ToolError, TypeError, ValueError) as exc:
            errors.append(f"R2 invalid arguments: {exc}")

    numeric = bool(NUMERIC.search(q))
    doc = bool(DOC.search(q_without_how_much))
    if using_v4() and names.intersection(TIME_TOOLS):
        if not re.search(r"p99|depth|µm|micromet|worn_frac", q):
            numeric = False
        if not re.search(r"guide|nsk|regime|transition|paper|failure|stop|why", q):
            doc = False
    if numeric and "query_depth" not in names and not refuse:
        errors.append("R1 numeric question without query_depth")
    if doc and "search_docs" not in names and not refuse:
        errors.append("R1 document question without search_docs")

    for phrase in UNSUPPORTED:
        if phrase in q:
            if not refuse:
                errors.append(f"R5 unsupported request must set refuse=true: {phrase}")
            if "search_docs" not in names:
                errors.append(f"R5 unsupported request needs a document explanation: {phrase}")

    stages = [int(x) for x in re.findall(r"stage\s*(\d+)", q)]
    bad = [s for s in stages if s not in valid_stages()]
    if bad and numeric and not refuse:
        errors.append(f"R6 stage(s) {bad} are outside the frozen table")

    # R1b: every structured evidence need must be covered by a matching call.
    doc_queries = {
        str(c["args"].get("query", "")).strip().lower()
        for c in plan if c["tool"] == "search_docs"
    }
    doc_needs = [n for n in (needs or []) if n.get("kind") == "doc"]
    if len(doc_queries) < len(doc_needs) and not refuse:
        errors.append(f"R1b {len(doc_needs)} document needs but only {len(doc_queries)} distinct searches")
    for need in needs or []:
        if need.get("kind") == "data":
            ok = any(
                c["tool"] == "query_depth"
                and c["args"].get("stage") == need.get("stage")
                and c["args"].get("metric") == (need.get("metric") or "p99")
                for c in plan
            )
            if not ok and not refuse:
                errors.append(f"R1b data need not covered: stage {need.get('stage')} {need.get('metric')}")
        else:
            if "search_docs" not in names and not refuse:
                errors.append(f"R1b document need not covered: {need.get('query')}")

    # R4: a plan may not use a general guide's number as a specimen-specific limit.
    if ("nsk" in q or "guide" in q) and numeric and "query_depth" in names and "search_docs" not in names:
        errors.append("R4 guide question needs its scope card, not only a depth reading")

    return errors
