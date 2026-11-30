#!/usr/bin/env python3
"""Summarise the ablation runs used in the report."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"


def get(name: str, split: str):
    d = json.loads((R / f"{name}.json").read_text())
    s = d["summary"]
    return s["evidence_complete"]["k"], s["n"], s["violations"]


rows = [
    ("C, k=1", *get("plan_verify_v3_k1", "v3")),
    ("C, k=3", *get("plan_verify_v3_k3", "v3")),
    ("C, k=5 (default)", *get("plan_verify_v3_test", "v3")),
    ("C, k=10", *get("plan_verify_v3_k10", "v3")),
    ("C, distractors", *get("plan_verify_v3_distractors", "v3")),
    ("D, verified", *get("plan_verify_synthesis_v3_test", "v3")),
    ("D, no checker", *get("plan_verify_synthesis_v3_nocheck", "v3")),
]
lines = ["# Ablations (v3 held-out)\n", "| Condition | Complete | n | Violations |", "|---|---|---|---|"]
for name, k, n, v in rows:
    lines.append(f"| {name} | {k} | {n} | {v} |")
lines += ["\n## Stress subset\n", "| Condition | Complete | n | Violations |", "|---|---|---|---|"]
for name, key in [("C, default", "plan_verify_stress"), ("C, distractors", "plan_verify_stress_distractors"),
                  ("D, verified", "plan_verify_synthesis_stress"), ("D, no checker", "plan_verify_synthesis_stress_nocheck")]:
    k, n, v = get(key, "stress")
    lines.append(f"| {name} | {k} | {n} | {v} |")
out = R / "ablations.md"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
