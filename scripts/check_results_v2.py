#!/usr/bin/env python3
"""Fail if the reproduced v2 counts differ from the reported ones."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
summary = json.loads((ROOT / "results" / "summary_v2.json").read_text(encoding="utf-8"))
expected = json.loads((ROOT / "expected_results_v2.json").read_text(encoding="utf-8"))
problems = []
for strategy in ("rule", "direct", "plan_verify", "plan_verify_plus", "plan_verify_synthesis"):
    for key in ("evidence_complete", "routing", "violations", "refusal_correct"):
        if summary[strategy][key] != expected[strategy][key]:
            problems.append(f"{strategy}.{key}: got {summary[strategy][key]}, expected {expected[strategy][key]}")
if problems:
    print("MISMATCH")
    for p in problems:
        print(" -", p)
    raise SystemExit(1)
print("OK: reproduced v2 counts match expected_results_v2.json")
