"""Numbers for the library article `ranknet`.

1. Four documents of Cranfield query 185 (abstracts 856, 766, 390, 285; features BM25 and title BM25 as
   normalized by ../cranfield/ltr_example.py, rounded to three decimals and then treated as exact): two steps
   of gradient descent traced pair by pair and document by document.
2. Identities proved on the page, checked numerically: the gradient formula against a numerical derivative,
   the lambdas of a query summing to zero, the factored gradient equal to the sum of the pair gradients, the
   cost bounding the number of misordered pairs, sigma absorbed into the weights of a linear model, and
   Burges et al.'s rule for combining pair probabilities.
3. Cranfield (225 queries, BM25's top 100, eight features): the factored linear RankNet reproduces the numbers of
   ../cranfield/ltr_example.py (the library article learning-to-rank); gradient evaluations per pass counted for pair-by-pair and per-document training;
   pair-by-pair stochastic descent against the factored update; a two-layer net (10 tanh units); 5-fold
   cross-validation over queries with 30 seeded fold assignments.
4. LETOR 4.0 MQ2008, five predefined folds: linear RankNet (deterministic) and the two-layer net (30 seeds),
   stopped at the best validation nDCG@10.

Needs the repository environment (ir_datasets for Cranfield; NumPy). About 20 minutes (1,146 s under Python 3.11
on the shared machine); --cached reuses the experiments from data/ranknet.json and checks the page in a minute.
Run from this directory:  <repo>/.venv/Scripts/python.exe ranknet.py
Writes data/ranknet.json.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

import ltrlib as T
from ltrlib import fmt, close

chk, report = T.page_checker("ranknet")
OUT = {}
log = math.log


def say(*a):
    print(*a)
    sys.stdout.flush()


# ------------------------------------------------------------------ 1. four documents
say("== 1. Four documents of query 185")
DOCS = ["856", "766", "390", "285"]
X4 = np.array([[1.000, 1.000], [0.769, 0.499], [0.764, 0.900], [0.580, 0.794]])
Y4 = np.array([2, 3, 0, 1])
I4, J4 = np.where(Y4[:, None] > Y4[None, :])
pairs4 = [(DOCS[i], DOCS[j]) for i, j in zip(I4, J4)]
say("pairs (more relevant first):", pairs4)
assert len(pairs4) == 6
chk("form six pairs", True, "")


def m4(v, places=4):
    """A number as the page's tables write it: negative values inside $...$."""
    return f"${fmt(v, places)}$" if v < 0 else fmt(v, places)


def step(w, eta=1.0, show=True):
    s = X4 @ w
    d = s[I4] - s[J4]
    P = 1 / (1 + np.exp(-d))
    C = np.logaddexp(0, -d)
    lam_pair = -1 / (1 + np.exp(d))
    lam = np.bincount(I4, weights=lam_pair, minlength=4) - np.bincount(J4, weights=lam_pair, minlength=4)
    grad = X4.T @ lam
    if show:
        say("  w", w, "scores", np.round(s, 4))
        for (a, b), dd, p, c, l in zip(pairs4, d, P, C, lam_pair):
            say(f"   pair ({a}, {b}): s_i - s_j {dd:+.4f}  P {p:.4f}  C {c:.4f}  lambda_ij {l:+.4f}")
        say("  lambda per document", dict(zip(DOCS, np.round(lam, 4))), "sum", round(float(np.sum(lam)), 12))
        say("  cost", round(float(np.sum(C)), 4), "gradient", np.round(grad, 4), "misordered pairs", int(np.sum(d < 0)))
    return s, d, P, C, lam_pair, lam, grad, w - eta * grad


w0 = np.zeros(2)
s, d, P, C, lp, lam, grad, w1 = step(w0)
assert np.allclose(lam, [-0.5, -1.5, 1.5, 0.5]) and close(np.sum(C), 6 * log(2), 1e-12)
for k, (doc, nb, nl) in enumerate((("766", 3, 0), ("856", 2, 1), ("285", 1, 2), ("390", 0, 3))):
    kk = DOCS.index(doc)
    assert int(np.sum(I4 == kk)) == nb and int(np.sum(J4 == kk)) == nl
    chk(f"| {doc} | {Y4[kk]} | {nb} | {nl} | ${'+' if lam[kk] > 0 else ''}{fmt(lam[kk], 1)}$ |", True, "")
chk(fmt(6 * log(2), 3), True, r"The cost is $6 \log 2 =")
assert np.allclose(grad, [-0.2175, 0.4985], atol=1e-12)
chk(f"({fmt(grad[0], 4)},\\ {fmt(grad[1], 4)})", True, "")
assert np.allclose(w1, [0.2175, -0.4985])
chk(f"({fmt(w1[0], 4)}, {fmt(w1[1], 4)})", True, r"\mathbf{w} \leftarrow (0, 0) - (-0.2175, 0.4985) =")
s1, d1, P1, C1, lp1, lam1, grad1, w2 = step(w1)
OUT["trace"] = {"w1": w1.tolist(), "scores1": s1.tolist(), "d1": d1.tolist(), "P1": P1.tolist(), "C1": C1.tolist(),
                "lam_pair1": lp1.tolist(), "lam1": lam1.tolist(), "grad1": grad1.tolist(), "w2": w2.tolist()}
for k, doc in enumerate(DOCS):
    chk(f"${fmt(s1[k], 4)}$ for {doc}", True, "")
for (a, b), dd, p, c, l in zip(pairs4, d1, P1, C1, lp1):
    chk(f"| ({a}, {b}) | {m4(dd)} | {m4(p)} | {m4(c)} | {m4(l)} |", True, "")
for k, doc in enumerate(DOCS):
    chk(fmt(lam1[k], 4), True, f"| {doc} |")
    # the cells of the row are the pair lambdas of the table above
    assert close(lam1[k], float(np.sum(lp1[I4 == k]) - np.sum(lp1[J4 == k])), 1e-15)
assert abs(float(np.sum(lam1))) < 1e-12
chk(fmt(np.sum(C1), 3), True, "The cost has fallen from 4.159 to")
assert [pairs4[p] for p in range(6) if d1[p] < 0] == [("856", "285")]
chk(f"({fmt(grad1[0], 4)}, {fmt(grad1[1], 4)})", True, r"The gradient is $\sum_a \lambda_a \mathbf{x}_a =")
chk(f"({fmt(w2[0], 4)}, {fmt(w2[1], 4)})", True, "the new weights are $")
s2, d2, P2, C2, lp2, lam2, grad2, w3 = step(w2)
chk(fmt(np.sum(C2), 3), True, "with cost")
say("  order after two steps:", [DOCS[i] for i in T.order_of(s2)], "misordered", int(np.sum(d2 < 0)))
# how many steps until no pair is misordered, and where plain descent is heading
w = w0.copy()
costs, misl, ws = [], [], []          # after update t (index t - 1): cost, misordered pairs, weights
for it in range(1, 5001):
    w = step(w, show=False)[-1]
    s_ = X4 @ w; dd_ = s_[I4] - s_[J4]
    costs.append(float(np.sum(np.logaddexp(0, -dd_))))
    misl.append([pairs4[p] for p in range(6) if dd_[p] <= 0])
    ws.append(w.copy())
ordered = [t for t in range(1, 5001) if not misl[t - 1]]
bad = [t for t in range(1, 5001) if misl[t - 1]]
say("  steps after which all six pairs are ordered: first", ordered[0], "; misordered again from", [t for t in bad if t > ordered[0]][0],
    "to", max(bad), "; pairs misordered then:", sorted({p for t in bad if t > 3 for p in misl[t - 1]}))
say("  cost after 10, 100, 1000, 2000 updates:", [round(costs[k - 1], 4) for k in (10, 100, 1000, 2000)], "w after 2000", np.round(ws[1999], 2))
OUT["trace"]["costs_after"] = {str(k): costs[k - 1] for k in (1, 2, 3, 10, 100, 1000, 2000)}
OUT["trace"]["w2000"] = ws[1999].tolist()
assert ordered[0] == 3 and misl[3] == [] and misl[4] == [] and misl[5] == [("285", "390")]
assert all(misl[t - 1] == [("285", "390")] for t in range(6, 3909)) and all(not misl[t - 1] for t in range(3909, 5001))
assert all(costs[k + 1] < costs[k] for k in range(len(costs) - 1))
assert close(costs[1], float(np.sum(C2)), 1e-12)                      # the cost after update 2 is the step-3 table's
chk("After the third step all six pairs are ordered correctly, but descent does not stay there", True, "")
chk("from step 6 to step 3,908 the pair (285, 390) is misordered again", True, "")
chk("From step 3,909 on, all six pairs are ordered again", True, "")
chk(f"it is {fmt(costs[9], 3)} after 10 steps, {fmt(costs[99], 3)} after 100, {fmt(costs[999], 3)} after 1,000 and "
    f"{fmt(costs[1999], 3)} after 2,000", True, "")
assert costs[1999] > log(2) and misl[1999] == [("285", "390")]
# a misordered pair forces the cost to at least log 2, but not conversely: after update 3 no pair is misordered
# and the cost is far above log 2
assert misl[2] == [] and costs[2] > log(2)
chk(fmt(costs[2], 3), True, "after step 3 every pair was ordered and the cost was")
chk(f"({fmt(ws[1999][0], 2)}, {fmt(ws[1999][1], 2)})", True, "the weights have grown to $")
# the band of directions (a, -b) that order all six pairs: each pair gives a bound on b / a
lo_b, hi_b = -np.inf, np.inf
for p in range(6):
    dx = X4[I4[p]] - X4[J4[p]]                     # need a dx0 - b dx1 > 0
    if dx[1] < 0:
        lo_b = max(lo_b, dx[0] / dx[1])
    else:
        assert dx[1] > 0
        hi_b = min(hi_b, dx[0] / dx[1])
bound = {pairs4[p]: (X4[I4[p]] - X4[J4[p]])[0] / (X4[I4[p]] - X4[J4[p]])[1] for p in range(6) if (X4[I4[p]] - X4[J4[p]])[1] != 0}
assert close(bound[("285", "390")], lo_b, 1e-15) and close(bound[("856", "285")], hi_b, 1e-15)
chk(f"only when ${fmt(lo_b)}\\,a < b < {fmt(hi_b)}\\,a$", True, "")
ratio = lambda t: -ws[t - 1][1] / ws[t - 1][0]
assert all(lo_b < ratio(t) < hi_b for t in (3, 4, 5)) and ratio(6) < lo_b
# are the four documents separable at all?  a direction that orders them: need w.(x_i - x_j) > 0 for all six pairs
sep = None
for k in range(72000):
    u = np.array([math.cos(2 * math.pi * k / 72000), math.sin(2 * math.pi * k / 72000)])
    if np.all((X4[I4] - X4[J4]) @ u > 1e-12):
        sep = u
        break
say("  a direction ordering all six pairs exists:", sep is not None)
OUT["trace"]["separable"] = sep is not None

# ------------------------------------------------------------------ 2. identities
say("== 2. Identities")
rng = np.random.default_rng(790)
for trial in range(200):
    n = int(rng.integers(2, 12))
    y = rng.integers(0, 4, n)
    I, J = np.where(y[:, None] > y[None, :])
    if len(I) == 0:
        continue
    s = rng.normal(0, 2, n)
    sig = float(rng.choice([0.5, 1.0, 2.0]))
    c, lam = T.ranknet(s, I, J, sig)
    assert abs(float(np.sum(lam))) < 1e-10                         # forces balance
    num = np.zeros(n)                                              # numerical derivative of the query cost
    for k in range(n):
        e = np.zeros(n); e[k] = 1e-6
        num[k] = (T.ranknet(s + e, I, J, sig)[0] - T.ranknet(s - e, I, J, sig)[0]) / 2e-6
    assert np.allclose(num, lam, atol=1e-6)
    # factored gradient equals the sum over pairs of pair gradients, for a linear model and for a tanh net
    m = 3
    X = rng.normal(0, 1, (n, m)); w = rng.normal(0, 1, m)
    s = X @ w
    c, lam = T.ranknet(s, I, J, sig)
    lam_pair = -sig / (1 + np.exp(sig * (s[I] - s[J])))
    pair_sum = np.zeros(m)
    for i, j, l in zip(I, J, lam_pair):
        pair_sum += l * (X[i] - X[j])
    assert np.allclose(pair_sum, X.T @ lam, atol=1e-10)
    # cost bounds the number of misordered pairs (ties in score count as misordered)
    mis = int(np.sum(s[I] - s[J] <= 0))
    assert c / log(2) >= mis - 1e-12
    # sigma absorbed: cost at (sigma, w) equals cost at (1, sigma w)
    assert close(T.ranknet(X @ w, I, J, sig)[0], T.ranknet(X @ (sig * w), I, J, 1.0)[0], 1e-10)
say("gradient, zero-sum, factorization, error bound and sigma identities hold on 200 random queries")
# descent with sigma and step eta from w0 equals descent with sigma 1 and step sigma^2 eta from sigma w0, rescaled
D4 = T.Data(X4, Y4, Y4, [np.arange(4)])
wa = T.train_linear(D4, iters=50, lr=0.3, l2=0.0, sigma=2.0, w0=[0.1, -0.2])
wb = T.train_linear(D4, iters=50, lr=0.3 * 4, l2=0.0, sigma=1.0, w0=[0.2, -0.4])
assert np.allclose(2.0 * wa, wb, atol=1e-10)
say("sigma = 2 with step eta gives half the weights of sigma = 1 with step 4 eta:", np.round(wa, 4), np.round(wb, 4))
chk(f"({fmt(wa[0], 4)}, {fmt(wa[1], 4)})", True, "end at $"); chk(f"({fmt(wb[0], 4)}, {fmt(wb[1], 4)})", True, "end at $")
chk(fmt(log(2), 3), True, r"At $s_i = s_j$ it is $\log 2 =")
# worked problems
sp = np.array([0.5, 1.5, 0.0]); yp = np.array([2, 1, 0]); Ip, Jp = np.where(yp[:, None] > yp[None, :])
dp = sp[Ip] - sp[Jp]; Cp = np.logaddexp(0, -dp); lp_ = -1 / (1 + np.exp(dp))
lamp = np.bincount(Ip, weights=lp_, minlength=3) - np.bincount(Jp, weights=lp_, minlength=3)
say("problem 1:", list(zip(Ip + 1, Jp + 1)), np.round(dp, 4), np.round(Cp, 4), np.round(lp_, 4), np.round(lamp, 4), round(float(np.sum(Cp)), 4))
chk(f"The costs are {fmt(Cp[0], 4)}, {fmt(Cp[1], 4)} and {fmt(Cp[2], 4)}, and $\\lambda = ({fmt(lamp[0], 4)},\\ {fmt(lamp[1], 4)},\\ {fmt(lamp[2], 4)})$", True, "")
for (i, j), dd, c, l in zip(zip(Ip + 1, Jp + 1), dp, Cp, lp_):
    dd_ = f"${int(dd)}$" if dd == int(dd) and dd < 0 else fmt(dd, 1)          # -1 is written $-1$
    chk(f"| ({i}, {j}) | {dd_} | {fmt(c, 4)} | ${fmt(l, 4)}$ |", True, "")
chk(f"\\lambda_1 = {fmt(lp_[0], 4)} - {fmt(-lp_[1], 4)} = {fmt(lamp[0], 4)}", True, "")
chk(f"\\lambda_2 = +{fmt(-lp_[0], 4)} - {fmt(-lp_[2], 4)} = {fmt(lamp[1], 4)}", True, "")
chk(f"\\lambda_3 = {fmt(-lp_[1], 4)} + {fmt(-lp_[2], 4)} = {fmt(lamp[2], 4)}", True, "")
chk(f"The total cost is {fmt(np.sum(Cp), 4)}, and ${fmt(np.sum(Cp), 4)}/\\log 2 = {fmt(np.sum(Cp) / log(2), 2)}$", True, "")
assert abs(float(np.sum(lamp))) < 1e-12 and lamp[2] < 0.5605 and abs(lamp[2] - lamp[1]) < 0.02
assert 5 * 95 + 15 * 80 == 1675 and 2 * 1675 == 3350 and 3350 / 100 == 33.5 and 50 * 50 == 2500
chk(f"= {5 * 95} + {15 * 80:,} = {5 * 95 + 15 * 80:,}", True, "")
chk(f"2 \\times {1675:,} = {2 * 1675:,}", True, ""); chk(fmt(3350 / 100, 1), True, "a factored pass 100, a ratio of")
chk(f"50 \\times 50 = {50 * 50:,}", True, ""); chk(f"{2 * 2500:,}/100 = 50 = n/2", True, "")
p3 = 0.5 + log(1 + math.exp(-1)); l3 = 0.5 - 1 / (1 + math.e)
chk(f"The cost is {fmt(p3, 4)}, against {fmt(log(2), 4)} at equal scores, and $\\lambda_{{ij}} = {fmt(l3, 4)}$", True, "")
chk(f"0.5 + {fmt(log(1 + math.exp(-1)), 4)} = {fmt(p3, 4)}", True, "")
chk(f"0.5 - {fmt(1 / (1 + math.e), 4)} = {fmt(l3, 4)}", True, "")
Tp = 12 * 1 + 1 * 3
chk(f"The score is {fmt(2 * Tp / (1.2 + Tp), 4)}, and the derivatives are {fmt(2 * 1.2 / (1.2 + Tp) ** 2, 4)} for the title weight and "
    f"{fmt(3 * 2 * 1.2 / (1.2 + Tp) ** 2, 4)} for the body weight", True, "")
chk(fmt(2 * Tp / (1.2 + Tp), 4), True, r"2 \times 15/16.2 =")
chk(fmt(2 * 1.2 / (1.2 + Tp) ** 2, 6), True, r"2 \times 1.2/16.2^2 =")
chk(fmt(2.4 / 2.2 ** 2, 3), True, r"2.4/2.2^2 ="); assert round((2.4 / 2.2 ** 2) / (2.4 / 16.2 ** 2)) == 54
cf = 2 * 1.2 / (1.2 + Tp) ** 2
assert close((12 * cf) / (3 * cf), 4.0, 1e-12)
chk(f"12 \\times 0.009145 = {fmt(12 * cf, 4)}", True, ""); chk(f"1 \\times 0.0274 = {fmt(3 * cf, 4)}", True, "")
chk(f"$\\eta \\times {fmt(12 * 12 * cf, 3)}$ for the title against $\\eta \\times {fmt(3 * cf, 4)}$", True, "")
chk("fifty-four times larger", round((2.4 / 2.2 ** 2) / (2.4 / 16.2 ** 2)) == 54, "")
assert 4 * 96 + 2 * 94 + 3 * 91 == 845
# second derivative of the pair cost
for dd in (-2.0, 0.0, 0.7):
    for sig in (0.5, 1.0, 2.0):
        f = lambda x: math.log(1 + math.exp(-sig * x))
        num2 = (f(dd + 1e-4) - 2 * f(dd) + f(dd - 1e-4)) / 1e-8
        p = 1 / (1 + math.exp(-sig * dd))
        assert close(num2, sig * sig * p * (1 - p), 1e-5)
# Burges et al. (2005), eq. 5: P_ik from P_ij and P_jk
for pij, pjk in ((0.5, 0.5), (0.8, 0.8), (0.9, 0.3), (1 / 3, 0.6)):
    oij, ojk = log(pij / (1 - pij)), log(pjk / (1 - pjk))
    direct = 1 / (1 + math.exp(-(oij + ojk)))
    formula = pij * pjk / (1 + 2 * pij * pjk - pij - pjk)
    assert close(direct, formula, 1e-12)
    say(f"  P_ij {pij:.4f}, P_jk {pjk:.4f} -> P_ik {formula:.4f}")
chk(fmt(0.8 * 0.8 / (1 + 2 * 0.64 - 1.6), 4), True, "it is $0.64/(1 + 1.28 - 1.6) =")
chk(fmt(0.9 * 0.3 / (1 + 2 * 0.27 - 1.2), 4), True, "0.9 and 0.3 give")
# general target probability: minimum of the pair cost
for pbar in (0.5, 0.75, 1 / 3):
    f = lambda x: -pbar * x + math.log(1 + math.exp(x))
    xs = np.linspace(-5, 5, 200001)
    xm = xs[np.argmin([-pbar * x + np.logaddexp(0, x) for x in xs])]
    assert close(xm, log(pbar / (1 - pbar)), 1e-3)
say("pair cost with target P is minimized at o = log(P / (1 - P))")
chk(fmt(log(3), 4), True, r"scaled score difference of $\log 3 =")

# ------------------------------------------------------------------ 3. Cranfield
say("== 3. Cranfield")
L, cdata, qids = T.cranfield()
ALL = T.cranfield_data(qids)
n_docs, n_pairs = len(ALL.y), len(ALL.I)
say(f"documents {n_docs}, pairs {n_pairs}, ratio 2|I|/n = {2 * n_pairs / n_docs:.2f}; queries with pairs "
    f"{int(np.sum(ALL.pairs_per_query > 0))}; pairs per query median {int(np.median(ALL.pairs_per_query))} max {int(ALL.pairs_per_query.max())}")
chk(f"there are {n_pairs:,} pairs among {n_docs:,} candidates, {2 * n_pairs:,} against {n_docs:,}, a factor of {fmt(2 * n_pairs / n_docs, 1)}",
    n_docs == 22500 and n_pairs == 105334, "")
OUT["cranfield_counts"] = {"docs": n_docs, "pairs": n_pairs}
w_all = T.train_linear(ALL)
w_ref = L.train(cdata, qids, "ranknet")
assert np.allclose(w_all, w_ref, rtol=0, atol=1e-12)
say("factored implementation reproduces ltr_example.train to", float(np.abs(w_all - w_ref).max()))
chk("$10^{-12}$", True, "returns the same weights as `tools/experiments/cranfield/ltr_example.py` to within")
say("weights:", dict(zip(L.FEATURES, np.round(w_all, 2))))
assert fmt(w_all[4], 2) == "2.37" and fmt(w_all[3], 2) == "-2.01"
chk(f"+{fmt(w_all[4], 2)} for title BM25 and −{fmt(-w_all[3], 2)} for query likelihood", True, "")
assert sorted(w_all)[-2] == w_all[4]                     # title BM25 has the second largest weight
chk(f"a weight of +{fmt(w_all[4], 2)}, the second largest of the eight", True, "")


def cran_eval(w_or_fn, test):
    aps, nds = {}, {}
    for q in test:
        s = cdata[q]["X"] @ w_or_fn if isinstance(w_or_fn, np.ndarray) else w_or_fn(cdata[q]["X"])
        order = sorted(range(len(s)), key=lambda i: (-s[i], i))
        r = [cdata[q]["docs"][i] for i in order] + cdata[q]["rest"]
        aps[q] = L.ap(r, L.qrels[q]); nds[q] = L.ndcg(r, L.qrels[q])
    return aps, nds


def folds(seed, k=5):
    rng_ = random.Random(seed); sh = qids[:]; rng_.shuffle(sh)
    for f in range(k):
        test = sh[f::k]; tset = set(test)
        yield [x for x in sh if x not in tset], test


# two-layer net
def net_init(m, h, rng_):
    return {"W": rng_.normal(0, 1 / math.sqrt(m), (h, m)), "b": np.zeros(h), "v": rng_.normal(0, 1 / math.sqrt(h), h)}


def net_score(th, X):
    H = np.tanh(X @ th["W"].T + th["b"])
    return H @ th["v"], H


def net_grad(th, X, H, lam):
    dH = (lam[:, None] * th["v"][None, :]) * (1 - H * H)
    return {"W": dH.T @ X, "b": dH.sum(axis=0), "v": H.T @ lam}


def train_net(data, seed, h=10, iters=400, lr=0.02, valid=None, every=10):
    """Adam on the mean pair cost, full batch. With valid=(Data), returns the parameters at the best validation nDCG@10."""
    rng_ = np.random.default_rng(seed)
    th = net_init(data.X.shape[1], h, rng_)
    mom = {k: np.zeros_like(v) for k, v in th.items()}; var = {k: np.zeros_like(v) for k, v in th.items()}
    best = (-1.0, None, 0)
    npairs = max(len(data.I), 1)
    for it in range(1, iters + 1):
        s, H = net_score(th, data.X)
        c, lam = T.ranknet(s, data.I, data.J)
        g = net_grad(th, data.X, H, lam / npairs)
        for k in th:
            mom[k] = 0.9 * mom[k] + 0.1 * g[k]; var[k] = 0.999 * var[k] + 0.001 * g[k] ** 2
            th[k] = th[k] - lr * (mom[k] / (1 - 0.9 ** it)) / (np.sqrt(var[k] / (1 - 0.999 ** it)) + 1e-8)
        if valid is not None and it % every == 0:
            v = T.nanmean(T.evaluate(valid, net_score(th, valid.X)[0])[0])
            if v > best[0]:
                best = (v, {k: x.copy() for k, x in th.items()}, it)
    return (best[1], best[2]) if valid is not None else (th, iters)


# gradient of the net checked numerically on query 185
D185 = T.cranfield_data(["185"])
th = net_init(8, 10, np.random.default_rng(1))
s, H = net_score(th, D185.X)
c, lam = T.ranknet(s, D185.I, D185.J)
g = net_grad(th, D185.X, H, lam)
for name, idx in (("W", (3, 4)), ("b", (2,)), ("v", (7,))):
    e = 1e-6
    th[name][idx] += e; cp = T.ranknet(net_score(th, D185.X)[0], D185.I, D185.J)[0]
    th[name][idx] -= 2 * e; cm = T.ranknet(net_score(th, D185.X)[0], D185.I, D185.J)[0]
    th[name][idx] += e
    assert close((cp - cm) / (2 * e), g[name][idx], 1e-4 * max(1, abs(g[name][idx])))
say(f"two-layer net: gradient through the lambdas matches the numerical derivative; query 185 has {len(D185.I)} pairs over 100 documents")
cnt185 = np.bincount(D185.y.astype(int), minlength=4)
chk(f"labels 3, 2, 1 and 0 in numbers {cnt185[3]}, {cnt185[2]}, {cnt185[1]} and {cnt185[0]}", cnt185.tolist() == [91, 3, 2, 4], "")
chk(str(len(D185.I)), len(D185.I) == 845, r"3 \times 91 =")
chk(f"{2 * len(D185.I):,} score gradients", True, "the pair-by-pair pass needs")
# the four abstracts of the trace are among query 185's candidates with these labels and (rounded) features
for doc, row, lab_ in zip(DOCS, X4, Y4):
    k = cdata["185"]["docs"].index(doc)
    assert int(cdata["185"]["y"][k]) == lab_ and np.allclose(np.round(cdata["185"]["X"][k, [0, 4]], 3), row), doc
    chk(f"| {doc} | {fmt(row[0], 3)} | {fmt(row[1], 3)} | {lab_} |", True, "")

JSON_PATH = Path(__file__).resolve().parent / "data" / "ranknet.json"
CACHED = "--cached" in sys.argv          # reuse the experiments' results from data/ranknet.json; recompute only the cheap parts


def cranfield_experiments():
    out = {}
    # pair-by-pair stochastic descent against the factored per-query update, fold assignment 0, linear model
    res_sgd = {"pair": [], "query": []}
    evals = {"pair": 0, "query": 0}
    for tr, te in folds(0):
        Dtr = T.cranfield_data(tr)
        for mode in ("pair", "query"):
            rng_ = np.random.default_rng(0)
            w = np.zeros(8)
            for epoch in range(5):
                if mode == "pair":
                    for p_ in rng_.permutation(len(Dtr.I)):
                        i, j = Dtr.I[p_], Dtr.J[p_]
                        xd = Dtr.X[i] - Dtr.X[j]
                        w += 0.01 / (1 + math.exp(float(xd @ w))) * xd
                        evals[mode] += 2
                else:
                    for q in rng_.permutation(Dtr.nq):
                        r = Dtr.rows(q)
                        if Dtr.pairs_per_query[q] == 0:
                            continue
                        lo = Dtr.ptr[q]
                        sel = (Dtr.I >= lo) & (Dtr.I < Dtr.ptr[q + 1])
                        c, lam = T.ranknet(Dtr.X[r] @ w, Dtr.I[sel] - lo, Dtr.J[sel] - lo)
                        w -= 0.01 * (Dtr.X[r].T @ lam)
                        evals[mode] += r.stop - r.start
            res_sgd[mode].append(cran_eval(w, te))
    for mode in ("pair", "query"):
        aps = {}; nds = {}
        for a, n_ in res_sgd[mode]:
            aps.update(a); nds.update(n_)
        out[f"sgd_{mode}"] = {"map": T.mean([aps[q] for q in qids]), "ndcg": T.mean([nds[q] for q in qids]), "evals": evals[mode]}
    # 30 fold assignments: linear (the protocol of ../cranfield/ltr_example.py) and the two-layer net
    runs = {"linear": [], "net": []}
    per0 = {}
    for seed in range(30):
        acc = {"linear": ({}, {}), "net": ({}, {})}
        for tr, te in folds(seed):
            Dtr = T.cranfield_data(tr)
            w = T.train_linear(Dtr)
            a, n_ = cran_eval(w, te); acc["linear"][0].update(a); acc["linear"][1].update(n_)
            th, _ = train_net(Dtr, seed)
            a, n_ = cran_eval(lambda X, th=th: net_score(th, X)[0], te); acc["net"][0].update(a); acc["net"][1].update(n_)
        for mname in runs:
            runs[mname].append((T.mean([acc[mname][0][q] for q in qids]), T.mean([acc[mname][1][q] for q in qids])))
        if seed == 0:
            per0 = {k: v[0] for k, v in acc.items()}
        if seed % 5 == 4:
            say("  seeds done:", seed + 1)
    base_ap = {q: L.ap(L.bm25(L.queries[q])[:1000], L.qrels[q]) for q in qids}
    out["bm25_map"] = T.mean(list(base_ap.values()))
    out["bm25_ndcg"] = T.mean([L.ndcg(L.bm25(L.queries[q])[:1000], L.qrels[q]) for q in qids])
    for mname in runs:
        med, q1, q3 = T.median_iqr([a for a, _ in runs[mname]]); nmed, n1, n3 = T.median_iqr([b for _, b in runs[mname]])
        imp = sum(1 for q in qids if per0[mname][q] > base_ap[q] + 1e-12); har = sum(1 for q in qids if per0[mname][q] < base_ap[q] - 1e-12)
        out[f"cran_{mname}"] = {"map": [med, q1, q3], "ndcg": [nmed, n1, n3], "improved": imp, "harmed": har,
                                "p": T.randtest([base_ap[q] for q in qids], [per0[mname][q] for q in qids]),
                                "runs": [[round(a, 5), round(b, 5)] for a, b in runs[mname]],
                                "ap0": {q: per0[mname][q] for q in qids}}      # per-query AP, fold assignment 0
    out["net_above_linear"] = sum(1 for (a, _), (b, _) in zip(runs["net"], runs["linear"]) if a > b)
    # training-set fit on all queries (capacity)
    th_all, _ = train_net(ALL, 0, iters=400)
    a_all, _ = cran_eval(lambda X: net_score(th_all, X)[0], qids)
    a_lin, _ = cran_eval(w_all, qids)
    out["cran_trainfit"] = {"linear": T.mean(list(a_lin.values())), "net": T.mean(list(a_all.values()))}
    return out


def mq_experiments():
    out = {}
    foldsets = [T.mq2008(k) for k in range(1, 6)]
    skipped = sum(int(np.isnan(T.evaluate(te, te.X[:, 0])[0]).sum()) for _, _, te in foldsets)
    out["mq_counts"] = {"skipped": skipped, "pairs": int(sum(len(te.I) for _, _, te in foldsets))}
    nd, ap, its = [], [], []
    for tr, va, te in foldsets:
        best = (-1, None, 0)
        w = np.zeros(46)
        for it in range(1, 501):
            c, lam = T.ranknet(tr.X @ w, tr.I, tr.J)
            w = w - 10.0 * (tr.X.T @ lam) / len(tr.I)
            if it % 10 == 0:
                v = T.nanmean(T.evaluate(va, va.X @ w)[0])
                if v > best[0]:
                    best = (v, w.copy(), it)
        a, b = T.evaluate(te, te.X @ best[1])
        nd.append(a); ap.append(b); its.append(best[2])
    nd_lin = T.nanmean(np.concatenate(nd))
    out["mq_linear"] = {"ndcg": nd_lin, "map": T.nanmean(np.concatenate(ap)), "iters": its,
                        "perq_ndcg": [None if np.isnan(v) else float(v) for v in np.concatenate(nd)],   # test queries of folds 1-5
                        "perq_ap": [None if np.isnan(v) else float(v) for v in np.concatenate(ap)]}
    single = []
    for k in range(46):
        for sign in (1, -1):
            v = np.concatenate([T.evaluate(te, sign * te.X[:, k])[0] for _, _, te in foldsets])
            single.append((T.nanmean(v), k + 1, sign))
    single.sort(reverse=True)
    out["mq_single"] = single[:5]
    mq_runs = []
    for seed in range(30):
        nd, ap = [], []
        for tr, va, te in foldsets:
            th, it = train_net(tr, seed, iters=300, valid=va)
            a, b = T.evaluate(te, net_score(th, te.X)[0])
            nd.append(a); ap.append(b)
        mq_runs.append((T.nanmean(np.concatenate(nd)), T.nanmean(np.concatenate(ap))))
        if seed % 5 == 4:
            say("  seeds done:", seed + 1)
    out["mq_net"] = {"ndcg": list(T.median_iqr([a for a, _ in mq_runs])), "map": list(T.median_iqr([b for _, b in mq_runs])),
                     "runs": [[round(a, 5), round(b, 5)] for a, b in mq_runs],
                     "above_linear": sum(1 for a, _ in mq_runs if a > nd_lin)}
    return out


if CACHED:
    saved = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    for k in ("sgd_pair", "sgd_query", "cran_linear", "cran_net", "cran_trainfit", "mq_counts", "mq_linear", "mq_single", "mq_net"):
        OUT[k] = saved[k]
    OUT["bm25_map"] = T.mean([L.ap(L.bm25(L.queries[q])[:1000], L.qrels[q]) for q in qids])
    OUT["bm25_ndcg"] = T.mean([L.ndcg(L.bm25(L.queries[q])[:1000], L.qrels[q]) for q in qids])
    OUT["net_above_linear"] = sum(1 for a, b in zip(OUT["cran_net"]["runs"], OUT["cran_linear"]["runs"]) if a[0] > b[0])
    say("(experiments read from data/ranknet.json)")
else:
    say("pair-by-pair against factored, then 30 fold assignments (linear and two-layer net):")
    OUT.update(cranfield_experiments())
    say("== 4. MQ2008")
    OUT.update(mq_experiments())
    JSON_PATH.parent.mkdir(exist_ok=True)
    JSON_PATH.write_text(json.dumps(OUT, indent=0, default=float), encoding="utf-8")

# ---- the experiments' numbers as the page shows them
SG = {"pair": "Pair by pair", "query": "Factored, one update per query"}
for mode in ("pair", "query"):
    r = OUT[f"sgd_{mode}"]
    say(f"  {mode:5s}: MAP {r['map']:.4f} nDCG@10 {r['ndcg']:.4f}; score gradients in 5 passes over 5 folds {int(r['evals']):,}")
    chk(f"| {SG[mode]} | {fmt(r['map'])} | {fmt(r['ndcg'])} | {int(r['evals']):,} |", True, "")
chk(fmt(OUT["sgd_pair"]["evals"] / OUT["sgd_query"]["evals"], 1), True, "the factored run evaluated")
q_with_pairs = int(np.sum(ALL.pairs_per_query > 0))
assert OUT["sgd_query"]["evals"] == 5 * 4 * 100 * q_with_pairs
chk(f"five passes over the {100 * q_with_pairs:,} candidates of the {q_with_pairs} queries that have at least one pair", True, "")
say(f"BM25 alone: MAP {OUT['bm25_map']:.4f} nDCG@10 {OUT['bm25_ndcg']:.4f}")
chk(f"| BM25 alone | {fmt(OUT['bm25_map'])} | {fmt(OUT['bm25_ndcg'])} | |", True, "")
RN = {"linear": "RankNet, linear", "net": "RankNet, two layers"}
for mname in ("linear", "net"):
    r = OUT[f"cran_{mname}"]
    say(f"  {mname:6s} MAP median {r['map'][0]:.4f} IQR {r['map'][1]:.4f}-{r['map'][2]:.4f}; nDCG@10 median {r['ndcg'][0]:.4f} "
        f"IQR {r['ndcg'][1]:.4f}-{r['ndcg'][2]:.4f}; seed 0 improved {r['improved']} harmed {r['harmed']} (p = {r['p']:.3f})")
    chk(f"| {RN[mname]} | {fmt(r['map'][0])} ({fmt(r['map'][1])}–{fmt(r['map'][2])}) | {fmt(r['ndcg'][0])} ({fmt(r['ndcg'][1])}–{fmt(r['ndcg'][2])}) "
        f"| {r['improved']} / {r['harmed']} |", True, "")
assert fmt(OUT["cran_linear"]["map"][0]) == "0.314" and fmt(OUT["cran_linear"]["ndcg"][0]) == "0.384"   # the row of ltr_example.py (learning-to-rank)
dmap = OUT["cran_net"]["map"][0] - OUT["cran_linear"]["map"][0]; dnd = OUT["cran_linear"]["ndcg"][0] - OUT["cran_net"]["ndcg"][0]
cn, cl = OUT["cran_net"], OUT["cran_linear"]
chk(f"median MAP is {fmt(cn['map'][0], 4)} against the linear model's {fmt(cl['map'][0], 4)}, and its median nDCG@10 is "
    f"{fmt(cn['ndcg'][0], 4)} against {fmt(cl['ndcg'][0], 4)}", dmap > 0 and dnd > 0, "")
chk("the two rankings scored within 0.001 of each other",
    abs(OUT["sgd_pair"]["map"] - OUT["sgd_query"]["map"]) < 0.001 and abs(OUT["sgd_pair"]["ndcg"] - OUT["sgd_query"]["ndcg"]) < 0.001, "")
chk("in one run, pair-by-pair and factored training gave rankings within 0.001 of each other",
    abs(OUT["sgd_pair"]["map"] - OUT["sgd_query"]["map"]) < 0.001 and abs(OUT["sgd_pair"]["ndcg"] - OUT["sgd_query"]["ndcg"]) < 0.001, "")
chk("learning rate 0.02, decay rates 0.9 and 0.999", True, "")      # train_net: lr=0.02, 0.9, 0.999
wid = lambda r: r[2] - r[1]
assert wid(OUT["cran_net"]["map"]) > wid(OUT["cran_linear"]["map"]) and wid(OUT["cran_net"]["ndcg"]) > wid(OUT["cran_linear"]["ndcg"])
say(f"  fold assignments in which the net's MAP exceeds the linear model's: {OUT['net_above_linear']} of 30")
chk(f"in {OUT['net_above_linear']} of the 30 fold assignments", True, "")
say(f"  trained and scored on all 225 queries: linear MAP {OUT['cran_trainfit']['linear']:.4f}, net MAP {OUT['cran_trainfit']['net']:.4f}")
chk(f"the linear model reaches a MAP of {fmt(OUT['cran_trainfit']['linear'])} and the network {fmt(OUT['cran_trainfit']['net'])}", True, "")
say("MQ2008: queries without a relevant document:", OUT["mq_counts"]["skipped"], "; pairs:", OUT["mq_counts"]["pairs"])
chk(f"The 784 queries have {OUT['mq_counts']['pairs']:,} pairs in all, and {OUT['mq_counts']['skipped']} queries have no relevant document", OUT["mq_counts"]["skipped"] == 220, "")
chk("so means are over the other 564", True, "")
ml = OUT["mq_linear"]
say(f"  linear RankNet: nDCG@10 {ml['ndcg']:.4f} MAP {ml['map']:.4f} (stopping steps {ml['iters']})")
say("  best single columns by nDCG@10:", [(round(a, 4), k, s_) for a, k, s_ in OUT["mq_single"]])
best1 = OUT["mq_single"][0]
assert best1[2] == 1
chk(f"| Best single feature (column {best1[1]}) | {fmt(best1[0])} | |", True, "")
chk(f"| RankNet, linear | {fmt(ml['ndcg'])} | {fmt(ml['map'])} |", True, "")
r = OUT["mq_net"]
say(f"  two-layer net: nDCG@10 median {r['ndcg'][0]:.4f} IQR {r['ndcg'][1]:.4f}-{r['ndcg'][2]:.4f}; MAP median {r['map'][0]:.4f} "
    f"IQR {r['map'][1]:.4f}-{r['map'][2]:.4f}; seeds above the linear model: {r['above_linear']}")
chk(f"| RankNet, two layers, median of 30 seeds (IQR) | {fmt(r['ndcg'][0])} ({fmt(r['ndcg'][1])}–{fmt(r['ndcg'][2])}) | "
    f"{fmt(r['map'][0])} ({fmt(r['map'][1])}–{fmt(r['map'][2])}) |", True, "")
nets = [a for a, _ in r["runs"]]
chk(f"from {fmt(min(nets))} to {fmt(max(nets))}", True, "over the 30 seeds the network's nDCG@10 ran")
chk({0: "none"}.get(r["above_linear"], str(r["above_linear"])) + " of the 30 seeds", True, "")
chk(f"stopped after {', '.join(str(i) for i in ml['iters'][:-1])} and {ml['iters'][-1]} steps", max(ml["iters"]) <= 100, "")
chk(fmt(ml["ndcg"] - best1[0]), True, "The linear RankNet scored")
chk(f"none of the 30 seeds reached the linear model's {fmt(ml['ndcg'])}", r["above_linear"] == 0, "")
chk("learning rate 10, no weight penalty, up to 500 steps, validation checked every 10", True, "")   # as in mq_experiments()
chk("by Adam, up to 300 steps, from 30 seeded starting points", True, "")
fs = [T.mq2008(k) for k in range(1, 6)]
ntr = sorted({tr.nq for tr, _, _ in fs}); usable = [int(sum(1 for q in range(va.nq) if va.g[va.rows(q)].max() > 0)) for _, va, _ in fs]
chk(f"trains on {ntr[0]} or {ntr[-1]} queries", len(ntr) == 2, "")
chk(f"validation parts of {min(usable)} to {max(usable)} usable queries", True, "")
# ---- added in the fix round (printed after the earlier lines): paired tests and counts the page states
for mname, shown, ctx in (("linear", None, "| 126 / 84 |"), ("net", None, "| 127 / 79 |")):
    pv = OUT[f"cran_{mname}"]["p"]
    assert pv > 0.05
    chk(fmt(pv, 2), True, ctx)
chk("Neither learned model's gain over BM25 was significant there", True, "")
ap_l, ap_n = OUT["cran_linear"]["ap0"], OUT["cran_net"]["ap0"]
dq = [ap_n[q] - ap_l[q] for q in qids]
n_hi, n_lo = sum(1 for x in dq if x > 1e-12), sum(1 for x in dq if x < -1e-12)
p_nl = T.randtest([ap_l[q] for q in qids], [ap_n[q] for q in qids])
say(f"  net against linear, first fold assignment, per-query AP: higher {n_hi}, lower {n_lo}, equal {len(qids) - n_hi - n_lo}; "
    f"paired randomization p = {p_nl:.4f}")
assert (n_hi, n_lo) == (98, 105) and close(p_nl, 0.5097, 1e-4)   # queries in the order of qids, as the tests against BM25
chk(f"higher on {n_hi} queries and lower on {n_lo}", True, "")
chk(fmt(p_nl, 2), True, "a paired randomization test on the difference in MAP gives $p =")
nd_above = sum(1 for a, b in zip(OUT["cran_net"]["runs"], OUT["cran_linear"]["runs"]) if a[1] > b[1])
say(f"  fold assignments in which the net's nDCG@10 exceeds the linear model's: {nd_above} of 30")
assert nd_above == 11
chk(f"and its nDCG@10 in {nd_above}", True, "")
b1 = OUT["mq_single"][0][0]
above1 = [a - b1 for a, _ in OUT["mq_net"]["runs"] if a > b1]
say(f"  MQ2008: net seeds above the best single feature ({b1:.5f}): {len(above1)} of 30, by at most {max(above1):.4f}")
assert len(above1) == 9 and max(above1) < 0.003
chk(f"{len(above1)} of them, by at most 0.003, were above the best single feature", True, "")
chk(f"the network's median, {fmt(r['ndcg'][0])}, is below that optimistic baseline's {fmt(best1[0])}", r["ndcg"][0] < best1[0], "")
report()
