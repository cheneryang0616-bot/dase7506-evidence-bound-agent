#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
s = json.loads((ROOT / "results" / "summary_v3.json").read_text())
e = json.loads((ROOT / "expected_results_v3.json").read_text())
bad = [f"{k}.{m}: {s[k][m]} != {e[k][m]}"
       for k in ("rule","direct","plan_verify","plan_verify_plus","plan_verify_synthesis")
       for m in ("evidence_complete","routing","violations","refusal_correct") if s[k][m] != e[k][m]]
if bad:
    print("MISMATCH"); print("\n".join(bad)); raise SystemExit(1)
print("OK: reproduced v3 counts match expected_results_v3.json")
