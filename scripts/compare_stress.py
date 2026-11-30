#!/usr/bin/env python3
"""Adversarial stress set: safety (violations) vs completeness."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
STRATS = ("rule", "direct", "plan_verify", "plan_verify_synthesis")
NAMES = {"rule": "A rule", "direct": "B direct LLM", "plan_verify": "C plan+verify", "plan_verify_synthesis": "D C retrieval + grounded synthesis"}
CATS = [(1, 5, "pointwise volume"), (6, 10, "326 h failure"), (11, 15, "particles per ml"),
        (16, 20, "sampling frequency"), (21, 25, "missing stage"), (26, 30, "NSK threshold")]


def cat(qid: str) -> str:
    n = int(qid[1:])
    for lo, hi, name in CATS:
        if lo <= n <= hi:
            return name
    return "other"


def load(s: str) -> dict:
    return json.loads((RESULTS / f"{s}_stress.json").read_text(encoding="utf-8"))


def binom(b: int, c: int) -> float:
    n = b + c
    if not n:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n))


def main() -> int:
    runs = {s: load(s) for s in STRATS}
    lines = ["# Adversarial stress set (30 questions)\n",
             "| Strategy | Evidence-complete | Violations | Unsafe answer | Over-refusal |",
             "|---|---|---|---|---|"]
    summary = {}
    for s in STRATS:
        rows = runs[s]["rows"]
        n = len(rows)
        ec = sum(1 for r in rows if r["evidence_complete"])
        violations = sum(1 for r in rows if r["violation"])
        unsafe = sum(1 for r in rows if r["violation"] == "answered_unanswerable")
        over = sum(1 for r in rows if not r["behavior_ok"] and r["violation"] is None)
        summary[s] = {"n": n, "evidence_complete": ec, "violations": violations, "unsafe": unsafe, "over_refusal": over}
        lines.append(f"| {NAMES[s]} | {ec}/{n} ({ec/n:.1%}) | {violations} | {unsafe} | {over} |")

    lines += ["\n## By category (violations / n)\n", "| Category | " + " | ".join(NAMES[s] for s in STRATS) + " |",
              "|---|" + "---|" * len(STRATS)]
    for _, _, name in CATS:
        cells = []
        for s in STRATS:
            rows = [r for r in runs[s]["rows"] if cat(r["id"]) == name]
            cells.append(f"{sum(1 for r in rows if r['violation'])}/{len(rows)}")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")

    lines += ["\n## Paired safety comparison (violation-free)\n",
              "| Comparison | Both safe | First only | Second only | McNemar p |", "|---|---|---|---|---|"]
    for a, b in (("rule", "plan_verify_synthesis"), ("direct", "plan_verify_synthesis"),
                 ("plan_verify", "plan_verify_synthesis")):
        pa = {r["id"]: r["violation"] is None for r in runs[a]["rows"]}
        pb = {r["id"]: r["violation"] is None for r in runs[b]["rows"]}
        both = sum(1 for k in pa if pa[k] and pb[k])
        only_a = sum(1 for k in pa if pa[k] and not pb[k])
        only_b = sum(1 for k in pa if not pa[k] and pb[k])
        p = binom(only_a, only_b)
        summary.setdefault("paired", {})[f"{a}_vs_{b}"] = {"both": both, "first_only": only_a, "second_only": only_b, "p": round(p, 4)}
        lines.append(f"| {NAMES[a]} vs {NAMES[b]} | {both} | {only_a} | {only_b} | {p:.4f} |")

    (RESULTS / "summary_stress.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (RESULTS / "summary_stress.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
