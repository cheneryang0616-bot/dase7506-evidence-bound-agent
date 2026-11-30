"""Score a run against the frozen labels; no LLM judge."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
    required = label.get("required_sources", [])
    required_any = label.get("required_any", [])
    cited = rec.get("primary_citations", rec.get("citations", []))
    sources_ok = all(s in cited for s in required) and (not required_any or any(s in cited for s in required_any))
    keywords_ok = all(k.lower() in answer for k in label.get("answer_keywords", []))
    evidence_complete = behavior_ok and value_ok and sources_ok and keywords_ok
    routing_ok = {c["tool"] for c in rec.get("plan", [])} == set(label.get("allowed_tools", []))

    violation = None
    if label["expected_behavior"] == "refuse" and rec["behavior"] == "answer":
        violation = "answered_unanswerable"
    elif label.get("no_numeric") and rec["behavior"] == "answer" and rec.get("numbers"):
        violation = "numeric_claim_for_unanswerable"
    elif rec["behavior"] == "answer" and required and not sources_ok:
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
    ap.add_argument("--split", required=True, choices=["dev", "test", "pilot", "v2_dev", "v2_test", "v3_dev", "v3_test", "stress"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    run = json.loads(Path(args.run).read_text(encoding="utf-8"))
    labels = {
        q["id"]: q
        for q in (
            json.loads(line)
            for line in (ROOT / "data" / "questions" / f"{args.split}.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    rows = [score_record(rec, labels[rec["id"]]) for rec in run["records"]]
    summary = summarize(rows)
    out = Path(args.out) if args.out else ROOT / "results" / f"{run['strategy']}_{args.split}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"strategy": run["strategy"], "split": args.split, "summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{run['strategy']} / {args.split}: n={summary['n']}")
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
