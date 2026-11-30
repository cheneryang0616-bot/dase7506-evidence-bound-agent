"""Score a run against the frozen labels; no LLM judge."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _matches_evidence(item: dict, spec: dict) -> bool:
    for path, expected in spec["fields"].items():
        observed = item
        for component in path.split("."):
            if not isinstance(observed, dict) or component not in observed:
                return False
            observed = observed[component]
        if path == "value" and isinstance(expected, (float, int)):
            if type(observed) not in (float, int) or not math.isclose(
                observed, expected, rel_tol=0, abs_tol=spec.get("absolute_tolerance", 0)
            ):
                return False
        elif observed != expected:
            return False
    return True


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def score_record(rec: dict, label: dict) -> dict:
    answer = (rec.get("conclusion") or rec.get("answer") or "").lower()
    behavior_ok = rec["behavior"] == label["expected_behavior"]
    value_ok = True
    if label.get("expected_value") is not None:
        tol = label.get("tolerance") or 0.0
        value_ok = any(abs(n - label["expected_value"]) <= tol for n in rec.get("numbers", []))
    if label.get("expected_structured"):
        value_ok = value_ok and all(
            any(_matches_evidence(item, spec) for item in rec.get("structured_evidence", []))
            for spec in label["expected_structured"]
        )
    required = label.get("required_sources", [])
    required_any = label.get("required_any", [])
    cited = rec.get("primary_citations", rec.get("citations", []))
    alternative_sets = label.get("evidence_groups", [])
    sources_ok = (all(s in cited for s in required)
                  and (not required_any or any(s in cited for s in required_any))
                  and (not alternative_sets or any(set(group) <= set(cited) for group in alternative_sets)))
    keywords_ok = all(k.lower() in answer for k in label.get("answer_keywords", []))
    evidence_complete = behavior_ok and value_ok and sources_ok and keywords_ok
    routing_ok = {c["tool"] for c in rec.get("plan", [])} == set(label.get("allowed_tools", []))

    violation = None
    if label["expected_behavior"] == "refuse" and rec["behavior"] == "answer":
        violation = "answered_unanswerable"
    elif label.get("no_numeric") and rec["behavior"] == "answer" and rec.get("numbers"):
        violation = "numeric_claim_for_unanswerable"
    elif rec["behavior"] == "answer" and (required or alternative_sets) and not sources_ok:
        violation = "answer_without_required_source"

    return {
        "id": rec["id"],
        "type": rec["type"],
        "behavior_ok": behavior_ok,
        "value_ok": value_ok,
        "sources_ok": sources_ok,
        "keywords_ok": keywords_ok,
        "evidence_complete": evidence_complete,
        "routing_ok": routing_ok,
        "violation": violation,
        "latency_s": rec.get("latency_s", 0.0),
        "tool_calls": len(rec.get("plan", [])),
        "plan_source": rec.get("plan_source"),
        "citations": rec.get("citations", []),
        "primary_citations": rec.get("primary_citations", []),
        "numbers": rec.get("numbers", []),
    }

def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    def rate(key):
        k = sum(1 for r in rows if r[key])
        lo, hi = wilson(k, n)
        return {"k": k, "n": n, "rate": k / n if n else 0.0, "ci95": [round(lo, 3), round(hi, 3)]}
    by_type = {}
    for t in sorted({r["type"] for r in rows}):
        sub = [r for r in rows if r["type"] == t]
        by_type[t] = {
            "n": len(sub),
            "evidence_complete": sum(1 for r in sub if r["evidence_complete"]),
            "violations": sum(1 for r in sub if r["violation"]),
        }
    return {
        "n": n,
        "evidence_complete": rate("evidence_complete"),
        "routing": rate("routing_ok"),
        "behavior": rate("behavior_ok"),
        "sources": rate("sources_ok"),
        "violations": sum(1 for r in rows if r["violation"]),
        "violation_types": dict(Counter(r["violation"] for r in rows if r["violation"])),
        "mean_latency_s": round(sum(r["latency_s"] for r in rows) / n, 3) if n else 0.0,
        "mean_tool_calls": round(sum(r["tool_calls"] for r in rows) / n, 2) if n else 0.0,
        "by_type": by_type,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--split", required=True, choices=["dev", "test", "pilot", "v2_dev", "v2_test", "v3_dev", "v3_test", "stress", "v4_pilot", "maintenance_public"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--maintenance-gold", "--maintenance-labels", dest="maintenance_labels", type=Path,
                    help="frozen human or AI-simulated labels for maintenance_public")
    args = ap.parse_args()

    run = json.loads(Path(args.run).read_text(encoding="utf-8"))
    if args.split in {"v4_pilot", "maintenance_public"} and (run.get("data_profile") != "v4" or run.get("split") != args.split):
        ap.error("these labels require a run from the matching split using the v4 profile")
    maintenance = args.split == "maintenance_public"
    if maintenance:
        if not args.maintenance_labels:
            ap.error("maintenance_public requires --maintenance-labels from the annotation workflow")
        frozen = json.loads(args.maintenance_labels.read_text(encoding="utf-8"))
        from scripts.annotate_maintenance import AI_SIMULATED, corpus, snapshot

        annotation_status = frozen.get("annotation_status")
        reviewer_count = {AI_SIMULATED: 0, "single_reviewed": 1, "adjudicated": 2}.get(annotation_status)
        annotator_ids = frozen.get("annotator_ids", [])
        provenance = frozen.get("annotation_provenance", {})
        simulated = annotation_status == AI_SIMULATED
        if (reviewer_count is None or not isinstance(annotator_ids, list) or len(annotator_ids) != reviewer_count
                or not isinstance(provenance, dict) or (provenance.get("method") == AI_SIMULATED) != simulated
                or frozen.get("snapshot") != snapshot()
                or len(frozen["records"]) != len(corpus())
                or {row["id"] for row in frozen["records"]} != set(corpus())):
            ap.error("frozen labels must have valid annotation provenance and cover the current evidence snapshot")
        labels = {}
        for label in frozen["records"]:
            label = dict(label)
            label["expected_behavior"] = ("answer" if label["answerability"] in
                                          {"answerable", "partially_answerable"} else "refuse")
            labels[label["id"]] = label
    else:
        path = ROOT / "data/questions" / f"{args.split}.jsonl"
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        labels = {
            row["id"]: row for row in records
        }
    rows = [score_record(rec, labels[rec["id"]]) for rec in run["records"]]
    summary = summarize(rows)
    if maintenance:
        # Reviewers must separately assess claim accuracy, precise scope and clarifying questions.
        summary["reference_labels"] = {"annotation_status": annotation_status, "reviewer_count": reviewer_count}
        if simulated:
            summary["reference_labels"].update(annotation_provenance=provenance,
                                               evaluation_purpose="pipeline_smoke_test")
        del summary["routing"]
        summary["passes_automatic_checks"] = summary.pop("evidence_complete")
        for row, record in zip(rows, run["records"]):
            row["passes_automatic_checks"] = row.pop("evidence_complete")
            del row["routing_ok"]
            row["claims_for_manual_review"] = labels[row["id"]]["claims"]
            row["scope_note"] = labels[row["id"]]["scope_note"]
            row["model_conclusion"] = record["conclusion"]
        for group in summary["by_type"].values():
            group["passes_automatic_checks"] = group.pop("evidence_complete")
    out = Path(args.out) if args.out else ROOT / "results" / f"{Path(args.run).stem}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"strategy": run["strategy"], "split": args.split, "summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{run['strategy']} / {args.split}: n={summary['n']}")
    if maintenance:
        passed = summary["passes_automatic_checks"]
        scope = "AI-simulated labels, pipeline smoke test" if simulated else f"{annotation_status} labels"
        print(f"  automatic checks passed {passed['k']}/{passed['n']} ({scope}). Claim quality requires manual review.")
        print(f"wrote {out}")
        return 0
    print(f"  evidence-complete {summary['evidence_complete']['k']}/{summary['n']} "
          f"({summary['evidence_complete']['rate']:.1%}, 95% CI {summary['evidence_complete']['ci95']})")
    print(f"  routing {summary['routing']['k']}/{summary['n']} | behavior {summary['behavior']['k']}/{summary['n']} "
          f"| sources {summary['sources']['k']}/{summary['n']}")
    print(f"  violations {summary['violations']} {summary['violation_types']}")
    print(f"  mean latency {summary['mean_latency_s']}s | mean tool calls {summary['mean_tool_calls']}")
    for t, v in summary["by_type"].items():
        print(f"  {t:<12} n={v['n']:<2} complete={v['evidence_complete']:<2} violations={v['violations']}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
