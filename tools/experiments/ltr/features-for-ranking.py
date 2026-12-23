"""Numbers for the library article `features-for-ranking`.

1. LETOR 4.0 MQ2008 as a catalogue: counts, the released files against the documented feature list
   (which columns behave as BM25 scores, which as language-model scores, which are constant), the query-only
   features, and the released normalization recomputed (per-query min-max).
2. Why normalize within a query: the spread of raw scores between queries on MQ2008 and Cranfield; exact
   checks of the three invariance results proved on the page.
3. Normalization experiment on MQ2008's five predefined folds: a linear RankNet and gradient-boosted
   regression trees on raw, globally standardized, log-scaled and per-query normalized features.
4. Feature importance in tree ensembles: a six-document tree by hand (fractions), the identity that the split
   gains of a tree add up to the squared error it removes, split-gain and permutation importance of a boosted
   model on MQ2008 (permuting within queries and across them, 30 seeds), and a duplicated feature.
5. The worked problems.

6. The numbers of the part page Learning to Rank Methods (learning-to-rank-methods.md).

NumPy only; either Python. Reads data/ranknet.json and data/ranking-svm.json (Cranfield's top BM25 scores, the
RankNet and Ranking SVM results it quotes), so run it after ranknet.py and ranking-svm.py; for the part page it
also reads the MQ2008 results in data/lambdarank-and-lambdamart.json and data/listwise-losses.json.
About 10 minutes (619 s under Python 3.13 on the shared machine); --cached reuses the long runs.
    python features-for-ranking.py      Writes data/features-for-ranking.json.
"""
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np

import ltrlib as T
from ltrlib import fmt, close

chk, report = T.page_checker("features-for-ranking")
OUT = {}
HERE = Path(__file__).resolve().parent


def say(*a):
    print(*a)
    sys.stdout.flush()


# ------------------------------------------------------------------ 1. the catalogue
say("== 1. MQ2008 as released")
letor, d, groups = T.mq2008_all()
R, X, y, qid = d["Xraw"], d["X"], d["y"], d["qid"]
N, m = X.shape
sizes = np.array([len(v) for v in groups.values()])
say(f"rows {N}, features {m}, queries {len(groups)}; labels {np.bincount(y).tolist()}; documents per query min {sizes.min()} median {int(np.median(sizes))} max {sizes.max()}")
chk(f"{len(groups)} queries and {N:,} judged query-document rows", N == 15211 and len(groups) == 784, "")
lab = np.bincount(y)
chk(f"labels 0, 1 and 2 on {lab[0]:,}, {lab[1]:,} and {lab[2]:,} rows", lab.tolist() == [12279, 2001, 931], "")
assert sizes.min() == 5 and int(np.median(sizes)) == 8 and sizes.max() == 121
chk(f"between {sizes.min()} and {sizes.max()} judged documents, with a median of {int(np.median(sizes))}", True, "")
norel = sum(1 for idx in groups.values() if y[idx].max() == 0)
chk(f"For {norel} queries every label is 0", norel == 220, "")
say("queries with fewer than 10 documents:", int((sizes < 10).sum()), "; with exactly 8:", int((sizes == 8).sum()))
OUT["sizes"] = {"lt10": int((sizes < 10).sum())}
chk(f"{int((sizes < 10).sum())} of the 784 queries have fewer than ten", True, "")
# the part page's description of the data
chkT, reportT = T.page_checker("learning-to-rank-methods")
chkT(f"{len(groups)} web queries with {N:,} judged query-document pairs, {m} features", True, "")

# the released normalization is per-query min-max of the "min" version
worst = 0.0
for idx in groups.values():
    r = R[idx]; lo = r.min(axis=0); span = r.max(axis=0) - lo
    n_ = np.where(span > 0, (r - lo) / np.where(span > 0, span, 1.0), 0.0)
    worst = max(worst, float(np.abs(n_ - X[idx]).max()))
say("largest difference between per-query min-max of the raw file and the normalized file:", worst)
assert worst <= 5e-7 + 1e-12   # the files print six decimals
chk("0.0000005", True, "to within")

# which columns are what: a BM25 score of a stream is zero exactly when the stream has no query term
tf_cols = {"body": 0, "anchor": 1, "title": 2, "URL": 3, "whole document": 4}
agree = np.array([[float(((R[:, c] == 0) == (R[:, s] == 0)).mean()) for s in tf_cols.values()] for c in range(20, 40)])
neg = np.array([float((R[:, c] < 0).mean()) for c in range(20, 40)])
say("columns 21-40: share of negative values, and the stream whose zero pattern they match exactly")
found = {}
for c in range(20, 40):
    exact = [name for (name, s), a in zip(tf_cols.items(), agree[c - 20]) if a == 1.0]
    say(f"  column {c + 1:2d} documented as {letor.FEATURE_NAMES[c]:26s} negative {neg[c - 20]:.3f}  zero exactly with TF of: {exact}")
    if exact:
        found[c + 1] = exact[0]
assert found == {21: "body", 25: "anchor", 29: "title", 33: "URL", 37: "whole document"}
for c in (22, 23, 24, 26, 27, 28, 30, 31, 32, 34, 35, 36, 38, 39, 40):
    assert neg[c - 21] > 0.9 and float(R[:, c - 1].max()) <= 0
chk("90%", all(neg[c - 21] > 0.9 for c in (22, 23, 24, 26, 27, 28, 30, 31, 32, 34, 35, 36, 38, 39, 40)), "negative on more than")
for c in (25, 29):
    assert float(R[:, c - 1].min()) >= 0
OUT["bm25_cols"] = found
chk("columns 21, 25, 29, 33 and 37 are zero on exactly the rows", True, "")
say("  share of negative values in columns 21, 33, 37:", [round(float(neg[c - 21]), 4) for c in (21, 33, 37)])
# columns 41-46
for c in range(40, 46):
    col = R[:, c]
    say(f"  column {c + 1} documented as {letor.FEATURE_NAMES[c]:24s} min {col.min():g} max {col.max():g} distinct {len(np.unique(col))} "
        f"integers only {bool(np.all(col == np.round(col)))} zeros {float((col == 0).mean()):.3f}")
assert len(np.unique(R[:, 42])) == 1 and R[0, 42] == 0
assert not np.all(R[:, 43] == np.round(R[:, 43])) and R[:, 44].max() == 33032 and R[:, 41].min() == 6 and R[:, 40].max() == 26
# columns 43 (outlinks), 44 (slashes) and 45 (URL length) as documented
chk(f"{int(R[:, 44].max()):,}", True, "documented as the length of the URL has a maximum of")
chk(fmt(100 * float((R[:, 44] == 0).mean()), 0) + "%", True, "and is zero on")
chk("11,508.3", close(R[:, 43].max(), 11508.3, 1e-6), "non-integer values up to")
# query-only features: the five IDF columns
const_q = [all(len(np.unique(R[idx, c])) == 1 for idx in groups.values()) for c in range(5, 10)]
say("IDF columns 6-10 constant within every query:", const_q, "; all zero after normalization:", [bool(np.all(X[:, c] == 0)) for c in range(5, 10)])
assert all(const_q) and all(np.all(X[:, c] == 0) for c in range(5, 10))
dead = [c + 1 for c in range(m) if np.all(X[:, c] == 0)]
say("columns that are zero everywhere in the normalized file:", dead)
OUT["dead"] = dead
chk("six columns of the normalized file are zero throughout", dead == [6, 7, 8, 9, 10, 43], "")
negidf = float((R[:, 5] < 0).mean())
say("share of rows with a negative IDF sum in column 6:", round(negidf, 4), "minimum", R[:, 5].min())
chk(fmt(100 * negidf, 1) + "% of rows", 0 < negidf < 0.01, "is negative on")
# one query in full: the smallest query whose labels are not all zero, first in file order
q0 = next(q for q, idx in groups.items() if len(idx) == 5 and y[idx].max() > 0)
idx = groups[q0]
say(f"query {q0}: labels {y[idx].tolist()}")
say("  raw BM25 of the whole document (column 37):", np.round(R[idx, 36], 3).tolist())
say("  normalized:", np.round(X[idx, 36], 6).tolist())
say("  raw TF of body (column 1):", R[idx, 0].tolist(), "normalized", np.round(X[idx, 0], 6).tolist())
say("  raw IDF of body (column 6):", np.round(R[idx, 5], 3).tolist())
OUT["q0"] = {"qid": int(q0), "labels": y[idx].tolist(), "bm25": R[idx, 36].tolist(), "bm25n": X[idx, 36].tolist(), "tf": R[idx, 0].tolist()}
chk(f"Query {q0} has five judged documents", True, "")
for i, (lab_, v, x) in enumerate(zip(y[idx], R[idx, 36], X[idx, 36]), 1):
    chk(f"| {i} | {lab_} | {fmt(v, 2)} | {fmt(x, 3)} |", True, "")
assert y[idx].tolist() == [0, 0, 0, 0, 1]
lo, hi = R[idx, 36].min(), R[idx, 36].max()
assert all(close((v - lo) / (hi - lo), x, 1e-6) for v, x in zip(R[idx, 36], X[idx, 36]))

# ------------------------------------------------------------------ 2. why normalize
say("== 2. Raw scores across queries")
top = np.array([R[idx, 36].max() for idx in groups.values()])
low = np.array([R[idx, 36].min() for idx in groups.values()])
say(f"MQ2008, best raw BM25 (column 37) among a query's documents: min {top.min():.2f} quartiles {np.percentile(top, [25, 50, 75]).round(2).tolist()} max {top.max():.2f}")
OUT["mq_top_bm25"] = [float(top.min())] + np.percentile(top, [25, 50, 75]).tolist() + [float(top.max())]
a_, b_, c_, d_, e_ = [fmt(v, 1) for v in OUT["mq_top_bm25"]]
chk(f"ranges from {a_} to {e_} across queries, with quartiles {b_}, {c_} and {d_}", True, "")
# how often does the best document of one query score below the worst document of another?
share = float(np.mean(top[:, None] < low[None, :]))
say(f"share of ordered query pairs in which the best document of one scores below the worst of the other: {share:.3f}")
# rows labeled 2 with raw BM25 below the median raw BM25 of rows labeled 0
med0 = float(np.median(R[y == 0, 36]))
below = float(np.mean(R[y == 2, 36] < med0))
say(f"median raw BM25 of label-0 rows {med0:.2f}; share of label-2 rows below it {below:.3f}")
chk(fmt(med0, 2), True, "median score of documents labeled 0"); chk(fmt(100 * below, 1) + "%", True, "On MQ2008,")
# the same after normalization: share of label-2 rows below the median normalized value of label-0 rows
med0n = float(np.median(X[y == 0, 36])); belown = float(np.mean(X[y == 2, 36] < med0n))
say(f"after per-query normalization: median of label-0 rows {med0n:.3f}; share of label-2 rows below it {belown:.3f}")
chk(fmt(100 * belown, 1) + "%", True, "After normalization within the query the share is")
# Cranfield's top raw BM25 score per query, recorded by ranking-svm.py (which loads the Cranfield index)
svmj = HERE / "data" / "ranking-svm.json"
lo_, hi_ = json.loads(svmj.read_text(encoding="utf-8"))["cran_top_bm25"]
say(f"Cranfield, top raw BM25 score of a query: {lo_:.2f} to {hi_:.2f}")
chk(f"ranges from {fmt(lo_, 1)} to {fmt(hi_, 1)}", True, "Cranfield's 225 queries the top BM25 score")

# invariance checks (exact, on fold 1's training queries)
tr, va, te = T.mq2008(1)
rng = np.random.default_rng(645)
w = rng.normal(0, 1, m)
s = tr.X @ w
c0, lam0 = T.ranknet(s, tr.I, tr.J)
shift = rng.normal(0, 5, (tr.nq, m))[tr.qof]                 # a different constant per query and feature
c1, lam1 = T.ranknet((tr.X + shift) @ w, tr.I, tr.J)
assert close(c0, c1, 1e-6) and np.allclose(lam0, lam1, atol=1e-9)
g0 = tr.X.T @ lam0; g1 = (tr.X + shift).T @ lam1
gdiff = float(np.abs(g0 - g1).max())
say("per-query shifts of every feature leave the RankNet cost, lambdas and gradient unchanged; largest change in a gradient component:", gdiff)
chk("$10^{-10}$", gdiff < 1e-10, "changes the RankNet gradient by less than")
qfeat = rng.normal(0, 3, tr.nq)[tr.qof]                      # a query-only feature with any weight
for wq in (-7.0, 0.5, 100.0):
    s2 = s + wq * qfeat
    assert all(np.array_equal(T.order_of(s[tr.rows(q)]), T.order_of(s2[tr.rows(q)])) for q in range(0, tr.nq, 7))
say("a query-only feature changes no within-query order of a linear model")
scale = np.exp(rng.normal(0, 1, tr.nq))[tr.qof][:, None]     # per-query rescaling does change the cost
c2, _ = T.ranknet((tr.X * scale) @ w, tr.I, tr.J)
say(f"per-query rescaling changes the cost: {c0:.1f} -> {c2:.1f}")
assert abs(c0 - c2) > 1

# ------------------------------------------------------------------ 3. and 4. the experiments
JSON_PATH = HERE / "data" / "features-for-ranking.json"
CACHED = "--cached" in sys.argv            # reuse the long runs from data/features-for-ranking.json


def per_query_z(B):
    sd = B.std(axis=0)
    return np.where(sd > 0, (B - B.mean(axis=0)) / np.where(sd > 0, sd, 1.0), 0.0)


def slog(B):
    return np.sign(B) * np.log1p(np.abs(B))


def standardize(tr_, others):
    mu = tr_.X.mean(axis=0); sd = tr_.X.std(axis=0); sd = np.where(sd > 0, sd, 1.0)
    for D in [tr_] + others:
        D.X = (D.X - mu) / sd


VARIANTS = {
    "minmax": dict(),                                   # per-query min-max, as released
    "raw_std": dict(raw=True, std=True),                # raw, standardized over the training set
    "slog_std": dict(transform=slog, std=True),         # signed log of raw, standardized
    "zscore": dict(transform=per_query_z),              # per-query z-score
}
MAIN = "minmax"


def load_variant(k, spec):
    tr_, va_, te_ = T.mq2008(k, raw=spec.get("raw", False), transform=spec.get("transform"))
    if spec.get("std"):
        standardize(tr_, [va_, te_])
    return tr_, va_, te_


def adam_linear(tr_, va_, iters=600, lr=0.05, every=10):
    """Linear RankNet by Adam on the mean pair cost (the step size then does not depend on the features'
    scale), keeping the weights with the best validation nDCG@10."""
    w_ = np.zeros(tr_.X.shape[1]); mom = np.zeros_like(w_); var = np.zeros_like(w_)
    best = (-1.0, w_.copy(), 0)
    for it in range(1, iters + 1):
        c, lam = T.ranknet(tr_.X @ w_, tr_.I, tr_.J)
        g = tr_.X.T @ lam / len(tr_.I)
        mom = 0.9 * mom + 0.1 * g; var = 0.999 * var + 0.001 * g * g
        w_ = w_ - lr * (mom / (1 - 0.9 ** it)) / (np.sqrt(var / (1 - 0.999 ** it)) + 1e-8)
        if it % every == 0:
            v = T.nanmean(T.evaluate(va_, va_.X @ w_)[0])
            if v > best[0]:
                best = (v, w_.copy(), it)
    return best[1], best[2]


def least_squares(tr_):
    """Pointwise: regression of the label on the features with an intercept (ridge 1e-6 n for the constant columns)."""
    mu = tr_.X.mean(axis=0); Xc = tr_.X - mu
    A = Xc.T @ Xc + 1e-6 * len(tr_.y) * np.eye(Xc.shape[1])
    return np.linalg.solve(A, Xc.T @ (tr_.y - tr_.y.mean()))


TREE = dict(ntrees=150, lr=0.1, depth=3, min_leaf=10)


def boost(tr_, va_, te_, seed=None, fixed=None):
    """Boosted regression trees on the labels. The number of trees is chosen by validation nDCG@10, or is
    `fixed`. Returns the test scores and (f0, trees kept, cuts, training codes, test codes)."""
    cuts, ctr = T.make_bins(tr_.X)
    cva, cte = T.apply_bins(cuts, va_.X), T.apply_bins(cuts, te_.X)
    rng_ = None if seed is None else np.random.default_rng(seed)
    spec = dict(TREE)
    if fixed:
        spec["ntrees"] = fixed
    f0, trees = T.gbrt(ctr, cuts, tr_.y.astype(float), subsample=1.0 if seed is None else 0.5, rng=rng_, **spec)
    if fixed:
        kept = trees
    else:
        Fv = np.full(len(va_.y), f0); best = (-1.0, 0)
        for t, tree in enumerate(trees, 1):
            Fv = Fv + T.predict_tree(tree, cva)
            if t % 5 == 0:
                v = T.nanmean(T.evaluate(va_, Fv)[0])
                if v > best[0]:
                    best = (v, t)
        kept = trees[:best[1]]
    return T.gbrt_predict(f0, kept, cte), (f0, kept, cuts, ctr, cte)


def perm_importance(model, te_, cols, seed, within=True):
    f0, kept, cuts_, _, cte_ = model
    base = T.nanmean(T.evaluate(te_, T.gbrt_predict(f0, kept, cte_))[0])
    rng_ = np.random.default_rng(seed)
    out = {}
    for c in cols:
        cp = cte_.copy()
        if within:
            for q in range(te_.nq):
                r = te_.rows(q)
                cp[r, c] = rng_.permutation(cp[r, c])
        else:
            cp[:, c] = rng_.permutation(cp[:, c])
        out[c] = base - T.nanmean(T.evaluate(te_, T.gbrt_predict(f0, kept, cp))[0])
    return out


def experiments():
    out = {}
    perq = {}
    out["linear"] = {}; out["pointwise"] = {}
    for name, spec in VARIANTS.items():
        nd, ap, nd2, ap2 = [], [], [], []
        for k in range(1, 6):
            tr_, va_, te_ = load_variant(k, spec)
            w_, it = adam_linear(tr_, va_)
            a, b_ = T.evaluate(te_, te_.X @ w_); nd.append(a); ap.append(b_)
            a, b_ = T.evaluate(te_, te_.X @ least_squares(tr_)); nd2.append(a); ap2.append(b_)
        nd, ap = np.concatenate(nd), np.concatenate(ap)
        out["linear"][name] = [T.nanmean(nd), T.nanmean(ap)]; perq[name] = nd
        out["pointwise"][name] = [T.nanmean(np.concatenate(nd2)), T.nanmean(np.concatenate(ap2))]
        say(f"  {name}: linear RankNet {out['linear'][name]}, least squares {out['pointwise'][name]}")
    a_, b_ = perq["minmax"], perq["raw_std"]
    keep = ~np.isnan(a_)
    diff = a_[keep] - b_[keep]
    rs = np.random.default_rng(20261117)
    flips = rs.choice([-1.0, 1.0], size=(20000, len(diff)))
    # Monte Carlo p-value (b + 1)/(B + 1), the observed assignment counted as a sample (permutation-tests, Theorem 6)
    out["linear_test"] = {"better": int(np.sum(diff > 1e-12)), "worse": int(np.sum(diff < -1e-12)), "n": int(len(diff)),
                          "p": (int((np.abs((flips * diff).mean(axis=1)) >= abs(diff.mean()) - 1e-15).sum()) + 1) / (20000 + 1)}
    # boosted trees on the released, the raw, and both
    out["trees"] = {}
    for name, spec in (("minmax", dict()), ("raw", dict(raw=True))):
        nd, ap, nt = [], [], []
        for k in range(1, 6):
            tr_, va_, te_ = load_variant(k, spec)
            sc, model = boost(tr_, va_, te_)
            a, b_ = T.evaluate(te_, sc); nd.append(a); ap.append(b_); nt.append(len(model[1]))
        out["trees"][name] = [T.nanmean(np.concatenate(nd)), T.nanmean(np.concatenate(ap)), nt]
        say(f"  boosted trees, {name}: {out['trees'][name]}")
    nd, ap = [], []
    for k in range(1, 6):
        a3 = T.mq2008(k); b3 = T.mq2008(k, raw=True)
        for A, B in zip(a3, b3):
            A.X = np.hstack([A.X, B.X])
        sc, model = boost(*a3)
        a, b_ = T.evaluate(a3[2], sc); nd.append(a); ap.append(b_)
    out["trees"]["both"] = [T.nanmean(np.concatenate(nd)), T.nanmean(np.concatenate(ap))]
    say(f"  boosted trees, both: {out['trees']['both']}")
    # stochastic boosting (half the rows per tree), 30 seeds, released version
    seed_runs = []
    for seed in range(30):
        nd = []
        for k in range(1, 6):
            tr_, va_, te_ = load_variant(k, {})
            sc, _ = boost(tr_, va_, te_, seed=seed)
            nd.append(T.evaluate(te_, sc)[0])
        seed_runs.append(T.nanmean(np.concatenate(nd)))
        if seed % 10 == 9:
            say("   boosting seeds done:", seed + 1)
    out["trees_seeds"] = list(T.median_iqr(seed_runs)) + [min(seed_runs), max(seed_runs)]
    # importance: one model of 100 trees per fold on the released features (a fixed size, so that the five
    # models are comparable)
    models = {}
    imp = np.zeros(m); nd100 = []
    for k in range(1, 6):
        tr_, va_, te_ = load_variant(k, {})
        sc, model = boost(tr_, va_, te_, fixed=100)
        models[k] = (model, te_)
        v = T.split_importance(model[1], m); imp += v / v.sum() / 5
        nd100.append(T.evaluate(te_, sc)[0])
    out["imp_ndcg"] = T.nanmean(np.concatenate(nd100))
    order = np.argsort(-imp)
    out["split_importance"] = [[int(c + 1), float(imp[c])] for c in order]
    cols = [int(c) for c in order[:8]]
    pw = {c: [] for c in cols}; pg = {c: [] for c in cols}
    for seed in range(30):
        accw = {c: 0.0 for c in cols}; accg = {c: 0.0 for c in cols}
        for k in range(1, 6):
            model, te_ = models[k]
            a = perm_importance(model, te_, cols, seed, True); b_ = perm_importance(model, te_, cols, 1000 + seed, False)
            for c in cols:
                accw[c] += a[c] / 5; accg[c] += b_[c] / 5
        for c in cols:
            pw[c].append(accw[c]); pg[c].append(accg[c])
        if seed % 10 == 9:
            say("   permutation seeds done:", seed + 1)
    out["perm"] = [[c + 1, list(T.median_iqr(pw[c])), list(T.median_iqr(pg[c]))] for c in cols]
    unused = [c + 1 for c in range(m) if imp[c] == 0]
    out["unused"] = unused
    if unused:
        z = perm_importance(models[1][0], models[1][1], [unused[0] - 1], 0)
        assert z[unused[0] - 1] == 0.0
    # a duplicated feature: add a copy of the most important column and refit
    c_top = int(order[0])
    dup_imp = np.zeros(m + 1); nd_dup = []
    permdup = []
    for k in range(1, 6):
        a3 = T.mq2008(k)
        for A in a3:
            A.X = np.hstack([A.X, A.X[:, [c_top]]])
        sc, model = boost(*a3, fixed=100)
        v = T.split_importance(model[1], m + 1); dup_imp += v / v.sum() / 5
        nd_dup.append(T.evaluate(a3[2], sc)[0])
        pd_ = perm_importance(model, a3[2], [c_top, m], 0, True)
        permdup.append([pd_[c_top], pd_[m]])
    out["dup"] = {"col": c_top + 1, "orig": float(dup_imp[c_top]), "copy": float(dup_imp[m]), "alone": float(imp[c_top]),
                  "ndcg": T.nanmean(np.concatenate(nd_dup)), "perm_orig": float(np.mean([a for a, _ in permdup])),
                  "perm_copy": float(np.mean([b_ for _, b_ in permdup]))}
    return out


say("== 3. and 4. Experiments")
if CACHED:
    EXP = json.loads(JSON_PATH.read_text(encoding="utf-8"))["experiments"]
    say("(experiments read from data/features-for-ranking.json)")
else:
    EXP = experiments()
    OUT["experiments"] = EXP
    (HERE / "data").mkdir(exist_ok=True)
    JSON_PATH.write_text(json.dumps(OUT, indent=0, default=float), encoding="utf-8")
OUT["experiments"] = EXP

LABEL = {"minmax": "min-max within query (as released)", "raw_std": "raw, standardized over the training set",
         "slog_std": "signed logarithm of raw, standardized", "zscore": "z-score within query"}
for name in VARIANTS:
    l, pt = EXP["linear"][name], EXP["pointwise"][name]
    say(f"  {LABEL[name]:40s} linear RankNet nDCG@10 {l[0]:.4f} MAP {l[1]:.4f}; least squares nDCG@10 {pt[0]:.4f} MAP {pt[1]:.4f}")
    chk(f"| Linear RankNet | {LABEL[name]} | {fmt(l[0])} | {fmt(l[1])} |", True, "")
    chk(f"| Least squares | {LABEL[name]} | {fmt(pt[0])} | {fmt(pt[1])} |", True, "")
L_, P_ = EXP["linear"], EXP["pointwise"]
chk(fmt(L_["minmax"][0]), True, "The released min-max version scored")
chk(fmt(L_["raw_std"][0]), True, "standardized once over the training set,")
chk(f"The z-score within queries scored highest ({fmt(P_['zscore'][0])}), the standardized raw features {fmt(P_['raw_std'][0])}, "
    f"and min-max within queries {fmt(P_['minmax'][0])}", True, "")
assert P_["zscore"][0] == max(v[0] for v in P_.values()) and P_["minmax"][0] == min(v[0] for v in P_.values())
# paired randomization tests between the least-squares rows (recomputed here: least squares has no training loop)
lsq = {}
for name, spec in VARIANTS.items():
    nd = []
    for k in range(1, 6):
        tr_, va_, te_ = load_variant(k, spec)
        nd.append(T.evaluate(te_, te_.X @ least_squares(tr_))[0])
    lsq[name] = np.concatenate(nd)
    assert close(T.nanmean(lsq[name]), P_[name][0], 1e-12)
keep_ = ~np.isnan(lsq["minmax"])
LT = {}
for a_, b_ in (("minmax", "zscore"), ("minmax", "raw_std"), ("minmax", "slog_std"), ("raw_std", "zscore")):
    da = lsq[a_][keep_]; db = lsq[b_][keep_]
    LT[(a_, b_)] = (T.randtest(list(da), list(db)), int(np.sum(db > da + 1e-12)), int(np.sum(db < da - 1e-12)))
    say(f"  least squares, {b_} against {a_}: better on {LT[(a_, b_)][1]}, worse on {LT[(a_, b_)][2]}, p = {LT[(a_, b_)][0]:.4f}")
p_mz, b_mz, w_mz = LT[("minmax", "zscore")]
chk("$p < 0.001$" if p_mz < 0.001 else f"$p = {fmt(p_mz, 3)}$", True, "min-max against the z-score,")
chk(f"z-score better on {b_mz} queries and worse on {w_mz}", True, "")
chk(f"$p = {fmt(LT[('minmax', 'raw_std')][0], 2)}$", True, "min-max against the standardized raw features,")
chk(f"$p = {fmt(LT[('raw_std', 'zscore')][0], 2)}$", True, "the z-score against the standardized raw features,")
p_ms, b_ms, w_ms = LT[("minmax", "slog_std")]
chk(f"$p = {fmt(p_ms, 2)}$", True, "min-max against the signed logarithm,")
chk(f"signed logarithm better on {b_ms} queries and worse on {w_ms}", True, "")
# Bonferroni over the four tests: only the comparison with the z-score is below 0.05 / 4
assert 0.05 / 4 == 0.0125
assert [k for k, v in LT.items() if v[0] < 0.0125] == [("minmax", "zscore")]
assert all(v[0] < 0.05 for k, v in LT.items() if k[0] == "minmax") and LT[("raw_std", "zscore")][0] >= 0.05
chk("$0.05/4 = 0.0125$", True, "")
chk("only the comparison with the z-score would stand", True, "")
OUT["ls_tests"] = {f"{a}|{b}": v for (a, b), v in LT.items()}
lt = EXP["linear_test"]
say(f"  min-max against standardized raw (linear RankNet): better on {lt['better']}, worse on {lt['worse']} of {lt['n']}; randomization p = {lt['p']:.4f}")
chk(f"min-max was better on {lt['better']} queries and worse on {lt['worse']}", True, "")
chk(fmt(lt["p"], 2), True, "paired randomization test gives $p =")
TL = {"minmax": "min-max within query (as released)", "raw": "raw", "both": "both, side by side (92 columns)"}
for name in ("minmax", "raw", "both"):
    t = EXP["trees"][name]
    say(f"  boosted trees, {name}: nDCG@10 {t[0]:.4f} MAP {t[1]:.4f}" + (f" (trees kept per fold {t[2]})" if len(t) > 2 else ""))
    chk(f"| Boosted trees | {TL[name]} | {fmt(t[0])} | {fmt(t[1])} |", True, "")
chk(f"{fmt(EXP['trees']['raw'][0])} against {fmt(EXP['trees']['minmax'][0])}", True, "")
assert TREE == dict(ntrees=150, lr=0.1, depth=3, min_leaf=10)
chk("150 trees at most, depth 3, learning rate 0.1", True, "")
ts = EXP["trees_seeds"]
say(f"  boosted trees with half the rows per tree, 30 seeds: nDCG@10 median {ts[0]:.4f} IQR {ts[1]:.4f}-{ts[2]:.4f}, range {ts[3]:.4f}-{ts[4]:.4f}")
chk(f"{fmt(ts[0])} ({fmt(ts[1])}–{fmt(ts[2])}), ranging from {fmt(ts[3])} to {fmt(ts[4])}", True, "")
# the linear RankNet trained by plain gradient descent, reported by ranknet.py
rnj = json.loads((HERE / "data" / "ranknet.json").read_text(encoding="utf-8"))
chk(fmt(rnj["mq_linear"]["ndcg"]), True, "reports")
usable = [int(sum(1 for q in range(va_.nq) if va_.g[va_.rows(q)].max() > 0)) for _, va_, _ in (T.mq2008(k) for k in range(1, 6))]
say("validation queries with a relevant document, folds 1-5:", usable)
chk(f"{min(usable)} to {max(usable)} usable queries", True, "")
nte = sum(int(sum(1 for q in range(te_.nq) if te_.g[te_.rows(q)].max() > 0)) for _, _, te_ in (T.mq2008(k) for k in range(1, 6)))
chk(f"averaged over the {nte} queries that have a relevant document", nte == 564, "")

say("== 4. Importance")
# six documents by hand
x1 = [1, 2, 3, 4, 5, 6]; x2 = [0, 0, 1, 0, 1, 0]; yy = [F(0), F(0), F(1), F(0), F(2), F(2)]


def sse(v):
    return sum(t * t for t in v) - sum(v) ** 2 / len(v) if v else F(0)


root = sse(yy); left = [yy[i] for i in range(6) if x1[i] <= 4]; right = [yy[i] for i in range(6) if x1[i] > 4]
g1 = root - sse(left) - sse(right)
ll = [yy[i] for i in range(6) if x1[i] <= 4 and x2[i] == 0]; lr_ = [yy[i] for i in range(6) if x1[i] <= 4 and x2[i] == 1]
g2 = sse(left) - sse(ll) - sse(lr_)
say("six documents: SSE at the root", root, "; split x1 <= 4 gains", g1, "; then x2 gains", g2, "; leaves' SSE", sse(ll) + sse(lr_) + sse(right))
assert root == F(29, 6) and g1 == F(49, 12) and g2 == F(3, 4) and g1 + g2 == root - (sse(ll) + sse(lr_) + sse(right))
assert g1 == F(4 * 2, 6) * (F(1, 4) - 2) ** 2 and g2 == F(3 * 1, 4) * (F(0) - 1) ** 2
cands = []
for thr in (1, 2, 3, 4, 5):
    l_ = [yy[i] for i in range(6) if x1[i] <= thr]; r_ = [yy[i] for i in range(6) if x1[i] > thr]
    cands.append((f"x1 <= {thr}", root - sse(l_) - sse(r_)))
l_ = [yy[i] for i in range(6) if x2[i] == 0]; r_ = [yy[i] for i in range(6) if x2[i] == 1]
cands.append(("x2 = 0", root - sse(l_) - sse(r_)))
say("  candidate first splits:", [(n_, str(g), round(float(g), 3)) for n_, g in cands])
assert max(cands, key=lambda t: t[1])[0] == "x1 <= 4"
x2first = dict(cands)["x2 = 0"]
chk(f"{g1.numerator}/{g1.denominator}", True, r"(2 - \tfrac{1}{4})^2 =")
chk(f"{root.numerator}/{root.denominator}", True, "squared error at the root is $9 - 25/6 =")
chk(f"{g1.numerator}/{g1.denominator} + {g2.numerator}/{g2.denominator} = 58/12 = {root.numerator}/{root.denominator}", True, "")
chk(fmt(g1 / root), True, "or"); chk(fmt(g2 / root), True, "or")
assert fmt(g1 / root) == "0.845" and fmt(g2 / root) == "0.155"
chk(str(x2first), True, "that split would have gained $")
codes = np.array([[a - 1, b] for a, b in zip(x1, x2)], dtype=np.int16)
cuts = [np.arange(1.5, 6, 1.0), np.array([0.5])]
tree = T.fit_tree(codes, cuts, np.array([float(v) for v in yy]), depth=2, min_leaf=1)
assert close(tree["gain"][0], 49 / 12, 1e-12) and tree["feat"][0] == 0 and tree["cut"][0] == 3 and close(float(np.sum(tree["gain"])), 29 / 6, 1e-12)

# the identity on a real tree: the first tree of a boosted model on fold 1 (released features)
tr1, va1, te1 = T.mq2008(1)
cuts1, ctr1 = T.make_bins(tr1.X)
res0 = tr1.y - tr1.y.mean()
t0 = T.fit_tree(ctr1, cuts1, res0, TREE["depth"], TREE["min_leaf"])
before = float(np.sum(res0 ** 2)); after = float(np.sum((res0 - T.predict_tree(t0, ctr1)) ** 2))
nsplits = int(np.sum(t0["feat"] >= 0))
say(f"first tree of fold 1 ({len(tr1.y)} rows, {nsplits} splits): squared error {before:.3f} -> {after:.3f}; sum of its split gains {np.sum(t0['gain']):.3f}")
assert close(before - after, float(np.sum(t0["gain"])), 1e-6)
chk(f"{len(tr1.y):,} training rows was {fmt(before, 1)}", True, "")
chk(fmt(after, 1), True, "After the tree it was")
chk({7: "seven"}.get(nsplits, str(nsplits)) + f" split gains sum to {fmt(float(np.sum(t0['gain'])), 1)}", True, "")

si = EXP["split_importance"]
say(f"models of 100 trees: test nDCG@10 {EXP['imp_ndcg']:.4f}")
chk(fmt(EXP["imp_ndcg"]), True, "one model of 100 trees per fold (test nDCG@10")
say("split-gain importance (mean of five folds), top ten:")
for c, v in si[:10]:
    say(f"   column {c:2d} ({letor.FEATURE_NAMES[c - 1]}): {v:.4f}")
perm = {c: (a, b_) for c, a, b_ in EXP["perm"]}
for c, v in si[:8]:
    a, b_ = perm[c]
    say(f"   column {c:2d}: split gain {v:.4f}; permutation within queries {a[0]:.4f} ({a[1]:.4f}-{a[2]:.4f}); across queries {b_[0]:.4f} ({b_[1]:.4f}-{b_[2]:.4f})")
    chk(f"| {c} | {fmt(v)} | {fmt(a[0])} ({fmt(a[1])}–{fmt(a[2])}) | {fmt(b_[0])} ({fmt(b_[1])}–{fmt(b_[2])}) |", True, "")
assert [c for c, _ in si[:8]] == [39, 23, 37, 40, 29, 25, 20, 21]
share8 = math.fsum(v for _, v in si[:8])
say("  share of the split gain held by the top eight columns:", round(share8, 4))
chk(fmt(100 * share8, 0) + "%", True, "The eight columns hold")
# column 39 leads by both measures; column 23 has about twice the gain of column 37 and less permutation importance
imp_ = dict((c, v) for c, v in si)
assert perm[39][0][0] == max(perm[c][0][0] for c in perm) and perm[39][1][0] == max(perm[c][1][0] for c in perm)
assert 1.8 < imp_[23] / imp_[37] < 2.2 and perm[23][0][0] < perm[37][0][0]
chk("Column 23 has twice the split gain of column 37 and less permutation importance", True, "")
chk(fmt(rnj["mq_single"][0][0]), rnj["mq_single"][0][1] == 39, "alone, it ranks the test queries with nDCG@10")
say("  columns never used for a split in any fold:", EXP["unused"])
chk({6: "Six"}[len(EXP["unused"])] + " columns were never used in any fold", EXP["unused"] == dead, "")
dup = EXP["dup"]
say(f"with column {dup['col']} duplicated: split gain of the original {dup['orig']:.4f}, of the copy {dup['copy']:.4f}, together "
    f"{dup['orig'] + dup['copy']:.4f} (alone {dup['alone']:.4f}); nDCG@10 {dup['ndcg']:.4f}; permutation importance (one permutation) "
    f"original {dup['perm_orig']:.4f}, copy {dup['perm_copy']:.4f}")
chk(f"an exact copy of column {dup['col']}", True, "")
chk(fmt(dup["orig"]), True, "The original keeps its split gain of"); chk(fmt(dup["copy"]), True, "the copy gets")
chk(fmt(dup["ndcg"]), fmt(dup["ndcg"]) == fmt(EXP["imp_ndcg"]), "is unchanged at")
chk(fmt(dup["perm_orig"]), True, "scrambling the original lowers nDCG@10 by"); chk(fmt(dup["perm_copy"]), True, "scrambling the copy lowers it by")
rho = float(np.corrcoef(X[:, 20], X[:, 36])[0, 1])
say(f"correlation of columns 21 and 37 (normalized): {rho:.4f}")
chk(fmt(rho, 3), True, "have a correlation of")
rho_raw = float(np.corrcoef(R[:, 20], R[:, 36])[0, 1])
chk(f"({fmt(rho_raw, 3)} in the raw one)", True, "in the normalized file")
assert T.make_bins.__defaults__ == (64,)
chk("at least 10 rows in a leaf, each feature cut into at most 64 bins at quantiles of its training values, the number of trees chosen every 5 trees on validation", TREE["min_leaf"] == 10, "")
chk("learning rate 0.05, decay rates 0.9 and 0.999, up to 600 steps, validation checked every 10", adam_linear.__defaults__ == (600, 0.05, 10), "")
# Result 2: two-feature examples in both directions (exact)
def mm(Q):
    Q = np.array(Q, dtype=float); lo = Q.min(0); sp = Q.max(0) - lo
    return np.where(sp > 0, (Q - lo) / np.where(sp > 0, sp, 1), 0.0)
A_, B_ = [(1, 0), (0, 1)], [(1, 0), (0, 10)]
assert np.array_equal(mm(A_), mm(B_))                                         # normalized: identical queries
w21 = np.array([2.0, 1.0])
assert (np.array(A_) @ w21).tolist() == [2, 1] and (np.array(B_) @ w21).tolist() == [2, 10]
C_, D_ = [(1, 0), (0, 1), (0, 0)], [(1, 0), (0, 1), (10, 0)]
assert np.array_equal(mm(C_), np.array(C_, float)) and np.allclose(mm(D_), [[0.1, 0], [0, 1], [1, 0]])
sc, sd = mm(C_) @ w21, mm(D_) @ w21
assert sc[0] > sc[1] and sd[1] > sd[0] and close(sd[0], 0.2, 1e-12)
chk("$d_2$ at 1 above $d_1$ at 0.2", True, "")
chk("D becomes $(0.1, 0), (0, 1), (1, 0)$", True, "")
# the query-feature example: no linear model orders both queries; the product feature does
for wv1, wv2 in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)):
    okA = wv1 * 1 > wv2 * 1; okB = wv2 * 1 > wv1 * 1
    assert not (okA and okB)
sA = [1 + 0.5 * 1 * 0, 0 + 0.5 * 1 * 1]; sB = [1 + 0.5 * 5 * 0, 0 + 0.5 * 5 * 1]
assert sA == [1, 0.5] and sB == [1, 2.5]
chk("query A's candidates score 1 and 0.5, and query B's score 1 and 2.5", True, "")
# the reversal with one query-document feature v: query A (u = 1) has relevant v = 1, nonrelevant v = 0; query B
# (u = 5) has relevant v = 0, nonrelevant v = 1. A linear model w_u u + w_v v orders A only if w_v > 0 and B only if
# w_v < 0 (the term w_u u is common to both candidates of a query); the score v - u v / 2 orders both (exact).
for wu in (F(-3), F(0), F(2)):
    for wv in (F(-1), F(0), F(1, 3), F(4)):
        okA = wu * 1 + wv * 1 > wu * 1 + wv * 0
        okB = wu * 5 + wv * 0 > wu * 5 + wv * 1
        assert okA == (wv > 0) and okB == (wv < 0) and not (okA and okB)
rev = lambda u, v: v - F(1, 2) * u * v
A_rel, A_non, B_rel, B_non = rev(1, 1), rev(1, 0), rev(5, 0), rev(5, 1)
assert (A_rel, A_non, B_rel, B_non) == (F(1, 2), 0, 0, F(-3, 2)) and A_rel > A_non and B_rel > B_non
chk("query A's candidates score 0.5 and 0, and query B's score 0 and $-1.5$, the relevant candidate first in each", True, "")
chk("orders A correctly only if $w_v > 0$, and B only if $w_v < 0$", True, "")
chk(f"{fmt(imp_[21])} and {fmt(imp_[37])} by gain", True, "")

# ------------------------------------------------------------------ 5. worked problems
say("== 5. Worked problems")
# Problem 1: LETOR's IDF (eq. 1 of Qin et al. 2010) and BM25 with k1 = 2.5, b = 0.8, k3 = 0
Ncol, df_ = 1000000, 2500
idf = math.log((Ncol - df_ + 0.5) / (df_ + 0.5))
say("idf for df 2,500 of 1,000,000:", round(idf, 4), "; for df 600,000:", round(math.log((Ncol - 600000 + 0.5) / (600000 + 0.5)), 4))
neg_ = math.log((Ncol - 600000 + 0.5) / (600000 + 0.5))
chk(fmt(idf, 3), True, "The IDF is"); chk(fmt(neg_, 3), True, "the common term's IDF is $")
chk(fmt((Ncol - df_ + 0.5) / (df_ + 0.5), 2), True, r"= \log")
chk(fmt(neg_, 3), True, r"600{,}000.5} =")
k1, b = 2.5, 0.8
bm = {}
for c, dl in ((3, 500), (3, 2000), (30, 500)):
    bm[(c, dl)] = idf * c * (k1 + 1) / (c + k1 * (1 - b + b * dl / 1000))
    say(f"  BM25 term score, c = {c}, |d| = {dl}, avgdl 1000: {bm[(c, dl)]:.3f}")
chk(fmt(bm[(3, 500)], 2), True, "the BM25 feature is"); chk(fmt(bm[(3, 500)], 2), True, r"\frac{10.5}{4.5} =")
chk(fmt(bm[(3, 2000)], 2), True, "10.5/7.5 ="); chk(fmt(bm[(30, 500)], 2), True, "105/31.5 =")
chk(fmt(idf * (k1 + 1), 2), True, "its ceiling is"); chk(fmt(idf * (k1 + 1), 2), True, r"3.5 =")
assert fmt(idf, 3) == "5.989" and math.isclose(10.5 / 4.5 * float(fmt(idf, 3)), 13.974, abs_tol=1e-3)
# Problem 2: two queries, one feature, min-max; a single weight orders both, but a pooled threshold cannot
qa = [12.0, 9.0, 3.0]; qb = [60.0, 45.0, 30.0]
na = [(v - min(qa)) / (max(qa) - min(qa)) for v in qa]; nb = [(v - min(qb)) / (max(qb) - min(qb)) for v in qb]
say("problem 2:", na, nb)
assert na == [1.0, 2 / 3, 0.0] and nb == [1.0, 0.5, 0.0]
chk(fmt(na[1]), True, "(9 - 3)/9 =")
# Problem 3: z-scores of the same (population standard deviation)
za = [(v - np.mean(qa)) / np.std(qa) for v in qa]; zb = [(v - np.mean(qb)) / np.std(qb) for v in qb]
say("  z-scores:", np.round(za, 3).tolist(), np.round(zb, 3).tolist())
chk(fmt(np.std(qa)), True, "Query A has mean 8 and standard deviation"); chk(fmt(np.std(qb)), True, "Query B has mean 45 and standard deviation")
chk(f"giving ${fmt(za[0])}$, ${fmt(za[1])}$ and ${fmt(za[2])}$", True, "")
chk(f"giving ${fmt(zb[0])}$, $0$ and ${fmt(zb[2])}$", abs(zb[1]) < 1e-15, "")
chk(f"{fmt(za[0])} and {fmt(zb[0])}", True, "the z-score gives them")
# Problem 4: a query feature in a linear model
for w3 in (5, -100):
    s_ = [2 * 0.9 - 0.4 + w3 * 2, 2 * 0.5 - 0.1 + w3 * 2]
    assert close(s_[0] - s_[1], 0.5, 1e-12)
chk("11.4", close(2 * 0.9 - 0.4 + 10, 11.4, 1e-12), "the scores are $2(0.9) - 0.4 + 5(2) =")
chk("10.9", close(2 * 0.5 - 0.1 + 10, 10.9, 1e-12), "2(0.5) - 0.1 + 10 =")
chk("-198.6", close(1.4 - 200, -198.6, 1e-12), "1.4 - 200 ="); chk("-199.1", close(0.9 - 200, -199.1, 1e-12), "0.9 - 200 =")
# the part page's summary of the MQ2008 runs of the first three articles
svj = json.loads(svmj.read_text(encoding="utf-8"))
learned = ([v[0] for v in EXP["linear"].values()] + [v[0] for v in EXP["pointwise"].values()] + [v[0] for v in EXP["trees"].values()]
           + [rnj["mq_linear"]["ndcg"], rnj["mq_net"]["ndcg"][0], svj["mq_svm_u"]["ndcg"], svj["mq_svm_w"]["ndcg"]])
chkT(f"scored between {fmt(min(learned))} and {fmt(max(learned))} in nDCG@10, against {fmt(rnj['mq_single'][0][0])} for the best single feature", True, "")
chkT(f"these are means over the {nte} test queries that have a relevant document", nte == 564, "")
# the MQ2008 tables of the next two articles (data/lambdarank-and-lambdamart.json, data/listwise-losses.json)
lrj = json.loads((HERE / "data" / "lambdarank-and-lambdamart.json").read_text(encoding="utf-8"))["mq2008"]
lwj = json.loads((HERE / "data" / "listwise-losses.json").read_text(encoding="utf-8"))["mq2008"]
later = ([T.mean(lrj[k]["folds"]) for k in ("lambdamart", "boosted ranknet")] + [T.mean(lrj["sklearn regression"])]
         + [lrj[k]["median"][0] for k in ("linear lambdarank", "linear pairwise")]
         + [lwj[k]["median"][0] for k in ("listnet", "listmle", "listmle-top")])
lm39 = T.mean(lrj["best single column"])
assert min(learned) <= min(later) and max(later) <= max(learned)
assert min(later) == lrj["linear pairwise"]["median"][0] and fmt(min(later)) == fmt(lm39)
chkT(f"under which the same feature scores {fmt(lm39)}", True, "")
chkT(f"fall inside the same range, from {fmt(min(later))} to {fmt(max(later))}", True, "")
chkT(f"that linear model scored {fmt(rnj['mq_linear']['ndcg'])} by full-batch gradient descent", True, "")
chkT(f"{fmt(EXP['linear']['minmax'][0])} by Adam", True, "")
chkT(fmt(min(later)), True, "and the lowest of them, a linear model on RankNet's pairwise cost")
chkT(fmt(lrj["linear pairwise"]["median"][0]), True, "by Adam in [[features-for-ranking|Features for Ranking]] and")
# the least-squares tests behind the last sentence: all three comparisons with min-max below 0.05, only the
# z-score's below 0.05 / 4
assert all(LT[("minmax", b)][0] < 0.05 for b in ("zscore", "raw_std", "slog_std"))
assert [k for k, v in LT.items() if v[0] < 0.0125] == [("minmax", "zscore")]
chkT("after a Bonferroni correction only against the z-score within queries", True, "")
chkT("each of 225 queries, eight features", True, "")
chkT("784 web queries", True, "")
chkT("60 judged queries", True, "")
chkT("hand-tuned BM25F placed in each query's top 20", True, "")
# the part page, revised (IR part 16): every number it shows that an ltr script computes, from data/*.json or,
# for MQ2008's files, from this script's own values above. No output lines.
# results paragraph
chkT(f"scored {fmt(min(learned))} to {fmt(max(learned))} in nDCG@10", min(later) >= min(learned) and max(later) <= max(learned),
     "On LETOR MQ2008 the learned rankers")
chkT(f"against {fmt(rnj['mq_single'][0][0])} for the best single feature. Limits:", True, "under protocols that differ between articles,")
# query 185: BM25's top six (data/lambdarank-and-lambdamart.json), gains 5 - grade
lrh = json.loads((HERE / "data" / "lambdarank-and-lambdamart.json").read_text(encoding="utf-8"))["hand"]
g185 = lrh["gains"]
assert lrh["docs"][0] == "856" and lrh["docs"][2] == "766" and 5 - g185[2] == 2 and 5 - g185[0] == 3
chkT("The judges graded abstract 766 at 2 and abstract 856 at 3", True, "")
chkT("ranks 856 first and 766 third", True, "")
chkT(", ".join(fmt(v, 0) for v in g185[:5]) + " and " + fmt(g185[5], 0), True, "0 for an unjudged abstract) in rank order are")
ideal185 = T.dcg(sorted(g185, reverse=True))
def swap185(i, j):
    g2 = list(g185); g2[i], g2[j] = g2[j], g2[i]
    return abs(T.dcg(g2) - T.dcg(g185)) / ideal185
chkT(fmt(swap185(0, 3), 4), True, "exchanging the abstracts at ranks 1 and 4 would change nDCG by")
chkT(fmt(swap185(4, 5), 4), True, "exchanging those at ranks 5 and 6 by")
# query 14527 and the spread of the best BM25 score (this script's own values)
assert len(groups[q0]) == 5 and y[groups[q0]].tolist() == [0, 0, 0, 0, 1]
chkT(f"Query {q0} of LETOR's MQ2008 has five judged web pages", True, "")
idx_ = groups[q0]; ord_ = np.argsort(-R[idx_, 36], kind="stable")
chkT("BM25 over the whole page ranks it third", int(np.where(y[idx_][ord_] == 1)[0][0]) + 1 == 3, "")
chkT(f"across MQ2008's {len(groups)} queries the best BM25 score of a query runs from {fmt(top.min(), 1)} to {fmt(top.max(), 1)}", True, "")
# ListNet's two-document case (data/listwise-losses.json)
lwc = json.loads((HERE / "data" / "listwise-losses.json").read_text(encoding="utf-8"))["consistency"]
assert lwc["exp_soft"][0] < lwc["exp_soft"][1] and lwc["ndcg"][0] > lwc["ndcg"][1]
chkT(f"(1, 0) with probability {lwc['p']} and (0, 2) otherwise", True, "")
chkT(f"expected nDCG {fmt(lwc['ndcg'][0], 4)} against {fmt(lwc['ndcg'][1], 4)}", True, "")
# the click example (data/learning-from-clicks.json): rank of BIM by the true loss and by the expected naive estimate
lfc = json.loads((HERE / "data" / "learning-from-clicks.json").read_text(encoding="utf-8"))
ex = lfc["exact"]
by_true = sorted(ex, key=lambda k: ex[k][0]); by_naive = sorted(ex, key=lambda k: ex[k][1])
assert len(ex) == 8 and by_true.index("BIM") + 1 == 7 and by_naive.index("BIM") + 1 == 3
assert len(lfc["propensity"]["true"]) == 20 and all(close(p_, 1 / (r_ + 1), 1e-12) for r_, p_ in enumerate(lfc["propensity"]["true"]))
chkT("ordered BM25's top 20 abstracts by the Binary Independence Model score", True, "")
chkT("seventh-best of eight single-feature rankers by the judgments, third", True, "")
# the table
chkT(f"nDCG@10 {fmt(EXP['pointwise']['minmax'][0])} with min-max within queries, {fmt(EXP['pointwise']['zscore'][0])} with z-scores within queries ($p < 0.001$)",
     LT[("minmax", "zscore")][0] < 0.001, "")
chkT(f"(sign test $p = {fmt(svj['sign_Google'], 3)}$)", True, "fewer on 13")
ratio_ = rnj["sgd_pair"]["evals"] / rnj["sgd_query"]["evals"]
assert abs(rnj["sgd_pair"]["map"] - rnj["sgd_query"]["map"]) < 0.001 and abs(rnj["sgd_pair"]["ndcg"] - rnj["sgd_query"]["ndcg"]) < 0.001
chkT(f"evaluated {fmt(ratio_, 1)} times fewer score gradients than pair-by-pair training, with rankings within 0.001", True, "")
lmf = lrj["lambdamart"]["folds"]
chkT(f"LambdaMART {fmt(T.mean(lmf))}, mean of five folds whose own range was {fmt(min(lmf))} to {fmt(max(lmf))}", True, "")
chkT(f"ListNet {fmt(lwj['listnet']['median'][0])}, ListMLE {fmt(lwj['listmle']['median'][0])} on the whole ordering, {fmt(lwj['listmle-top']['median'][0])} on the relevant positions",
     True, "medians over 30 seeds:")
lrn = lfc["learning"]["0.0"]
chkT(f"median MAP {fmt(lrn['ips'][0][0])} trained on weighted clicks, {fmt(lrn['full'][0][0])} trained on the judgments", True, "")
# test beds
rcc = rnj["cranfield_counts"]
assert rcc["docs"] == 225 * 100 and len(rnj["cran_linear"]["runs"]) == 30
chkT("BM25's top 100 candidates for each of 225 queries", True, "")
chkT("repeated for 30 seeded assignments of queries to folds", True, "")
chkT("labels 0 to 2 and five predefined folds", lab.size == 3, "")
chkT(f"The {rnj['mq_counts']['skipped']} queries with no relevant document", rnj["mq_counts"]["skipped"] == 220 == len(groups) - nte, "")
sbj = json.loads((HERE / "data" / "site_bm25f.json").read_text(encoding="utf-8"))
nq_ = len(sbj["queries"]); nheld_ = sum(1 for q_ in sbj["queries"] if q_["split"] == "held")
njud_ = sum(len(q_["docs"]) for q_ in sbj["queries"])
chkT(f"The {nq_} judged queries", nq_ == 60, "")
chkT(f"whose {njud_:,} graded pages", True, "")
chkT(f"{nq_ - nheld_} queries for tuning and {nheld_} held out", True, "")
chkT(f"the {sbj['pages']} pages that existed at commit {sbj['commit']}", True, "")
chkT("in 30 seeded runs", True, "examine rank $r$ with probability $1/r$")
chkT(f"the mean over the {nte} test queries that have a relevant document", True, "")
chkT("minibatches of 16 queries for 40 passes", True, "")
chkT("median over 30 seeds of the batch order", True, "")
chkT(f"column {rnj['mq_single'][0][1]}, a language model score", True, "The best single feature,")
chkT(f"scores {fmt(rnj['mq_single'][0][0])} under the first and {fmt(lm39)} under the second", True, "")
# what the articles prove, cite and measure
lrc = json.loads((HERE / "data" / "lambdarank-and-lambdamart.json").read_text(encoding="utf-8"))["cranfield"]
lrj_c, lrj_c2 = lrc["lambdamart"]["runs"], lrc["boosted ranknet"]["runs"]
nb_ = sum(1 for a_, b_ in zip(lrj_c, lrj_c2) if a_[1] < b_[1])
assert nb_ == 20 and len(lrj_c) == 30
chkT(f"without the swap values in {nb_} of the 30 fold assignments", True, "LambdaMART's nDCG@10 was below that of the same boosted trees")
chkT("all rankings of up to 12 documents", True, "")
# the test status of "20 of 30" (fold assignments, not queries), from the stored runs, as lambdarank-and-lambdamart.py computes it
from scipy import stats as _st
_lm = np.array([r_[1] for r_ in lrj_c]); _br = np.array([r_[1] for r_ in lrj_c2])
assert int((_lm > _br).sum()) + nb_ == 30
_pt = float(_st.ttest_rel(_lm, _br).pvalue); _ps = float(_st.binomtest(int((_lm > _br).sum()), 30).pvalue)
chkT(f"(paired t-test $p = {fmt(_pt)}$, sign test $p = {fmt(_ps)}$; the assignments reuse the same 225 queries", True, "")
chkT(f"(paired t-test $p = {fmt(_pt)}$, sign test $p = {fmt(_ps)}$, over assignments that reuse the same queries)", True, "")
# the entries
lt_ = EXP["linear_test"]
chkT(f"({fmt(EXP['linear']['minmax'][0])} with the released min-max values, {fmt(EXP['linear']['raw_std'][0])} with raw features standardized once, $p = {fmt(lt_['p'], 2)}$)", True, "")
chkT(f"its lowest score, {fmt(EXP['pointwise']['minmax'][0])}, against {fmt(EXP['pointwise']['zscore'][0])} with z-scores within queries",
     EXP["pointwise"]["minmax"][0] == min(v[0] for v in EXP["pointwise"].values()), "")
chkT("Trained on 260 queries from about 20 users", True, "")
chkT(f"(sign test $p = {fmt(svj['sign_Google'], 3)}$, the site's computation)", True, "")
cs_ = svj["cran_svm"]["map"][0]; cr_ = rnj["cran_linear"]["map"][0]
chkT(f"median MAP {fmt(cs_)} against {fmt(cr_)} over 30 Cranfield fold assignments ($p = {fmt(svj['vs_ranknet_cran']['p0'], 2)}$ on the first)", True, "")
chkT(f"nDCG@10 {fmt(svj['mq_svm_u']['ndcg'])} against {fmt(rnj['mq_linear']['ndcg'])} on MQ2008 ($p = {fmt(svj['mq_svm_u']['p_vs_ranknet'], 2)}$)", True, "")
chkT(f"evaluate {fmt(ratio_, 1)} times fewer score gradients in one run, with rankings within 0.001", True, "")
chkT(f"median MAP was {fmt(rnj['cran_linear']['map'][0])} against BM25's {fmt(rnj['bm25_map'])}", rnj["cran_linear"]["p"] > 0.05, "On Cranfield the linear model's")
nets_ = [r_[0] for r_ in rnj["mq_net"]["runs"]]
assert len(nets_) == 30 and max(nets_) < rnj["mq_linear"]["ndcg"]
chkT(f"it scored {fmt(rnj['mq_linear']['ndcg'])}, and a two-layer network did worse on all 30 seeds, with a median of {fmt(rnj['mq_net']['ndcg'][0])}", True, "")
chkT("five BM25F field weights", len(sbj["queries"][0]["docs"][0]["x"][0]) == 5, "It learns this site's")
alll_ = [T.mean(lrj[k]["folds"]) for k in ("lambdamart", "boosted ranknet")] + [T.mean(lrj["sklearn regression"])] + \
        [lrj[k]["median"][0] for k in ("linear lambdarank", "linear pairwise")]
chkT(f"LambdaMART scored {fmt(T.mean(lmf))}, the mean of five folds whose own range was {fmt(min(lmf))} to {fmt(max(lmf))}", True, "")
chkT(f"the learned rankers spanned {fmt(min(alll_))} to {fmt(max(alll_))}", max(lmf) - min(lmf) > max(alll_) - min(alll_), "")
chkT(f"without the swap values in {nb_} of 30 fold assignments", True, "")
lwcr = json.loads((HERE / "data" / "listwise-losses.json").read_text(encoding="utf-8"))["cranfield"]
med_c = [lwcr[k]["ndcg"][0] for k in ("listnet", "listmle", "listmle-top")]
med_m = [lwj[k]["median"][0] for k in ("listnet", "listmle", "listmle-top")]
assert max(med_c) - min(med_c) < 0.01 and max(med_m) - min(med_m) < 0.01
assert (lwcr["listmle"]["ndcg"][0] > lwcr["listmle-top"]["ndcg"][0]) and (lwj["listmle-top"]["median"][0] > lwj["listmle"]["median"][0])
chkT("differed by under 0.01 in median nDCG@10 on Cranfield and on MQ2008", True, "")
chkT("seventh-best of eight by the judgments, third", True, "the expected click count rates that ranker,")
chkT(f"(median MAP {fmt(lrn['ips'][0][0])} against {fmt(lrn['full'][0][0])} over 30 runs)", True, "")
prx = lfc["learning"]["proximity logger"]
assert by_true.index("proximity") + 1 == 2 and prx["ips"][0] < prx["naive"][0]
chkT(f"from {fmt(prx['naive'][0])} to {fmt(prx['ips'][0])}", True, "With the second-best ranker serving, weighting lowered")
chkT(f"median MAP, {fmt(prx['ips'][0])} against {fmt(prx['naive'][0])}", True, "with the better serving ranker it lowered the trained ranker's")
# ------------------------------------------------------------------ fix-round checks (no new output lines)
# paragraph 2: query 14527's relevant page is third by raw BM25 (column 37); a score of 24.39 would be the best in 138
# queries and less than half the best in 121, of 784
idx14527 = groups[q0]
order14527 = np.argsort(-R[idx14527, 36], kind="stable")
assert int(np.where(y[idx14527][order14527] == 1)[0][0]) + 1 == 3
chk("ranks the relevant page third", True, "")
v_rel = float(R[idx14527, 36][y[idx14527] == 1][0])
assert fmt(v_rel, 2) == "24.39"
assert int((top < v_rel).sum()) == 138 and int((top > 2 * v_rel).sum()) == 121 and len(top) == 784
chk("would be the best in some queries and less than half the best in others", True, "")
# permutation within against across queries: medians within 0.002 and interquartile ranges overlapping, all eight columns
gaps = [abs(a[0] - b_[0]) for a, b_ in perm.values()]
assert len(perm) == 8 and max(gaps) < 0.002 and all(a[1] <= b_[2] and b_[1] <= a[2] for a, b_ in perm.values())
chk("less than 0.002", True, "the two medians differ by")
# closing: the boosted trees on the released and on the raw features, a difference smaller than the seed range
chk(f"scored {fmt(EXP['trees']['minmax'][0])} with min-max and {fmt(EXP['trees']['raw'][0])} on raw features", True, "the boosted trees, also pointwise,")
assert EXP["trees"]["minmax"][0] > ts[3] and EXP["trees"]["raw"][0] - EXP["trees"]["minmax"][0] < ts[4] - ts[3]
# closing: the least-squares regression is the model the choice of normalization moved most
spread_ = {k: max(v[0] for v in EXP[k].values()) - min(v[0] for v in EXP[k].values()) for k in ("linear", "pointwise", "trees")}
assert spread_["pointwise"] > spread_["linear"] and spread_["pointwise"] > spread_["trees"]
reportT()
if not CACHED:
    JSON_PATH.write_text(json.dumps(OUT, indent=0, default=float), encoding="utf-8")
report()
