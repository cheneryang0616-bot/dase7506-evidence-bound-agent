"""Build annotation packets, compare human reviews, and freeze labels."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "data/questions/maintenance_public.jsonl"
EVIDENCE = ["data/corpus/cards.jsonl", "data/corpus/cards_v4_overrides.jsonl",
            "data/derived/topography_v4.json", "data/derived/inspections_v4.json"]
STATUS = {"answerable", "partially_answerable", "insufficient_evidence", "needs_clarification"}
AI_SIMULATED = "ai_simulated"


def corpus() -> dict[str, dict]:
    return {row["id"]: row for row in map(json.loads, QUESTIONS.read_text(encoding="utf-8").splitlines())}


def snapshot() -> dict[str, str]:
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in [str(QUESTIONS.relative_to(ROOT)), *EVIDENCE]}


def write(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def packet(annotator: str) -> dict:
    return {
        "annotator_id": annotator, "profile": "v4", "snapshot": snapshot(),
        "records": [{"id": key, "question": row["question"], "answerability": None,
                     "claims": [], "evidence_groups": [], "expected_structured": [], "scope_note": ""}
                    for key, row in corpus().items()],
    }


def source_ids() -> set[str]:
    cards = {json.loads(line)["chunk_id"] for line in (ROOT / EVIDENCE[0]).read_text(encoding="utf-8").splitlines()}
    return cards | {f"topography_v4:stage{n}:{metric}" for n in range(2, 31)
                    for metric in ("p99", "p99_9", "max", "worn_frac")}


def read_labels(path: Path) -> tuple[str, dict[str, dict]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    provenance = data.get("annotation_provenance", {})
    if isinstance(provenance, dict) and provenance.get("method") == AI_SIMULATED:
        raise ValueError(f"{path} contains AI-simulated labels. Use freeze-ai for a pipeline smoke test.")
    return validate_labels(path, data)


def validate_labels(path: Path, data: dict) -> tuple[str, dict[str, dict]]:
    annotator = data.get("annotator_id")
    if data.get("profile") != "v4" or data.get("snapshot") != snapshot():
        raise ValueError(f"{path} uses a different evidence snapshot")
    if not isinstance(annotator, str) or not annotator.strip():
        raise ValueError(f"{path} requires an annotator ID")
    records = data["records"]
    labels = {row["id"]: row for row in records}
    questions = corpus()
    if len(labels) != len(records) or labels.keys() != questions.keys():
        raise ValueError(f"{path} must contain each question exactly once")
    allowed = source_ids()
    for key, label in labels.items():
        if label["question"] != questions[key]["question"] or label.get("answerability") not in STATUS:
            raise ValueError(f"{path}: invalid question or incomplete answerability on {key}")
        if not isinstance(label["scope_note"], str) or not label["scope_note"].strip():
            raise ValueError(f"{path}: scope note required on {key}")
        if not isinstance(label["claims"], list) or not all(isinstance(c, str) and c.strip() for c in label["claims"]):
            raise ValueError(f"{path}: claims must be non-empty strings on {key}")
        groups = label["evidence_groups"]
        if not isinstance(groups, list) or any(not isinstance(g, list) or not g or any(s not in allowed for s in g) for g in groups):
            raise ValueError(f"{path}: invalid evidence groups on {key}")
        if label["answerability"] in {"answerable", "partially_answerable"} and (not label["claims"] or not groups):
            raise ValueError(f"{path}: answerable questions require claims and evidence on {key}")
        if not isinstance(label["expected_structured"], list) or any(
            not isinstance(spec, dict) or not isinstance(spec.get("fields"), dict) or not spec["fields"]
            or type(spec.get("absolute_tolerance", 0)) not in (int, float)
            or not 0 <= spec.get("absolute_tolerance", 0) < float("inf") for spec in label["expected_structured"]
        ):
            raise ValueError(f"{path}: invalid numerical labels on {key}")
    return annotator, labels


def report(first: dict, second: dict) -> dict:
    def evidence(row):
        return {source for group in row["evidence_groups"] for source in group}

    def jaccard(key):
        left, right = evidence(first[key]), evidence(second[key])
        return len(left & right) / len(left | right) if left or right else None

    n = len(first)
    left = Counter(row["answerability"] for row in first.values())
    right = Counter(row["answerability"] for row in second.values())
    raw = mean(first[q]["answerability"] == second[q]["answerability"] for q in first)
    chance = sum(left[key] * right[key] for key in STATUS) / n**2
    overlaps = [v for key in first if (v := jaccard(key)) is not None]
    disagreements = [key for key in first if any(first[key][f] != second[key][f]
                     for f in ("answerability", "claims", "evidence_groups", "expected_structured"))]
    return {"n": n, "answerability_agreement": raw, "cohens_kappa": (raw - chance) / (1 - chance) if chance < 1 else None,
            "mean_evidence_jaccard": mean(overlaps) if overlaps else None,
            "structured_agreement": mean(first[key]["expected_structured"] == second[key]["expected_structured"] for key in first),
            "disagreement_ids": disagreements}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("packet")
    make.add_argument("--annotator", required=True)
    make.add_argument("--out", type=Path, required=True)
    single = commands.add_parser("freeze-single", help="freeze one completed human review as exploratory labels")
    single.add_argument("review", type=Path)
    single.add_argument("--out", type=Path, required=True)
    simulated = commands.add_parser("freeze-ai", help="freeze AI-simulated labels for a pipeline smoke test")
    simulated.add_argument("review", type=Path)
    simulated.add_argument("--out", type=Path, required=True)
    compare = commands.add_parser("agree")
    freeze = commands.add_parser("freeze")
    for command in (compare, freeze):
        command.add_argument("first", type=Path)
        command.add_argument("second", type=Path)
    freeze.add_argument("adjudication", type=Path)
    freeze.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "packet":
        write(args.out, packet(args.annotator))
        return
    if args.command == "freeze-ai":
        data = json.loads(args.review.read_text(encoding="utf-8"))
        provenance = data.get("annotation_provenance")
        if not isinstance(provenance, dict) or provenance.get("method") != AI_SIMULATED:
            parser.error("freeze-ai requires annotation_provenance.method = ai_simulated")
        annotator, labels = validate_labels(args.review, data)
        write(args.out, {"annotation_status": AI_SIMULATED, "annotator_ids": [],
                         "simulated_annotator_id": annotator, "annotation_provenance": provenance,
                         "snapshot": data["snapshot"], "records": list(labels.values())})
        return
    if args.command == "freeze-single":
        annotator, labels = read_labels(args.review)
        write(args.out, {"annotation_status": "single_reviewed", "annotator_ids": [annotator],
                         "snapshot": snapshot(), "records": list(labels.values())})
        return
    name_a, first = read_labels(args.first)
    name_b, second = read_labels(args.second)
    if name_a.strip().casefold() == name_b.strip().casefold():
        parser.error("use different ID values for the two human annotators")
    agreement = report(first, second)
    if args.command == "agree":
        print(json.dumps(agreement, indent=2))
        return
    adjudicator, labels = read_labels(args.adjudication)
    for key in agreement["disagreement_ids"]:
        rationale = labels[key].get("adjudication_note")
        if not isinstance(rationale, str) or not rationale.strip():
            parser.error(f"adjudication_note is required for {key}")
    write(args.out, {"annotation_status": "adjudicated", "annotator_ids": [name_a, name_b],
                     "adjudicator_id": adjudicator, "snapshot": snapshot(), "agreement": agreement,
                     "records": list(labels.values())})


if __name__ == "__main__":
    main()
