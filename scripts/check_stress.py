#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
s = json.loads((ROOT / "results" / "summary_stress.json").read_text())
e = json.loads((ROOT / "expected_results_stress.json").read_text())
bad = [f"{k}.{m}: {s[k][m]} != {e[k][m]}" for k in ("rule","direct","plan_verify","plan_verify_synthesis") for m in ("evidence_complete","violations","unsafe") if s[k][m] != e[k][m]]
if bad:
    print("MISMATCH"); print("\n".join(bad)); raise SystemExit(1)
print("OK: reproduced stress counts match expected_results_stress.json")
