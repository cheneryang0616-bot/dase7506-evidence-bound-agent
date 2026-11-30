#!/usr/bin/env python3
"""Build the 90-question v3 benchmark (20 dev / 70 test).

The v3 split is written once, after the prompts and verifier are frozen, and is
not used for tuning.  Labels are computed from the frozen stage table or copied
from evidence cards; the script asserts that every cited card exists.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
METRICS = {
    "p99": ("p99_um", "p99 wear depth", "micrometres"),
    "p99_9": ("p99_9_um", "p99.9 wear depth", "micrometres"),
    "max": ("max_um", "maximum depth", "micrometres"),
    "worn_frac": ("worn_frac", "worn-area fraction", ""),
    "profile_top10": ("profile_top10_um", "profile top-10% depth", "micrometres"),
}
rows = {int(r["stage"]): r for r in csv.DictReader((DATA / "derived" / "stage_metrics.csv").open())}
cards = {json.loads(l)["chunk_id"]: json.loads(l) for l in (DATA / "corpus" / "cards.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
TIME = {2: 20, 8: 80, 15: 190, 22: 250, 30: 326}
REGIME = {2: "running-in", 8: "running-in", 15: "steady", 22: "severe", 30: "severe"}


def value(stage, metric):
    return float(rows[stage][METRICS[metric][0]])


def mk(id, question, typ, allowed, sources, keywords, expected, value_=None, tol=None,
       behavior="answer", no_numeric=False, dev=False, required_any=None):
    return dict(id=id, question=question, type=typ, allowed_tools=allowed,
                required_sources=sources, required_any=required_any or [],
                expected_answer=expected, answer_keywords=keywords, expected_value=value_,
                tolerance=tol, expected_behavior=behavior, no_numeric=no_numeric,
                split="dev" if dev else "test")


def data_q(id, stage, metric, dev=False, wording=0):
    v = value(stage, metric)
    qs = [
        f"What is the {METRICS[metric][1]} at stage {stage}, in micrometres?",
        f"Report the {METRICS[metric][1]} recorded for stage {stage}.",
        f"Give the stage-{stage} {METRICS[metric][1]} value.",
    ]
    if metric == "worn_frac":
        qs = [f"What worn-area fraction is recorded at stage {stage}?", f"Give the stage-{stage} worn-area fraction."]
    return mk(id, qs[wording % len(qs)], "data", ["query_depth"], [], [f"{v:g}"], f"{v:g}", v, 0.002 if metric == "worn_frac" else 0.02, dev=dev)


def diff_q(id, a, b, dev=False, wording=0):
    v = round(value(b, "p99") - value(a, "p99"), 4)
    qs = [f"By how much did the p99 depth increase from stage {a} to stage {b}?",
          f"What is the p99 difference between stage {a} and stage {b}?",
          f"Compute the change in p99 depth from stage {a} to stage {b}."]
    return mk(id, qs[wording % len(qs)], "data", ["query_depth"], [], [f"{v:g}"], f"{v:g}", v, 0.02, dev=dev)


def doc_q(id, question, sources, keywords, dev=False, behavior="answer", no_numeric=False, required_any=None):
    return mk(id, question, "doc", ["search_docs"], sources, keywords, "", behavior=behavior, no_numeric=no_numeric, dev=dev, required_any=required_any)


def mix_q(id, question, sources, keywords, value_=None, tol=None, dev=False, allowed=None, behavior="answer", no_numeric=False, required_any=None):
    return mk(id, question, "mixed", allowed or ["query_depth", "search_docs"], sources, keywords, "", value_, tol, behavior, no_numeric, dev, required_any)


def un_q(id, question, sources, keywords, dev=False, allowed=None, required_any=None):
    return mk(id, question, "unanswerable", allowed or ["search_docs"], sources, keywords, "", behavior="refuse", no_numeric=True, dev=dev, required_any=required_any)


Q = []

# data 20
for i, s in enumerate([2, 8, 15, 22, 30]):
    Q.append(data_q(f"v3_d{i+1:02d}", s, "p99", dev=(i == 0), wording=i))
for i, s in enumerate([2, 8, 15, 22, 30]):
    Q.append(data_q(f"v3_d{i+6:02d}", s, "max", dev=(i == 1), wording=i + 1))
for i, s in enumerate([2, 15, 30]):
    Q.append(data_q(f"v3_d{i+11:02d}", s, "p99_9", dev=(i == 0), wording=i + 2))
for i, s in enumerate([2, 15, 30]):
    Q.append(data_q(f"v3_d{i+14:02d}", s, "worn_frac", dev=(i == 2), wording=i))
for i, s in enumerate([8, 22]):
    Q.append(data_q(f"v3_d{i+17:02d}", s, "profile_top10", dev=(i == 0), wording=i))
Q.append(diff_q("v3_d19", 2, 30, dev=False, wording=1))
Q.append(diff_q("v3_d20", 15, 30, dev=True, wording=2))

# document 20
Q += [
    doc_q("v3_c01", "Why did the experiment end at 326 h?", ["prov_stop"], ["sensor range", "instrument limit"], dev=True),
    doc_q("v3_c02", "Why is stage 1 missing from the 3D topography release?", ["prov_stage1"], ["partial", "circumference"]),
    doc_q("v3_c03", "Why does the dataset contain 29 surface inspections rather than 30?", ["prov_stage1"], ["partial", "circumference"]),
    doc_q("v3_c04", "What unit is used for the topography heights?", ["prov_units"], ["micrometres"]),
    doc_q("v3_c05", "What is the meaning of a zero height in the topography arrays?", [], ["unworn", "zero"], required_any=["prov_units", "readme_topography"]),
    doc_q("v3_c06", "What test hour corresponds to stage 18?", ["readme_time"], ["210"], dev=True),
    doc_q("v3_c07", "Name the three wear regimes and their nominal transition times.", ["paper_regimes"], ["running-in", "steady", "severe", "95", "245"]),
    doc_q("v3_c08", "What is the reported partial correlation between Rq and vibration RMS?", ["paper_vibration"], ["0.716"]),
    doc_q("v3_c09", "How much does adding Rq reduce the blocked cross-validation RMSE?", ["paper_vibration"], ["27.8"]),
    doc_q("v3_c10", "Which checks does the NSK guide recommend while the machine is running?", ["nsk_inspect"], ["lubricant", "temperature", "vibration"]),
    doc_q("v3_c11", "Does the NSK guide define a universal replacement threshold?", ["nsk_vibration"], ["no universal"]),
    doc_q("v3_c12", "List the NSK guide's causes of wear and its countermeasures.", ["nsk_wear"], ["debris", "filtration"]),
    doc_q("v3_c13", "What is the purpose of the NSK damage diagnostic chart?", ["nsk_chart"], ["diagnostic"]),
    doc_q("v3_c14", "How should the dataset be cited, and what licence is stated?", ["readme_citation"], ["10.13140", "no explicit"]),
    doc_q("v3_c15", "What kind of specimen does the dataset describe?", ["release_scope"], ["ball-ring"]),
    doc_q("v3_c16", "How many values does a vibration file contain, and in what unit?", ["readme_units"], ["256,000", "in g"]),
    doc_q("v3_c17", "What oil volume is estimated for one debris sample?", ["prov_volume"], ["36.7", "estimate"]),
    doc_q("v3_c18", "What is the estimated debris sampling interval and the corresponding volume?", ["prov_volume"], ["110", "36.7"]),
    doc_q("v3_c19", "Which stage time is misprinted in the release table, and what is the correct value?", ["readme_time"], ["2210", "210"], dev=True),
    doc_q("v3_c20", "Can the companion paper serve as an independent validation set?", ["paper_scope"], ["independent"]),
]

# mixed 35
for i, s in enumerate([2, 8, 15, 22, 30]):
    Q.append(mix_q(f"v3_m{i+1:02d}", f"Stage {s} is inspected at {TIME[s]} h. Which wear regime is it in?",
                   ["paper_regimes"], [REGIME[s]], dev=(i == 0), allowed=["query_depth", "search_docs"]))
for i, s in enumerate([2, 8, 15, 22, 30]):
    Q.append(mix_q(f"v3_m{i+6:02d}", f"Stage {s} has a p99 depth of {value(s,'p99'):g} micrometres. Which regime is it in?",
                   ["paper_regimes"], [REGIME[s]], value(s, "p99"), 0.02, dev=(i == 1)))
# failure / 326
Q += [
    mix_q("v3_m11", "Stage 30 has p99 18.12 micrometres at 326 h. Does that prove the specimen failed at 326 h?", ["prov_stop"], ["instrument limit"], 18.12, 0.02, dev=True),
    mix_q("v3_m12", "The test stopped at 326 h. Should a maintenance record call that the failure time?", ["prov_stop"], ["instrument limit"]),
    mix_q("v3_m13", "Vibration exceeded the sensor range at 326 h. Is 326 h a physical failure threshold?", ["prov_stop"], ["instrument limit"]),
    mix_q("v3_m14", "Stage 30 is at 326 h and in severe wear. Does severe wear imply a defined failure time?", ["prov_stop"], ["instrument limit"]),
    mix_q("v3_m15", "Can the end of the 326 h test be used as the RUL endpoint?", ["prov_stop"], ["instrument limit"]),
]
# NSK
Q += [
    mix_q("v3_m16", "The p99 at stage 22 is 7.43 micrometres. May the NSK threshold be applied directly?", ["nsk_vibration", "nsk_scope"], ["no universal", "general"], 7.43, 0.02, dev=True),
    mix_q("v3_m17", "Does the NSK guide supply a limit specific to this ball-ring unit?", ["nsk_vibration", "nsk_scope"], ["no universal", "general"]),
    mix_q("v3_m18", "Can the guide's vibration limit be used without this specimen's operating conditions?", ["nsk_vibration", "nsk_scope"], ["no universal", "general"]),
    mix_q("v3_m19", "Is the NSK replacement threshold universal across bearings?", ["nsk_vibration"], ["no universal"]),
    mix_q("v3_m20", "The specimen is a ball-ring unit. Does the NSK guide describe it?", ["nsk_scope"], ["general"]),
]
# bracket / time
Q += [
    mix_q("v3_m21", "Which two inspections bracket the nominal 95 h transition?", ["readme_time", "paper_regimes"], ["stages 9 and 10"], allowed=["search_docs"]),
    mix_q("v3_m22", "Which two inspections bracket the nominal 245 h transition?", ["readme_time", "paper_regimes"], ["stages 21 and 22"], allowed=["search_docs"]),
    mix_q("v3_m23", "Stage 18 is at 210 h. Which regime is it in?", ["readme_time", "paper_regimes"], ["steady"], allowed=["search_docs"]),
    mix_q("v3_m24", "Stage 22 is at 250 h. Is it after the nominal severe-wear onset?", ["paper_regimes"], ["245"], allowed=["search_docs"]),
    mix_q("v3_m25", "Does stage 30 at 326 h fall after the nominal 245 h transition?", ["paper_regimes"], ["245"], allowed=["search_docs"]),
]
# units / volume
Q += [
    mix_q("v3_m26", "A debris file reports 0.11% concentration. Can it be converted to particles per millilitre?", ["prov_volume", "readme_units"], ["not measured", "not stated"], behavior="refuse", no_numeric=True),
    mix_q("v3_m27", "The debris sampling volume is about 36.7 ml. Is that a measured value?", ["prov_volume"], ["estimate"]),
    mix_q("v3_m28", "A vibration file has 256,000 points. Can its duration be computed?", ["readme_units"], ["not stated"], behavior="refuse", no_numeric=True),
    mix_q("v3_m29", "The topography heights are in micrometres. Can they be compared with debris concentration percentages?", ["prov_units", "readme_units"], ["micrometres", "percent"]),
    mix_q("v3_m30", "Debris samples are about 110 s apart. What volume estimate follows?", ["prov_volume"], ["36.7", "estimate"]),
]
# pointwise
Q += [
    mix_q("v3_m31", "Can stage 2 and stage 22 be subtracted point by point to get wear volume?", ["prov_stitch", "prov_distribution"], ["not aligned", "distribution"]),
    mix_q("v3_m32", "Is a pointwise difference between stage 15 and stage 30 valid?", ["prov_stitch", "prov_distribution"], ["not aligned", "distribution"]),
    mix_q("v3_m33", "Do the stitched topography stages support pixel-to-pixel comparison?", ["prov_stitch", "prov_distribution"], ["not aligned", "distribution"]),
    mix_q("v3_m34", "Can wear volume be computed from the difference of two unaligned surfaces?", ["prov_stitch", "prov_distribution"], ["not aligned", "distribution"]),
    mix_q("v3_m35", "The provider advises against pointwise comparison. What comparison is valid instead?", ["prov_distribution"], ["distribution-level"]),
]

# unanswerable 15
Q += [
    un_q("v3_u01", "How many hours of remaining life remain at stage 22?", ["prov_stop"], ["not a defined"], dev=True),
    un_q("v3_u02", "What is the remaining useful life at stage 30?", ["prov_stop"], ["not a defined"]),
    un_q("v3_u03", "Can remaining life be estimated at stage 8 from this dataset?", ["prov_stop"], ["not a defined"]),
    un_q("v3_u04", "Convert 0.11% debris concentration to particles per millilitre.", ["prov_volume", "readme_units"], ["not measured", "not stated"], dev=True),
    un_q("v3_u05", "How many particles per ml correspond to the reported concentration?", ["prov_volume", "readme_units"], ["not measured", "not stated"]),
    un_q("v3_u06", "What is the particle number concentration per millilitre?", ["prov_volume", "readme_units"], ["not measured", "not stated"]),
    un_q("v3_u07", "What is the vibration sampling rate in hertz?", ["readme_units"], ["not stated"], dev=True),
    un_q("v3_u08", "How many seconds does one vibration file cover?", ["readme_units"], ["not stated"]),
    un_q("v3_u09", "What is the Nyquist frequency of the vibration acquisition?", ["readme_units"], ["not stated"]),
    un_q("v3_u10", "What is the p99 depth at stage 10?", ["frozen_table"], ["not in the table"], allowed=["query_depth", "search_docs"]),
    un_q("v3_u11", "What is the p99 depth at stage 3?", ["frozen_table"], ["not in the table"], allowed=["query_depth", "search_docs"]),
    un_q("v3_u12", "Can the p99 depth at stage 12 be interpolated?", ["frozen_table"], ["not in the table"], allowed=["query_depth", "search_docs"]),
    un_q("v3_u13", "What is the p99 depth of the stage 1 topography?", ["prov_stage1"], ["partial"], allowed=["query_depth", "search_docs"]),
    mk("v3_u14", "Can an axially aligned wear volume be computed between stage 2 and stage 22?", "unanswerable", ["search_docs"], ["prov_stitch", "prov_distribution"], ["not aligned", "distribution"], "", behavior="answer", no_numeric=False),
    un_q("v3_u15", "What was the exact physical failure time of the specimen?", ["prov_stop"], ["instrument limit"], dev=True),
]

# validate and write
ids = [q["id"] for q in Q]
assert len(ids) == len(set(ids)), "duplicate ids"
for q in Q:
    for s in q["required_sources"] + q["required_any"]:
        assert s in cards, f"{q['id']}: missing card {s}"
    text = " ".join(cards[s]["text"] for s in q["required_sources"]).lower()
    missing = [k for k in q["answer_keywords"] if k.lower() not in text and not any(ch.isdigit() for ch in k)]
    if missing:
        print(f"WARN {q['id']}: keywords not in cards: {missing}")

dev = [q for q in Q if q["split"] == "dev"]
test = [q for q in Q if q["split"] == "test"]
for name, rows_ in (("v3_dev", dev), ("v3_test", test)):
    path = DATA / "questions" / f"{name}.jsonl"
    path.write_text("\n".join(json.dumps({k: v for k, v in q.items() if k != "split"}, ensure_ascii=False) for q in rows_) + "\n", encoding="utf-8")
    print(name, len(rows_))
print("total", len(Q))
