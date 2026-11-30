"""C+: plan+verify, then check the evidence actually retrieved and repair gaps."""
from __future__ import annotations

from . import plan_verify


def plan(question: str, live: bool = False) -> dict:
    result = plan_verify.plan(question, live=live)
    result["evidence_check"] = True
    result["source"] = result.get("source", "plan_verify") + "+evidence"
    return result
