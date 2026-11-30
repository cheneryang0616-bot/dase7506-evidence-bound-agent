"""Run one routing strategy over a question split and write per-question logs."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.answer import build
from src.agents import direct, plan_verify, plan_verify_plus, plan_verify_synthesis, rule

STRATEGIES = {
    "rule": rule, "direct": direct, "plan_verify": plan_verify,
    "plan_verify_plus": plan_verify_plus, "plan_verify_synthesis": plan_verify_synthesis,
}


def load_questions(split: str) -> list[dict]:
    path = ROOT / "data" / "questions" / f"{split}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", required=True, choices=sorted(STRATEGIES))
    ap.add_argument("--split", default="dev", choices=["pilot", "dev", "test", "v2_dev", "v2_test", "v3_dev", "v3_test", "stress"])
    ap.add_argument("--live", action="store_true", help="call the LLM instead of replaying the cache")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--plans", default=None, help="reuse plan_result from a previous run (for C+)")
    ap.add_argument("--docs-k", type=int, default=None, help="override retrieval depth for an ablation")
    ap.add_argument("--no-claim-check", action="store_true", help="ablate the claim/number verifier")
    args = ap.parse_args()

    questions = load_questions(args.split)
    if args.limit:
        questions = questions[: args.limit]
    strategy = STRATEGIES[args.strategy]
    plan_map = {}
    if args.plans:
        prior = json.loads(Path(args.plans).read_text(encoding="utf-8"))["records"]
        plan_map = {r["id"]: r.get("plan_result") for r in prior if r.get("plan_result")}
    records = []
    for q in questions:
        t0 = time.time()
        if args.plans:
            plan = dict(plan_map[q["id"]])
            plan["evidence_check"] = args.strategy == "plan_verify_plus"
            plan["synthesis"] = args.strategy == "plan_verify_synthesis"
            plan["synthesis_live"] = args.live
            plan["source"] = plan.get("source", "plan_verify") + "+evidence"
        else:
            plan = strategy.plan(q["question"], live=args.live) if args.strategy != "rule" else strategy.plan(q["question"])
        answer = build(q["question"], plan, docs_k=args.docs_k, claim_check=not args.no_claim_check)
        records.append(
            {
                "id": q["id"],
                "type": q["type"],
                "strategy": args.strategy,
                "plan": plan.get("plan", []),
                "plan_result": plan,
                "plan_source": plan.get("source"),
                "refuse_flag": bool(plan.get("refuse")),
                "missing": plan.get("missing", []),
                "plan_error": plan.get("error"),
                "behavior": answer["behavior"],
                "answer": answer["answer"],
                "conclusion": answer["conclusion"],
                "citations": answer["citations"],
                "primary_citations": answer["primary_citations"],
                "numbers": answer["numbers"],
                "tool_errors": answer["tool_errors"],
                "evidence_report": answer.get("evidence_report"),
                "synthesis": answer.get("synthesis"),
                "docs_k": args.docs_k,
                "claim_check": not args.no_claim_check,
                "latency_s": round(time.time() - t0, 3),
            }
        )
        print(f"{q['id']:<24} {answer['behavior']:<6} {len(answer['citations'])} cites {round(time.time()-t0,2)}s")

    out = Path(args.out) if args.out else ROOT / "runs" / f"{args.strategy}_{args.split}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"strategy": args.strategy, "split": args.split, "records": records}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {out} ({len(records)} records)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
