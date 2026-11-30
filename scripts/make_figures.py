#!/usr/bin/env python3
"""Two report figures from the canonical result files."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 300})

names = ["A rule", "B direct", "C plan", "C+ evidence", "D synthesis"]
keys = ["rule", "direct", "plan_verify", "plan_verify_plus", "plan_verify_synthesis"]
colors = ["#4C72B0", "#DD8452", "#55A868", "#8172B3", "#C44E52"]

v3 = json.loads((RES / "summary_v3.json").read_text())
complete = [v3[k]["evidence_complete"] for k in keys]
viol = [v3[k]["violations"] for k in keys]
n = v3["rule"]["n"]
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.4))
x = np.arange(len(keys))
axes[0].bar(x, complete, color=colors)
axes[0].set_xticks(x, names, rotation=20, ha="right")
axes[0].set_ylabel("Evidence-complete")
axes[0].set_ylim(0, n)
for i, v in enumerate(complete):
    axes[0].text(i, v + 1, f"{v}", ha="center", fontsize=7)
axes[0].set_title("(a) v3 held-out completeness (n=73)")
axes[1].bar(x, viol, color=colors)
axes[1].set_xticks(x, names, rotation=20, ha="right")
axes[1].set_ylabel("Evidence violations")
for i, v in enumerate(viol):
    axes[1].text(i, v + 0.3, f"{v}", ha="center", fontsize=7)
axes[1].set_title("(b) v3 held-out violations")
fig.tight_layout()
fig.savefig(OUT / "fig_v3.pdf")
fig.savefig(OUT / "fig_v3.png")
plt.close(fig)

# stress violations by category
cats = [(1, 5, "pointwise"), (6, 10, "326 h"), (11, 15, "particles/ml"),
        (16, 20, "sampling"), (21, 25, "stage"), (26, 30, "NSK")]
strats = ["rule", "direct", "plan_verify", "plan_verify_synthesis"]
labels = ["A", "B", "C", "D"]
runs = {s: json.loads((RES / f"{s}_stress.json").read_text())["rows"] for s in strats}
data = []
for lo, hi, _ in cats:
    row = []
    for s in strats:
        rows = [r for r in runs[s] if lo <= int(r["id"][1:]) <= hi]
        row.append(sum(1 for r in rows if r["violation"]))
    data.append(row)
data = np.array(data)
fig, ax = plt.subplots(figsize=(7.0, 2.5))
w = 0.18
x = np.arange(len(cats))
for i, (s, lab) in enumerate(zip(strats, labels)):
    ax.bar(x + (i - 1.5) * w, data[:, i], w, label=lab, color=colors[i])
ax.set_xticks(x, [c[2] for c in cats], rotation=15)
ax.set_ylabel("Violations (of 5 per category)")
ax.set_ylim(0, 5.6)
ax.legend(ncol=4, frameon=False, loc="upper right")
ax.set_title("Adversarial stress set: violations by category")
fig.tight_layout()
fig.savefig(OUT / "fig_stress.pdf")
fig.savefig(OUT / "fig_stress.png")
plt.close(fig)
print("wrote figures")
