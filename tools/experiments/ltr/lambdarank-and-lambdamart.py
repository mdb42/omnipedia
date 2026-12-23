"""Numbers for the library article lambdarank-and-lambdamart.

1. The swap identity |delta nDCG_ij| = |g_i - g_j| |1/log2(1 + r_i) - 1/log2(1 + r_j)| / maxDCG, checked against
   recomputing nDCG after every swap (the six documents of the article and seeded random lists, with a cutoff).
2. One boosting round by hand: the first six BM25 candidates of Cranfield query 185, two features (BM25 and
   title BM25, rounded to three decimals), all scores 0. Lambdas, second derivatives, the stump, the leaf values,
   the scores and nDCG after the round, and the same round done by rankers.LambdaMART.
3. The Newton step: the two-class formula of Burges (2010, section 6) against a numerical minimization; the
   leaf step sum(lambda)/sum(w) against the exact one-dimensional Newton step, in which pairs inside a leaf cancel.
4. LambdaLoss (Wang et al. 2018): the decomposition of their equation 16 and the inequality behind
   Proposition 5.1, checked on the six documents and on seeded random lists.
5. Cranfield: LambdaMART and the same boosting without |delta nDCG| on the overview's eight features and its 30
   fold assignments (5-fold cross-validation over queries, seeds 0 to 29), next to the overview's own numbers,
   which are read from ../cranfield/data/ltr.json.
6. LETOR 4.0 MQ2008, the five predefined folds: linear LambdaRank and the unweighted pairwise gradient by
   stochastic gradient descent (30 seeds), each with the learning rate of LR_GRID that is best on fold 1's
   validation queries with seed 0 (and the pairwise ranker also with the runner-up rate, 0.03); LambdaMART with and
   without |delta nDCG| (no random element: one run); scikit-learn's GradientBoostingRegressor on the labels as a
   pointwise comparison.
7. The worked problems, and the page's statements about the MQ2008 table (per-fold comparison and paired t).

Every number shown on the page is asserted here and the page is checked to contain it as a whole token (newer
checks also after a stated context on the same line).
Needs ir_datasets, nltk and scikit-learn (the repository's .venv Python 3.11). Run from this directory:
    python lambdarank-and-lambdamart.py            (about 35 minutes; --quick skips parts 5 and 6; --cached reuses their
    saved runs from data/lambdarank-and-lambdamart.json, reruns the learning-rate selection and re-checks every
    number, under a minute)
Writes data/lambdarank-and-lambdamart.json for tools/figures/lambdarank-and-lambdamart.py. For the page's comparison
with the MQ2008 protocols of two other articles it reads data/ranknet.json (the best single column averaged over queries, and
the linear RankNet by full-batch descent) and data/features-for-ranking.json (the linear RankNet by Adam).
"""
import itertools
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "cranfield"))

import rankers as R                                         # noqa: E402
from ltrlib import _token_pattern                           # noqa: E402

PAGE = HERE.parents[2] / "app" / "content" / "library" / "lambdarank-and-lambdamart.md"
section = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
missing = []
DRAFT = "--draft" in sys.argv
QUICK = "--quick" in sys.argv
CACHED = "--cached" in sys.argv        # reuse the long runs of parts 5 and 6 saved in data/ by an earlier full run
CACHE = HERE / "data" / "lambdarank-and-lambdamart.json"
saved = json.loads(CACHE.read_text(encoding="utf-8")) if CACHED and CACHE.exists() else {}
T0 = time.time()


def mean(xs):
    """Mean by math.fsum (the built-in sum differs between Python 3.11 and 3.12+)."""
    xs = [float(v) for v in xs]
    return math.fsum(xs) / len(xs)


def on_page(shown, ctx=None, near=400):
    """True if `shown` is on the page as a whole token (not part of a longer number), and, when `ctx` is given,
    with `ctx` earlier on the same line and at most `near` characters before it."""
    pat = _token_pattern(shown)
    for line in section.split("\n"):
        for m in pat.finditer(line):
            if ctx is None or ctx in line[max(0, m.start() - near):m.start()]:
                return True
    return False


def chk(value, shown, ctx=None):
    """Assert that value, rounded half up as the page rounds it, is the string shown, and that the page shows it
    as a whole token (after the context `ctx` on the same line, when one is given)."""
    places = len(shown.split(".")[1]) if "." in shown else 0
    txt = shown.replace("−", "-")
    got = f"{float(R.half_up(abs(value), places)) * (-1 if value < 0 else 1):,.{places}f}"
    if float(got.replace(",", "")) == 0:
        got = got.replace("-", "")
    if DRAFT and got != txt:
        print(f"      DRAFT: computed {got}, written {txt}")
        return
    assert got == txt, (got, shown)
    if section and not on_page(shown, ctx):                  # the token pattern accepts either minus sign
        missing.append(shown if ctx is None else f"{shown} after {ctx!r}")


out = {}
log2 = math.log2

print("== 1. The swap identity")


def ndcg_list(gains_in_rank_order, k, maxdcg):
    return math.fsum(g / log2(1 + r) for r, g in enumerate(gains_in_rank_order[:k], 1)) / maxdcg


def swap_check(gains, k):
    """gains in the current rank order. Returns max |formula - recomputed| over all pairs."""
    n = len(gains)
    maxdcg = math.fsum(g / log2(1 + r) for r, g in enumerate(sorted(gains, reverse=True)[:k], 1))
    base = ndcg_list(gains, k, maxdcg)
    worst = 0.0
    for i, j in itertools.combinations(range(n), 2):
        sw = list(gains)
        sw[i], sw[j] = sw[j], sw[i]
        di = 1 / log2(2 + i) if i < k else 0.0
        dj = 1 / log2(2 + j) if j < k else 0.0
        formula = abs(gains[i] - gains[j]) * abs(di - dj) / maxdcg
        worst = max(worst, abs(abs(ndcg_list(sw, k, maxdcg) - base) - formula))
    return worst


SIX = [2.0, 3.0, 3.0, 0.0, 3.0, 2.0]                        # gains of query 185's first six BM25 candidates
assert swap_check(SIX, 10) < 1e-12
rnd = random.Random(742)
for _ in range(2000):
    n = rnd.randint(2, 15)
    assert swap_check([float(rnd.choice([0, 0, 0, 1, 2, 3, 4])) or 0.0 for _ in range(n)] + [1.0], rnd.choice([1, 3, 5, 10, 20])) < 1e-12
print("swap formula equals the recomputed change in nDCG on the six documents and on 2,000 random lists")

print("\n== 2. One boosting round by hand (query 185, six candidates)")
DOCS = ["856", "857", "766", "390", "858", "1008"]
FEAT = np.array([[1.000, 1.000], [0.896, 0.727], [0.769, 0.499], [0.764, 0.900], [0.753, 0.514], [0.742, 0.000]])
if not QUICK or True:
    import ltr_example as L
    from cranexp import qrels, ap, ndcg as cran_ndcg          # their means here use this script's mean (math.fsum)
    data = L.build()
    d185 = data["185"]
    assert d185["docs"][:6] == DOCS and d185["y"][:6].tolist() == SIX
    assert np.allclose(np.round(d185["X"][:6][:, [0, 4]], 3), FEAT)          # BM25 and title BM25, as the page shows
g6 = np.array([SIX])
m6 = np.ones((1, 6), dtype=bool)
s0 = np.zeros((1, 6))
disc = [1 / log2(1 + r) for r in range(1, 7)]
print("discounts:", [round(v, 4) for v in disc])
for v, s in zip(disc, ("1.0000", "0.6309", "0.5000", "0.4307", "0.3869", "0.3562")):
    chk(v, s)
dcg0 = math.fsum(g * d for g, d in zip(SIX, disc))
maxdcg = math.fsum(g * d for g, d in zip(sorted(SIX, reverse=True), disc))
print(f"DCG {dcg0:.4f}  maxDCG {maxdcg:.4f}  nDCG {dcg0 / maxdcg:.4f}")
chk(dcg0, "7.2658")
chk(maxdcg, "8.0278")
chk(dcg0 / maxdcg, "0.9051")
assert abs(R.ndcg(s0, g6, m6)[0] - dcg0 / maxdcg) < 1e-12

# pair table: |delta nDCG| for the eleven pairs with different gains
dz = {}
for i in range(6):
    for j in range(6):
        if SIX[i] > SIX[j]:
            dz[(i, j)] = abs(SIX[i] - SIX[j]) * abs(disc[i] - disc[j]) / maxdcg
print("pairs (more relevant first), |delta nDCG|:")
for (i, j), v in dz.items():
    print(f"   ({DOCS[i]}, {DOCS[j]})  gains {SIX[i]:.0f} > {SIX[j]:.0f}  ranks {i + 1}, {j + 1}  {v:.4f}")
chk(len(dz), "11")
shown_dz = {(1, 0): "0.0460", (2, 0): "0.0623", (4, 0): "0.0764", (0, 3): "0.1418", (1, 3): "0.0748", (2, 3): "0.0259",
            (4, 3): "0.0164", (5, 3): "0.0186", (1, 5): "0.0342", (2, 5): "0.0179", (4, 5): "0.0038"}
for key, s in shown_dz.items():
    chk(dz[key], s)
lam_hand, w_hand = [0.0] * 6, [0.0] * 6
for (i, j), v in dz.items():                                # all scores equal: rho = 1/2 for every pair
    lam_hand[i] += -v / 2
    lam_hand[j] += v / 2
    w_hand[i] += v / 4
    w_hand[j] += v / 4
lam, w, cost = R.lambdas(s0, g6, m6, k=10)
assert np.allclose(lam[0], lam_hand) and np.allclose(w[0], w_hand)
print("lambda:", [round(v, 4) for v in lam_hand])
print("w     :", [round(v, 4) for v in w_hand])
for v, s in zip(lam_hand, ("0.0214", "−0.0775", "−0.0531", "0.1388", "−0.0483", "0.0187")):
    chk(v, s)
for v, s in zip(w_hand, ("0.0816", "0.0388", "0.0265", "0.0694", "0.0241", "0.0186")):
    chk(v, s)
assert abs(math.fsum(lam_hand)) < 1e-15
chk(cost[0], "0.3591")
assert abs(cost[0] - math.log(2) * math.fsum(dz.values())) < 1e-12
chk(math.fsum(dz.values()), "0.5181")
lam_rn, w_rn, _ = R.lambdas(s0, g6, m6, weighted=False)
print("RankNet lambda (no |delta nDCG|):", lam_rn[0].tolist())
assert lam_rn[0].tolist() == [1.0, -1.5, -1.5, 2.5, -1.5, 1.0]
out["hand"] = {"docs": DOCS, "gains": SIX, "lambda": lam_hand, "ranknet_lambda": lam_rn[0].tolist()}

# the stump: every threshold on both features, squared error of fitting t = -lambda
t = [-v for v in lam_hand]
tbar = math.fsum(t) / 6
sse0 = math.fsum((v - tbar) ** 2 for v in t)
print(f"targets -lambda: {[round(v, 4) for v in t]}; squared error of the constant fit {sse0:.5f}")
chk(sse0, "0.03121")
cands = []
for f, name in ((0, "BM25"), (1, "title BM25")):
    vals = sorted(set(FEAT[:, f]))
    for a, b in zip(vals, vals[1:]):
        thr = (a + b) / 2
        left = [t[i] for i in range(6) if FEAT[i, f] <= thr]
        right = [t[i] for i in range(6) if FEAT[i, f] > thr]
        sse = math.fsum((v - math.fsum(left) / len(left)) ** 2 for v in left) + \
            math.fsum((v - math.fsum(right) / len(right)) ** 2 for v in right)
        cands.append((sse, name, thr, [DOCS[i] for i in range(6) if FEAT[i, f] > thr]))
        print(f"   split {name:10s} <= {thr:.4f}: squared error {sse:.5f}   right side {cands[-1][3]}")
best = min(cands)
print("best split:", best)
assert best[1] == "title BM25" and abs(best[2] - 0.8135) < 1e-12 and best[3] == ["856", "390"]
chk(best[0], "0.01198")
chk(best[2], "0.8135")
second = sorted(cands)[1]
chk(second[0], "0.02327")
assert second[1] == "BM25" and abs(second[2] - 0.7665) < 1e-12
chk(len(cands), "10")
srt = sorted(c[0] for c in cands)
for v, sh in zip((srt[2], srt[3], srt[4], srt[-1]), ("0.02666", "0.02885", "0.03033", "0.03079")):
    chk(v, sh)
chk(disc[0] - disc[1], "0.3691")
chk(disc[4] - disc[5], "0.0306", ctx="ranks 5 and 6 by")
chk(lam_hand[3] / lam_hand[0], "6.5")
assert abs(lam_rn[0, 3] / lam_rn[0, 0] - 2.5) < 1e-12 and lam_hand[0] / lam_hand[3] < 1 / 6
leafR, leafL = [0, 3], [1, 2, 4, 5]
numR, denR = -math.fsum(lam_hand[i] for i in leafR), math.fsum(w_hand[i] for i in leafR)
numL, denL = -math.fsum(lam_hand[i] for i in leafL), math.fsum(w_hand[i] for i in leafL)
gR, gL = numR / denR, numL / denL
print(f"right leaf: -sum lambda {numR:.4f}, sum w {denR:.4f}, gamma {gR:.4f}; left leaf: {numL:.4f}, {denL:.4f}, {gL:.4f}")
chk(-numR, "0.1602")
chk(denR, "0.1510")
chk(gR, "−1.0606")
chk(numL, "0.1602")
chk(denL, "0.1081")
chk(gL, "1.4822")
chk(math.fsum(t[i] for i in leafR) / 2, "−0.0801")
chk(math.fsum(t[i] for i in leafL) / 4, "0.0400")
ETA = 0.1
s1 = np.array([[ETA * (gR if i in leafR else gL) for i in range(6)]])
print("scores after the round (eta 0.1):", s1[0].round(4).tolist(), " nDCG", R.ndcg(s1, g6, m6)[0])
chk(ETA * gL, "0.1482")
chk(ETA * gR, "−0.1061")
assert abs(R.ndcg(s1, g6, m6)[0] - 1.0) < 1e-12 and R.ranks(s1, m6)[0].tolist() == [5, 1, 2, 6, 3, 4]
model = R.LambdaMART(trees=1, leaves=2, eta=ETA).fit(FEAT[None, :, :], g6, m6)
assert np.allclose(model.predict(FEAT[None, :, :], m6), s1)                 # the script's LambdaMART does the same round
cost_before = cost[0]
_, _, cost_fixed = R.lambdas(s1, g6, m6, k=10)                              # cost with the NEW ranks' weights
# the cost with the ranks (and so the weights) held as they were before the round:
cost_held = math.fsum(v * math.log(1 + math.exp(-(s1[0, i] - s1[0, j]))) for (i, j), v in dz.items())
print(f"cost with the old weights: before {cost_before:.4f}, after {cost_held:.4f}")
chk(cost_held, "0.3210")
# second round, for the page's remark
lam2, w2, _ = R.lambdas(s1, g6, m6, k=10)
print("lambda at the start of round 2:", lam2[0].round(4).tolist())
chk(lam2[0, 0], "0.0490")
chk(lam2[0, 3], "0.1853")
chk(lam2[0, 1], "−0.1739")

print("\n== 3. Newton steps")
# (a) two-class logistic loss, Burges (2010) section 6: gamma = sum(ybar) / sum(|ybar| (2 sigma - |ybar|))
rng = np.random.default_rng(5)
for sigma in (0.5, 1.0, 2.0):
    y = rng.choice([-1.0, 1.0], 40)
    F = rng.normal(size=40)
    ybar = 2 * y * sigma / (1 + np.exp(2 * y * sigma * F))
    gam = ybar.sum() / (np.abs(ybar) * (2 * sigma - np.abs(ybar))).sum()
    loss = lambda c: np.log1p(np.exp(-2 * y * sigma * (F + c))).sum()       # noqa: E731
    e = 1e-4
    g1 = (loss(e) - loss(-e)) / (2 * e)
    g2 = (loss(e) - 2 * loss(0) + loss(-e)) / e ** 2
    assert abs(gam - (-g1 / g2)) < 1e-5 and loss(gam) < loss(0)
print("two-class leaf value equals -g'/g'' of the summed loss (sigma = 0.5, 1, 2)")


# (b) the leaf step of LambdaMART against the exact one-dimensional Newton step
def leaf_steps(s, leaf_members, pairs):
    """pairs: {(i, j): |dZ|}. Returns (-sum lambda, sum w (diagonal), exact g''), all with sigma = 1."""
    g1 = diag = exact = 0.0
    for (i, j), v in pairs.items():
        rho = 1 / (1 + math.exp(s[i] - s[j]))
        h = v * rho * (1 - rho)
        if i in leaf_members:
            g1 += -v * rho
            diag += h
        if j in leaf_members:
            g1 += v * rho
            diag += h
        if (i in leaf_members) != (j in leaf_members):
            exact += h
    return -g1, diag, exact


for name, members, shown in (("right", leafR, ("0.1510", "0.0801", "−2.0000")), ("left", leafL, ("0.1081", "0.0801", "2.0000"))):
    num, diag, exact = leaf_steps([0.0] * 6, members, dz)
    print(f"   {name} leaf: -sum lambda {num:.4f}; sum of w {diag:.4f}, step {num / diag:.4f}; exact curvature {exact:.4f}, "
          f"step {num / exact:.4f}")
    chk(diag, shown[0])
    chk(exact, shown[1])
    chk(num / exact, shown[2])
    # numerical check of both derivatives of g(gamma) = C(s + gamma on the leaf), weights held fixed
    def gfun(c, members=members):
        sc = [c if i in members else 0.0 for i in range(6)]
        return math.fsum(v * math.log(1 + math.exp(-(sc[i] - sc[j]))) for (i, j), v in dz.items())
    e = 1e-4
    assert abs((gfun(e) - gfun(-e)) / (2 * e) + num) < 1e-8
    assert abs((gfun(e) - 2 * gfun(0) + gfun(-e)) / e ** 2 - exact) < 1e-6
inside_right = math.fsum(v / 4 for (i, j), v in dz.items() if i in leafR and j in leafR)
inside_left = math.fsum(v / 4 for (i, j), v in dz.items() if i in leafL and j in leafL)
chk(inside_right, "0.0355")
chk(inside_left, "0.0140")
assert abs(denR - 2 * inside_right - leaf_steps([0.0] * 6, leafR, dz)[2]) < 1e-12
assert abs(denL - 2 * inside_left - leaf_steps([0.0] * 6, leafL, dz)[2]) < 1e-12
# why the exact steps are exactly 2 in size: the seven pairs that straddle the split all have their less relevant
# member in the leaf of 856 and 390, so all push the same way (at equal scores each has rho = 1/2)
straddle = [(i, j) for (i, j) in dz if (i in leafR) != (j in leafR)]
assert len(straddle) == 7 and all(j in leafR and i in leafL for i, j in straddle)
# the push on 857 (rank 2) and on 858 (rank 5) from their pairs with 390 and 1008, and the discount gaps behind them
chk(dz[(1, 3)], "0.0748", ctx="Most of 857's push comes from its pairs with 390 and 1008")
chk(dz[(1, 5)], "0.0342", ctx="Most of 857's push comes from its pairs with 390 and 1008")
chk(dz[(4, 3)], "0.0164", ctx="so the same pairs are worth only")
chk(dz[(4, 5)], "0.0038", ctx="so the same pairs are worth only")
assert max(range(6), key=lambda r: abs(disc[r] - disc[1])) == 0          # rank 1's discount differs most from rank 2's
chk(disc[3] - disc[4], "0.0438", ctx="differ from its own by only")
chk(disc[4] - disc[5], "0.0306", ctx="differ from its own by only")
# general check on random leaves and scores, with the cutoff of 10 (every pair weighted) and with a cutoff of 3
# (pairs wholly below rank 3 have weight 0): the diagonal curvature is never below the exact one; it is strictly
# above when the leaf holds both members of a pair of positive weight and the step is not zero; the two are equal
# when no pair of positive weight lies inside; and when no pair straddles the leaf both derivatives vanish.
dz3 = {(i, j): abs(SIX[i] - SIX[j]) * abs((disc[i] if i < 3 else 0.0) - (disc[j] if j < 3 else 0.0))
       for (i, j) in dz}
assert any(v == 0 for v in dz3.values())
for _ in range(500):
    for pairs in (dz, dz3):
        sc = [rnd.gauss(0, 1) for _ in range(6)]
        mem = [i for i in range(6) if rnd.random() < 0.5]
        num, diag, exact = leaf_steps(sc, mem, pairs)
        inside_pos = any(i in mem and j in mem and v > 0 for (i, j), v in pairs.items())
        straddles = any((i in mem) != (j in mem) and v > 0 for (i, j), v in pairs.items())
        assert diag >= exact - 1e-12
        assert (not inside_pos) or abs(num) < 1e-15 or diag > exact
        assert inside_pos or abs(diag - exact) < 1e-12
        assert straddles or (abs(num) < 1e-15 and abs(exact) < 1e-15)

print("\n== 4. LambdaLoss")


def lambdaloss_terms(gains_by_rank):
    """Documents listed in rank order (rank i = position i). G_i = gain / maxDCG, D_i = log2(1 + i).
    Returns NDCGcost = sum G_i (1 - 1/D_i), Metric_LambdaRank = sum_i G_i sum_{j<i} |1/D_i - 1/D_j|, and the
    three terms of the decomposition of the metric."""
    n = len(gains_by_rank)
    mx = math.fsum(g / log2(1 + r) for r, g in enumerate(sorted(gains_by_rank, reverse=True), 1))
    G = [g / mx for g in gains_by_rank]
    D = [log2(2 + i) for i in range(n)]
    rho = lambda i, j: abs(1 / D[i] - 1 / D[j])             # noqa: E731
    cost = math.fsum(G[i] * (1 - 1 / D[i]) for i in range(n))
    metric = math.fsum(G[i] * rho(i, j) for i in range(n) for j in range(i))
    # pairs with different gains: the misordered ones (higher gain at the lower position) and a remainder
    mis = math.fsum(rho(i, j) * abs(G[i] - G[j]) for i in range(n) for j in range(i) if G[i] > G[j])
    c3 = math.fsum(rho(i, j) * min(G[i], G[j]) for i in range(n) for j in range(i) if G[i] != G[j])
    c2 = math.fsum(rho(i, j) * G[i] for i in range(n) for j in range(i) if G[i] == G[j])
    return cost, metric, mis, c3, c2, 1 - math.fsum(G[i] / D[i] for i in range(n)), math.fsum(G)


cst, met, mis, c3, c2, one_minus, sumG = lambdaloss_terms(SIX)
print(f"six documents: sum of G {sumG:.4f}; NDCGcost {cst:.4f} (= sum G - nDCG); metric {met:.4f} = misordered {mis:.4f} "
      f"+ C3 {c3:.4f} + C2 {c2:.4f}")
assert abs(met - (mis + c3 + c2)) < 1e-12 and cst <= met and abs(cst - (sumG - dcg0 / maxdcg)) < 1e-12
chk(sumG, "1.6194")
chk(cst, "0.7143")
chk(met, "1.0435")
chk(mis, "0.2196")
# the misordered sum counts pairs misordered by RANK: with every score 0 a score indicator [s_i < s_j] is 0 for
# every pair, and five pairs are misordered by rank (857/856, 766/856, 858/856, 858/390, 1008/390)
by_rank = [(hi, lo) for lo in range(6) for hi in range(lo + 1, 6) if SIX[hi] > SIX[lo]]
assert len(by_rank) == 5 and all(s0[0, i] == s0[0, j] for i, j in by_rank)
assert abs(mis - math.fsum(dz[p] for p in by_rank)) < 1e-12
assert "and yet five pairs are misordered by rank" in section or not section
# the misordered term is bounded by the LambdaRank cost in bits (log2), pair by pair
assert mis <= cost[0] / math.log(2) + 1e-12
chk(cost[0] / math.log(2), "0.5181")
for _ in range(2000):
    gl = [float(rnd.choice([0, 0, 1, 2, 3, 4])) for _ in range(rnd.randint(2, 12))] + [1.0]
    rnd.shuffle(gl)
    a, b, c, d3, d2, _, _ = lambdaloss_terms(gl)
    assert abs(b - (c + d3 + d2)) < 1e-10 and a <= b + 1e-12
print("decomposition and NDCGcost <= Metric_LambdaRank hold on 2,000 random lists")

if not QUICK:
    print("\n== 5. Cranfield, 30 fold assignments")
    qids = L.qids
    ref = json.loads((HERE.parent / "cranfield" / "data" / "ltr.json").read_text(encoding="utf-8"))
    CR = dict(trees=50, leaves=4, eta=0.1)

    def evalq(q, s):
        order = sorted(range(len(s)), key=lambda i: (-s[i], i))
        r = [data[q]["docs"][i] for i in order] + data[q]["rest"]
        return ap(r, qrels[q]), cran_ndcg(r, qrels[q])

    base_map = mean([evalq(q, -np.arange(100.0))[0] for q in qids])
    base_nd = mean([evalq(q, -np.arange(100.0))[1] for q in qids])
    print(f"BM25 order: MAP {base_map:.4f} nDCG@10 {base_nd:.4f}")
    chk(base_map, "0.307")
    chk(base_nd, "0.368")
    runs = {"lambdamart": [], "boosted ranknet": []}
    if "cranfield" in saved:
        runs = {k: [tuple(v) for v in saved["cranfield"][k]["runs"]] for k in runs}
    for seed in range(0 if "cranfield" in saved else 30):
        sh = qids[:]
        random.Random(seed).shuffle(sh)                     # the overview's fold assignment (ltr_example.cv)
        per = {k: {} for k in runs}
        for f in range(5):
            test = sh[f::5]
            ts = set(test)
            tr = [x for x in sh if x not in ts and data[x]["y"].max() > 0]
            Xt, gt, mt = R.pad([(data[q]["X"], data[q]["y"]) for q in tr])
            Xe, ge, me = R.pad([(data[q]["X"], data[q]["y"]) for q in test])
            for name, wtd in (("lambdamart", True), ("boosted ranknet", False)):
                sc = R.LambdaMART(weighted=wtd, **CR).fit(Xt, gt, mt).predict(Xe, me)
                for i, q in enumerate(test):
                    per[name][q] = evalq(q, sc[i])
        for name in runs:
            runs[name].append((mean([per[name][q][0] for q in qids]), mean([per[name][q][1] for q in qids])))
        if seed % 5 == 4:
            print(f"   seeds done: {seed + 1}  ({time.time() - T0:.0f} s)", flush=True)
    shown_cr = {"lambdamart": ("0.313", "0.310", "0.315", "0.379", "0.375", "0.382"),
                "boosted ranknet": ("0.314", "0.311", "0.316", "0.381", "0.379", "0.383")}
    out["cranfield"] = {"bm25": [base_map, base_nd]}
    for name in runs:
        m = R.median_iqr([a for a, _ in runs[name]])
        n = R.median_iqr([b for _, b in runs[name]])
        print(f"   {name:16s} MAP {m[0]:.4f} ({m[1]:.4f} to {m[2]:.4f})  nDCG@10 {n[0]:.4f} ({n[1]:.4f} to {n[2]:.4f})")
        for v, s in zip(m + n, shown_cr[name]):
            chk(v, s)
        out["cranfield"][name] = {"map": list(m), "ndcg": list(n), "runs": runs[name]}
    for name, key in (("linear LambdaRank (overview)", "lambdarank"), ("linear RankNet (overview)", "ranknet")):
        m = R.median_iqr([a for a, _ in ref["runs"][key]])
        n = R.median_iqr([b for _, b in ref["runs"][key]])
        print(f"   {name:28s} MAP {m[0]:.4f} ({m[1]:.4f} to {m[2]:.4f})  nDCG@10 {n[0]:.4f} ({n[1]:.4f} to {n[2]:.4f})")
        out["cranfield"][key] = {"map": list(m), "ndcg": list(n)}
    chk(out["cranfield"]["lambdarank"]["map"][0], "0.314")
    chk(out["cranfield"]["lambdarank"]["ndcg"][0], "0.382")
    chk(out["cranfield"]["ranknet"]["map"][0], "0.314")
    chk(out["cranfield"]["ranknet"]["ndcg"][0], "0.384")
    better = sum(a > b for (a, _), (b, _) in zip(runs["lambdamart"], ref["runs"]["lambdarank"]))
    print("   fold assignments in which LambdaMART has the higher MAP than linear LambdaRank:", better)
    chk(better, "9")

    print("\n== 6. LETOR 4.0 MQ2008, predefined folds")
    import letor
    from sklearn.ensemble import GradientBoostingRegressor
    dl = letor.load()
    groups = letor.by_query(dl)

    def padq(qs):
        return R.pad([(dl["X"][groups[q]], 2.0 ** dl["y"][groups[q]] - 1) for q in qs])

    def score(nd):
        return float(np.nanmean(nd))

    folds = [tuple(padq(part) for part in letor.fold(k)) for k in range(1, 6)]
    skipped = sum(int(np.isnan(R.ndcg(np.zeros(te[1].shape), te[1], te[2])).sum()) for _, _, te in folds)
    print(f"test queries with no relevant document, skipped in the means: {skipped} of {len(groups)}")
    chk(skipped, "220", ctx="no relevant document (")
    chk(len(groups) - skipped, "564", ctx="220 of the 784, so")
    MQ = dict(trees=200, leaves=8, eta=0.1, min_leaf=10)
    LR_GRID = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)      # learning rates tried for the linear rankers, chosen below
    LR = {}
    EPOCHS, BATCH = 40, 16

    def boosted(wtd):
        res, ntrees, curves = [], [], []
        for (Xt, gt, mt), (Xv, gv, mv), (Xe, ge, me) in folds:
            m = R.LambdaMART(weighted=wtd, **MQ).fit(Xt, gt, mt)
            sv, se = np.zeros(mv.shape), np.zeros(me.shape)
            best = (-1.0, 0, 0.0)
            curve = []
            for b, (nodes, gamma) in enumerate(m.model):
                sv[mv] += m.eta * gamma[R.tree_leaf(nodes, Xv[mv])]
                se[me] += m.eta * gamma[R.tree_leaf(nodes, Xe[me])]
                v, e = score(R.ndcg(sv, gv, mv)), score(R.ndcg(se, ge, me))
                curve.append(e)
                if v > best[0]:
                    best = (v, b + 1, e)
            res.append(best[2])
            ntrees.append(best[1])
            curves.append(curve)
        return res, ntrees, np.mean(np.array(curves), axis=0)

    def sgd(method, seed, lr=None, only=None):
        """Mean test nDCG@10 over the folds (or the folds listed in `only`); each fold keeps the pass with the best
        validation nDCG@10. Returns (mean test value, list of best validation values)."""
        res, vals = [], []
        for k, ((Xt, gt, mt), (Xv, gv, mv), (Xe, ge, me)) in enumerate(folds, 1):
            if only is not None and k not in only:
                continue
            rng = np.random.default_rng(seed)
            w = np.zeros(Xt.shape[2])
            best = (-1.0, 0.0)
            for ep in range(EPOCHS):
                order = rng.permutation(len(Xt))
                for a in range(0, len(order), BATCH):
                    b = order[a:a + BATCH]
                    gs = R.lambdas(Xt[b] @ w, gt[b], mt[b], 10, weighted=(method == "lambdarank"))[0]
                    w -= (lr or LR[method]) * np.einsum("qn,qnm->m", gs, Xt[b]) / len(b)
                v = score(R.ndcg(Xv @ w, gv, mv))
                if v > best[0]:
                    best = (v, score(R.ndcg(Xe @ w, ge, me)))
            res.append(best[1])
            vals.append(best[0])
        return mean(res), vals

    # the learning rates: the value of LR_GRID with the best validation nDCG@10 on fold 1, one seed (0); the test
    # parts are not used
    for method in ("lambdarank", "pairwise"):
        sel = {lr: sgd(method, 0, lr=lr, only=(1,))[1][0] for lr in LR_GRID}
        LR[method] = max(LR_GRID, key=lambda lr: sel[lr])
        print(f"   learning rate for linear {method}: {LR[method]} (fold 1 validation nDCG@10: "
              + ", ".join(f"{lr} {v:.4f}" for lr, v in sel.items()) + ")", flush=True)
        if method == "pairwise":
            runner_up = sorted(LR_GRID, key=lambda lr: -sel[lr])[1]
    assert LR == {"lambdarank": 1.0, "pairwise": 1.0} and runner_up == 0.03
    chk(LR["lambdarank"], "1", ctx="no test query played a part; the selection chose")

    bm25col = 36                                             # BM25 of the whole document (see features-for-ranking)
    bm = [score(R.ndcg(Xe[:, :, bm25col], ge, me)) for _, _, (Xe, ge, me) in folds]
    print(f"   BM25 of the whole document alone: mean over folds {mean(bm):.4f}  folds {[round(v, 4) for v in bm]}")
    chk(mean(bm), "0.645", ctx="| BM25 of the whole document, alone |")
    chk(min(bm), "0.605", ctx="| BM25 of the whole document, alone |")
    chk(max(bm), "0.673", ctx="| BM25 of the whole document, alone |")
    # BM25 is not the best single column: under this page's measure (mean over the five folds) the best is column
    # 39, a language model score of the whole document, as in ranknet.py (where it is averaged over queries)
    single = [mean([score(R.ndcg(Xe[:, :, c], ge, me)) for _, _, (Xe, ge, me) in folds]) for c in range(folds[0][2][0].shape[2])]
    lmcol = max(range(len(single)), key=lambda c: single[c])
    lm = [score(R.ndcg(Xe[:, :, lmcol], ge, me)) for _, _, (Xe, ge, me) in folds]
    print(f"   best single column (mean over folds): column {lmcol + 1}, {mean(lm):.4f}; BM25 (column {bm25col + 1}) "
          f"{mean(bm):.4f}, ranked {sorted(single, reverse=True).index(single[bm25col]) + 1} of {len(single)}")
    assert lmcol == 38 and single[bm25col] < single[lmcol]
    chk(len(groups), "784", ctx="MQ2008 (Qin and Liu, 2013) has")
    chk(len(dl["y"]), "15,211", ctx="784 queries,")
    out["mq2008"] = {"bm25": bm, "best single column": lm}
    shown_b = {True: ("0.698", "0.663", "0.729"), False: ("0.694", "0.662", "0.731")}
    for wtd, name in ((True, "lambdamart"), (False, "boosted ranknet")):
        if "mq2008" in saved:
            res, nt, curve = saved["mq2008"][name]["folds"], saved["mq2008"][name]["trees"], np.array(saved["mq2008"][name]["curve"])
        else:
            res, nt, curve = boosted(wtd)
        print(f"   {name:16s} test nDCG@10 mean over folds {mean(res):.4f}; folds {[round(v, 4) for v in res]}; "
              f"trees chosen {nt}  ({time.time() - T0:.0f} s)", flush=True)
        row = {True: "| LambdaMART |", False: "| Boosted trees, RankNet gradients |"}[wtd]
        chk(mean(res), shown_b[wtd][0], ctx=row)
        chk(min(res), shown_b[wtd][1], ctx=row)
        chk(max(res), shown_b[wtd][2], ctx=row)
        out["mq2008"][name] = {"folds": res, "trees": nt, "curve": curve.tolist()}
    gb = list(saved["mq2008"]["sklearn regression"]) if "mq2008" in saved else []
    for (Xt, gt, mt), (Xv, gv, mv), (Xe, ge, me) in ([] if gb else folds):
        reg = GradientBoostingRegressor(n_estimators=MQ["trees"], learning_rate=MQ["eta"], max_leaf_nodes=MQ["leaves"],
                                        max_depth=None, min_samples_leaf=MQ["min_leaf"], random_state=0)
        reg.fit(Xt[mt], np.log2(gt[mt] + 1))
        best = (-1.0, 0.0)
        sv, se = np.zeros(mv.shape), np.zeros(me.shape)
        for pv, pe in zip(reg.staged_predict(Xv[mv]), reg.staged_predict(Xe[me])):
            sv[mv], se[me] = pv, pe
            v = score(R.ndcg(sv, gv, mv))
            if v > best[0]:
                best = (v, score(R.ndcg(se, ge, me)))
        gb.append(best[1])
    print(f"   scikit-learn regression on the labels: mean {mean(gb):.4f}; folds {[round(v, 4) for v in gb]}")
    chk(mean(gb), "0.702", ctx="| Regression trees on the labels (scikit-learn) |")
    out["mq2008"]["sklearn regression"] = gb
    shown_l = {"lambdarank": ("0.696", "0.693", "0.699"), "pairwise": ("0.687", "0.681", "0.691")}
    for method in ("lambdarank", "pairwise"):
        # saved runs are reused only if they were made with the learning rate chosen above (runs saved before the
        # rate was recorded used 1.0 for LambdaRank and 0.03 for the pairwise gradients)
        prev = saved.get("mq2008", {}).get("linear " + method)
        prev_lr = prev.get("lr", {"lambdarank": 1.0, "pairwise": 0.03}[method]) if prev else None
        if prev and prev_lr == LR[method]:
            vals = prev["runs"]
        else:
            vals = [sgd(method, seed)[0] for seed in range(30)]
        med = R.median_iqr(vals)
        print(f"   linear {method:10s} mean over folds, median of 30 seeds {med[0]:.4f} ({med[1]:.4f} to {med[2]:.4f})"
              f"  ({time.time() - T0:.0f} s)", flush=True)
        row = {"lambdarank": "| Linear LambdaRank |", "pairwise": "| Linear, RankNet gradients |"}[method]
        for v, s in zip(med, shown_l[method]):
            chk(v, s, ctx=row)
        out["mq2008"]["linear " + method] = {"median": list(med), "runs": vals, "lr": LR[method]}
    # sensitivity: the pairwise ranker with the rate fold 1's validation queries placed second
    prev = saved.get("mq2008", {}).get("linear pairwise lr 0.03")
    alt = prev["runs"] if prev else [sgd("pairwise", seed, lr=runner_up)[0] for seed in range(30)]
    med = R.median_iqr(alt)
    print(f"   linear pairwise with learning rate {runner_up}: median {med[0]:.4f} ({med[1]:.4f} to {med[2]:.4f})"
          f"  ({time.time() - T0:.0f} s)", flush=True)
    for v, s in zip(med, ("0.698", "0.693", "0.700")):
        chk(v, s, ctx="with 0.03, the rate that came second")
    out["mq2008"]["linear pairwise lr 0.03"] = {"median": list(med), "runs": alt, "lr": runner_up}

print("\n== 7. Worked problems")
if not QUICK:                                               # statements the page makes about the MQ2008 table
    mm = out["mq2008"]
    means = [mean(mm[k]["folds"]) for k in ("lambdamart", "boosted ranknet")] + [mean(gb)] + \
        [mm["linear " + k]["median"][0] for k in ("lambdarank", "pairwise")]
    print("   means of the learned rankers:", [round(v, 4) for v in means])
    assert max(means) == mean(gb) and min(means) == mm["linear pairwise"]["median"][0]
    chk(min(means) - mean(bm), "0.04", ctx="Every learned ranker is between")
    chk(max(means) - mean(bm), "0.06", ctx="Every learned ranker is between")
    assert on_page("above BM25 of the whole document alone", "Every learned ranker is between 0.04 and 0.06")
    # the best single column (39) under this page's measure, and averaged over queries as ranknet.py reports it
    lm = mm["best single column"]
    rnj = json.loads((HERE / "data" / "ranknet.json").read_text(encoding="utf-8"))
    best_q, col_q, _ = rnj["mq_single"][0]
    assert col_q == 39
    chk(mean(lm), "0.687", ctx="a language model score of the whole document, which scores")
    chk(best_q, "0.689", ctx="under this page's measure (the mean over the five folds) and")
    others = means[:4]                                       # all but the linear pairwise ranker
    assert all(v > mean(lm) for v in others)
    chk(min(others) - mean(lm), "0.007", ctx="other than the linear pairwise one are between")
    chk(max(others) - mean(lm), "0.015", ctx="other than the linear pairwise one are between 0.007 and")
    pw = mm["linear pairwise"]["median"][0]
    assert -0.001 < pw - mean(lm) < 0 and R.half_up(pw, 3) == R.half_up(mean(lm), 3)
    assert on_page("is level with it, less than 0.001 below", "the linear pairwise ranker at its selected rate")
    # the learning rate's effect against the swap weights' effect, at the selected rate
    alt_med = mm["linear pairwise lr 0.03"]["median"][0]
    chk(alt_med - pw, "0.011", ctx="the change of rate moves it by")
    chk(mm["linear lambdarank"]["median"][0] - pw, "0.009", ctx="linear LambdaRank is")
    # the same linear model under the protocols of two other articles (ranknet, features-for-ranking)
    chk(rnj["mq_linear"]["ndcg"], "0.703", ctx="under the protocols of two other articles:")
    fj = json.loads((HERE / "data" / "features-for-ranking.json").read_text(encoding="utf-8"))
    chk(fj["experiments"]["linear"]["minmax"][0], "0.696", ctx="learning rate 10, and")
    assert on_page("trained by full-batch gradient descent with learning rate 10", "0.703 in [[ranknet|RankNet]],")
    chk(max(means) - min(means), "0.015", ctx="within")
    chk(means[0] - means[1], "0.004", ctx="a little above the same trees without the swap values, by")
    assert (min(mm["lambdamart"]["trees"]), max(mm["lambdamart"]["trees"])) == (30, 190)
    # LambdaMART against the same trees without the swap values, fold by fold: a paired t statistic on 4 degrees
    # of freedom, and the two-sided 5 percent point of t with 4 degrees of freedom, 2.776 (from SciPy when present)
    dif = [a - b for a, b in zip(mm["lambdamart"]["folds"], mm["boosted ranknet"]["folds"])]
    dbar = mean(dif)
    sd = math.sqrt(math.fsum((x - dbar) ** 2 for x in dif) / (len(dif) - 1))
    tstat = dbar / (sd / math.sqrt(len(dif)))
    ahead, behind = sum(x > 0 for x in dif), sum(x < 0 for x in dif)
    print(f"   per-fold differences LambdaMART - boosted RankNet: {[round(x, 4) for x in dif]}; ahead {ahead}, behind "
          f"{behind}; paired t {tstat:.3f}")
    chk(ahead, "3", ctx="was ahead in")
    chk(behind, "2", ctx="and behind in")
    chk(tstat, "0.73", ctx="paired t statistic of")
    chk(min(dif), "−0.012", ctx="the differences ran from")
    chk(max(dif), "0.020", ctx="the differences ran from")
    try:
        from scipy import stats
        assert abs(stats.t.ppf(0.975, 4) - 2.776) < 5e-4
    except ImportError:
        pass
    chk(2.776, "2.776", ctx="two-sided 5 percent point")
    assert abs(tstat) < 2.776
    spread = max(mm["lambdamart"]["folds"]) - min(mm["lambdamart"]["folds"])
    chk(spread / (max(means) - min(means)), "4.5", ctx="for LambdaMART, is")
    chk(spread, "0.067", ctx="from 0.663 to 0.729, a range of")
# Problem 1: |delta nDCG@3| for swaps in the six documents with a cutoff of 3
mx3 = math.fsum(g * d for g, d in zip(sorted(SIX, reverse=True)[:3], disc))
chk(mx3, "6.3928")
p1a = abs(SIX[0] - SIX[1]) * abs(disc[0] - disc[1]) / mx3     # ranks 1 and 2, both inside the cutoff
p1b = abs(SIX[4] - SIX[3]) * 0.0 / mx3                         # ranks 4 and 5, both outside
p1c = abs(SIX[4] - SIX[0]) * abs(disc[0] - 0.0) / mx3          # ranks 1 and 5, one inside
print(f"P1: maxDCG@3 {mx3:.4f}; swaps (1,2) {p1a:.4f}, (4,5) {p1b:.4f}, (1,5) {p1c:.4f}")
chk(p1a, "0.0577")
chk(p1c, "0.1564")
assert swap_check(SIX, 3) < 1e-12
# Problem 2: a leaf holding one document; exact and diagonal steps agree
num, diag, exact = leaf_steps([0.0] * 6, [3], dz)
print(f"P2: leaf {{390}}: -sum lambda {num:.4f}, sum w {diag:.4f}, exact {exact:.4f}, gamma {num / diag:.4f}")
assert abs(diag - exact) < 1e-15 and abs(num / diag + 2.0) < 1e-12
chk(num, "−0.1388")
chk(diag, "0.0694")
# Problem 3: sigma. lambda scales with sigma, w with sigma^2, gamma with 1/sigma, so sigma * gamma is unchanged
for sg in (0.5, 2.0):
    l_s, w_s, _ = R.lambdas(s0, g6, m6, sigma=sg)
    gam_s = -l_s[0, leafR].sum() / w_s[0, leafR].sum()
    assert abs(sg * gam_s - gR) < 1e-12
    print(f"P3: sigma {sg}: right-leaf gamma {gam_s:.4f}; sigma * gamma {sg * gam_s:.4f}")
chk(gR / 2, "−0.5303")
# Problem 4: scores (1, 0) for a pair with the more relevant document first: lambda and w, RankNet weights
rho = 1 / (1 + math.e)
print(f"P4: rho {rho:.4f}, lambda {-rho:.4f}, w {rho * (1 - rho):.4f}, Newton step for the first document alone {rho / (rho * (1 - rho)):.4f}")
chk(rho, "0.2689")
chk(rho * (1 - rho), "0.1966")
chk(1 / (1 - rho), "1.3679")
chk(1 + 1 / (1 - rho), "2.3679")
chk(1 / (1 + math.exp(1 + 1 / (1 - rho))), "0.0857")
chk(1 - rho, "0.7311")
# Appended: paired comparisons over the 30 Cranfield fold assignments, and the p-value of the MQ2008 paired t.
# The assignments reuse the same 225 queries, so the tests measure sensitivity to the fold assignment, not
# generalization to new queries; the linear rankers' runs in ../cranfield/data/ltr.json are stored rounded.
if not QUICK:
    from scipy import stats
    print("\n== 8. Paired comparisons (appended)")
    lmr = np.array(runs["lambdamart"])
    cmp_ = {"boosted ranknet": np.array(runs["boosted ranknet"]), "linear lambdarank": np.array(ref["runs"]["lambdarank"])}
    res8 = {}
    for name, other in cmp_.items():
        for k, met in ((0, "MAP"), (1, "nDCG@10")):
            dif8 = lmr[:, k] - other[:, k]
            below, above = int((dif8 < 0).sum()), int((dif8 > 0).sum())
            assert below + above == 30                       # no ties
            pt = float(stats.ttest_rel(lmr[:, k], other[:, k]).pvalue)
            ps = float(stats.binomtest(above, 30).pvalue)
            res8[(name, met)] = (below, pt, ps)
            print(f"   LambdaMART against {name:17s} {met:8s}: below in {below} of 30; paired t p {pt:.4g}; sign test p {ps:.4g}")
    b, pt, ps = res8[("boosted ranknet", "nDCG@10")]
    chk(b, "20", ctx="below that of the same trees without the swap values in")
    chk(pt, "0.011", ctx="paired t-test p =")
    chk(ps, "0.099", ctx="sign test p =")
    b, pt, ps = res8[("linear lambdarank", "nDCG@10")]
    chk(b, "26", ctx="below linear LambdaRank's in")
    assert pt < 0.001 and ps < 0.001 and on_page("(p < 0.001 by either test)", "below linear LambdaRank's in 26")
    b, pt, ps = res8[("linear lambdarank", "MAP")]
    chk(b, "21", ctx="its MAP was below linear LambdaRank's in")
    chk(pt, "0.014", ctx="its MAP was below linear LambdaRank's in 21 (p =")
    chk(ps, "0.043", ctx="its MAP was below linear LambdaRank's in 21 (p = 0.014 and")
    b, pt, ps = res8[("boosted ranknet", "MAP")]
    chk(b, "17", ctx="below the trees without the swap values in")
    chk(pt, "0.25", ctx="below the trees without the swap values in 17 (p =")
    chk(ps, "0.58", ctx="below the trees without the swap values in 17 (p = 0.25 and")
    chk(res8[("boosted ranknet", "nDCG@10")][0], "20", ctx="was below that of the same trees without it in")   # closing
    p_mq = float(2 * stats.t.sf(abs(tstat), 4))            # five folds: 4 degrees of freedom
    print(f"   MQ2008 LambdaMART against boosted RankNet, five folds: paired t {tstat:.3f}, two-sided p {p_mq:.4f}")
    chk(p_mq, "0.51", ctx="(two-sided p =")
print("checks passed")

d = HERE / "data"
d.mkdir(exist_ok=True)
if not QUICK:
    CACHE.write_text(json.dumps(out, indent=0), encoding="utf-8")
if section and missing:
    raise SystemExit(f"numbers not found on the page: {missing}")
if not section:
    print("page not written yet; numbers not checked against it")
