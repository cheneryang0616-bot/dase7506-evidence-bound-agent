#!/usr/bin/env bash
# Regenerate v4 results without API credentials or writes to frozen runs.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -gt 1 ]]; then
  echo "Usage: $0 [output-directory]" >&2
  exit 2
fi
v4_out="${1:-$(mktemp -d)}"
mkdir -p "$v4_out"
export STRICT_LLM_REPLAY=1
python3 -m src.run --strategy rule --split v4_pilot --out "$v4_out/rule.json"
for mode in disabled enabled; do
  MODEL_CONFIG="configs/model.flash.$mode.json" python3 -m src.run --strategy plan_verify --split v4_pilot --out "$v4_out/$mode.json"
done
for arm in rule disabled enabled; do
  python3 -m src.score --run "$v4_out/$arm.json" --split v4_pilot --out "$v4_out/$arm.score.json"
done
python3 -m scripts.compare_stage_coverage --out "$v4_out/stage_coverage.json"
python3 -m scripts.probe_claim_checker --out "$v4_out/claim_checker_probe.json"
python3 -m src.run --strategy rule --split maintenance_public --out "$v4_out/maintenance.rule.json"
python3 -m src.score --split maintenance_public --run "$v4_out/maintenance.rule.json" \
  --maintenance-labels data/annotations/maintenance-ai-simulated.json \
  --out "$v4_out/maintenance.rule.score.json"
python3 - "$v4_out" <<'PY'
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
expected = {"rule": (14, 0), "disabled": (12, 0), "enabled": (14, 0)}
for arm, expected_counts in expected.items():
    result = json.loads((out / f"{arm}.score.json").read_text())
    summary = result["summary"]
    counts = (summary["evidence_complete"]["k"], summary["violations"])
    if summary["n"] != 14 or counts != expected_counts:
        raise SystemExit(f"{arm}: expected 14 items with {expected_counts}, got {summary['n']} items and {counts}")
    if arm != "rule":
        run = json.loads((out / f"{arm}.json").read_text())
        requests = [req for row in run["records"] for req in row["llm_requests"]]
        if len(requests) != 14 or any(req["status"] != "cache_hit" for req in requests):
            raise SystemExit(f"{arm}: strict replay did not use all 14 cached model outputs")

for name in ("stage_coverage.json", "claim_checker_probe.json"):
    actual = json.loads((out / name).read_text())
    frozen = json.loads((Path("results/v4") / name).read_text())
    if actual != frozen:
        raise SystemExit(f"{name}: reproduced result differs from the submitted snapshot")

maintenance = json.loads((out / "maintenance.rule.score.json").read_text())
frozen_maintenance = json.loads(Path("results/v4/maintenance_ai_simulated/rule.score.json").read_text())
def without_latency(rows):
    return [{key: value for key, value in row.items() if key != "latency_s"} for row in rows]

if without_latency(maintenance["rows"]) != without_latency(frozen_maintenance["rows"]):
    raise SystemExit("maintenance per-question results differ from the submitted snapshot")
for field in ("n", "reference_labels", "passes_automatic_checks", "violation_types"):
    if maintenance["summary"][field] != frozen_maintenance["summary"][field]:
        raise SystemExit(f"maintenance {field} differs from the submitted snapshot")
print(f"v4 pilot, coverage, checker probe, and simulated-label smoke test reproduced in {out}")
PY
