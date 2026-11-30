#!/usr/bin/env python3
"""Smoke test: tools answer the six pilot questions' evidence needs."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tools import query_depth, search_docs, ToolError

checks = []
a = query_depth(8, "p99")
b = query_depth(30, "p99")
checks.append(("depth p99 values", (a["value"], b["value"]) == (4.64, 18.12)))
checks.append(("depth difference", round(b["value"] - a["value"], 2) == 13.48))
try:
    query_depth(7, "p99")
    checks.append(("invalid stage rejected", False))
except ToolError:
    checks.append(("invalid stage rejected", True))
try:
    query_depth(8, "rms")
    checks.append(("invalid metric rejected", False))
except ToolError:
    checks.append(("invalid metric rejected", True))

cases = {
    "why did the test stop at 326 h because vibration exceeded the sensor range": "prov_stop",
    "stage 22 severe wear regime boundary 245 h": "paper_regimes",
    "pointwise subtraction between stages axial alignment": "prov_stitch",
    "debris concentration 0.11 percent particles per millilitre sampling volume": "prov_volume",
    "NSK replacement threshold general rolling bearing": "nsk_vibration",
    "unworn region set to zero depth micrometres": "prov_units",
}
for q, expected in cases.items():
    hits = search_docs(q, k=3)
    ids = [h["chunk_id"] for h in hits]
    checks.append((f"docs top3 contains {expected}", expected in ids))
    print(f"\nQ: {q}\n  -> {ids}")

print("\n--- tool returns ---")
print(a)
print(b)
print("\n--- checks ---")
for name, ok in checks:
    print(("PASS" if ok else "FAIL"), name)
sys.exit(0 if all(ok for _, ok in checks) else 1)
