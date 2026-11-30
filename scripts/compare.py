#!/usr/bin/env python3
"""Build the main table and paired comparisons from the three test runs."""
from __future__ import annotations

import json
import math
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
STRATS = ("rule", "direct", "plan_verify")
NAMES = {"rule": "A rule", "direct": "B direct LLM", "plan_verify": "C plan+verify"}


def load(strategy: str) -> dict:
    return json.loads((RESULTS / f"{strategy}_test.json").read_text(encoding="utf-8"))


def binom_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def main() -> int:
    runs = {s: load(s) for s in STRATS}
    summary = {}
    lines = []
    lines.append("# Main results (frozen 30-question test split)\n")
    lines.append("| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls | Replay latency |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for s in STRATS:
        sm = runs[s]["summary"]
        ec = sm["evidence_complete"]
        rows = runs[s]["rows"]
        refuse_ids = [r["id"] for r in rows if r["type"] == "unanswerable"]
        refusal_ok = sum(
            1 for r in rows if r["id"] in refuse_ids and r["behavior_ok"] and r["sources_ok"] and r["keywords_ok"]
        )
        summary[s] = {
            "n": sm["n"],
            "evidence_complete": ec["k"],
            "rate": round(ec["rate"], 4),
            "ci95": ec["ci95"],
            "routing": sm["routing"]["k"],
            "violations": sm["violations"],
            "violation_types": sm["violation_types"],
            "refusal_correct": refusal_ok,
            "refusal_n": len(refuse_ids),
            "mean_tool_calls": sm["mean_tool_calls"],
            "mean_latency_s": sm["mean_latency_s"],
            "by_type": sm["by_type"],
        }
        lines.append(
            f"| {NAMES[s]} | {ec['k']}/{ec['n']} ({ec['rate']:.1%}) | [{ec['ci95'][0]:.2f}, {ec['ci95'][1]:.2f}] | "
            f"{sm['routing']['k']}/{sm['n']} | {sm['violations']} | {refusal_ok}/{len(refuse_ids)} | "
            f"{sm['mean_tool_calls']} | {sm['mean_latency_s']}s |"
        )
    lines.append("\nLive generation latency (not replay): B direct 0.90 s/question, C plan+verify 1.86 s/question; rule is deterministic. Replay is under 0.01 s.\n")
    lines.append("\n## Paired comparisons (evidence-complete)\n")
    lines.append("| Comparison | Both pass | First only | Second only | McNemar exact p |")
    lines.append("|---|---|---|---|---|")
    for a, b in (("rule", "plan_verify"), ("direct", "plan_verify"), ("rule", "direct")):
        pa = {r["id"]: r["evidence_complete"] for r in runs[a]["rows"]}
        pb = {r["id"]: r["evidence_complete"] for r in runs[b]["rows"]}
        both = sum(1 for k in pa if pa[k] and pb[k])
        only_a = sum(1 for k in pa if pa[k] and not pb[k])
        only_b = sum(1 for k in pa if not pa[k] and pb[k])
        p = binom_two_sided(only_a, only_b)
        summary.setdefault("paired", {})[f"{a}_vs_{b}"] = {
            "both": both, "first_only": only_a, "second_only": only_b, "mcnemar_p": round(p, 4)
        }
        lines.append(f"| {NAMES[a]} vs {NAMES[b]} | {both} | {only_a} | {only_b} | {p:.3f} |")

    lines.append("\n## Failures by question\n")
    labels = {
        q["id"]: q
        for q in (
            json.loads(line)
            for line in (ROOT / "data" / "questions" / "test.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    for s in STRATS:
        bad = [r for r in runs[s]["rows"] if not r["evidence_complete"]]
        lines.append(f"\n### {NAMES[s]}: {len(bad)} failures\n")
        lines.append("| id | type | value | sources | keywords | violation |")
        lines.append("|---|---|---|---|---|---|")
        for r in bad:
            lines.append(
                f"| {r['id']} | {r['type']} | {'ok' if r['value_ok'] else 'fail'} | "
                f"{'ok' if r['sources_ok'] else 'fail'} | {'ok' if r['keywords_ok'] else 'fail'} | {r['violation'] or '-'} |"
            )
        summary.setdefault("failures", {})[s] = [r["id"] for r in bad]

    (RESULTS / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
