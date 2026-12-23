"""Numbers for the library article learning-from-clicks.

Simulated clicks over the Cranfield judgments under a position-based model that is KNOWN to the script:

    P(click on the document at rank r) = p_r * P(click | examined),   p_r = 1/r for r = 1..20,
    P(click | examined) = 1 for a relevant document and EPS_MINUS for a nonrelevant one (0 unless stated).

Each query's candidates are BM25's top 20 abstracts with the eight features of
tools/experiments/cranfield/ltr_example.py. The production ranker that "logs" the clicks orders the 20 by the
Binary Independence Model feature (other loggers are reported for comparison).

1. Exact expectations (fractions): the loss of Joachims, Swaminathan and Schnabel (2017, eq. 2), the sum of the
   ranks of the relevant documents, for eight single-feature rankers; the expectation of the naive click estimate
   and of the inverse-propensity estimate; the variance of one impression's estimate.
2. Propensity estimation by the swap intervention of Joachims et al. (2017, section 5.3): 200,000 impressions,
   the top document swapped with rank r chosen uniformly (30 seeds).
3. Simulated logs (30 seeds): both estimates from 20,000 impressions, with true and with estimated propensities.
4. Learning (30 seeds): queries split in half; a linear ranker trained on 50,000 impressions of the training half
   by a pairwise logistic loss, unweighted (naive), weighted by 1/p_r (true and estimated), and on the judgments
   themselves; tested on the other half against the judgments. Repeated with noisy clicks (EPS_MINUS = 0.1), with
   the decomposition of the expected noisy objective checked and the weighted ranker's weights compared, and
   repeated without noise with the proximity ranker as the production ranker.
5. The worked problems.
6. Paired randomization tests over the 30 seeds for the comparisons the page makes (ltrlib.randtest), the spread of
   the simulated-log estimates, and the naive estimate's rating of each ranker when it does the logging.

Every number shown on the page is asserted here, and the page is checked to contain it as a whole token (newer
checks also after a stated context on the same line).
Needs ir_datasets and nltk (the repository's .venv Python 3.11). Run from this directory:
    python learning-from-clicks.py            (about two minutes)
Writes data/learning-from-clicks.json for tools/figures/learning-from-clicks.py.
"""
import json
import math
import random
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "cranfield"))

import ltr_example as L                                    # noqa: E402
from cranexp import qrels, ap, ndcg                        # noqa: E402  (means below use math.fsum)
from rankers import half_up, median_iqr                    # noqa: E402
from ltrlib import _token_pattern                          # noqa: E402

PAGE = HERE.parents[2] / "app" / "content" / "library" / "learning-from-clicks.md"
section = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
missing = []
DRAFT = "--draft" in sys.argv          # while writing: report numbers that differ from the text instead of stopping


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
    as a whole token (after the context `ctx` on the same line, when one is given). Signed values are shown with
    a sign: "+1.85", "−0.77"."""
    places = len(shown.split(".")[1]) if "." in shown else 0
    signed = shown[0] in "+−-"
    if isinstance(value, Fr):
        scaled = abs(value) * 10 ** places
        n = math.floor(scaled + Fr(1, 2))
        got = f"{n // 10 ** places:,}" + (f".{n % 10 ** places:0{places}d}" if places else "")
    else:
        got = f"{float(half_up(abs(value), places)):,.{places}f}"
    if value < 0:
        got = "-" + got
    elif signed:
        got = "+" + got
    if DRAFT and got != shown.replace("−", "-"):
        print(f"      DRAFT: computed {got}, written {shown}")
        return
    assert got == shown.replace("−", "-"), (got, shown)
    if section and not on_page(shown, ctx):
        missing.append(shown if ctx is None else f"{shown} after {ctx!r}")


NC = 20
FEATURES = L.FEATURES
data = L.build()
qids = L.qids
Q = len(qids)
X = np.stack([data[q]["X"][:NC] for q in qids])                                # (Q, 20, 8)
REL = np.stack([(data[q]["y"][:NC] > 0) for q in qids])                        # binary relevance of the candidates
P = [Fr(1, r) for r in range(1, NC + 1)]                                       # examination probabilities
Pf = np.array([float(v) for v in P])
SIGN = np.array([1, 1, 1, 1, 1, 1, 1, -1.0])                                   # log length ranks shortest first


def rank_of(score):
    """1-based ranks by decreasing score, ties by candidate (BM25) order."""
    order = np.argsort(-score, axis=1, kind="stable")
    r = np.empty_like(order)
    np.put_along_axis(r, order, np.arange(1, NC + 1)[None, :].repeat(len(score), 0), axis=1)
    return r


RANKS = {f: rank_of(X[:, :, k] * SIGN[k]) for k, f in enumerate(FEATURES)}     # the eight single-feature rankers
LOGGER = "BIM"
out = {}

print("== 1. Exact expectations")
nrel = int(REL.sum())
print(f"candidates: {NC} per query, {Q} queries; relevant among them: {nrel}; queries with none: "
      f"{int((REL.sum(1) == 0).sum())}; mean relevant per query {nrel / Q:.3f}")
chk(nrel, "703")
chk(int((REL.sum(1) == 0).sum()), "20")
chk(Fr(nrel, Q), "3.124")
chk(Q * NC, "4,500")
assert Fr(19, 20) / Fr(1, 20) == 19 and Fr(1, 20) * Fr(19, 20) == Fr(475, 10000)     # the rank-20 variance factors


def exact(logger, eps_minus=Fr(0)):
    """Per ranker: true loss, expected naive estimate, expected IPS estimate, as Fractions (means over queries)."""
    rb = RANKS[logger]
    res = {}
    for f in FEATURES:
        rk = RANKS[f]
        true = naive = ips = Fr(0)
        for q in range(Q):
            for d in range(NC):
                a = Fr(1) if REL[q, d] else eps_minus          # P(click | examined)
                pr = P[rb[q, d] - 1]
                if REL[q, d]:
                    true += int(rk[q, d])
                naive += pr * a * int(rk[q, d])
                ips += pr * a * int(rk[q, d]) / pr
        res[f] = (true / Q, naive / Q, ips / Q)
    return res


ex = exact(LOGGER)
order_true = sorted(FEATURES, key=lambda f: ex[f][0])
order_naive = sorted(FEATURES, key=lambda f: ex[f][1])
print("ranker           true loss   E[naive]   E[IPS]")
for f in order_true:
    t, n, i = ex[f]
    assert i == t                                              # unbiased: exactly, not approximately
    print(f"  {f:16s} {float(t):8.3f}  {float(n):8.3f}  {float(i):8.3f}")
print("order by true loss :", order_true)
print("order by E[naive]  :", order_naive)
shown_true = {"BM25": "21.760", "proximity": "21.844", "title BM25": "22.787", "TF-IDF": "22.827",
              "QL (Dirichlet)": "23.787", "coverage": "26.787", "BIM": "27.129", "log length": "31.880"}
shown_naive = {"BM25": "2.952", "proximity": "3.100", "title BM25": "4.968", "TF-IDF": "3.730",
               "QL (Dirichlet)": "3.352", "coverage": "3.512", "BIM": "3.124", "log length": "8.896"}
for f in FEATURES:
    chk(ex[f][0], shown_true[f])
    chk(ex[f][1], shown_naive[f])
assert order_true.index("BIM") == 6 and order_naive.index("BIM") == 2          # seventh by truth, third by clicks
assert order_true[:2] == ["BM25", "proximity"] == order_naive[:2]
pairs = [(a, b) for i, a in enumerate(FEATURES) for b in FEATURES[i + 1:]]
rev = [(a, b) for a, b in pairs if (ex[a][0] - ex[b][0]) * (ex[a][1] - ex[b][1]) < 0]
print("pairs of rankers ordered differently by truth and by E[naive]:", len(rev), "of", len(pairs), rev)
chk(len(rev), "9")
chk(len(pairs), "28")
# the naive estimate of the logger's own loss is the mean number of relevant candidates, whatever the logger
for lg in FEATURES:
    e2 = exact(lg)
    assert e2[lg][1] == Fr(nrel, Q)
    best_naive = min(FEATURES, key=lambda f: e2[f][1])
    print(f"  logger {lg:16s}: naive estimate of itself {float(e2[lg][1]):.3f}; rank of the logger by E[naive] "
          f"{sorted(FEATURES, key=lambda f: e2[f][1]).index(lg) + 1}, by truth "
          f"{order_true.index(lg) + 1}; best by E[naive]: {best_naive}")
e_title = exact("title BM25")
assert min(FEATURES, key=lambda f: e_title[f][1]) == "title BM25" and order_true.index("title BM25") == 2
chk(e_title["BM25"][1], "4.498")
out["exact"] = {f: [float(v) for v in ex[f]] for f in FEATURES}

# variance of one impression's estimate of the loss of ranker S (clicks at different ranks are independent)
def moments(logger, f):
    rb, rk = RANKS[logger], RANKS[f]
    var_naive = var_ips = Fr(0)
    m_naive = m_ips = Fr(0)
    for q in range(Q):                                          # law of total variance over the random query
        mn = mi = vn = vi = Fr(0)
        for d in range(NC):
            if REL[q, d]:
                pr = P[rb[q, d] - 1]
                r = int(rk[q, d])
                mn += pr * r
                mi += r
                vn += pr * (1 - pr) * r * r
                vi += (1 - pr) / pr * r * r
        m_naive += mn / Q
        m_ips += mi / Q
        var_naive += (vn + mn * mn) / Q
        var_ips += (vi + mi * mi) / Q
    return var_naive - m_naive ** 2, var_ips - m_ips ** 2


vn_bm, vi_bm = moments(LOGGER, "BM25")
vn_bi, vi_bi = moments(LOGGER, "BIM")
print(f"variance of one impression: BM25 naive {float(vn_bm):.2f} IPS {float(vi_bm):.1f}; "
      f"BIM naive {float(vn_bi):.2f} IPS {float(vi_bi):.1f}")
chk(vi_bm, "3,530.5")
chk(vi_bi, "5,381.7")
chk(vn_bm, "24.92")
N_LOG = 20000
se_bm = math.sqrt(float(vi_bm) / N_LOG)
print(f"standard error of the IPS estimate for BM25 from {N_LOG} impressions: {se_bm:.3f}")
chk(se_bm, "0.420")

print("\n== 2. Propensity estimation by swapping rank 1 with rank r")
M_SWAP = 200000
TOPREL = REL[np.arange(Q), np.argmax(RANKS[LOGGER] == 1, axis=1)]              # is the logger's top document relevant?
print(f"the production ranker's top document is relevant for {int(TOPREL.sum())} of {Q} queries")
chk(int(TOPREL.sum()), "57")


def swap_experiment(seed, eps_minus=0.0, m=M_SWAP):
    """Returns estimated p_r / p_1 for r = 1..20 from m impressions: each takes a random query and a random r,
    shows the top document at rank r (and the document of rank r on top) and records a click on it."""
    rng = np.random.default_rng(seed)
    q = rng.integers(0, Q, m)
    r = rng.integers(1, NC + 1, m)
    a = np.where(TOPREL[q], 1.0, eps_minus)
    click = rng.random(m) < Pf[r - 1] * a
    shows = np.bincount(r, minlength=NC + 1)[1:]
    clicks = np.bincount(r, weights=click, minlength=NC + 1)[1:]
    ctr = clicks / shows
    return ctr / ctr[0], clicks


est = np.array([swap_experiment(1000 + s)[0] for s in range(30)])
clk = np.array([swap_experiment(1000 + s)[1] for s in range(30)])
prop_rows = {}
for r, shown in ((1, ("1.000", "1.000", "1.000")), (2, ("0.501", "0.493", "0.506")), (5, ("0.199", "0.192", "0.206")),
                 (10, ("0.099", "0.096", "0.105")), (20, ("0.051", "0.049", "0.053"))):
    med, q1, q3 = median_iqr(est[:, r - 1])
    print(f"  rank {r:2d}: true {1 / r:.3f}  estimate median {med:.4f} IQR {q1:.4f} to {q3:.4f}; clicks median "
          f"{np.median(clk[:, r - 1]):.0f}")
    for v, s in zip((med, q1, q3), shown):
        chk(v, s)
    prop_rows[r] = [med, q1, q3]
relerr = np.abs(est - Pf[None, :]) / Pf[None, :]
print(f"  median relative error at rank 2: {np.median(relerr[:, 1]):.3f}; at rank 20: {np.median(relerr[:, 19]):.3f}")
chk(np.median(relerr[:, 1]), "0.014")
chk(np.median(relerr[:, 19]), "0.055")
chk(np.median(clk[:, 0]), "2,539")
chk(np.median(clk[:, 19]), "130")
out["propensity"] = {"true": Pf.tolist(), "median": np.median(est, 0).tolist(),
                     "q1": np.percentile(est, 25, 0).tolist(), "q3": np.percentile(est, 75, 0).tolist()}

print("\n== 3. Estimates from simulated logs")


def click_counts(rng, queries, n, logger=LOGGER, eps_minus=0.0):
    """Clicks per (query, candidate) from n impressions, each on a uniformly random query of `queries`.
    Clicks at different ranks are independent given the query, so binomial totals are an exact simulation."""
    nq = rng.multinomial(n, np.full(len(queries), 1.0 / len(queries)))
    pr = Pf[RANKS[logger][queries] - 1]
    a = np.where(REL[queries], 1.0, eps_minus)
    return rng.binomial(nq[:, None].repeat(NC, 1), pr * a)


allq = np.arange(Q)
sim = {f: {"naive": [], "ips": [], "ips_hat": []} for f in FEATURES}
wins = {"naive": 0, "ips": 0, "ips_hat": 0}
for seed in range(30):
    rng = np.random.default_rng(seed)
    c = click_counts(rng, allq, N_LOG)
    phat = swap_experiment(1000 + seed)[0]
    pr = Pf[RANKS[LOGGER] - 1]
    ph = phat[RANKS[LOGGER] - 1]
    for f in FEATURES:
        rk = RANKS[f]
        sim[f]["naive"].append(float((c * rk).sum() / N_LOG))
        sim[f]["ips"].append(float((c * rk / pr).sum() / N_LOG))
        sim[f]["ips_hat"].append(float((c * rk / ph).sum() / N_LOG))
    for k in wins:
        wins[k] += sim["BM25"][k][-1] < sim["BIM"][k][-1]       # is BM25 (truly better) estimated better than BIM?
shown_sim = {("BM25", "naive"): ("2.962", "2.940", "2.977"), ("BM25", "ips"): ("21.82", "21.62", "22.14"),
             ("BM25", "ips_hat"): ("22.01", "21.65", "22.44"),
             ("BIM", "naive"): ("3.131", "3.119", "3.151"), ("BIM", "ips"): ("27.26", "26.99", "27.48"),
             ("BIM", "ips_hat"): ("27.36", "27.10", "28.02")}
for f in ("BM25", "BIM"):
    for k in ("naive", "ips", "ips_hat"):
        med, q1, q3 = median_iqr(sim[f][k])
        print(f"  {f:5s} {k:8s} median {med:.4f} IQR {q1:.4f} to {q3:.4f}")
        for v, s in zip((med, q1, q3), shown_sim[(f, k)]):
            chk(v, s)
print("  runs of 30 in which BM25 is estimated better than BIM:", wins)
assert wins == {"naive": 30, "ips": 30, "ips_hat": 30}
# a comparison the naive estimate gets wrong: BIM against title BM25 (true 27.129 against 22.787)
w2 = {k: sum(a < b for a, b in zip(sim["title BM25"][k], sim["BIM"][k])) for k in wins}
print("  runs of 30 in which title BM25 is estimated better than BIM:", w2)
assert w2 == {"naive": 0, "ips": 30, "ips_hat": 30}
out["sim"] = {f: {k: list(median_iqr(v)) for k, v in sim[f].items()} for f in FEATURES}

print("\n== 4. Learning from the clicks")
N_TRAIN = 50000


def train(Xq, wt, iters=300, lr=10.0):
    """Minimize sum_d wt_d sum_{d' != d} log(1 + exp(-(s_d - s_d'))) / (sum of wt * (NC - 1)) over linear scores."""
    w = np.zeros(Xq.shape[2])
    tot = wt.sum() * (NC - 1)
    for _ in range(iters):
        s = Xq @ w
        rho = 1.0 / (1.0 + np.exp(s[:, :, None] - s[:, None, :]))
        gd = -(wt[:, :, None] * rho)
        gs = gd.sum(axis=2) - gd.sum(axis=1)
        w -= lr * np.einsum("qd,qdm->m", gs, Xq) / tot
    return w


def evaluate(w, queries):
    aps, nds, loss = [], [], []
    for qi in queries:
        q = qids[qi]
        s = X[qi] @ w
        order = sorted(range(NC), key=lambda j: (-s[j], j))
        docs = data[q]["docs"]
        r = [docs[j] for j in order] + docs[NC:] + data[q]["rest"]
        aps.append(ap(r, qrels[q]))
        nds.append(ndcg(r, qrels[q]))
        rk = np.empty(NC, int)
        rk[order] = np.arange(1, NC + 1)
        loss.append(float((rk * REL[qi]).sum()))
    return mean(aps), mean(nds), mean(loss)


def learning(eps_minus, logger=LOGGER):
    res = {k: [] for k in ("logger", "naive", "ips", "ips_hat", "full")}
    weights = {k: [] for k in ("naive", "ips", "ips_hat", "full")}
    for seed in range(30):
        sh = list(range(Q))
        random.Random(seed).shuffle(sh)
        tr, te = np.array(sorted(sh[:112])), np.array(sorted(sh[112:]))
        rng = np.random.default_rng(500 + seed)
        c = click_counts(rng, tr, N_TRAIN, logger, eps_minus).astype(float)
        pr = Pf[RANKS[logger][tr] - 1]
        ph = swap_experiment(1000 + seed, eps_minus)[0][RANKS[logger][tr] - 1]
        models = {"naive": train(X[tr], c), "ips": train(X[tr], c / pr), "ips_hat": train(X[tr], c / ph),
                  "full": train(X[tr], REL[tr].astype(float))}
        k = FEATURES.index(logger)
        wl = np.zeros(len(FEATURES))
        wl[k] = SIGN[k]
        res["logger"].append(evaluate(wl, te))
        for name, w in models.items():
            res[name].append(evaluate(w, te))
            if name in weights:
                weights[name].append(w)
    return res, {k: np.median(np.array(v), axis=0) for k, v in weights.items()}


shown_learn = {
    0.0: {"logger": ("0.259", "0.302", "27.2"), "naive": ("0.299", "0.363", "22.7"), "ips": ("0.305", "0.378", "20.4"),
          "ips_hat": ("0.305", "0.378", "20.4"), "full": ("0.306", "0.377", "20.4")},
    0.1: {"logger": ("0.259", "0.302", "27.2"), "naive": ("0.289", "0.347", "24.1"), "ips": ("0.308", "0.379", "20.4"),
          "ips_hat": ("0.308", "0.380", "20.3"), "full": ("0.306", "0.377", "20.4")}}
out["learning"] = {}
all_wts = {}
all_res = {}                                                                   # per-seed results, for the tests of section 6
for eps in (0.0, 0.1):
    res, wts = learning(eps)
    all_wts[eps] = wts
    all_res[eps] = res
    print(f"  clicks on examined nonrelevant documents with probability {eps}:")
    out["learning"][str(eps)] = {}
    for name in ("logger", "naive", "ips", "ips_hat", "full"):
        arr = np.array(res[name])
        meds = [median_iqr(arr[:, j]) for j in range(3)]
        print(f"    {name:8s} MAP {meds[0][0]:.4f} ({meds[0][1]:.4f} to {meds[0][2]:.4f})  nDCG@10 {meds[1][0]:.4f} "
              f"({meds[1][1]:.4f} to {meds[1][2]:.4f})  loss {meds[2][0]:.3f} ({meds[2][1]:.3f} to {meds[2][2]:.3f})")
        for j, s in enumerate(shown_learn[eps][name]):
            chk(meds[j][0], s)
        out["learning"][str(eps)][name] = [list(m) for m in meds]
        if eps == 0.0 and name in ("naive", "ips"):           # the spread of test MAP over the 30 runs
            lo, hi = {"naive": ("0.292", "0.313"), "ips": ("0.297", "0.316")}[name]
            ctx = {"naive": "for the weighted ranker and from",
                   "ips": "interquartile ranges of test MAP over the 30 runs are from"}[name]
            chk(meds[0][1], lo, ctx=ctx)
            chk(meds[0][2], hi, ctx=ctx)
    for name in ("naive", "ips", "ips_hat", "full"):
        print(f"    median weights {name:7s}:", ", ".join(f"{n} {v:+.2f}" for n, v in zip(FEATURES, wts[name])))
    if eps == 0.0:
        chk(wts["naive"][2], "3.22")
        assert int(np.argmax(wts["naive"])) == 2 and abs(wts["full"][2]) < 0.1     # BIM: largest naive weight
        gap = np.median(np.array(res["ips"])[:, 0]) - np.median(np.array(res["naive"])[:, 0])
        chk(gap, "0.006")
        chk(wts["ips"][2], "0.06")
        chk(wts["ips_hat"][2], "0.09", ctx="clicks, weighted by estimated $p_r$")
        chk(wts["full"][2], "0.04")
        diffs = np.array(res["ips"])[:, 0] - np.array(res["naive"])[:, 0]
        print("    seeds in which IPS has the higher test MAP than naive:", int((diffs > 0).sum()))
        chk(int((diffs > 0).sum()), "23")
        dfull = np.abs(np.array(res["ips"])[:, 0] - np.array(res["full"])[:, 0])
        print(f"    largest |MAP(IPS) - MAP(full information)| over the seeds: {dfull.max():.4f}")
        chk(dfull.max(), "0.004")
    else:
        diffs = np.array(res["ips"])[:, 0] - np.array(res["naive"])[:, 0]
        print("    seeds in which IPS has the higher test MAP than naive:", int((diffs > 0).sum()))
        chk(int((diffs > 0).sum()), "29")

# what the noise does to the weighted ranker's weights: median weights with and without noise
for k, (with_noise, without) in {"BM25": ("+1.85", "+3.74"), "QL (Dirichlet)": ("−0.77", "−1.57"),
                                 "coverage": ("−0.64", "−1.34")}.items():
    j = FEATURES.index(k)
    chk(all_wts[0.1]["ips"][j], with_noise, ctx="median weights of the weighted ranker")
    chk(all_wts[0.0]["ips"][j], without, ctx="median weights of the weighted ranker")
ratios = [all_wts[0.1]["ips"][j] / all_wts[0.0]["ips"][j] for j in (0, 3, 5)]
print("  ratio of the weighted ranker's median weights with and without noise (BM25, QL, coverage):",
      [round(v, 3) for v in ratios])
assert all(0.45 < v < 0.55 for v in ratios)
chk(out["learning"]["0.0"]["ips"][0][0], "0.305", ctx="the weighted ranker's median MAP was")
chk(out["learning"]["0.1"]["ips"][0][0], "0.308", ctx="the weighted ranker's median MAP was")
# the noise term of the objective, l(x) + l(-x) = log2(2 + 2 cosh x): 2 at x = 0, growing with |x|, symmetric
lb = lambda x: math.log2(1 + math.exp(-x))                                  # noqa: E731
for x in (0.0, 0.3, 1.0, 2.5):
    assert abs(lb(x) + lb(-x) - math.log2(2 + 2 * math.cosh(x))) < 1e-12
assert lb(0) + lb(-0.0) == 2 and lb(1) + lb(-1) < lb(2) + lb(-2)
# the expected weighted objective under noise is (eps+ - eps-) times the full-information objective plus eps- times
# the sum over unordered pairs of l(x) + l(-x), for any scores (checked on random linear scores, one query set)
rq = np.random.default_rng(7)
for _ in range(5):
    s = X @ rq.normal(size=len(FEATURES))
    diff = s[:, :, None] - s[:, None, :]                                     # s_d - s_d'
    lmat = np.log2(1 + np.exp(-diff))
    np.einsum("qii->qi", lmat)[:] = 0.0                                      # d' != d
    alpha = np.where(REL, 1.0, 0.1)                                          # eps+ = 1, eps- = 0.1
    lhs = math.fsum((alpha[:, :, None] * lmat).ravel())                      # sum_d alpha(d) sum_d' l(s_d - s_d')
    full = math.fsum((REL[:, :, None] * lmat).ravel())
    iu = np.triu_indices(NC, 1)
    sym = math.fsum((lmat[:, iu[0], iu[1]] + lmat[:, iu[1], iu[0]]).ravel())
    assert abs(lhs - (0.9 * full + 0.1 * sym)) < 1e-9 * lhs
# trained to convergence on the expected objective itself (weights rel(d) + eps- (1 - rel(d)), no sampled clicks,
# 3,000 steps) on the first run's training queries, the BM25 weight is halved too: the noise term, not slow training
sh0 = list(range(Q))
random.Random(0).shuffle(sh0)
tr0 = np.array(sorted(sh0[:112]))
w_exp = {e: train(X[tr0], (REL[tr0] + e * (~REL[tr0])).astype(float), iters=3000) for e in (0.0, 0.1)}
print("  expected objective, first split, 3,000 steps: BM25 weight", {e: round(float(w[0]), 3) for e, w in w_exp.items()})
chk(w_exp[0.0][0], "4.38", ctx="the BM25 weight is")
chk(w_exp[0.1][0], "1.98", ctx="the BM25 weight is")
# converged: twice as many steps change no weight by more than 0.001
w_exp2 = {e: train(X[tr0], (REL[tr0] + e * (~REL[tr0])).astype(float), iters=6000) for e in (0.0, 0.1)}
assert all(np.max(np.abs(w_exp2[e] - w_exp[e])) < 1e-3 for e in (0.0, 0.1))
# the noise term does not rescale the weights: the factor differs between features (expected objective)
fac = {f: float(w_exp[0.1][j] / w_exp[0.0][j]) for j, f in enumerate(FEATURES)}
print("  expected objective: weights without noise", dict(zip(FEATURES, np.round(w_exp[0.0], 3))))
print("                      weights with noise   ", dict(zip(FEATURES, np.round(w_exp[0.1], 3))))
print("                      factor with/without  ", {f: round(v, 3) for f, v in fac.items()})
cosE = float(w_exp[0.0] @ w_exp[0.1] / math.sqrt(math.fsum(w_exp[0.0] ** 2) * math.fsum(w_exp[0.1] ** 2)))
print(f"                      cosine between the two weight vectors {cosE:.4f}")
# and in the training runs: the weighted ranker's median weights with and without noise
facR = {f: float(all_wts[0.1]["ips"][j] / all_wts[0.0]["ips"][j]) for j, f in enumerate(FEATURES)}
print("  training runs, median weights: factor with/without", {f: round(v, 3) for f, v in facR.items()})
# phi(x) = l(x) + l(-x) is even with phi'(x) of the sign of x, so x phi'(x) >= 0: the noise term's gradient has a
# nonnegative inner product with w (checked numerically on a grid)
phi = lambda x: lb(x) + lb(-x)                                               # noqa: E731
for x in np.linspace(-6, 6, 241):
    dphi = (phi(x + 1e-6) - phi(x - 1e-6)) / 2e-6
    assert x * dphi >= -1e-9
chk(fac["BM25"], "0.45", ctx="the BM25 weight is 4.38 without noise and 1.98 with it, a factor of")
chk(fac["TF-IDF"], "0.18", ctx="In the same minimization the factor is")
chk(fac["title BM25"], "0.55", ctx="In the same minimization the factor is 0.18 for TF-IDF and")
assert min(fac, key=fac.get) == "TF-IDF" and sorted(fac, key=fac.get)[-2:] == ["title BM25", "log length"]
assert fac["log length"] > 1 and all(0 < v < 1 for f, v in fac.items() if f != "log length")
chk(w_exp[0.0][7], "0.04", ctx="the small weight on log length grows, from")
chk(w_exp[0.1][7], "0.13", ctx="the small weight on log length grows, from 0.04 to")
chk(cosE, "0.990", ctx="the cosine between the two converged weight vectors is")
assert FEATURES[7] == "log length" and FEATURES[2] == "BIM"
rest = {f: v for f, v in facR.items() if f != "BIM"}
assert abs(all_wts[0.0]["ips"][2]) < 0.1 and abs(all_wts[0.1]["ips"][2]) < 0.1        # BIM near zero in both
assert min(rest, key=rest.get) == "proximity" and max(rest, key=rest.get) == "title BM25"
chk(rest["proximity"], "0.44", ctx="the factors run from")
chk(rest["title BM25"], "0.61", ctx="the factors run from 0.44 on proximity to")
assert all(0 < v < 1 for v in rest.values())
assert on_page("doubling them changes no weight by as much as 0.001", "to convergence (3,000 steps;")

# a production ranker closer to the best: the same experiment logged by the proximity ranker (second by true loss)
res_p, _ = learning(0.0, logger="proximity")
gap_p = np.median(np.array(res_p["ips"])[:, 0]) - np.median(np.array(res_p["naive"])[:, 0])
wins_p = int(((np.array(res_p["ips"])[:, 0] - np.array(res_p["naive"])[:, 0]) > 0).sum())
print(f"  logged by proximity: median MAP naive {np.median(np.array(res_p['naive'])[:, 0]):.4f}, weighted "
      f"{np.median(np.array(res_p['ips'])[:, 0]):.4f}; gap {gap_p:.4f}; weighted higher in {wins_p} of 30")
out["learning"]["proximity logger"] = {k: np.median(np.array(v), axis=0).tolist() for k, v in res_p.items()}
assert order_true.index("proximity") == 1
chk(wins_p, "8", ctx="the weighted ranker had the higher test MAP in only")
mp = {k: [median_iqr(np.array(res_p[k])[:, j]) for j in range(3)] for k in ("logger", "naive", "ips")}
for k in ("logger", "naive", "ips"):
    print(f"    proximity logger, {k:6s}: MAP {mp[k][0][0]:.4f} ({mp[k][0][1]:.4f} to {mp[k][0][2]:.4f})  nDCG@10 "
          f"{mp[k][1][0]:.4f} ({mp[k][1][1]:.4f} to {mp[k][1][2]:.4f})  loss {mp[k][2][0]:.3f} ({mp[k][2][1]:.3f} to {mp[k][2][2]:.3f})")
out["learning"]["proximity logger, median and IQR"] = {k: [list(m) for m in v] for k, v in mp.items()}
chk(mp["ips"][0][0], "0.306", ctx="and its median MAP,")
chk(mp["naive"][0][0], "0.311", ctx="was below the unweighted ranker's")
# interquartile ranges of test MAP in this rerun
iq = "interquartile ranges of test MAP in this rerun are from"
chk(mp["ips"][0][1], "0.297", ctx=iq)
chk(mp["ips"][0][2], "0.316", ctx=iq + " 0.297 to")
chk(mp["naive"][0][1], "0.302", ctx=iq)
chk(mp["naive"][0][2], "0.318", ctx=iq)
# the production ranker alone scores the same median MAP as the weighted ranker, at three places
assert half_up(mp["logger"][0][0], 3) == half_up(mp["ips"][0][0], 3)
chk(mp["logger"][0][0], "0.306", ctx="the same as the production ranker's own")
# nDCG@10 reversed too; on the true loss R(f) (lower is better) the weighted ranker is still ahead
assert mp["ips"][1][0] < mp["naive"][1][0] and mp["ips"][2][0] < mp["naive"][2][0]
chk(mp["ips"][1][0], "0.378", ctx="Its median nDCG@10 was also lower,")
chk(mp["naive"][1][0], "0.381", ctx="Its median nDCG@10 was also lower, 0.378 against")
chk(mp["ips"][2][0], "20.3", ctx="it was still ahead, with a median of")
chk(mp["naive"][2][0], "20.8", ctx="it was still ahead, with a median of")

# with noise the expected IPS estimate is an affine function of the true loss (exact check)
EPS = Fr(1, 10)
exn = exact(LOGGER, EPS)
for f in FEATURES:
    assert exn[f][2] == (1 - EPS) * ex[f][0] + EPS * Fr(NC * (NC + 1), 2)
print(f"\nwith eps- = 1/10: E[IPS] = 0.9 * true + 0.1 * {NC * (NC + 1) // 2} for all eight rankers (exact); e.g. BM25 "
      f"{float(exn['BM25'][2]):.3f}")
chk(exn["BM25"][2], "40.584")
chk(NC * (NC + 1) // 2, "210")

print("\n== 5. Worked problems")
# Problem 1: three documents, logger shows a, b, c; p = 1, 1/2, 1/4; a and c relevant
p3 = [Fr(1), Fr(1, 2), Fr(1, 4)]
relv = {"a": 1, "b": 0, "c": 1}
shown_rank = {"a": 1, "b": 2, "c": 3}
new_rank = {"c": 1, "a": 2, "b": 3}
true_new = sum(new_rank[d] * relv[d] for d in relv)
true_old = sum(shown_rank[d] * relv[d] for d in relv)
naive_new = sum(p3[shown_rank[d] - 1] * new_rank[d] * relv[d] for d in relv)
naive_old = sum(p3[shown_rank[d] - 1] * shown_rank[d] * relv[d] for d in relv)
print("P1: true loss old", true_old, "new", true_new, "; E[naive] old", naive_old, "new", naive_new)
assert (true_old, true_new) == (4, 3) and (naive_old, naive_new) == (Fr(7, 4), Fr(9, 4))
# distribution of the IPS estimate for the new ranking: click on a (prob 1) contributes 2/1, on c (prob 1/4) 1/(1/4)
vals = {Fr(2): Fr(3, 4), Fr(6): Fr(1, 4)}
m1 = sum(v * pr for v, pr in vals.items())
var = sum(v * v * pr for v, pr in vals.items()) - m1 ** 2
assert m1 == 3 and var == 3
# Problem 2: swap estimate
ctr1, ctr4 = Fr(300, 1000), Fr(81, 1000)
assert ctr4 / ctr1 == Fr(27, 100)
chk(ctr4 / ctr1, "0.27")
se = math.sqrt(1 / 81 - 1 / 1000 + 1 / 300 - 1 / 1000)       # delta method for a ratio of two binomial proportions
print(f"P2: estimate {float(ctr4 / ctr1):.2f}, relative standard error {se:.3f}")
chk(se, "0.117")
rs = np.random.default_rng(42)
ratio = (rs.binomial(1000, 0.081, 200000) / 1000) / (rs.binomial(1000, 0.3, 200000) / 1000)
assert abs(ratio.std() / 0.27 - se) < 0.003                 # the first-order formula against 200,000 simulated ratios
# Problem 3: noise. One query, 4 documents, ranks under S: relevant at ranks 1 and 3
n4, rel_ranks = 4, [1, 3]
true4 = sum(rel_ranks)
for e_minus in (Fr(1, 10), Fr(1, 4)):
    exp_ips = sum((1 if r in rel_ranks else e_minus) * r for r in range(1, n4 + 1))
    assert exp_ips == (1 - e_minus) * true4 + e_minus * Fr(n4 * (n4 + 1), 2)
    print(f"P3: eps- {e_minus}: E[IPS] = {float(exp_ips)}")
chk((1 - Fr(1, 10)) * 4 + Fr(1, 10) * 10, "4.6")
# Problem 4: clipping. propensity 1/20 clipped at 1/10: estimate of a relevant document's rank contribution is halved
assert Fr(1, 20) / Fr(1, 10) == Fr(1, 2)
r20 = RANKS[LOGGER] == 20
print("P4: relevant documents shown at rank 20 by the logger:", int((REL & r20).sum()))
chk(int((REL & r20).sum()), "19")
term_var = Fr(20) ** 2 * Fr(1, 20) * Fr(19, 20)
clip_var = Fr(10) ** 2 * Fr(1, 20) * Fr(19, 20)
assert term_var == 19 and clip_var == Fr(19, 4) and Fr(10) * Fr(1, 20) == Fr(1, 2)
chk(clip_var, "4.75")

print("\n== 6. Paired tests, spreads and every logger's self-rating")
from ltrlib import randtest                                                  # noqa: E402


def ptest(a, b, j):
    """Paired randomization test (20,000 sign assignments, seed 1) of column j (0 MAP, 1 nDCG@10, 2 loss)."""
    return randtest([float(v[j]) for v in a], [float(v[j]) for v in b])


R0, R1 = all_res[0.0], all_res[0.1]
tests = {
    "no noise, weighted (true p) against full information, MAP": (ptest(R0["full"], R0["ips"], 0), "0.56",
                                                                   "finds no difference in MAP ($p ="),
    "no noise, weighted (true p) against unweighted, MAP": (ptest(R0["naive"], R0["ips"], 0), "0.003",
                                                             "paired randomization test, $p ="),
    "no noise, weighted (estimated p) against unweighted, MAP": (ptest(R0["naive"], R0["ips_hat"], 0), "0.005",
                                                                  "the loss; $p ="),
    "proximity logger, weighted against unweighted, MAP": (ptest(res_p["naive"], res_p["ips"], 0), "0.008",
                                                            "puts the reversal at $p ="),
    "proximity logger, weighted against the production ranker, MAP": (ptest(res_p["logger"], res_p["ips"], 0), "0.60",
                                                                       "and the production ranker ($p ="),
    "proximity logger, weighted against unweighted, nDCG@10": (ptest(res_p["naive"], res_p["ips"], 1), "0.057",
                                                                "does not separate from chance ($p ="),
    "proximity logger, weighted against unweighted, loss": (ptest(res_p["naive"], res_p["ips"], 2), "0.0006",
                                                             "(lower is better; $p ="),
    "weighted (true p) with noise against without, MAP": (ptest(R0["ips"], R1["ips"], 0), "0.003",
                                                           "in 23 of the 30 runs (paired randomization test, $p ="),
}
for name, (pv, shown, ctx) in tests.items():
    print(f"  {name}: p = {pv:.5f}")
    chk(pv, shown, ctx=ctx)
small = {"no noise, weighted against unweighted, nDCG@10": ptest(R0["naive"], R0["ips"], 1),
         "no noise, weighted against unweighted, loss": ptest(R0["naive"], R0["ips"], 2),
         "noise, weighted against unweighted, MAP": ptest(R1["naive"], R1["ips"], 0)}
for name, pv in small.items():
    print(f"  {name}: p = {pv:.5f}")
    assert pv < 0.001
assert on_page("below 0.001 for nDCG@10 and the loss", "paired randomization test, $p = 0.003$ for MAP and")
assert on_page("below 0.001)", "has the higher MAP in 29 of 30 runs (paired randomization test, $p$")
assert on_page("20,000 random sign assignments")
up = int(sum(b[0] > a[0] for a, b in zip(R0["ips"], R1["ips"])))
print(f"  runs in which the weighted ranker's MAP is higher with noise than without: {up} of 30")
chk(up, "23", ctx="It was higher with noise in")
# the spread of the 30 simulated-log estimates of BM25's loss (standard deviation, ddof = 1)
sd_ips = float(np.std(sim["BM25"]["ips"], ddof=1))
sd_hat = float(np.std(sim["BM25"]["ips_hat"], ddof=1))
print(f"  standard deviation of the 30 weighted estimates of BM25's loss: true p {sd_ips:.4f}, estimated p {sd_hat:.4f}")
chk(sd_ips, "0.41", ctx="the standard deviation of the 30 weighted estimates is")
chk(sd_hat, "0.62", ctx="a standard deviation of")
above = {f: int(sum(h > t for h, t in zip(sim[f]["ips_hat"], sim[f]["ips"]))) for f in ("BM25", "BIM")}
print("  runs in which the estimate with estimated propensities is above the one with true propensities:", above)
assert above == {"BM25": 22, "BIM": 22}
chk(above["BM25"], "22", ctx="was higher than the one with true propensities in")
# the naive estimate's rating of each ranker when that ranker does the logging
self_rank = {}
for lg in FEATURES:
    e2 = exact(lg)
    self_rank[lg] = sorted(FEATURES, key=lambda f: e2[f][1]).index(lg) + 1
print("  rank of each logger by the expected naive estimate of its own log:", self_rank)
assert sorted(f for f, k in self_rank.items() if k == 1) == sorted(["BM25", "proximity", "title BM25", "TF-IDF"])
assert max(self_rank.values()) == 3 and self_rank["log length"] == 2 and order_true[-1] == "log length"
assert on_page("four of them (BM25, proximity, title BM25 and TF-IDF) are then rated best of the eight")
assert on_page("none is rated below third")
assert on_page("is rated second when it does the logging")
print("checks passed")

d = HERE / "data"
d.mkdir(exist_ok=True)
(d / "learning-from-clicks.json").write_text(json.dumps(out, indent=0), encoding="utf-8")
if section and missing:
    raise SystemExit(f"numbers not found on the page: {missing}")
if not section:
    print("page not written yet; numbers not checked against it")
