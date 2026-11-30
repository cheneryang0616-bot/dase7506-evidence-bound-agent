"""Rebuild the 29-stage summary from three local, provider-derived sample sets.

Requires NumPy. Each input directory contains A_remote_sample.json and its
3D_<stage>_sample.npy files. This script never writes a copy of an input array.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for window in ("quarter", "middle", "three-quarter"):
        parser.add_argument(f"--{window}", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "data/derived/topography_v4.json")
    args = parser.parse_args()
    import numpy as np

    stages = set(range(2, 31))
    inputs = ((0.25, args.quarter), (0.5, args.middle), (0.75, args.three_quarter))
    manifests = []
    for _, folder in inputs:
        raw = json.loads((folder / "A_remote_sample.json").read_text(encoding="utf-8"))
        by_stage = {row["stage"]: row for row in raw}
        if len(raw) != len(stages) or by_stage.keys() != stages:
            raise ValueError(f"Expected exactly stages 2 through 30 in {folder}")
        manifests.append(by_stage)

    rows = []
    for stage in sorted(stages):
        depths, windows, source_shapes = [], [], set()
        for (fraction, folder), manifest in zip(inputs, manifests):
            row = manifest[stage]
            columns = row["column_starts_zero_based"]
            columns_per_window = row["columns_per_window"]
            source_shape = tuple(row["shape"])
            sample_path = folder / f"3D_{stage:02d}_sample.npy"
            values = np.load(sample_path, allow_pickle=False)
            if (row.get("window_fraction", 0.5) != fraction or row["row_stride"] != 8
                or columns_per_window != 2 or len(columns) != 8
                or not all(0 <= col <= source_shape[1] - 2 for col in columns)
                or values.shape != (math.ceil(source_shape[0] / 8), 16)
                or list(values.shape) != row["sample_shape"] or not np.isfinite(values).all()):
                raise ValueError(f"Invalid sample geometry for {sample_path}")
            depth = np.maximum(-values, 0)
            p99 = float(np.quantile(depth, 0.99, method="linear"))
            if not math.isclose(p99, row["p99"], abs_tol=1e-9, rel_tol=0):
                raise ValueError(f"Sample statistic disagrees with manifest for {sample_path}")
            source_shapes.add(source_shape)
            depths.append(depth)
            windows.append({"fraction": fraction, "column_starts_zero_based": columns,
                            "sample_sha256": hashlib.sha256(sample_path.read_bytes()).hexdigest(),
                            "p99_um": round(p99, 6)})
        if len(source_shapes) != 1:
            raise ValueError(f"Source dimensions disagree for stage {stage}")
        used_columns = [col + offset for window in windows for col in window["column_starts_zero_based"]
                        for offset in (0, 1)]
        if len(set(used_columns)) != 48:
            raise ValueError(f"Sample windows overlap for stage {stage}")
        depths_combined = np.concatenate(depths, axis=1)
        p99, p999 = np.quantile(depths_combined, [0.99, 0.999], method="linear")
        window_p99s = [window["p99_um"] for window in windows]
        rows.append({
            "stage": stage, "source_file": f"WornTopography/3D_{stage:02d}.npy",
            "source_shape": list(source_shapes.pop()), "sample_count": int(depths_combined.size),
            "windows": windows, "sample_p99_um": round(float(p99), 6),
            "sample_p99_9_um": round(float(p999), 6),
            "sample_max_um": round(float(depths_combined.max()), 6),
            "sample_worn_frac": round(float(np.mean(depths_combined > 1)), 8),
            "window_p99_range_um": round(max(window_p99s) - min(window_p99s), 6),
        })
    result = {
        "method_id": "xjtu-sampled-48col-v1", "source_doi": "10.13140/RG.2.2.25027.05924",
        "row_stride": 8, "column_count": 48, "input_unit": "um",
        "depth_transform": "maximum(-height, 0)", "quantile_method": "linear", "rows": rows,
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(rows)} stage summaries to {args.out}")


if __name__ == "__main__":
    main()
