#!/usr/bin/env python3
"""Deterministic failure categories for the v3 held-out run."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for strategy in ("plan_verify", "plan_verify_synthesis"):
    rows = json.loads((ROOT / "results" / f"{strategy}_v3_test.json").read_text())["rows"]
    bad = [r for r in rows if not r["evidence_complete"]]
    cats = {"behaviour": [], "value": [], "source": [], "keyword": []}
    for r in bad:
        if not r["behavior_ok"]:
            cats["behaviour"].append(r["id"])
        if not r["value_ok"]:
            cats["value"].append(r["id"])
        if not r["sources_ok"]:
            cats["source"].append(r["id"])
        if not r["keywords_ok"]:
            cats["keyword"].append(r["id"])
    print(f"\n{strategy}: {len(bad)} failures")
    for k, v in cats.items():
        print(f"  {k:<10} {len(v):>2}  {', '.join(v) if v else '-'}")
