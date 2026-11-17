"""Figure for the library article listwise-losses (no data needed: both panels are computed here).

Left: the loss for two documents as a function of the score gap d = s1 - s2, for ListMLE (which is RankNet's
cost) and for ListNet with labels (1, 0) and (2, 0). Right: the Plackett-Luce probabilities of the six orderings
of three documents with scores (2, 1, 0).
Run with the system Python (matplotlib):  python tools/figures/listwise-losses.py
"""
import itertools
import math

from wikifig import C, new, save


def listnet2(d, y1, y2):
    py1 = math.exp(y1) / (math.exp(y1) + math.exp(y2))
    return py1 * math.log(1 + math.exp(-d)) + (1 - py1) * math.log(1 + math.exp(d))


def pl(perm, s):
    out = 1.0
    for j in range(len(perm)):
        out *= math.exp(s[perm[j]]) / sum(math.exp(s[k]) for k in perm[j:])
    return out


fig, (a, b) = new(8.4, 3.8, ncols=2, gridspec_kw={"width_ratios": [1.2, 1]})
ds = [i / 50 for i in range(-150, 301)]
a.plot(ds, [math.log(1 + math.exp(-d)) for d in ds], color=C.series[0])
a.plot(ds, [listnet2(d, 1, 0) for d in ds], color=C.series[1], linestyle="--")
a.plot(ds, [listnet2(d, 2, 0) for d in ds], color=C.series[2], linestyle="-.")
for gap, col in ((1, C.series[1]), (2, C.series[2])):
    a.plot([gap], [listnet2(gap, gap, 0)], marker="o", color=col, markersize=6)
a.annotate("ListMLE (= RankNet)", (3.6, math.log(1 + math.exp(-3.6))), textcoords="offset points", xytext=(-6, 8),
           ha="center", fontsize=9.5, color=C.series[0])
a.annotate("ListNet, labels (1, 0)", (4.6, listnet2(4.6, 1, 0)), textcoords="offset points", xytext=(-48, 10), fontsize=9.5,
           color=C.series[1])
a.annotate("ListNet, labels (2, 0)", (5.3, listnet2(5.3, 2, 0)), textcoords="offset points", xytext=(-62, -17), fontsize=9.5,
           color=C.series[2])
a.set_xlabel("score gap, more relevant minus less relevant")
a.set_ylabel("loss")
a.set_ylim(0, 3.2)
a.set_title("Two documents")

S = [2.0, 1.0, 0.0]
perms = sorted(itertools.permutations(range(3)), key=lambda p: -pl(p, S))
vals = [pl(p, S) for p in perms]
names = [", ".join("abc"[i] for i in p) for p in perms]
b.barh(range(6), vals, color=C.series[0], height=0.62)
b.set_yticks(range(6))
b.set_yticklabels(names)
b.invert_yaxis()
for i, v in enumerate(vals):
    b.text(v + 0.012, i, f"{v:.4f}", va="center", fontsize=9.5, color=C.text)
b.set_xlim(0, 0.62)
b.set_xlabel("Plackett-Luce probability")
b.set_title("Scores a = 2, b = 1, c = 0")
b.grid(axis="y", visible=False)
fig.tight_layout()
save(fig, "listwise-losses", "two-documents.svg")
