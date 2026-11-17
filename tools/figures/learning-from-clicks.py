"""Figure for the library article learning-from-clicks.

Reads tools/experiments/ltr/data/learning-from-clicks.json (written by tools/experiments/ltr/learning-from-clicks.py).
Run with the system Python (matplotlib):  python tools/figures/learning-from-clicks.py
"""
import json
from pathlib import Path

from wikifig import C, new, save

D = json.loads((Path(__file__).resolve().parents[1] / "experiments" / "ltr" / "data" / "learning-from-clicks.json")
               .read_text(encoding="utf-8"))
LABEL = {"BM25": "BM25", "TF-IDF": "TF-IDF", "BIM": "BIM (production)", "QL (Dirichlet)": "QL",
         "title BM25": "title BM25", "coverage": "coverage", "proximity": "proximity", "log length": "length"}
OFFSET = {"BM25": (6, -12), "proximity": (-62, -1), "title BM25": (6, -3), "TF-IDF": (6, -3), "QL (Dirichlet)": (7, -4),
          "coverage": (6, 4), "BIM": (6, -12), "log length": (-44, -14)}

fig, (a, b) = new(8.4, 3.9, ncols=2, gridspec_kw={"width_ratios": [1.15, 1]})
for name, (true, naive, _) in D["exact"].items():
    prod = name == "BIM"
    a.plot(true, naive, marker="s" if prod else "o", color=C.series[1] if prod else C.series[0], markersize=7, linestyle="none")
    a.annotate(LABEL[name], (true, naive), textcoords="offset points", xytext=OFFSET[name], fontsize=9.5, color=C.text)
a.set_xlabel("true loss (mean rank-sum of relevant documents)")
a.set_ylabel("expected naive click estimate")
a.set_xlim(18.2, 34.5)
a.set_title("What a click count estimates")

r = list(range(1, 21))
p = D["propensity"]
b.plot(r, p["true"], color=C.muted, linewidth=1.5, linestyle="--", label="true 1/r")
lo = [m - q for m, q in zip(p["median"], p["q1"])]
hi = [q - m for m, q in zip(p["median"], p["q3"])]
b.errorbar(r, p["median"], yerr=[lo, hi], fmt="o", color=C.series[2], markersize=4, elinewidth=1.4, capsize=2,
           label="swap estimate (median, IQR)")
b.set_xscale("log")
b.set_yscale("log")
b.set_xticks([1, 2, 5, 10, 20])
b.set_xticklabels(["1", "2", "5", "10", "20"])
b.set_yticks([1, 0.5, 0.2, 0.1, 0.05])
b.set_yticklabels(["1", "0.5", "0.2", "0.1", "0.05"])
b.minorticks_off()
b.set_xlabel("rank r")
b.set_ylabel("propensity ratio p(r) / p(1)")
b.set_title("Propensities from swaps")
b.legend(loc="lower left", fontsize=9.5)
fig.tight_layout()
save(fig, "learning-from-clicks", "estimates.svg")
