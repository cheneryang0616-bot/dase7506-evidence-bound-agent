#!/usr/bin/env bash
# Offline reproduction of the v3 held-out benchmark.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m src.run --strategy rule --split v3_test --out runs/rule_v3_test.json
python3 -m src.run --strategy direct --split v3_test --out runs/direct_v3_test.json
python3 -m src.run --strategy plan_verify --split v3_test --out runs/plan_verify_v3_test.json
python3 -m src.run --strategy plan_verify_plus --split v3_test --plans runs/plan_verify_v3_test.json --out runs/plan_verify_plus_v3_test.json
python3 -m src.run --strategy plan_verify_synthesis --split v3_test --plans runs/plan_verify_v3_test.json --out runs/plan_verify_synthesis_v3_test.json
for s in rule direct plan_verify plan_verify_plus plan_verify_synthesis; do python3 -m src.score --run "runs/${s}_v3_test.json" --split v3_test; done
python3 scripts/compare_v3.py
python3 scripts/check_v3.py
