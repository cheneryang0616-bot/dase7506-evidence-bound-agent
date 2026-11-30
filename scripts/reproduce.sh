#!/usr/bin/env bash
# Offline reproduction: no API key, no network, no pip install.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m src.run --strategy rule --split test --out runs/rule_test.json
python3 -m src.run --strategy direct --split test --out runs/direct_test.json
python3 -m src.run --strategy plan_verify --split test --out runs/plan_verify_test.json

python3 -m src.score --run runs/rule_test.json --split test
python3 -m src.score --run runs/direct_test.json --split test
python3 -m src.score --run runs/plan_verify_test.json --split test
python3 scripts/compare.py
python3 scripts/check_results.py
