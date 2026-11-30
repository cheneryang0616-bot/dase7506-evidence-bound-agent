"""A: deterministic keyword router. No LLM, no hidden state."""
from __future__ import annotations

import re

from ..tools.depth import valid_stages
from ..tools.profiles import using_v4

DATA_WORDS = (
    "p99", "p99.9", "depth", "micrometre", "micrometer", " um", "value",
    "increase", "difference", "maximum", "highest", "fraction", "ratio",
    "how much", "how deep", "worn",
)
DOC_RE = re.compile(
    r"\b(why|how|can|could|according|paper|guide|nsk|regime|failure|fail|align|"
    r"pointwise|subtract|concentration|sampling|volume|units?|licen[cs]e|citation|"
    r"specimen|ball-ring|vibration|debris|roughness|rq|rmse|correlation|stated|"
    r"document|dataset|remaining|frequency|cause|countermeasure|transition|onset)\b"
)
REFUSE_WORDS = (
    "particles per millilitre", "particles per ml", "remaining life",
    "remaining useful life", " rul", "exact failure time", "exact physical failure time",
    "sampling frequency", "sample rate", "duration in seconds",
)


def _stages(q: str) -> list[int]:
    if using_v4():
        return [int(x) for x in re.findall(r"(?:stage|inspection)[-\s]*(\d+)", q)]
    return [int(x) for x in re.findall(r"stage[-\s]*(\d+)", q)]


def _metric(q: str) -> str:
    if "p99.9" in q or "p99_9" in q:
        return "p99_9"
    if "worn" in q or "fraction" in q:
        return "worn_frac"
    if "maximum depth" in q or "max depth" in q or re.search(r"\bmax\b", q):
        return "max"
    if "profile" in q or "top 10" in q:
        return "profile_top10"
    return "p99"


def plan(question: str) -> dict:
    q = question.lower()
    stages = _stages(q)
    metric = _metric(q)
    wants_data = any(w in q for w in DATA_WORDS) or bool(stages and re.search(r"\bp99\b", q))
    wants_docs = bool(DOC_RE.search(q.replace("how much", "")))
    refuse = any(w in q for w in REFUSE_WORDS)
    missing = []
    calls = []

    if using_v4():
        hour = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:h|hours?)\b", q)
        if hour and re.search(r"bracket|surround|before and after", q):
            calls.append({"tool": "bracket_inspections", "args": {"hour": float(hour[1])}})
            wants_data = False
        elif stages and re.search(r"when|what (?:test )?hour|inspection time|monitoring window", q):
            calls.extend({"tool": "lookup_inspection", "args": {"stage": s}} for s in stages)
            wants_data = wants_data and bool(re.search(r"p99|depth|worn fraction", q))
        if re.search(r"\brul\b|time (?:left|remaining) until (?:failure|it fails)", q):
            refuse = True
        if re.search(r"subtract .*pixel|subtract .*point|pointwise (?:volume|subtraction)", q):
            refuse = True
        queries = []
        if any(s == 1 for s in stages) and wants_data:
            queries.append("stage 1 partial circumference missing 3D")
        if re.search(r"\brul\b|\bfailure\b|instrument limit", q):
            queries.append("326 h test stop instrument limit physical failure remaining life")
        if re.search(r"bracket|transition|wear regime", q):
            queries.append("nominal wear regime boundaries 95 h 245 h")
        for query in queries:
            calls.append({"tool": "search_docs", "args": {"query": query, "k": 3}})

    if wants_data:
        available = valid_stages()
        bad = [s for s in stages if s not in available]
        if bad:
            refuse = True
            missing.append(f"depth data for stage(s) {bad}; only stages {list(available)} are frozen")
        elif "highest" in q or "maximum p99" in q:
            calls.extend({"tool": "query_depth", "args": {"stage": s, "metric": metric}} for s in available)
        elif len(stages) >= 2:
            calls.extend({"tool": "query_depth", "args": {"stage": s, "metric": metric}} for s in stages[:2])
        elif len(stages) == 1:
            calls.append({"tool": "query_depth", "args": {"stage": stages[0], "metric": metric}})

    if (wants_docs and not (using_v4() and any(c["tool"] == "search_docs" for c in calls))) or not calls:
        calls.append({"tool": "search_docs", "args": {"query": question, "k": 3}})

    if refuse and not missing:
        missing.append("the requested quantity is not supported by the available evidence")
    return {"plan": calls, "refuse": refuse, "missing": missing, "source": "rule"}
