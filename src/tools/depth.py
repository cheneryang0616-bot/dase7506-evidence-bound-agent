"""Deterministic depth-metric lookup over the frozen five-stage table."""
from __future__ import annotations

import csv
from pathlib import Path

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


class ToolError(ValueError):
    """Raised when a tool cannot answer as requested; the message lists valid inputs."""


def _load() -> dict[int, dict[str, str]]:
    with TABLE.open(newline="", encoding="utf-8") as fh:
        return {int(row["stage"]): row for row in csv.DictReader(fh)}


def query_depth(stage: int, metric: str) -> dict:
    """Return one metric for one inspection stage.

    Args:
        stage: inspection stage, one of 2, 8, 15, 22, 30.
        metric: one of p99, p99_9, max, worn_frac, profile_top10.
    """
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
