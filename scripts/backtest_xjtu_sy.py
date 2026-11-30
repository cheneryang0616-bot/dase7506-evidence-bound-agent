"""Operate on local XJTU-SY condition-1 vibration CSVs to predict protocol RUL."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from io import BytesIO
from pathlib import Path
from statistics import mean, median

DATASET = "https://biaowang.tech/xjtu-sy-bearing-datasets/"
# Dataset-author table, condition 1 (35 Hz / 12 kN). One snapshot per minute.
FAILURE_MINUTES = dict(zip((f"Bearing1_{n}" for n in range(1, 6)), (123, 161, 158, 122, 52)))
FRAME_STEP_MIN = 5


def extract_features(raw_root: Path) -> dict:
    import numpy as np

    bearings = {}
    for bearing, endpoint in FAILURE_MINUTES.items():
        matches = [path for path in raw_root.rglob(bearing) if path.is_dir()]
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one folder for {bearing} under {raw_root}")
        frames = []
        # The actual endpoint file must also be present. Do not infer an endpoint from an incomplete download.
        for minute in (*range(1, endpoint, FRAME_STEP_MIN), endpoint):
            path = matches[0] / f"{minute}.csv"
            raw = path.read_bytes()
            frame_sha256 = hashlib.sha256(raw).hexdigest()
            acceleration = np.loadtxt(BytesIO(raw), delimiter=",", skiprows=1)
            if acceleration.shape != (32768, 2) or not np.isfinite(acceleration).all():
                raise ValueError(f"Expected 32768 finite horizontal/vertical samples in {path}")
            frames.append({"elapsed_min": minute, "rms": np.sqrt(np.mean(acceleration**2, axis=0)).tolist(),
                           "peak": np.max(np.abs(acceleration), axis=0).tolist(), "sha256": frame_sha256})
        bearings[bearing] = {"endpoint_min": endpoint, "frames": frames}
    return {"source_url": DATASET, "condition": {"speed_hz": 35, "load_kn": 12},
            "sampling_step_min": FRAME_STEP_MIN, "bearings": bearings}


def measurement_rows(data: dict) -> dict[str, list]:
    rows = {}
    bearings = data["bearings"]
    if bearings.keys() != FAILURE_MINUTES.keys() or data["sampling_step_min"] != FRAME_STEP_MIN:
        raise ValueError("Expected the condition-1 set and the declared five-minute cadence")
    for name, bearing in bearings.items():
        endpoint = FAILURE_MINUTES[name]
        frames = bearing["frames"]
        if bearing["endpoint_min"] != endpoint or [f["elapsed_min"] for f in frames] != [*range(1, endpoint, FRAME_STEP_MIN), endpoint]:
            raise ValueError(f"Unexpected endpoint or missing frames for {name}")
        rows[name] = []
        for frame in frames[:-1]:
            elapsed = frame["elapsed_min"]
            values = [*frame["rms"], *frame["peak"]]
            if len(values) != 4 or any(not math.isfinite(v) or v < 0 for v in values):
                raise ValueError(f"Invalid acceleration features for {name}/{elapsed}")
            features = [elapsed, *map(math.log1p, values)]
            rows[name].append((elapsed, features, endpoint - elapsed))
    return rows


def metrics(records: list[dict], key: str) -> dict:
    errors = [record[key] - record["actual_rul_min"] for record in records]
    return {"mae_min": mean(map(abs, errors)), "rmse_min": math.sqrt(mean(e * e for e in errors))}


def evaluate(data: dict) -> dict:
    import numpy as np

    rows = measurement_rows(data)
    folds = []
    for held_out, test in rows.items():
        train_ids = sorted(set(rows) - {held_out})
        train = [row for name in train_ids for row in rows[name]]
        # Equalize the training influence of short and long bearing trajectories.
        weights = np.array([1 / len(rows[name]) for name in train_ids for _ in rows[name]])
        weights *= len(train) / weights.sum()
        x = np.array([r[1] for r in train])
        y = np.log1p([r[2] for r in train])
        center = np.average(x, axis=0, weights=weights)
        scale = np.sqrt(np.average((x - center)**2, axis=0, weights=weights))
        scale[scale == 0] = 1
        design = np.column_stack([np.ones(len(x)), (x - center) / scale])
        penalty = np.diag([0, 10, 10, 10, 10, 10])
        coeff = np.linalg.solve(design.T @ (weights[:, None] * design) + penalty, design.T @ (weights * y))
        baseline_life = median(FAILURE_MINUTES[name] for name in train_ids)
        predictions = []
        for elapsed, features, actual in test:
            exponent = float(np.r_[1, (np.array(features) - center) / scale] @ coeff)
            predictions.append({"elapsed_min": elapsed, "actual_rul_min": actual,
                                "age_baseline_min": max(0, baseline_life - elapsed),
                                "vibration_ridge_min": max(0.0, math.expm1(exponent))})
        folds.append({"held_out_bearing": held_out, "train_bearings": train_ids,
                      "n_predictions": len(test), "metrics": {key: metrics(predictions, key + "_min")
                      for key in ("age_baseline", "vibration_ridge")}, "predictions": predictions})
    return {"source_url": DATASET, "target": "minutes to the XJTU-SY run-to-failure protocol endpoint",
            "split": "leave-one-bearing-out within 35 Hz / 12 kN", "n_predictions": sum(f["n_predictions"] for f in folds),
            "n_bearings": len(folds), "macro_mean_metrics": {key: {metric: mean(f["metrics"][key][metric] for f in folds)
            for metric in ("mae_min", "rmse_min")} for key in ("age_baseline", "vibration_ridge")}, "folds": folds}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--raw-root", type=Path)
    source.add_argument("--features", type=Path)
    parser.add_argument("--write-features", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.write_features and not args.raw_root:
        parser.error("--write-features requires --raw-root")
    data = extract_features(args.raw_root) if args.raw_root else json.loads(args.features.read_text(encoding="utf-8"))
    results = evaluate(data)
    if args.write_features:
        args.write_features.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    args.out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results["macro_mean_metrics"], indent=2))


if __name__ == "__main__":
    main()
