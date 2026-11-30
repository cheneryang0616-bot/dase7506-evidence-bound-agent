"""Read the v4 sample windows from locally acquired original XJTU .npy scans."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

WINDOWS = 8
WINDOW_WIDTH = 2
ROW_STRIDE = 8
WINDOW_POSITIONS = {"quarter": 0.25, "middle": 0.5, "three-quarter": 0.75}


def sample(source: Path, out: Path, stage: int, position: float) -> dict:
    import numpy as np

    array = np.load(source, mmap_mode="r", allow_pickle=False)
    if array.ndim != 2 or array.dtype.kind != "f" or array.shape[1] < WINDOWS * WINDOW_WIDTH:
        raise ValueError(f"Unexpected topography array layout: {source}")
    edges = np.linspace(0, array.shape[1], WINDOWS + 1, dtype=int)
    columns = edges[:-1] + np.floor((np.diff(edges) - WINDOW_WIDTH) * position).astype(int)
    blocks = [array[::ROW_STRIDE, col:col + WINDOW_WIDTH].astype(np.float32) for col in columns]
    values = np.concatenate(blocks, axis=1)
    if not np.isfinite(values).all():
        raise ValueError(f"Non-finite sampled height in {source}")
    depth = np.maximum(-values, 0)
    np.save(out / f"3D_{stage:02d}_sample.npy", values, allow_pickle=False)
    return {"stage": stage, "shape": list(array.shape), "full_file_bytes": source.stat().st_size,
            "sample_shape": list(values.shape), "column_starts_zero_based": columns.tolist(),
            "columns_per_window": WINDOW_WIDTH, "row_stride": ROW_STRIDE, "window_fraction": position,
            "p99": float(np.quantile(depth, 0.99, method="linear"))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, required=True, help="provider's WornTopography directory")
    parser.add_argument("--out", type=Path, required=True, help="new directory for the three locally generated sample sets")
    args = parser.parse_args()
    stages = {stage: args.raw_dir / f"3D_{stage:02d}.npy" for stage in range(2, 31)}
    missing = [str(path) for path in stages.values() if not path.is_file()]
    if missing:
        parser.error(f"{len(missing)} original scans missing. First missing input is {missing[0]}")
    args.out.mkdir(parents=True, exist_ok=False)
    for group, position in WINDOW_POSITIONS.items():
        folder = args.out / group
        folder.mkdir()
        rows = [sample(source, folder, stage, position) for stage, source in stages.items()]
        (folder / "A_remote_sample.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
