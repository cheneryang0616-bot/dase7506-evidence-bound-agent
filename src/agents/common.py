"""Shared parsing and plan validation."""
from __future__ import annotations

import json
import re

from ..tools.depth import valid_metrics, valid_stages
from ..tools.profiles import using_v4

VALID_STAGES = (2, 8, 15, 22, 30)
VALID_METRICS = ("p99", "p99_9", "max", "worn_frac", "profile_top10")
TOOL_NAMES = ("query_depth", "search_docs")
TIME_TOOLS = ("lookup_inspection", "bracket_inspections")


def planner_prompt(legacy: str, *, candidates: bool = False) -> str:
    if not using_v4():
        return legacy
    envelope = ('Return {"evidence_needs": [], "candidates": [{"plan": [], "refuse": false, "why": "..."}]}.'
                if candidates else 'Return {"plan": [], "refuse": false, "missing": []}.')
    stages = valid_stages()
    return f"""You plan evidence retrieval for a ball-ring wear experiment. Do not answer.
{envelope} Every call has a tool name and an args object. Return one JSON object.
Available tools:
- query_depth(stage, metric): every integer stage from {stages[0]} through {stages[-1]} inclusive, metrics {list(valid_metrics())}; sampled statistics, never pointwise.
- lookup_inspection(stage): stages 1 through 30; distinguishes monitoring window from observed 3D inspection.
- bracket_inspections(hour): returns 3D inspections on either side, or the exact match.
- search_docs(query, k): retrieve evidence cards. Search independently for distinct facts.
For example, asking for stage 3 p99 requires {{"tool":"query_depth","args":{{"stage":3,"metric":"p99"}}}}.
Use the inspection tools for times and brackets, depth for an observed depth value, and documents for procedural or scope facts.
Do not substitute a nearby stage, a generic guide threshold, or the instrument stop for an unavailable observation or failure endpoint.
Set refuse=true when the requested result cannot be calculated from these sources, while retrieving evidence for the limitation.
When documentation supports a qualified negative answer, retrieve it and use refuse=false.
For candidate plans use at most two candidates. evidence_needs may contain data needs with stage and metric, and doc needs with query. Use dedicated tools in the plan for inspection lookups."""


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
        if name not in (TOOL_NAMES + TIME_TOOLS if using_v4() else TOOL_NAMES):
            raise ValueError(f"unknown tool: {name!r}")
        if not isinstance(args, dict):
            raise ValueError("args must be an object")
        calls.append({"tool": name, "args": args})
    return calls


def plan_signature(plan: list[dict]) -> tuple:
    return tuple((c["tool"], tuple(sorted(c["args"].items()))) for c in plan)
