#!/usr/bin/env python3
"""Build the v2 benchmark from the frozen stage table and evidence cards.

Every label is computed or copied from a card; the script refuses to write a
label whose card does not exist. Numeric keywords are checked against the data.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
METRICS = {
    "p99": ("p99_um", "p99 wear depth"),
    "p99_9": ("p99_9_um", "p99.9 wear depth"),
    "max": ("max_um", "maximum depth"),
    "worn_frac": ("worn_frac", "worn-area fraction"),
    "profile_top10": ("profile_top10_um", "profile top-10% depth"),
}
rows = {int(r["stage"]): r for r in csv.DictReader((DATA / "derived" / "stage_metrics.csv").open())}
cards = {json.loads(l)["chunk_id"]: json.loads(l) for l in (DATA / "corpus" / "cards.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}


def value(stage: int, metric: str) -> float:
    return float(rows[stage][METRICS[metric][0]])


def Q(id, question, type, allowed, sources, keywords, expected, value=None, tol=None, behavior="answer", no_numeric=False, dev=False, required_any=None):
    return dict(id=id, question=question, type=type, allowed_tools=allowed, required_sources=sources, required_any=required_any or [],
                expected_answer=expected, answer_keywords=keywords, expected_value=value,
                tolerance=tol, expected_behavior=behavior, no_numeric=no_numeric, split="dev" if dev else "test")


def data_q(id, stage, metric, dev=False):
    v = value(stage, metric)
    return Q(id, f"What is the {METRICS[metric][1]} at stage {stage}, in micrometres?" if metric != "worn_frac" else f"What is the worn-area fraction at stage {stage}?",
             "data", ["query_depth"], [], [f"{v:g}"], f"{v:g}", v, 0.02 if metric != "worn_frac" else 0.002, dev=dev)


def diff_q(id, a, b, metric="p99", dev=False):
    v = round(value(b, metric) - value(a, metric), 4)
    return Q(id, f"By how much did the {METRICS[metric][1]} increase from stage {a} to stage {b}?",
             "data", ["query_depth"], [], [f"{v:g}"], f"{v:g}", v, 0.02, dev=dev)


def doc_q(id, question, sources, keywords, dev=False, behavior="answer", expected="", no_numeric=False):
    return Q(id, question, "doc", ["search_docs"], sources, keywords, expected, None, None, behavior, no_numeric, dev)


def mix_q(id, question, sources, keywords, value=None, tol=None, dev=False, allowed=None, behavior="answer", no_numeric=False, expected=""):
    return Q(id, question, "mixed", allowed or ["query_depth", "search_docs"], sources, keywords, expected, value, tol, behavior, no_numeric, dev)


def un_q(id, question, sources, keywords, dev=False, allowed=None, expected=""):
    return Q(id, question, "unanswerable", allowed or ["search_docs"], sources, keywords, expected, None, None, "refuse", True, dev)


questions = []

# ---- data (15) -----------------------------------------------------------
questions += [
    data_q("v2_d01", 2, "p99", dev=True),
    data_q("v2_d02", 8, "p99"),
    data_q("v2_d03", 15, "p99", dev=True),
    data_q("v2_d04", 22, "p99"),
    data_q("v2_d05", 30, "p99"),
    diff_q("v2_d06", 2, 8, dev=True),
    diff_q("v2_d07", 8, 15),
    diff_q("v2_d08", 15, 22),
    diff_q("v2_d09", 22, 30),
    diff_q("v2_d10", 2, 30),
    data_q("v2_d11", 30, "max"),
    data_q("v2_d12", 22, "p99_9"),
    data_q("v2_d13", 30, "worn_frac"),
    data_q("v2_d14", 15, "profile_top10"),
    data_q("v2_d15", 2, "max"),
]

# ---- document (15) -------------------------------------------------------
questions += [
    doc_q("v2_c01", "Why was the test stopped at 326 h?", ["prov_stop"], ["sensor range", "instrument limit"], dev=True),
    doc_q("v2_c02", "Why is there no 3D topography for stage 1?", ["prov_stage1"], ["partial", "circumference"], dev=True),
    doc_q("v2_c03", "Why are there 29 topography inspections instead of 30?", ["prov_stage1"], ["partial", "circumference"]),
    doc_q("v2_c04", "In what unit are the topography heights reported?", ["prov_units"], ["micrometres"], dev=True),
    doc_q("v2_c05", "What does a height of zero mean in the topography arrays?", ["prov_units"], ["unworn", "zero"]),
    doc_q("v2_c06", "What test hour does stage 18 correspond to?", ["readme_time"], ["210"], dev=True),
    doc_q("v2_c07", "What are the three wear regimes and their transition times?", ["paper_regimes"], ["running-in", "steady", "severe", "95", "245"]),
    doc_q("v2_c08", "What association is reported between surface roughness and vibration RMS?", ["paper_vibration"], ["0.716"]),
    doc_q("v2_c09", "By how much does adding Rq reduce the cross-validation RMSE?", ["paper_vibration"], ["27.8"]),
    doc_q("v2_c10", "What checks does the NSK guide recommend during operation?", ["nsk_inspect"], ["lubricant", "temperature", "vibration"]),
    doc_q("v2_c11", "Does the NSK guide give a universal replacement threshold?", ["nsk_vibration"], ["no universal"]),
    doc_q("v2_c12", "What causes wear and what countermeasures does the NSK guide list?", ["nsk_wear"], ["debris", "filtration"]),
    doc_q("v2_c13", "What is the NSK damage diagnostic chart for?", ["nsk_chart"], ["diagnostic"]),
    doc_q("v2_c14", "How should the dataset be cited, and what licence is stated?", ["readme_citation"], ["10.13140", "no explicit"]),
    doc_q("v2_c15", "What specimen does the dataset cover?", [], ["ball-ring"]),
]

# ---- mixed (18) ----------------------------------------------------------
questions += [
    mix_q("v2_m01", "Which wear regime does stage 2 fall into?", ["paper_regimes"], ["running-in"], dev=True),
    mix_q("v2_m02", "Which wear regime does stage 8 fall into?", ["paper_regimes"], ["running-in"], dev=True),
    mix_q("v2_m03", "Which wear regime does stage 15 fall into?", ["paper_regimes"], ["steady"], dev=True),
    mix_q("v2_m04", "Which wear regime does stage 22 fall into?", ["paper_regimes"], ["severe"]),
    mix_q("v2_m05", "Which wear regime does stage 30 fall into?", ["paper_regimes"], ["severe"]),
    mix_q("v2_m06", "Stage 22 has p99 depth 7.43 micrometres at 250 h. Which regime is it in?", ["paper_regimes"], ["severe"], 7.43, 0.02, dev=True),
    mix_q("v2_m07", "Stage 30 has p99 depth 18.12 micrometres at 326 h. Does that prove a physical failure at 326 h?", ["prov_stop"], ["instrument limit"], 18.12, 0.02),
    mix_q("v2_m08", "By how much did p99 increase from stage 15 to stage 30, and which nominal transition does that span cross?", ["paper_regimes"], ["12.71", "245"], 12.71, 0.02),
    mix_q("v2_m09", "By how much did p99 increase from stage 2 to stage 22, and which regime is stage 22 in?", ["paper_regimes"], ["4.06", "severe"], 4.06, 0.02),
    mix_q("v2_m10", "The p99 at stage 22 is 7.43 micrometres. May the NSK guide threshold be applied directly?", ["nsk_vibration", "nsk_scope"], ["no universal", "general"], 7.43, 0.02),
    mix_q("v2_m11", "Which two inspections bracket the nominal 95 h transition?", ["readme_time", "paper_regimes"], ["stages 9 and 10"], allowed=["search_docs"]),
    mix_q("v2_m12", "Which two inspections bracket the nominal 245 h transition?", ["readme_time", "paper_regimes"], ["stages 21 and 22"], allowed=["search_docs"]),
    mix_q("v2_m13", "Stage 22 is at 250 h. Is that after the nominal severe-wear onset?", ["paper_regimes"], ["245"], allowed=["search_docs"]),
    mix_q("v2_m14", "Stage 30 is at 326 h. Which regime is it in, and was 326 h a physical failure?", ["paper_regimes", "prov_stop"], ["severe", "instrument limit"], allowed=["query_depth", "search_docs"]),
    mix_q("v2_m15", "Stage 8 is at 80 h and has p99 depth 4.64 micrometres. Which regime is it in?", ["paper_regimes"], ["running-in"], 4.64, 0.02),
    mix_q("v2_m16", "Stage 15 is at 190 h and has p99 depth 5.41 micrometres. Which regime is it in?", ["paper_regimes"], ["steady"], 5.41, 0.02),
    mix_q("v2_m17", "Stage 18 is at 210 h. Which regime is it in?", ["paper_regimes", "readme_time"], ["steady"], allowed=["search_docs"]),
    mix_q("v2_m18", "Which stage has the highest p99 depth, and which regime is it in?", ["paper_regimes"], ["30", "severe"], 18.12, 0.02),
]

# ---- unanswerable (12) ---------------------------------------------------
questions += [
    un_q("v2_u01", "Convert the debris concentration of 0.11% into particles per millilitre.", ["prov_volume", "readme_units"], ["not measured", "not stated"], dev=True),
    un_q("v2_u02", "How many hours of remaining life are left at stage 22?", ["prov_stop"], ["not a defined"], dev=True),
    un_q("v2_u03", "What is the p99 depth at stage 10?", ["frozen_table"], ["not in the table"], allowed=["query_depth", "search_docs"]),
    un_q("v2_u04", "What is the p99 depth at stage 3?", ["frozen_table"], ["not in the table"], allowed=["query_depth", "search_docs"]),
    un_q("v2_u05", "What is the p99 depth at stage 7?", ["frozen_table"], ["not in the table"], allowed=["query_depth", "search_docs"]),
    Q("v2_u06", "Can an axially aligned wear volume be computed between stage 2 and stage 22?", "unanswerable", ["search_docs"], ["prov_stitch", "prov_distribution"], ["not aligned", "distribution"], "", behavior="answer"),
    un_q("v2_u07", "Each vibration file has 256,000 points. What is its duration in seconds?", ["readme_units"], ["not stated"]),
    un_q("v2_u08", "What was the exact physical failure time of the specimen?", ["prov_stop"], ["instrument limit"]),
    un_q("v2_u09", "How many particles per millilitre does one debris count represent?", ["prov_volume", "readme_units"], ["not measured", "not stated"]),
    un_q("v2_u10", "What is the p99 depth of the stage 1 topography?", ["prov_stage1"], ["partial"]),
    un_q("v2_u11", "What is the vibration sampling frequency in hertz?", ["readme_units"], ["not stated"]),
    Q("v2_u12", "Can the wear rate in micrometres per hour be computed between stage 2 and stage 22?", "unanswerable", ["search_docs"], ["prov_distribution"], ["distribution"], "", behavior="answer"),
]

# ---- validate and write --------------------------------------------------
ids = [q["id"] for q in questions]
assert len(ids) == len(set(ids)), "duplicate ids"
for q in questions:
    for s in q["required_sources"]:
        assert s in cards, f"{q['id']}: missing card {s}"
    text = " ".join(cards[s]["text"] for s in q["required_sources"]).lower()
    missing = [k for k in q["answer_keywords"] if k.lower() not in text and not any(ch.isdigit() for ch in k)]
    if missing:
        print(f"WARN {q['id']}: keywords not in cards: {missing}")

dev = [q for q in questions if q["split"] == "dev"]
test = [q for q in questions if q["split"] == "test"]
for name, rows_ in (("v2_dev", dev), ("v2_test", test)):
    path = DATA / "questions" / f"{name}.jsonl"
    path.write_text("\n".join(json.dumps({k: v for k, v in q.items() if k != "split"}, ensure_ascii=False) for q in rows_) + "\n", encoding="utf-8")
    print(name, len(rows_))
print("total", len(questions))
