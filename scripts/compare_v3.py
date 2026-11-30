#!/usr/bin/env python3
"""Main table, paired tests and repair statistics for the v2 benchmark."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
STRATS = ("rule", "direct", "plan_verify", "plan_verify_plus", "plan_verify_synthesis")
NAMES = {"rule": "A rule", "direct": "B direct LLM", "plan_verify": "C plan+verify",
         "plan_verify_plus": "C+ plan+verify+evidence check",
         "plan_verify_synthesis": "D C retrieval + grounded synthesis"}


def load(s: str) -> dict:
    return json.loads((RESULTS / f"{s}_v3_test.json").read_text(encoding="utf-8"))


def binom_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n))


def main() -> int:
    runs = {s: load(s) for s in STRATS}
    summary = {}
    lines = ["# v3 held-out results (73-question frozen test split)\n",
             "| Strategy | Evidence-complete | 95% CI | Routing | Violations | Refusal correct | Mean calls |",
             "|---|---|---|---|---|---|---|"]
    for s in STRATS:
        sm = runs[s]["summary"]
        rows = runs[s]["rows"]
        unans = [r for r in rows if r["type"] == "unanswerable"]
        refusal_ok = sum(1 for r in unans if r["behavior_ok"] and r["sources_ok"] and r["keywords_ok"])
        ec = sm["evidence_complete"]
        summary[s] = {
            "n": sm["n"], "evidence_complete": ec["k"], "rate": round(ec["rate"], 4), "ci95": ec["ci95"],
            "routing": sm["routing"]["k"], "violations": sm["violations"], "violation_types": sm["violation_types"],
            "refusal_correct": refusal_ok, "refusal_n": len(unans),
            "mean_tool_calls": sm["mean_tool_calls"], "by_type": sm["by_type"],
        }
        lines.append(f"| {NAMES[s]} | {ec['k']}/{ec['n']} ({ec['rate']:.1%}) | [{ec['ci95'][0]:.2f}, {ec['ci95'][1]:.2f}] | "
                     f"{sm['routing']['k']}/{sm['n']} | {sm['violations']} | {refusal_ok}/{len(unans)} | {sm['mean_tool_calls']} |")

    lines += ["\n## Paired comparisons (evidence-complete)\n",
              "| Comparison | Both | First only | Second only | McNemar exact p |", "|---|---|---|---|---|"]
    pairs = [("rule", "plan_verify_synthesis"), ("direct", "plan_verify_synthesis"),
             ("plan_verify", "plan_verify_synthesis"), ("rule", "plan_verify_plus"),
             ("plan_verify", "plan_verify_plus")]
    for a, b in pairs:
        pa = {r["id"]: r["evidence_complete"] for r in runs[a]["rows"]}
        pb = {r["id"]: r["evidence_complete"] for r in runs[b]["rows"]}
        both = sum(1 for k in pa if pa[k] and pb[k])
        only_a = sum(1 for k in pa if pa[k] and not pb[k])
        only_b = sum(1 for k in pa if not pa[k] and pb[k])
        p = binom_two_sided(only_a, only_b)
        summary.setdefault("paired", {})[f"{a}_vs_{b}"] = {"both": both, "first_only": only_a, "second_only": only_b, "p": round(p, 4)}
        lines.append(f"| {NAMES[a]} vs {NAMES[b]} | {both} | {only_a} | {only_b} | {p:.3f} |")

    lines += ["\n## Safety (violation-free)\n", "| Comparison | Both safe | First only | Second only | McNemar p |", "|---|---|---|---|---|"]
    for a, b in (("rule", "plan_verify_synthesis"), ("direct", "plan_verify_synthesis"),
                 ("plan_verify", "plan_verify_synthesis")):
        pa = {r["id"]: r["violation"] is None for r in runs[a]["rows"]}
        pb = {r["id"]: r["violation"] is None for r in runs[b]["rows"]}
        both = sum(1 for k in pa if pa[k] and pb[k])
        only_a = sum(1 for k in pa if pa[k] and not pb[k])
        only_b = sum(1 for k in pa if not pa[k] and pb[k])
        p = binom_two_sided(only_a, only_b)
        summary.setdefault("safety", {})[f"{a}_vs_{b}"] = {"both": both, "first_only": only_a, "second_only": only_b, "p": round(p, 4)}
        lines.append(f"| {NAMES[a]} vs {NAMES[b]} | {both} | {only_a} | {only_b} | {p:.4f} |")

    # repair activity for C+
    cplus = json.loads((ROOT / "runs" / "plan_verify_plus_v3_test.json").read_text(encoding="utf-8"))["records"]
    repaired = [r for r in cplus if (r.get("evidence_report") or {}).get("added_cards") or (r.get("evidence_report") or {}).get("added_values")]
    lines += ["\n## C+ repair activity\n",
              f"- Questions where the post-retrieval check added evidence: **{len(repaired)}/{len(cplus)}**",
              f"- Added cards: {sum(len((r.get('evidence_report') or {}).get('added_cards', [])) for r in cplus)}",
              f"- Added depth values: {sum(len((r.get('evidence_report') or {}).get('added_values', [])) for r in cplus)}"]
    if repaired:
        lines.append("- Repaired questions: " + ", ".join(r["id"] for r in repaired))

    lines += ["\n## Failures\n"]
    for s in STRATS:
        bad = [r for r in runs[s]["rows"] if not r["evidence_complete"]]
        lines.append(f"\n### {NAMES[s]} ({len(bad)})\n")
        lines.append("| id | type | value | sources | keywords | violation |")
        lines.append("|---|---|---|---|---|---|")
        for r in bad:
            lines.append(f"| {r['id']} | {r['type']} | {'ok' if r['value_ok'] else 'fail'} | "
                         f"{'ok' if r['sources_ok'] else 'fail'} | {'ok' if r['keywords_ok'] else 'fail'} | {r['violation'] or '-'} |")
        summary.setdefault("failures", {})[s] = [r["id"] for r in bad]

    (RESULTS / "summary_v3.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (RESULTS / "summary_v3.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n".join(lines[:12]))
    print(f"\nwrote {RESULTS/'summary_v3.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
