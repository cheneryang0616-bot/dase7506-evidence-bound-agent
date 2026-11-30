"""Deterministic depth-metric lookup over the frozen five-stage table."""
from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path

from .inspections import lookup_inspection
from .profiles import ToolError, using_v4

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "data" / "derived" / "stage_metrics.csv"

# metric name -> (column, unit, plain-language label)
METRICS = {
    "p99": ("p99_um", "um", "99th percentile depth"),
    "p99_9": ("p99_9_um", "um", "99.9th percentile depth"),
    "max": ("max_um", "um", "maximum depth"),
    "worn_frac": ("worn_frac", "fraction", "fraction of pixels deeper than 1 um"),
    "profile_top10": ("profile_top10_um", "um", "mean of the top 10% of the circumferential profile"),
}


SAMPLED_METRICS = {
    key: (f"sample_{column}", unit, f"sample {label}")
    for key, (column, unit, label) in METRICS.items()
    if key != "profile_top10"
}


@lru_cache(maxsize=1)
def _sampled() -> tuple[str, dict[int, dict]]:
    payload = json.loads((ROOT / "data/derived/topography_v4.json").read_text(encoding="utf-8"))
    return payload["method_id"], {row["stage"]: row for row in payload["rows"]}


def _load() -> dict[int, dict[str, str]]:
    with TABLE.open(newline="", encoding="utf-8") as fh:
        return {int(row["stage"]): row for row in csv.DictReader(fh)}


def valid_stages() -> tuple[int, ...]:
    return tuple(sorted(_sampled()[1] if using_v4() else _load()))


def valid_metrics() -> tuple[str, ...]:
    return tuple(SAMPLED_METRICS if using_v4() else METRICS)


def _query_sampled(stage: int, metric: str) -> dict:
    method, rows = _sampled()
    if type(stage) is not int or stage not in rows:
        if type(stage) is int and stage == 1:
            raise ToolError("stage 1: no_3d (no released full-circumference 3D scan)")
        raise ToolError("stage must be an integer in the sampled 3D range 2 through 30")
    if not isinstance(metric, str) or metric not in SAMPLED_METRICS:
        raise ToolError(f"unsupported sampled metric: {metric!r}; use {list(SAMPLED_METRICS)}")
    column, unit, label = SAMPLED_METRICS[metric]
    inspection = lookup_inspection(stage)
    return {"stage": stage, "time_h": inspection["inspection_h"], "metric": metric,
            "time_status": inspection["time_status"], "label": label, "value": rows[stage][column],
            "unit": unit, "provenance": method, "sample_count": rows[stage]["sample_count"],
            "source_id": f"topography_v4:stage{stage}:{metric}"}


def query_depth(stage: int, metric: str) -> dict:
    """Return one metric for one inspection stage.

    Args:
        stage: inspection stage, one of 2, 8, 15, 22, 30.
        metric: one of p99, p99_9, max, worn_frac, profile_top10.
    """
    if using_v4():
        return _query_sampled(stage, metric)
    try:
        stage = int(stage)
    except (TypeError, ValueError):
        raise ToolError(f"stage must be an integer; valid stages: {sorted(_load())}")
    rows = _load()
    if stage not in rows:
        raise ToolError(f"stage {stage} is not in the frozen table; valid stages: {sorted(rows)}")
    if metric not in METRICS:
        raise ToolError(f"metric {metric!r} is not supported; valid metrics: {sorted(METRICS)}")
    col, unit, label = METRICS[metric]
    row = rows[stage]
    return {
        "stage": stage,
        "time_h": int(row["time_h"]),
        "metric": metric,
        "label": label,
        "value": float(row[col]),
        "unit": unit,
        "provenance": "A_report.md (strided 3D topography; distribution-level p99)",
    }
