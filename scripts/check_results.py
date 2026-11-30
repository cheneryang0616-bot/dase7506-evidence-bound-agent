#!/usr/bin/env python3
"""Fail if the reproduced main counts differ from the reported ones."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
summary = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
expected = json.loads((ROOT / "expected_results.json").read_text(encoding="utf-8"))

problems = []
for strategy in ("rule", "direct", "plan_verify"):
    for key in ("evidence_complete", "routing", "violations", "refusal_correct"):
        got = summary[strategy][key]
        want = expected[strategy][key]
        if got != want:
            problems.append(f"{strategy}.{key}: got {got}, expected {want}")

if problems:
    print("MISMATCH")
    for p in problems:
        print(" -", p)
    raise SystemExit(1)
print("OK: reproduced counts match expected_results.json")
