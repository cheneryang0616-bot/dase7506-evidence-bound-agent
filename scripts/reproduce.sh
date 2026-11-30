#!/usr/bin/env bash
# Offline reproduction of the v2 benchmark: no API key, no network, no pip install.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m src.run --strategy rule --split v2_test --out runs/rule_v2_test.json
python3 -m src.run --strategy direct --split v2_test --out runs/direct_v2_test.json
python3 -m src.run --strategy plan_verify --split v2_test --out runs/plan_verify_v2_test.json
# C+ reuses C's exact plans; only the evidence check is added.
python3 -m src.run --strategy plan_verify_plus --split v2_test --plans runs/plan_verify_v2_test.json --out runs/plan_verify_plus_v2_test.json
python3 -m src.run --strategy plan_verify_synthesis --split v2_test --plans runs/plan_verify_v2_test.json --out runs/plan_verify_synthesis_v2_test.json

for s in rule direct plan_verify plan_verify_plus plan_verify_synthesis; do
  python3 -m src.score --run "runs/${s}_v2_test.json" --split v2_test
done
python3 scripts/compare_v2.py
python3 scripts/check_results_v2.py
