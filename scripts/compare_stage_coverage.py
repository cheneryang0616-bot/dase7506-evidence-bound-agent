"""Compare five and 29 available metric rows with the same v4 agent and values."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

from src.agents import rule
from src.answer import build
from src.run import load_questions
from src.score import score_record
from src.tools import depth

ROOT = Path(__file__).resolve().parents[1]
FIVE_STAGES = (2, 8, 15, 22, 30)
QUERIES = {
    "p99": ("sample_p99_um", "um", "What is the sampled p99 depth at stage {stage}?"),
    "p99_9": ("sample_p99_9_um", "um", "What is the sampled p99.9 depth at stage {stage}?"),
    "max": ("sample_max_um", "um", "What is the sampled maximum depth at stage {stage}?"),
    "worn_frac": ("sample_worn_frac", "fraction", "What is the worn fraction in the sample at stage {stage}?"),
}


def score(question: dict) -> dict:
    plan = rule.plan(question["question"])
    answer = build(question["question"], plan)
    return score_record({**answer, "id": question["id"], "type": question["type"], "plan": plan["plan"]}, question)


def labels(table: dict) -> list[dict]:
    cases = []
    for sample in table["rows"]:
        stage = sample["stage"]
        for metric, (column, unit, template) in QUERIES.items():
            source = f"topography_v4:stage{stage}:{metric}"
            cases.append({"id": f"stage{stage}:{metric}", "question": template.format(stage=stage),
                          "type": metric, "expected_behavior": "answer", "allowed_tools": ["query_depth"],
                          "required_sources": [source], "expected_structured": [{"fields": {
                              "stage": stage, "metric": metric, "source_id": source,
                              "value": sample[column], "unit": unit,
                          }}]})
    return cases


def compare() -> dict:
    table = json.loads((ROOT / "data/derived/topography_v4.json").read_text(encoding="utf-8"))
    questions = labels(table)
    controls = [q for q in load_questions("v4_pilot") if q["id"] in {"v4_u01", "v4_u02", "v4_u03", "v4_n01"}]
    with patch.dict(os.environ, {"EVIDENCE_DATA_PROFILE": "v4"}):
        method, all_stages = depth._sampled()
        five_stages = {stage: all_stages[stage] for stage in FIVE_STAGES}
        report = {}
        for arm, stages in (("five_stages", five_stages), ("all_stages", all_stages)):
            with patch.object(depth, "_sampled", return_value=(method, stages)):
                results = [score(question) for question in questions]
                boundary_results = [score(question) for question in controls]
            report[arm] = {
                "available_stages": sorted(stages),
                "complete": sum(item["evidence_complete"] for item in results),
                "by_metric": {metric: sum(item["evidence_complete"] for item in results if item["type"] == metric)
                              for metric in QUERIES},
                "refusals": sum(not item["behavior_ok"] for item in results),
                "boundary_cases": {item["id"]: item["evidence_complete"] for item in boundary_results},
                "miss_ids": [item["id"] for item in results if not item["evidence_complete"]],
            }
    return {"task": "source-defined metric lookups using the v4 rule router", "n_questions": len(questions), "arms": report}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write the per-arm summary as JSON")
    args = parser.parse_args()
    text = json.dumps(compare(), indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
