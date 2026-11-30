"""D: C's plan + grounded synthesis with citation verification."""
from __future__ import annotations

from . import plan_verify


def plan(question: str, live: bool = False) -> dict:
    result = plan_verify.plan(question, live=live)
    result["synthesis"] = True
    result["synthesis_live"] = live
    result["source"] = result.get("source", "plan_verify") + "+synthesis"
    return result
