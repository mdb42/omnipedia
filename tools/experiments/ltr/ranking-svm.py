"""Numbers for the library article `ranking-svm`.

1. Exact small cases (fractions): one pair (the textbook's device driver documents), three documents with
   three grades, a fourth document that makes the query inseparable (soft margin, solved by coordinate ascent
   on the dual and certified by equal primal and dual objectives), mirrored pairs and the intercept.
2. Joachims (2002): Kendall's tau of the paper's example, its lower bound on average precision checked on
   every ranking of up to 12 documents, Algorithm 1 on the paper's clicks, and sign tests of its Table 2.
3. Cranfield (BM25's top 100, the eight features of ../cranfield/ltr_example.py): Ranking SVM in 5-fold
   cross-validation over queries, 30 seeded fold assignments, C chosen on a quarter of each training set;
   pairs per query; the hinge solution's support pairs.
4. LETOR 4.0 MQ2008, five predefined folds, C chosen on each fold's validation set; with and without
   weighting each query's pairs equally.

The large problems are solved by liblinear through scikit-learn (LinearSVC, hinge loss, no intercept), checked
here against the exact solver on the small case. Needs the repository environment (ir_datasets, scikit-learn
1.5). About 4 minutes (216 s under Python 3.11 on the shared machine). Run after ranknet.py (it reads
data/ranknet.json for the RankNet rows and the per-query RankNet results of the paired tests):
    <repo>/.venv/Scripts/python.exe ranking-svm.py
"""
import itertools
import json
import math
import random
import sys
import warnings
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from sklearn.svm import LinearSVC

import ltrlib as T
from ltrlib import fmt, close

chk, report = T.page_checker("ranking-svm")
OUT = {}
HERE = Path(__file__).resolve().parent


def say(*a):
    print(*a)
    sys.stdout.flush()


# ---------------------------------------------------------------- 1. exact small cases
say("== 1. Exact small cases")
# one pair: min 1/2 |w|^2 s.t. w.Phi >= 1 has solution Phi / |Phi|^2
phi = (F(3, 1000), F(-3))
n2 = phi[0] ** 2 + phi[1] ** 2
w = (phi[0] / n2, phi[1] / n2)
say("textbook pair: |Phi|^2 =", n2, float(n2), "w =", [float(x) for x in w], "w.Phi =", w[0] * phi[0] + w[1] * phi[1])
assert w[0] * phi[0] + w[1] * phi[1] == 1 and n2 == F(9000009, 1000000)
chk(f"{float(n2):.6f}", True, r"\lVert \Phi \rVert^2 = 0.000009 + 9 =")
chk(f"({fmt(w[0], 6)},\\ {fmt(w[1], 6)})", True, "")
assert round(float(w[1] / w[0])) == -1000
chk("a thousand times the weight", True, "")
# the hand-set line 100 alpha - omega on this pair: score difference 100 (0.003) - (-3)
chk(fmt(100 * phi[0] - phi[1], 1), 100 * phi[0] - phi[1] >= 1, "Its score difference on this pair is")
# with alpha multiplied by 100 so that both features have comparable ranges
phi2 = (F(3, 10), F(-3)); m2 = phi2[0] ** 2 + phi2[1] ** 2
w2 = (phi2[0] / m2, phi2[1] / m2)
say("rescaled pair: |Phi|^2 =", m2, "w =", [float(x) for x in w2], "ratio of weights", float(w2[0] / w2[1]), "against", float(w[0] / w[1]))
chk(fmt(m2, 2), m2 == F(909, 100), r"(0.3, -3)$ with $\lVert \Phi \rVert^2 =")
chk(f"({fmt(w2[0], 4)}, {fmt(w2[1], 4)})", True, "The solution is then $")
# in the new units the ratio of the weights grew 100-fold; converted back to the original cosine (weight 100 w2[0])
# the ratio grew 10,000-fold
r_old, r_new = abs(w[0] / w[1]), abs(w2[0] / w2[1]); r_back = abs(100 * w2[0] / w2[1])
assert r_new / r_old == 100 and r_back / r_old == 10000
chk(f"from {fmt(r_old)} to {fmt(r_new, 1)} in magnitude", True, "the cosine's weight has grown a hundredfold in the new units,")
chk(f"${fmt(100 * w2[0], 2)}\\,\\alpha - {fmt(-w2[1], 3)}\\,\\omega$, so in the original units the ratio went from {fmt(r_old)} to {int(r_back)}, ten thousand times", True, "")

# three documents, grades 2, 1, 0
Xs = {"a": (F(4), F(1)), "b": (F(2), F(2)), "c": (F(1), F(0))}
grade = {"a": 2, "b": 1, "c": 0}


def diff(u, v):
    return (Xs[u][0] - Xs[v][0], Xs[u][1] - Xs[v][1])


def dot(u, v):
    return u[0] * v[0] + u[1] * v[1]


pab, pbc, pac = diff("a", "b"), diff("b", "c"), diff("a", "c")
assert pab == (2, -1) and pbc == (1, 2) and pac == (3, 1)
# both adjacent constraints tight: solve [pab; pbc] w = (1, 1)
det = pab[0] * pbc[1] - pab[1] * pbc[0]
w3 = (F(pbc[1] - pab[1], det), F(pab[0] - pbc[0], det))
assert w3 == (F(3, 5), F(1, 5)) and dot(w3, pab) == 1 and dot(w3, pbc) == 1 and dot(w3, pac) == 2
# multipliers: w = al_ab pab + al_bc pbc
al_ab = F(w3[0] * pbc[1] - w3[1] * pbc[0], det); al_bc = F(pab[0] * w3[1] - pab[1] * w3[0], det)
assert (al_ab, al_bc) == (F(1, 5), F(1, 5)) and al_ab * pab[0] + al_bc * pbc[0] == w3[0] and al_ab * pab[1] + al_bc * pbc[1] == w3[1]
primal = F(1, 2) * dot(w3, w3); dual = al_ab + al_bc - F(1, 2) * dot(w3, w3)
assert primal == dual == F(1, 5)
scores = {k: dot(w3, v) for k, v in Xs.items()}
say("three documents: w =", w3, "scores", scores, "multipliers", al_ab, al_bc, "objective", primal, "1/|w| =", 1 / math.sqrt(float(dot(w3, w3))))
assert scores == {"a": F(13, 5), "b": F(8, 5), "c": F(3, 5)}
chk(fmt(1 / math.sqrt(0.4)), True, r"1/\lVert \mathbf{w} \rVert ="); chk(fmt(math.sqrt(0.4)), True, r"\sqrt{2/5} =")


def solve_dual(Phi, C, sweeps=200000, tol=1e-13):
    """Coordinate ascent on  max sum(al) - 1/2 |sum al_p Phi_p|^2,  0 <= al_p <= C  (no intercept).
    Returns w, alpha, primal objective, dual objective."""
    Phi = np.asarray(Phi, dtype=float)
    al = np.zeros(len(Phi)); w_ = np.zeros(Phi.shape[1])
    sq = np.sum(Phi * Phi, axis=1)
    for _ in range(sweeps):
        biggest = 0.0
        for p in range(len(Phi)):
            new = min(max(al[p] + (1 - Phi[p] @ w_) / sq[p], 0.0), C)
            if new != al[p]:
                w_ += (new - al[p]) * Phi[p]
                biggest = max(biggest, abs(new - al[p]))
                al[p] = new
        if biggest < tol:
            break
    xi = np.maximum(0, 1 - Phi @ w_)
    return w_, al, 0.5 * w_ @ w_ + C * float(np.sum(xi)), float(np.sum(al)) - 0.5 * w_ @ w_, xi


Phi3 = np.array([[2, -1], [1, 2], [3, 1]], dtype=float)
w_, al, P_, D_, xi = solve_dual(Phi3, 1e6)
assert np.allclose(w_, [0.6, 0.2], atol=1e-9) and np.allclose(al, [0.2, 0.2, 0.0], atol=1e-9) and close(P_, 0.2, 1e-9) and close(D_, 0.2, 1e-9)
say("coordinate ascent reproduces the exact solution of the three-document case")

# a fourth document d = (3, 3) with grade 0: no w orders all pairs
Xs["d"] = (F(3), F(3)); grade["d"] = 0
names = ["a", "b", "c", "d"]
pairs = [(u, v) for u in names for v in names if grade[u] > grade[v]]
say("pairs with the fourth document:", pairs)
assert pairs == [("a", "b"), ("a", "c"), ("a", "d"), ("b", "c"), ("b", "d")]
Phi4 = np.array([[float(x) for x in diff(u, v)] for u, v in pairs])
say("difference vectors:", Phi4.tolist())
# inseparable: (b, d) needs w.(-1,-1) > 0 while (b, c) needs w.(1, 2) > 0 and (a, b) needs w.(2,-1) > 0
sep = any(np.all(Phi4 @ np.array([math.cos(t), math.sin(t)]) > 1e-12) for t in np.linspace(0, 2 * math.pi, 72001))
assert not sep
# the reason, exactly: Phi_bd = -(3/5) Phi_ab - (1/5)... check a nonnegative combination of pair vectors that sums to zero
comb = 3 * Phi4[3] + 1 * Phi4[0] + 5 * Phi4[4]        # 3 (b,c) + (a,b) + 5 (b,d)
say("3 Phi_bc + Phi_ab + 5 Phi_bd =", comb.tolist())
assert np.allclose(comb, 0)
chk("3\\,\\Phi_{bc} + \\Phi_{ab} + 5\\,\\Phi_{bd} = (3 + 2 - 5,\\ 6 - 1 - 5) = (0, 0)", True, "")
soft = {}


def short(v):
    """0.05, 0, 0.8, 2: two decimals at most, trailing zeros dropped."""
    s = fmt(v, 2).replace("-0.00", "0.00")
    return s.rstrip("0").rstrip(".") if "." in s else s


for C in (0.1, 1.0, 10.0):
    w_, al, P_, D_, xi = solve_dual(Phi4, C)
    assert abs(P_ - D_) < 5e-10, (C, P_, D_)                 # "agree to nine decimals"
    mis = int(np.sum(Phi4 @ w_ <= 0))
    assert mis == 1 and Phi4[4] @ w_ <= 0                     # the one misordered pair is (b, d)
    assert math.fsum(xi) >= mis - 1e-9
    soft[C] = {"w": w_.tolist(), "alpha": al.tolist(), "xi": xi.tolist(), "obj": P_, "mis": mis}
    sc_ = [float(Xs[k][0]) * w_[0] + float(Xs[k][1]) * w_[1] for k in names]
    order_ = ", ".join(names[i] for i in np.argsort(-np.array(sc_), kind="stable"))
    say(f"  C = {C}: w = {np.round(w_, 4)}, alpha = {np.round(al, 4)}, slacks = {np.round(xi, 4)}, sum {math.fsum(xi):.4f}, "
        f"objective {P_:.4f} (dual {D_:.4f}), misordered {mis}, scores {np.round(sc_, 4)}")
    wtxt = ", ".join(fmt(v, 4).replace("-0.0000", "0.0000") for v in w_)
    chk(f"| {C:g} | $({wtxt})$ | {', '.join(short(v) for v in xi)} | {fmt(math.fsum(xi), 4)} | {fmt(P_, 4)} | ${order_}$ |", True, "")
OUT["soft"] = {str(k): v for k, v in soft.items()}
assert np.allclose(soft[1.0]["xi"], [0, 0, 0, 0.8, 1.4], atol=1e-8) and np.allclose(soft[1.0]["alpha"], [0, 0, 0.6, 1, 1], atol=1e-8)
chk("(" + ", ".join(short(v) for v in soft[1.0]["alpha"]) + ")", True, r"the multipliers are $\alpha =")
assert np.allclose(soft[0.1]["xi"], [0.05, 0, 0.27, 0.95, 1.22], atol=1e-8) and np.allclose(soft[10.0]["xi"], [0, 0, 0, 0, 2], atol=1e-8)
chk("the bound reads " + ", ".join(f"${short(math.fsum(soft[C]['xi']))} \\ge 1$" for C in (0.1, 1.0)) + f" and ${short(math.fsum(soft[10.0]['xi']))} \\ge 1$", True, "")
assert all(np.array_equal(np.argsort(-np.array([float(Xs[k][0]) * soft[C]["w"][0] + float(Xs[k][1]) * soft[C]["w"][1] for k in names])), [0, 3, 1, 2]) for C in soft)
# liblinear agrees with the exact solver on this case
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    svc = LinearSVC(loss="hinge", C=1.0, fit_intercept=False, dual=True, tol=1e-10, max_iter=1000000, random_state=0)
    svc.fit(np.vstack([Phi4, -Phi4]), np.r_[np.ones(5), -np.ones(5)])
# mirrored pairs double the hinge sum, so C there is half of ours for the same w: refit with C/2
    svc2 = LinearSVC(loss="hinge", C=0.5, fit_intercept=False, dual=True, tol=1e-10, max_iter=1000000, random_state=0)
    svc2.fit(np.vstack([Phi4, -Phi4]), np.r_[np.ones(5), -np.ones(5)])
assert np.allclose(svc2.coef_[0], soft[1.0]["w"], atol=1e-5), (svc2.coef_, soft[1.0]["w"])
say("liblinear on the mirrored pairs with C/2 gives the same w:", np.round(svc2.coef_[0], 5))
# an intercept cannot help on mirrored pairs: the hinge sum is even and convex in b, so b = 0 is best for every w
rs_ = np.random.default_rng(7)


def mirrored_hinge(w_, b_):
    return float(np.sum(np.maximum(0, 1 - (Phi4 @ w_ + b_))) + np.sum(np.maximum(0, 1 - (Phi4 @ w_ - b_))))


for _ in range(2000):
    w_ = rs_.normal(0, 1, 2); b_ = float(rs_.normal(0, 2))
    assert mirrored_hinge(w_, b_) >= mirrored_hinge(w_, 0.0) - 1e-12 and close(mirrored_hinge(w_, b_), mirrored_hinge(w_, -b_), 1e-12)
say("mirrored pairs: for 2,000 random (w, b) the hinge sum with intercept b is never below the sum with b = 0")
chk("2,000 random choices", True, "The script checks the inequality on")
chk("$(0.6, -0.2)$, the exact solution", np.allclose(svc2.coef_[0], [0.6, -0.2], atol=1e-5), "")

# ---------------------------------------------------------------- 2. Joachims (2002)
say("== 2. Joachims (2002)")
ra, rb = [1, 2, 3, 4, 5], [3, 2, 1, 4, 5]
posb = {d: i for i, d in enumerate(rb)}
Q = sum(1 for x, y in itertools.combinations(ra, 2) if posb[x] > posb[y])
tau = 1 - F(2 * Q, math.comb(5, 2))
say("example of eqs. 3-4: discordant", Q, "concordant", 10 - Q, "tau", tau)
assert Q == 3 and tau == F(2, 5)
chk(f"so $Q = {Q}$, $P = {10 - Q}$ and $\\tau = 1 - {2 * Q}/10 = {fmt(tau, 1)}$", True, "")


def ap_and_Q(rel):
    R = sum(rel); hits = 0; s = F(0); Qd = 0; non = 0
    for k, r in enumerate(rel, 1):
        if r:
            hits += 1; s += F(hits, k); Qd += non
        else:
            non += 1
    return s / R, Qd, R


worst = None
count = 0
for n in range(1, 13):
    for rel in itertools.product((0, 1), repeat=n):
        if not any(rel):
            continue
        ap, Qd, R = ap_and_Q(rel)
        bound = (math.fsum(math.sqrt(i) for i in range(1, R + 1)) ** 2) / (R * (Qd + math.comb(R + 1, 2)))
        count += 1
        assert float(ap) >= bound - 1e-12
        gap = float(ap) - bound
        if worst is None or gap < worst[0]:
            worst = (gap, rel)
say(f"average precision bound of Theorem 1 holds on all {count} rankings of 1 to 12 documents; smallest gap {worst[0]:.6f}")
chk(f"{count:,} rankings", count == 2 ** 13 - 2 - 12, "")
# one worked instance: relevant documents at ranks 2, 4, 5 of 6
ap, Qd, R = ap_and_Q((0, 1, 0, 1, 1, 0))
sq = math.fsum(math.sqrt(i) for i in range(1, R + 1)) ** 2
bound = sq / (R * (Qd + math.comb(R + 1, 2)))
say("ranks 2, 4, 5 relevant: AP", ap, float(ap), "Q", Qd, "bound", bound)
assert Qd == 5 and ap == F(1, 3) * (F(1, 2) + F(2, 4) + F(3, 5)) and math.comb(R + 1, 2) == 6
chk(f"$Q = 1 + 2 + 2 = {Qd}$", True, "")
chk(fmt(ap), True, r"\tfrac{3}{5}\big) =")
chk(f"\\tfrac{{1}}{{3}} \\cdot {fmt(sq, 2)} / ({Qd} + 6) = {fmt(bound)}", True, "")


def click_preferences(clicked, n):
    """Algorithm 1: link i preferred to link j for all j < i with i clicked and j not clicked."""
    return [(i, j) for i in sorted(clicked) for j in range(1, i) if j not in clicked]


prefs = click_preferences({1, 3, 7}, 10)
say("clicks on 1, 3, 7:", prefs)
assert prefs == [(3, 2), (7, 2), (7, 4), (7, 5), (7, 6)]
chk("The clicks on 1, 3 and 7 give five preferences", len(prefs) == 5, "")
chk("| 7 | 2, 4, 5, 6 | 7 over 2, 7 over 4, 7 over 5, 7 over 6 |", [j for i, j in prefs if i == 7] == [2, 4, 5, 6], "")
for clicked in ({1}, {1, 2, 3}, {10}, {2, 9}):
    say("  clicks", sorted(clicked), "->", len(click_preferences(clicked, 10)), "preferences")
assert len(click_preferences({1}, 10)) == 0 and len(click_preferences({10}, 10)) == 9 and len(click_preferences({2, 9}, 10)) == 8
chk("A single click on link 10 yields nine preferences", len(click_preferences({10}, 10)) == 9, "")


def sign_test(a, b):
    n = a + b; k = max(a, b)
    return float(2 * sum(F(math.comb(n, i), 2 ** n) for i in range(k, n + 1)))


for name, a, b, tie, tot in (("Google", 29, 13, 46, 88), ("MSNSearch", 18, 4, 18, 40), ("Toprank", 21, 9, 22, 52)):
    p = sign_test(a, b)                                    # exact (fractions), then one rounding
    say(f"  learned vs {name}: {a} against {b}, two-sided sign test p = {p:.4f}")
    OUT[f"sign_{name}"] = p
    assert a + b + tie == tot and p < 0.05
    chk(f"| {name} | {a} | {b} | {tie} | {tot} | {fmt(p)} |", True, "")

# worked problems
p1 = (F(9, 10) - F(5, 10), F(2, 10) - F(5, 10)); n1 = p1[0] ** 2 + p1[1] ** 2
wp1 = (p1[0] / n1, p1[1] / n1)
assert wp1 == (F(8, 5), F(-6, 5)) and wp1[0] * F(9, 10) + wp1[1] * F(2, 10) == F(6, 5) and wp1[0] * F(5, 10) + wp1[1] * F(5, 10) == F(1, 5)
assert wp1[0] ** 2 + wp1[1] ** 2 == 4 and n1 == F(1, 4)
Phi_p2 = np.array([[3.0, 0.0], [1.0, -1.0], [4.0, -1.0]])
w_, al, P_, D_, xi = solve_dual(Phi_p2, 1e6)
assert np.allclose(w_, [0.5, -0.5], atol=1e-9) and np.allclose(al, [0, 0.5, 0], atol=1e-9) and close(P_, 0.25, 1e-9) and close(D_, 0.25, 1e-9)
assert F(1, 2) * (F(1, 9) + F(4, 9)) == F(5, 18) and F(5, 18) > F(1, 4)
assert click_preferences({2, 5}, 6) == [(2, 1), (5, 1), (5, 3), (5, 4)]
chk("$\\mathbf{w} = (1.6, -1.2)$", True, ""); chk("$s_1 = 1.6 \\times 0.9 - 1.2 \\times 0.2 = 1.2$", True, "")
chk("$\\sqrt{2.56 + 1.44} = 2$", True, "")
chk("$\\mathbf{w} = (\\tfrac{1}{2}, -\\tfrac{1}{2})$, and $(q, r)$ is the only support pair", True, "")
chk("$\\alpha_{pq} = -\\tfrac{1}{9}$", True, "")
chk("There are four preferences: 2 over 1, 5 over 1, 5 over 3 and 5 over 4", True, "")
# problem 4 in exact arithmetic: w = (3/5, -1/5) at C = 1
w4 = np.array(soft[1.0]["w"]); sc4 = [float(Xs[k][0]) * w4[0] + float(Xs[k][1]) * w4[1] for k in names]
assert np.allclose(sc4, [2.2, 0.8, 0.6, 1.2], atol=1e-8) and np.allclose(soft[1.0]["xi"], [0, 0, 0, 0.8, 1.4], atol=1e-8)
assert close(0.5 * float(w4 @ w4) + 2.2, 2.4, 1e-8)
wq = (F(3, 5), F(-1, 5)); scq = {k: wq[0] * Xs[k][0] + wq[1] * Xs[k][1] for k in names}
diffs = [scq[u] - scq[v] for u, v in pairs]
assert diffs == [F(7, 5), F(8, 5), F(1), F(1, 5), F(-2, 5)]
slq = [max(F(0), 1 - d_) for d_ in diffs]
assert slq == [0, 0, 0, F(4, 5), F(7, 5)] and F(1, 2) * (wq[0] ** 2 + wq[1] ** 2) + sum(slq) == F(12, 5)
conc = sum(1 for d_ in diffs if d_ > 0)
chk(f"$\\tau = ({conc} - {5 - conc})/5 = {fmt(F(conc - (5 - conc), 5), 1)}$", conc == 4, "")
say("worked problems 1, 2, 3 and 4 check")

if "--small" in sys.argv:          # the exact cases only (either Python, a few seconds)
    report()
    sys.exit(0)

# ---------------------------------------------------------------- 3. Cranfield
say("== 3. Cranfield")
L, cdata, qids = T.cranfield()
ALL = T.cranfield_data(qids)
ppq = ALL.pairs_per_query
order = np.sort(ppq)[::-1]
top10 = int(round(0.1 * len(ppq)))
say(f"pairs {len(ALL.I)}; per query min {ppq.min()} median {int(np.median(ppq))} max {ppq.max()}; the {top10} queries with most pairs hold "
    f"{order[:top10].sum() / ppq.sum():.3f} of all pairs; queries with no pair {int((ppq == 0).sum())}")
chk(f"give {len(ALL.I):,} pairs", len(ALL.I) == 105334, "")
chk(f"the {top10} Cranfield queries with the most pairs hold {fmt(100 * order[:top10].sum() / ppq.sum(), 1)}% of all pairs, and one query alone has "
    f"{int(ppq.max()):,} against a median of {int(np.median(ppq))}", top10 == 22 and np.median(ppq) == int(np.median(ppq)), "")
OUT["cran_pairs"] = {"max": int(ppq.max()), "median": int(np.median(ppq)), "top10share": float(order[:top10].sum() / ppq.sum())}
tops = [float(cdata[q]["raw"][:, 0].max()) for q in qids]
OUT["cran_top_bm25"] = [min(tops), max(tops)]            # used by features-for-ranking.py
say(f"top raw BM25 score per query: {min(tops):.2f} to {max(tops):.2f}")
GRID = [0.0001, 0.001, 0.01, 0.1, 1.0]


def fit_svm(D, C, weight=None):
    Phi = D.X[D.I] - D.X[D.J]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = LinearSVC(loss="hinge", C=C / 2, fit_intercept=False, dual=True, tol=1e-6, max_iter=200000, random_state=0)
        m.fit(np.vstack([Phi, -Phi]), np.r_[np.ones(len(Phi)), -np.ones(len(Phi))],
              sample_weight=None if weight is None else np.r_[weight, weight])
    return m.coef_[0].copy()


def cran_eval(w, test):
    aps, nds = {}, {}
    for q in test:
        s = cdata[q]["X"] @ w
        o = sorted(range(len(s)), key=lambda i: (-s[i], i))
        r = [cdata[q]["docs"][i] for i in o] + cdata[q]["rest"]
        aps[q] = L.ap(r, L.qrels[q]); nds[q] = L.ndcg(r, L.qrels[q])
    return aps, nds


def folds(seed, k=5):
    rng_ = random.Random(seed); sh = qids[:]; rng_.shuffle(sh)
    for f in range(k):
        test = sh[f::k]; tset = set(test)
        yield [x for x in sh if x not in tset], test


runs, chosen, per0 = [], [], {}
for seed in range(30):
    aps, nds = {}, {}
    for tr, te in folds(seed):
        inner_val = tr[::4]; inner_tr = [q for q in tr if q not in set(inner_val)]
        Din = T.cranfield_data(inner_tr)
        best = (-1, None)
        for C in GRID:
            a, _ = cran_eval(fit_svm(Din, C), inner_val)
            v = T.mean(list(a.values()))
            if v > best[0]:
                best = (v, C)
        chosen.append(best[1])
        w = fit_svm(T.cranfield_data(tr), best[1])
        a, n_ = cran_eval(w, te); aps.update(a); nds.update(n_)
    runs.append((T.mean([aps[q] for q in qids]), T.mean([nds[q] for q in qids])))
    if seed == 0:
        per0 = dict(aps)
    if seed % 5 == 4:
        say("  seeds done:", seed + 1)
med, q1, q3 = T.median_iqr([a for a, _ in runs]); nmed, n1, n3 = T.median_iqr([b for _, b in runs])
base_ap = {q: L.ap(L.bm25(L.queries[q])[:1000], L.qrels[q]) for q in qids}
imp = sum(1 for q in qids if per0[q] > base_ap[q] + 1e-12); har = sum(1 for q in qids if per0[q] < base_ap[q] - 1e-12)
p0 = T.randtest([base_ap[q] for q in qids], [per0[q] for q in qids])
say(f"Ranking SVM: MAP median {med:.4f} IQR {q1:.4f}-{q3:.4f}; nDCG@10 median {nmed:.4f} IQR {n1:.4f}-{n3:.4f}; "
    f"seed 0 improved {imp} harmed {har} p {p0:.3f}; C chosen: { {c: chosen.count(c) for c in GRID} }")
OUT["cran_svm"] = {"map": [med, q1, q3], "ndcg": [nmed, n1, n3], "improved": imp, "harmed": har, "p": p0,
                   "chosen": {str(c): chosen.count(c) for c in GRID}, "runs": [[round(a, 5), round(b, 5)] for a, b in runs]}
chk(f"| Ranking SVM | {fmt(med)} ({fmt(q1)}–{fmt(q3)}) | {fmt(nmed)} ({fmt(n1)}–{fmt(n3)}) |", True, "")
chk(f"improved average precision on {imp} queries and harmed it on {har}", True, "")
chk(fmt(p0, 2), True, "compared with BM25 ($p =")
# against RankNet (data/ranknet.json, same 30 fold assignments, same folds)
rn = json.loads((HERE / "data" / "ranknet.json").read_text(encoding="utf-8"))
rl = rn["cran_linear"]
chk(f"| RankNet, linear | {fmt(rl['map'][0])} ({fmt(rl['map'][1])}–{fmt(rl['map'][2])}) | {fmt(rl['ndcg'][0])} ({fmt(rl['ndcg'][1])}–{fmt(rl['ndcg'][2])}) |", True, "")
bm_nd = T.mean([L.ndcg(L.bm25(L.queries[q])[:1000], L.qrels[q]) for q in qids])
chk(f"| BM25 alone | {fmt(T.mean(list(base_ap.values())))} | {fmt(bm_nd)} |", True, "")
svm_above = sum(1 for (a, _), (b, _) in zip(runs, rl["runs"]) if a > b)
svm_above_nd = sum(1 for (_, a), (_, b) in zip(runs, rl["runs"]) if a > b)
p_rn = T.randtest([rl["ap0"][q] for q in qids], [per0[q] for q in qids])
diff0 = T.mean([per0[q] for q in qids]) - T.mean([rl["ap0"][q] for q in qids])
say(f"  against linear RankNet: SVM MAP higher in {svm_above} of 30 fold assignments, nDCG@10 higher in {svm_above_nd}; "
    f"fold assignment 0: MAP difference {diff0:+.4f}, paired randomization p = {p_rn:.3f}")
OUT["vs_ranknet_cran"] = {"map_above": svm_above, "ndcg_above": svm_above_nd, "diff0": diff0, "p0": p_rn}
chk(f"higher MAP than RankNet in {svm_above} of the 30 fold assignments and higher nDCG@10 in {svm_above_nd}", True, "")
chk(fmt(p_rn, 2), True, "the difference in MAP between the two is")
gain_map = med - T.mean(list(base_ap.values())); gain_nd = nmed - bm_nd
chk(f"MAP by {fmt(gain_map)} and nDCG@10 by {fmt(gain_nd)}", True, "")
# all 225 queries: the solution, its support pairs, and the weights beside RankNet's
sens = {}
for C in GRID:
    w = fit_svm(ALL, C)
    margins = (ALL.X[ALL.I] - ALL.X[ALL.J]) @ w
    a, _ = cran_eval(w, qids)
    sens[C] = {"w": w.tolist(), "norm": float(np.linalg.norm(w)), "support": int(np.sum(margins <= 1 + 1e-6)),
               "misordered": int(np.sum(margins <= 0)), "slack": float(np.sum(np.maximum(0, 1 - margins))), "map": T.mean(list(a.values()))}
    say(f"  all queries, C = {C}: |w| {sens[C]['norm']:.3f}, pairs at or inside the margin {sens[C]['support']} ({sens[C]['support'] / len(ALL.I):.3f}), "
        f"misordered {sens[C]['misordered']} ({sens[C]['misordered'] / len(ALL.I):.3f}), sum of slacks {sens[C]['slack']:.0f}, training MAP {sens[C]['map']:.4f}")
    assert sens[C]["slack"] >= sens[C]["misordered"]
OUT["cran_sens"] = {str(k): v for k, v in sens.items()}
for C in GRID:
    chk(f"| {C:g} | {fmt(sens[C]['norm'], 2)} | {sens[C]['support']:,} | {sens[C]['misordered']:,} | {fmt(sens[C]['map'])} |", True, "")
ch = OUT["cran_svm"]["chosen"]
chk(f"{ch['0.0001']} of the 150 training folds", True, "the smallest value, $C = 0.0001$, in")
assert max(ch.values()) == ch["0.0001"]
n_I = len(ALL.I); s_lo, s_hi = sens[GRID[0]], sens[GRID[-1]]
chk(f"from {s_lo['support']:,} ({fmt(100 * s_lo['support'] / n_I, 0)}% of the pairs) to {s_hi['support']:,} ({fmt(100 * s_hi['support'] / n_I, 0)}%)", True, "")
chk(f"from {s_lo['misordered']:,} to {s_hi['misordered']:,}", True, "misordered pairs fall only")
assert all(sens[a]["support"] > sens[b]["support"] for a, b in zip(GRID, GRID[1:]))
assert all(sens[a]["misordered"] >= sens[b]["misordered"] for a, b in zip(GRID, GRID[1:]))
maps = [sens[C]["map"] for C in GRID]
chk(f"between {fmt(min(maps))} and {fmt(max(maps))}", True, "MAP on the training queries stays")
chk(f"{s_hi['slack']:,.0f}", s_hi["slack"] >= s_hi["misordered"], "the total slack is")
wsvm = np.array(sens[0.01]["w"])
say("  weights at C = 0.01:", dict(zip(L.FEATURES, np.round(wsvm, 2))))
w_rn = T.train_linear(ALL)
cosine = float(wsvm @ w_rn / np.linalg.norm(wsvm) / np.linalg.norm(w_rn))
mis_rn = int(np.sum((ALL.X[ALL.I] - ALL.X[ALL.J]) @ w_rn <= 0))
say(f"  RankNet weights {np.round(w_rn, 2)}; cosine with the SVM's {cosine:.3f}; RankNet misorders {mis_rn} training pairs ({mis_rn / len(ALL.I):.3f})")
OUT["cosine"] = cosine; OUT["ranknet_mis"] = mis_rn
sgn = lambda v: fmt(v, 2).replace("-", "−") if v < 0 else "+" + fmt(v, 2)
for name, a, b in zip(L.FEATURES, wsvm, w_rn):
    chk(f"| {name} | {sgn(a)} | {sgn(b)} |", True, "")
agree = [i for i in range(8) if np.sign(wsvm[i]) == np.sign(w_rn[i])]
assert len(agree) == 7 and L.FEATURES[[i for i in range(8) if i not in agree][0]] == "log length"
assert abs(wsvm[7]) < 0.2 and abs(w_rn[7]) < 0.2
chk("agree in sign on seven of the eight features", True, "")
chk(f"{s_hi['slack']:,.0f}, more than twice the number of misordered pairs", s_hi["slack"] > 2 * s_hi["misordered"], "")
chk(fmt(cosine, 2), True, "the cosine between the two weight vectors is")
chk(f"{mis_rn:,}", True, "RankNet's weights misorder")
chk(f"{sens[0.01]['misordered']:,}", True, "against the SVM's")

# ---------------------------------------------------------------- 4. MQ2008
say("== 4. MQ2008")
foldsets = [T.mq2008(k) for k in range(1, 6)]
allq = np.concatenate([te.pairs_per_query for _, _, te in foldsets])
o = np.sort(allq)[::-1]; t10 = int(round(0.1 * len(allq)))
say(f"pairs {allq.sum()}; queries with none {int((allq == 0).sum())}; median among the rest {int(np.median(allq[allq > 0]))}; max {allq.max()}; "
    f"the {t10} queries with most pairs hold {o[:t10].sum() / allq.sum():.3f}")
nz = allq[allq > 0]
chk(f"{int(allq.sum()):,} pairs", True, "the 784 queries of MQ2008 have")
chk(f"the {t10} queries with the most pairs hold {fmt(100 * o[:t10].sum() / allq.sum(), 1)}% of them", t10 == 78, "")
chk(f"{int(allq.max()):,} pairs against a median of {int(np.median(nz))}", np.median(nz) == int(np.median(nz)), "the largest query has")
OUT["mq_pairs"] = {"total": int(allq.sum()), "none": int((allq == 0).sum()), "max": int(allq.max()), "top10share": float(o[:t10].sum() / allq.sum()),
                   "median_nonzero": float(np.median(nz))}
perq = {}
for label, weighted in (("all pairs equal", False), ("each query's pairs sharing weight 1", True)):
    nd, ap, cs = [], [], []
    for tr, va, te in foldsets:
        wt = None
        if weighted:
            per = tr.pairs_per_query[tr.qof[tr.I]]
            wt = (len(tr.I) / np.sum(tr.pairs_per_query > 0)) / per        # mean weight 1
        best = (-1, None, None)
        for C in GRID:
            w = fit_svm(tr, C, wt)
            v = T.nanmean(T.evaluate(va, va.X @ w)[0])
            if v > best[0]:
                best = (v, w, C)
        a, b = T.evaluate(te, te.X @ best[1])
        nd.append(a); ap.append(b); cs.append(best[2])
    nd, ap = np.concatenate(nd), np.concatenate(ap)
    key = "w" if weighted else "u"
    perq[key] = nd
    say(f"  Ranking SVM, {label}: nDCG@10 {T.nanmean(nd):.4f} MAP {T.nanmean(ap):.4f} (C per fold {cs})")
    OUT[f"mq_svm_{key}"] = {"ndcg": T.nanmean(nd), "map": T.nanmean(ap), "C": cs}
    chk(f"| Ranking SVM, {label} | {fmt(T.nanmean(nd))} | {fmt(T.nanmean(ap))} |", True, "")
# against linear RankNet, query by query (the same test queries in the same order)
rq = np.array([np.nan if v is None else v for v in rn["mq_linear"]["perq_ndcg"]])
assert np.array_equal(np.isnan(rq), np.isnan(perq["u"])) and int((~np.isnan(rq)).sum()) == 564
for key in ("u", "w"):
    keep = ~np.isnan(rq)
    p_ = T.randtest(list(rq[keep]), list(perq[key][keep]))
    OUT[f"mq_svm_{key}"]["p_vs_ranknet"] = p_
    OUT[f"mq_svm_{key}"]["better_worse"] = [int(np.sum(perq[key][keep] > rq[keep] + 1e-12)), int(np.sum(perq[key][keep] < rq[keep] - 1e-12))]
    say(f"  {key}: minus RankNet {T.nanmean(perq[key]) - T.nanmean(rq):+.4f}, better/worse {OUT[f'mq_svm_{key}']['better_worse']}, p = {p_:.3f}")
bu, bw = OUT["mq_svm_u"], OUT["mq_svm_w"]
chk(f"$p = {fmt(bu['p_vs_ranknet'], 2)}$", True, "all pairs counted equally")
chk(f"$p = {fmt(bw['p_vs_ranknet'], 2)}$", True, "each query's pairs sharing one unit of weight")
chk(f"better on {bu['better_worse'][0]} queries and worse on {bu['better_worse'][1]}", True, "")
chk(f"chosen on the validation parts ran from {min(bu['C'] + bw['C']):g} to {max(bu['C'] + bw['C']):g}", True, "")
assert min(bu["ndcg"], bw["ndcg"], rn["mq_linear"]["ndcg"]) > rn["mq_single"][0][0]
chk("All three learned linear rankers scored above the best single feature", True, "")
chk(f"raised nDCG@10 from {fmt(bu['ndcg'])} to {fmt(bw['ndcg'])} and MAP from {fmt(bu['map'])} to {fmt(bw['map'])}", True, "")
chk(f"over the {int(np.sum(~np.isnan(rq)))} queries", True, "Paired randomization tests on nDCG@10")
(HERE / "data").mkdir(exist_ok=True)
(HERE / "data" / "ranking-svm.json").write_text(json.dumps(OUT, indent=0, default=float), encoding="utf-8")
# the RankNet rows of the article's tables come from ranknet.py
chk(f"| RankNet, linear | {fmt(rn['mq_linear']['ndcg'])} | {fmt(rn['mq_linear']['map'])} |", True, "")
assert rn["mq_single"][0][2] == 1
chk(f"| Best single feature (column {rn['mq_single'][0][1]}) | {fmt(rn['mq_single'][0][0])} | |", True, "")
# ---------------------------------------------------------------- appended (fix round): values on the page checked here
# Cranfield queries with no pair; differences between RankNet's (data/ranknet.json) and the SVM's results, unrounded
n_nopair = int((ppq == 0).sum())
chk(f"{n_nopair} queries have no pair at all", n_nopair == 7, "")
dmap, dnd = rl["map"][0] - med, rl["ndcg"][0] - nmed
say(f"Cranfield, linear RankNet minus Ranking SVM, medians over the 30 fold assignments: MAP {dmap:+.5f}, nDCG@10 {dnd:+.5f}")
assert dmap > 0 and dnd > 0 and fmt(dmap, 4) == "0.0007" and fmt(dnd, 4) == "0.0014"
chk(f"{fmt(dmap, 4)} in MAP and {fmt(dnd, 4)} in nDCG@10", True, "by about a thousandth in the medians:")
chk(f"({fmt(dmap, 4)} in MAP, {fmt(dnd, 4)} in nDCG@10)", True, "by about a thousandth in the medians")
g_nd = [rn["mq_linear"]["ndcg"] - bu["ndcg"], rn["mq_linear"]["ndcg"] - bw["ndcg"]]
g_map = [rn["mq_linear"]["map"] - bu["map"], rn["mq_linear"]["map"] - bw["map"]]
say(f"MQ2008, linear RankNet minus Ranking SVM (all pairs equal, each query's pairs sharing weight 1): "
    f"nDCG@10 {g_nd[0]:+.5f} {g_nd[1]:+.5f}, MAP {g_map[0]:+.5f} {g_map[1]:+.5f} (MAP not tested)")
assert min(g_nd + g_map) > 0
chk(f"by {fmt(min(g_nd))} to {fmt(max(g_nd))} in nDCG@10 and {fmt(min(g_map))} to {fmt(max(g_map))} in MAP", True, "on MQ2008")
chk(f"{fmt(rn['mq_linear']['map'])} is ahead of the two SVMs by {fmt(g_map[0])} and {fmt(g_map[1])}", True, "In MAP, RankNet's")
report()
