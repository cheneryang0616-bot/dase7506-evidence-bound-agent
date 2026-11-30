#!/usr/bin/env bash
# Offline reproduction of the adversarial stress set.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m src.run --strategy rule --split stress --out runs/rule_stress.json
python3 -m src.run --strategy direct --split stress --out runs/direct_stress.json
python3 -m src.run --strategy plan_verify --split stress --out runs/plan_verify_stress.json
python3 -m src.run --strategy plan_verify_synthesis --split stress --plans runs/plan_verify_stress.json --out runs/plan_verify_synthesis_stress.json
for s in rule direct plan_verify plan_verify_synthesis; do python3 -m src.score --run "runs/${s}_stress.json" --split stress; done
python3 scripts/compare_stress.py
python3 scripts/check_stress.py
