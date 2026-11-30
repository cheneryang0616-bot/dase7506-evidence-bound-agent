"""One-step p99 forecasting on the ball-ring trajectory."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]


def backtest(depths: dict[int, float], hours: dict[int, int], *, exclude=(18, 30)) -> dict:
    excluded = set(exclude)
    history, predictions = [], []
    for origin, target in zip(sorted(depths), sorted(depths)[1:]):
        if {origin, target} & excluded:
            continue
        horizon = hours[target] - hours[origin]
        if len(history) >= 10:
            slope = median(history[-5:])
            predictions.append({"origin_stage": origin, "target_stage": target, "horizon_h": horizon,
                                "actual_um": depths[target], "persistence_um": depths[origin],
                                "recent_trend_um": max(0.0, depths[origin] + horizon * slope)})
        history.append((depths[target] - depths[origin]) / horizon)
    metrics = {}
    for model in ("persistence", "recent_trend"):
        errors = [r[f"{model}_um"] - r["actual_um"] for r in predictions]
        metrics[model] = {"mae_um": mean(map(abs, errors)), "rmse_um": math.sqrt(mean(e * e for e in errors))}
    return {"target": "sampled p99 at the next scheduled inspection", "excluded_stages": sorted(excluded),
            "n_specimens": 1, "metrics": metrics, "predictions": predictions}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    table = json.loads((ROOT / "data/derived/topography_v4.json").read_text(encoding="utf-8"))
    inspections = json.loads((ROOT / "data/derived/inspections_v4.json").read_text(encoding="utf-8"))
    depths = {row["stage"]: row["sample_p99_um"] for row in table["rows"]}
    hours = {row["stage"]: row["inspection_h"] for row in inspections["rows"]}
    args.out.write_text(json.dumps(backtest(depths, hours), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
