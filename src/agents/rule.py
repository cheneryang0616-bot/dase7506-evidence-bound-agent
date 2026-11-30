"""A: deterministic keyword router. No LLM, no hidden state."""
from __future__ import annotations

import re

from .common import VALID_STAGES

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
    return [int(x) for x in re.findall(r"stage\s*(\d+)", q)]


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

    if wants_data:
        bad = [s for s in stages if s not in VALID_STAGES]
        if bad:
            refuse = True
            missing.append(f"depth data for stage(s) {bad}; only stages {list(VALID_STAGES)} are frozen")
        elif "highest" in q or "maximum p99" in q or "which stage" in q:
            calls.extend({"tool": "query_depth", "args": {"stage": s, "metric": metric}} for s in VALID_STAGES)
        elif len(stages) >= 2:
            calls.extend({"tool": "query_depth", "args": {"stage": s, "metric": metric}} for s in stages[:2])
        elif len(stages) == 1:
            calls.append({"tool": "query_depth", "args": {"stage": stages[0], "metric": metric}})

    if wants_docs or not calls:
        calls.append({"tool": "search_docs", "args": {"query": question, "k": 3}})

    if refuse and not missing:
        missing.append("the requested quantity is not supported by the available evidence")
    return {"plan": calls, "refuse": refuse, "missing": missing, "source": "rule"}
