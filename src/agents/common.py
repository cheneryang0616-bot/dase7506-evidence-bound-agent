"""Shared parsing and plan validation."""
from __future__ import annotations

import json
import re

VALID_STAGES = (2, 8, 15, 22, 30)
VALID_METRICS = ("p99", "p99_9", "max", "worn_frac", "profile_top10")
TOOL_NAMES = ("query_depth", "search_docs")


def parse_json(text: str) -> dict:
    """Extract the first JSON object from a model reply, tolerating code fences."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("no JSON object in model reply")
    return json.loads(text[start : end + 1])


def normalize_plan(raw) -> list[dict]:
    """Accept either a list of calls or {'plan': [...]}; return a clean list."""
    if isinstance(raw, dict):
        raw = raw.get("plan", [])
    if not isinstance(raw, list):
        raise ValueError("plan must be a list")
    calls = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("each plan item must be an object")
        name = item.get("tool") or item.get("name")
        args = item.get("args") or item.get("arguments") or {}
        if name not in TOOL_NAMES:
            raise ValueError(f"unknown tool: {name!r}")
        if not isinstance(args, dict):
            raise ValueError("args must be an object")
        calls.append({"tool": name, "args": args})
    return calls


def plan_signature(plan: list[dict]) -> tuple:
    return tuple((c["tool"], tuple(sorted(c["args"].items()))) for c in plan)
