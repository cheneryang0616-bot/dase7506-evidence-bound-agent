"""Versioned XJTU inspection times and post-stop evidence boundaries."""
from __future__ import annotations

import bisect
import json
from functools import lru_cache
from math import isfinite
from pathlib import Path

from .profiles import ToolError, using_v4

TABLE = Path(__file__).resolve().parents[2] / "data/derived/inspections_v4.json"


@lru_cache(maxsize=1)
def _rows() -> dict[int, dict]:
    return {row["stage"]: row for row in json.loads(TABLE.read_text(encoding="utf-8"))["rows"]}


def lookup_inspection(stage: int) -> dict:
    if not using_v4():
        raise ToolError("inspection lookup requires the v4 data profile")
    if type(stage) is not int or stage not in _rows():
        raise ToolError("stage must be an integer in 1 through 30")
    return {**_rows()[stage], "source_id": "readme_time"}


def bracket_inspections(hour: float) -> dict:
    if not using_v4():
        raise ToolError("inspection lookup requires the v4 data profile")
    if type(hour) not in (int, float) or not isfinite(hour):
        raise ToolError("hour must be a finite number")
    rows = [row for row in _rows().values() if row["inspection_h"] is not None]
    times = [row["inspection_h"] for row in rows]
    index = bisect.bisect_left(times, hour)
    if index == len(times) or (index == 0 and hour != times[0]):
        raise ToolError("hour is outside the observed 3D inspection range (20–326 h)")
    before = index if hour == times[index] else index - 1
    return {"hour": hour, "before": lookup_inspection(rows[before]["stage"]),
            "after": lookup_inspection(rows[index]["stage"]), "source_id": "readme_time"}
