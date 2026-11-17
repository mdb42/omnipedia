"""Figures for the library article lambdarank-and-lambdamart.

Reads tools/experiments/ltr/data/lambdarank-and-lambdamart.json (written by
tools/experiments/ltr/lambdarank-and-lambdamart.py).
Run with the system Python (matplotlib):  python tools/figures/lambdarank-and-lambdamart.py
"""
import json
from pathlib import Path

from wikifig import C, new, save

D = json.loads((Path(__file__).resolve().parents[1] / "experiments" / "ltr" / "data" / "lambdarank-and-lambdamart.json")
               .read_text(encoding="utf-8"))
H = D["hand"]
labels = [f"{d}\nrank {i + 1}\ngain {g:.0f}" for i, (d, g) in enumerate(zip(H["docs"], H["gains"]))]

fig, axes = new(8.4, 3.9, ncols=2)
for ax, key, title, fmt in ((axes[0], "ranknet_lambda", "RankNet", "{:+.1f}"), (axes[1], "lambda", "LambdaRank", "{:+.4f}")):
    force = [-v for v in H[key]]
    cols = [C.series[0] if f > 0 else C.series[1] for f in force]
    ax.bar(range(6), force, color=cols, width=0.62, hatch=None)
    ax.axhline(0, color=C.muted, linewidth=0.8)
    top = max(abs(f) for f in force)
    for i, f in enumerate(force):
        ax.text(i, f + (0.04 if f > 0 else -0.04) * top, fmt.format(f).replace("-", "−"), ha="center",
                va="bottom" if f > 0 else "top", fontsize=9, color=C.text)
    ax.set_ylim(-1.25 * top, 1.25 * top)
    ax.set_xticks(range(6))
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_title(title + ": force on each abstract (−λ)")
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("up = score pushed up")
fig.tight_layout()
save(fig, "lambdarank-and-lambdamart", "forces.svg")

M = D["mq2008"]
fig, ax = new(7.0, 3.6)
n = len(M["lambdamart"]["curve"])
ax.plot(range(1, n + 1), M["lambdamart"]["curve"], color=C.series[0])
ax.plot(range(1, n + 1), M["boosted ranknet"]["curve"], color=C.series[1], linestyle="--")
ax.axhline(sum(M["bm25"]) / len(M["bm25"]), color=C.muted, linewidth=1.2, linestyle=":")
ax.text(118, 0.676, "LambdaMART (solid)", fontsize=9.5, color=C.series[0])
ax.text(118, 0.669, "same trees without |ΔnDCG| (dashed)", fontsize=9.5, color=C.series[1])
ax.annotate("BM25 of the whole document, alone", (n * 0.45, sum(M["bm25"]) / len(M["bm25"])), textcoords="offset points",
            xytext=(0, 5), fontsize=9.5, color=C.muted)
ax.set_xlabel("number of trees")
ax.set_ylabel("test nDCG@10, mean of five folds")
ax.set_title("MQ2008: boosting with and without the swap weights")
fig.tight_layout()
save(fig, "lambdarank-and-lambdamart", "mq2008-trees.svg")
