"""Shared code for the learning-to-rank scripts (NumPy only, either Python).

    Data            documents of many queries stacked, with the pair index arrays I, J (y[I] > y[J], same query)
    mq2008(k)       the three Data sets (train, validation, test) of predefined fold k of LETOR 4.0 MQ2008
    cranfield()     the 225 Cranfield queries with the eight features of ../cranfield/ltr_example.py
                    (needs the repository environment: ir_datasets)
    ndcg, avg_prec  nDCG@k (gain as given, discount 1/log2(1 + rank)) and average precision for one query;
                    ties in score are broken by the documents' order in the data
    evaluate        per-query nDCG@10 and AP of a score vector (NaN for a query with no relevant document)
    ranknet         the RankNet cost of a score vector and its per-document lambdas
    Trees           least-squares regression trees on binned features, gradient boosting, split importance

Conventions (the notation of the learning-to-rank pages): labels y are integers, larger is better; s are scores; (i, j) in I means
document i is more relevant than document j; lambda_i = dC/ds_i, so descent raises the score of a document
whose lambda is negative.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------- data
class Data:
    def __init__(self, X, y, gains, groups, names=None):
        """groups: list of index arrays, one per query, into the rows of X."""
        order = np.concatenate(groups)
        self.X = np.ascontiguousarray(X[order], dtype=float)
        self.y = np.asarray(y)[order]
        self.g = np.asarray(gains, dtype=float)[order]
        sizes = np.array([len(v) for v in groups])
        self.ptr = np.concatenate([[0], np.cumsum(sizes)])
        self.nq = len(groups)
        self.names = names
        self.qof = np.repeat(np.arange(self.nq), sizes)
        I, J = [], []
        for q in range(self.nq):
            a, b = self.ptr[q], self.ptr[q + 1]
            yq = self.y[a:b]
            i, j = np.where(yq[:, None] > yq[None, :])
            I.append(i + a)
            J.append(j + a)
        self.I = np.concatenate(I) if I else np.zeros(0, int)
        self.J = np.concatenate(J) if J else np.zeros(0, int)
        self.pairs_per_query = np.array([len(i) for i in I])

    def rows(self, q):
        return slice(self.ptr[q], self.ptr[q + 1])


_MQ = None


def mq2008_all():
    global _MQ
    if _MQ is None:
        sys.path.insert(0, str(HERE))
        import letor
        d = letor.load()
        _MQ = (letor, d, letor.by_query(d))
    return _MQ


def mq2008(k, raw=False, transform=None):
    """(train, validation, test) Data of fold k. raw=True uses the "min" version (unnormalized features).
    transform(X_query) -> X_query, if given, is applied to each query's raw block."""
    letor, d, groups = mq2008_all()
    X = d["Xraw"] if (raw or transform) else d["X"]
    if transform is not None:
        X = X.copy()
        for idx in groups.values():
            X[idx] = transform(X[idx])
    gains = 2.0 ** d["y"] - 1
    out = []
    for qids in letor.fold(k, d):
        out.append(Data(X, d["y"], gains, [groups[q] for q in qids], names=qids))
    return out


_CRAN = None


def cranfield():
    """(module ltr_example, its build() dict, sorted query ids). Gains are 5 - grade (0 if not judged relevant),
    and the gain is used as the label, as on the page learning-to-rank."""
    global _CRAN
    if _CRAN is None:
        sys.path.insert(0, str(HERE.parent / "cranfield"))
        import ltr_example as L
        _CRAN = (L, L.build(), L.qids)
    return _CRAN


def cranfield_data(qids):
    L, data, _ = cranfield()
    X = np.vstack([data[q]["X"] for q in qids])
    y = np.concatenate([data[q]["y"] for q in qids])
    groups, a = [], 0
    for q in qids:
        n = len(data[q]["y"])
        groups.append(np.arange(a, a + n))
        a += n
    return Data(X, y.astype(int), y, groups, names=list(qids))


# ---------------------------------------------------------------- measures
def order_of(s):
    """Indices by decreasing score; ties keep the original order."""
    return np.lexsort((np.arange(len(s)), -np.asarray(s, dtype=float)))


def dcg(gains_in_rank_order, k=10):
    g = np.asarray(gains_in_rank_order, dtype=float)[:k]
    return float(np.sum(g / np.log2(np.arange(2, len(g) + 2))))


def ndcg(g, s, k=10):
    ideal = dcg(np.sort(g)[::-1], k)
    if ideal == 0:
        return float("nan")
    return dcg(np.asarray(g)[order_of(s)], k) / ideal


def avg_prec(rel, s):
    rel = np.asarray(rel, dtype=bool)[order_of(s)]
    R = int(rel.sum())
    if R == 0:
        return float("nan")
    hits = np.cumsum(rel)
    return float(np.sum(hits[rel] / (np.nonzero(rel)[0] + 1)) / R)


def evaluate(data, s, k=10):
    nd = np.empty(data.nq)
    ap = np.empty(data.nq)
    for q in range(data.nq):
        r = data.rows(q)
        nd[q] = ndcg(data.g[r], s[r], k)
        ap[q] = avg_prec(data.g[r] > 0, s[r])
    return nd, ap


def mean(xs):
    """Mean of a list of floats by math.fsum (the built-in sum differs between Python 3.11 and 3.12+)."""
    xs = list(xs)
    return math.fsum(xs) / len(xs)


def randtest(a, b, trials=20000, seed=1):
    """Paired randomization test of the mean difference b - a, two-sided: the algorithm and random stream of
    ../cranfield/cranexp.py's randtest, with fsum in place of the built-in sum.
    Monte Carlo p-value (b + 1)/(B + 1): b of the B sampled sign assignments are at least as extreme as
    the observed one, which is counted as one more sample (Theorem 6 of the library article
    permutation-tests; b/B is not a valid p-value and can be exactly 0)."""
    import random
    rng = random.Random(seed)
    d = [y - x for x, y in zip(a, b)]
    obs = abs(mean(d))
    c = 0
    for _ in range(trials):
        if abs(mean([x if rng.random() < .5 else -x for x in d])) >= obs - 1e-12:
            c += 1
    return (c + 1) / (trials + 1)


def nanmean(v):
    v = np.asarray(v, dtype=float)
    v = v[~np.isnan(v)]
    return float(np.sum(v) / len(v))


def median_iqr(values):
    q1, med, q3 = np.percentile(np.asarray(values, dtype=float), [25, 50, 75])
    return float(med), float(q1), float(q3)


def fmt(x, places=3):
    """Round half up from the decimal expansion of the float (never by float formatting alone)."""
    from decimal import Decimal, ROUND_HALF_UP
    return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------- RankNet
def ranknet(s, I, J, sigma=1.0, weight=None):
    """Cost sum over pairs of log(1 + exp(-sigma (s_i - s_j))) and the per-document lambdas dC/ds."""
    d = sigma * (s[I] - s[J])
    cost = np.logaddexp(0.0, -d)
    lam_pair = -sigma / (1.0 + np.exp(d))            # dC_ij/ds_i, negative
    if weight is not None:
        cost = cost * weight
        lam_pair = lam_pair * weight
    n = len(s)
    lam = np.bincount(I, weights=lam_pair, minlength=n) - np.bincount(J, weights=lam_pair, minlength=n)
    return float(np.sum(cost)), lam


def train_linear(data, loss="ranknet", iters=300, lr=10.0, l2=1e-3, sigma=1.0, w0=None, weight=None, trace=None):
    """Full-batch gradient descent on the mean pair cost, as ../cranfield/ltr_example.py trains RankNet:
    w <- w - lr * (gradient / number of pairs) - 0.5 * l2 * w  (its lr = 0.5 times 20, its decay lr * l2)."""
    w = np.zeros(data.X.shape[1]) if w0 is None else np.array(w0, dtype=float)
    npairs = max(len(data.I), 1)
    for it in range(iters):
        s = data.X @ w
        if loss == "ranknet":
            c, lam = ranknet(s, data.I, data.J, sigma, weight)
        elif loss == "hinge":
            m = s[data.I] - s[data.J]
            act = (m < 1).astype(float)
            if weight is not None:
                act = act * weight
            c = float(np.sum(np.maximum(0, 1 - m) * (1 if weight is None else weight)))
            lam = -np.bincount(data.I, weights=act, minlength=len(s)) + np.bincount(data.J, weights=act, minlength=len(s))
        else:
            raise ValueError(loss)
        if trace is not None:
            trace.append(c / npairs)
        w = w - lr * (data.X.T @ lam) / npairs - 0.5 * l2 * w
    return w


# ---------------------------------------------------------------- regression trees on binned features
def make_bins(X, nbins=64):
    """Per feature, up to nbins - 1 cut points at quantiles of its distinct values; returns (cuts, codes)."""
    cuts, codes = [], np.zeros(X.shape, dtype=np.int16)
    for k in range(X.shape[1]):
        u = np.unique(X[:, k])
        if len(u) > nbins:
            qs = np.quantile(X[:, k], np.arange(1, nbins) / nbins)
            c = np.unique(qs)
        else:
            c = (u[:-1] + u[1:]) / 2
        cuts.append(c)
        codes[:, k] = np.searchsorted(c, X[:, k], side="left")      # code b means value > c[b-1] and <= c[b]
    return cuts, codes


def apply_bins(cuts, X):
    codes = np.zeros(X.shape, dtype=np.int16)
    for k in range(X.shape[1]):
        codes[:, k] = np.searchsorted(cuts[k], X[:, k], side="left")
    return codes


def fit_tree(codes, cuts, r, depth=3, min_leaf=5, rows=None):
    """Least-squares regression tree for targets r, grown level by level. A split on feature k at cut b sends
    rows with code <= b left. Returns a dict of arrays; 'gain' is the reduction in the sum of squared errors
    achieved by each internal node's split."""
    n_all = len(r)
    rows = np.arange(n_all) if rows is None else rows
    nodes = [{"rows": rows, "depth": 0}]
    feat, cut, left, right, value, gain, size = [], [], [], [], [], [], []
    i = 0
    while i < len(nodes):
        nd = nodes[i]
        idx = nd["rows"]
        rr = r[idx]
        S, n = float(np.sum(rr)), len(idx)
        feat.append(-1); cut.append(-1); left.append(-1); right.append(-1)
        value.append(S / n); gain.append(0.0); size.append(n)
        best = (1e-12, None, None)
        if nd["depth"] < depth and n >= 2 * min_leaf:
            for k in range(codes.shape[1]):
                nb = len(cuts[k]) + 1
                if nb < 2:
                    continue
                ck = codes[idx, k]
                cnt = np.cumsum(np.bincount(ck, minlength=nb))[:-1]
                sm = np.cumsum(np.bincount(ck, weights=rr, minlength=nb))[:-1]
                ok = (cnt >= min_leaf) & (n - cnt >= min_leaf)
                if not ok.any():
                    continue
                nl = np.where(ok, cnt, 1)
                nr = np.where(ok, n - cnt, 1)
                imp = np.where(ok, sm * sm / nl + (S - sm) ** 2 / nr - S * S / n, -np.inf)
                b = int(np.argmax(imp))
                if imp[b] > best[0]:
                    best = (float(imp[b]), k, b)
        if best[1] is not None:
            g, k, b = best
            go_left = codes[idx, k] <= b
            feat[i], cut[i], gain[i] = k, b, g
            left[i] = len(nodes)
            nodes.append({"rows": idx[go_left], "depth": nd["depth"] + 1})
            right[i] = len(nodes)
            nodes.append({"rows": idx[~go_left], "depth": nd["depth"] + 1})
        i += 1
    return {"feat": np.array(feat), "cut": np.array(cut), "left": np.array(left), "right": np.array(right),
            "value": np.array(value), "gain": np.array(gain), "size": np.array(size)}


def predict_tree(tree, codes):
    node = np.zeros(len(codes), dtype=int)
    for _ in range(64):
        f = tree["feat"][node]
        inner = f >= 0
        if not inner.any():
            break
        ii = np.nonzero(inner)[0]
        go_left = codes[ii, f[ii]] <= tree["cut"][node[ii]]
        node[ii] = np.where(go_left, tree["left"][node[ii]], tree["right"][node[ii]])
    return tree["value"][node]


def gbrt(codes, cuts, y, ntrees=100, lr=0.1, depth=3, min_leaf=5, subsample=1.0, rng=None, staged=None):
    """Gradient boosting for squared error: each tree is fitted to the residuals y - F. Returns (f0, trees).
    staged, if given, is called after each tree with (number of trees, f0, trees)."""
    f0 = float(np.sum(y) / len(y))
    F = np.full(len(y), f0)
    trees = []
    for t in range(ntrees):
        rows = None
        if subsample < 1.0:
            rows = np.sort(rng.choice(len(y), size=int(round(subsample * len(y))), replace=False))
        tree = fit_tree(codes, cuts, y - F, depth, min_leaf, rows)
        tree["value"] = tree["value"] * lr
        F = F + predict_tree(tree, codes)
        trees.append(tree)
        if staged is not None:
            staged(t + 1, f0, trees)
    return f0, trees


def gbrt_predict(f0, trees, codes, upto=None):
    F = np.full(len(codes), f0)
    for tree in trees[:upto]:
        F = F + predict_tree(tree, codes)
    return F


def split_importance(trees, m):
    """Sum over all splits on each feature of the split's reduction in squared error."""
    imp = np.zeros(m)
    for tree in trees:
        inner = tree["feat"] >= 0
        np.add.at(imp, tree["feat"][inner], tree["gain"][inner])
    return imp


# ---------------------------------------------------------------- page checks
def _token_pattern(shown):
    """A regular expression for `shown` as a whole token: a number is not part of a longer number (no digit,
    letter, decimal point, minus sign or thousands separator joined to it), and a thousands separator may be
    written `,` or `{,}` (inside mathematics)."""
    import re
    s = str(shown)
    body = re.escape(s).replace(",", r"(?:,|\{,\})")
    head = r"(?<![\w.\-−])" if s[0].isalnum() else ""
    if s[0] in "-−":                                    # a minus sign may be written either way
        body = "[-−]" + body[2 if body.startswith("\\-") else 1:]
        head = r"(?<![\w.])"
    tail = r"(?![\w]|[.,]\d|\{,\})" if s[-1].isalnum() else ""
    return re.compile(head + body + tail)


def page_checker(slug, section="library"):
    """chk(shown, cond, ctx) asserts the condition, and that the string appears on the page as a whole token
    with the context string `ctx` earlier on the same line (a paragraph, list item or table row) and at most
    `near` characters before it. ctx="" is allowed only for a shown string of several words, which carries its
    own context."""
    page = HERE.parents[2] / "app" / "content" / section / f"{slug}.md"
    text = page.read_text(encoding="utf-8") if page.exists() else None
    missing = []
    count = [0]

    def chk(shown, cond=True, ctx=None, near=400):
        assert cond, f"check failed for {shown!r}"
        assert ctx is not None, f"no context given for {shown!r}"
        assert ctx or " " in str(shown), f"empty context for the single token {shown!r}"
        count[0] += 1
        if text is None:
            return shown
        pat = _token_pattern(shown)
        for line in text.split("\n"):
            for m in pat.finditer(line):
                before = line[max(0, m.start() - near):m.start()]
                if ctx == "" or ctx in before:
                    return shown
        missing.append(f"{shown!r} after {ctx!r}")
        return shown

    def report():
        if text is None:
            print(f"[page {slug}.md not written yet: values not checked against it]")
        elif missing:
            raise AssertionError(f"{len(missing)} of {count[0]} values not on the page in context: " + "; ".join(missing[:60]))
        else:
            print(f"all {count[0]} checked values appear on {slug}.md, each as a whole token after its context")
    return chk, report


def close(a, b, tol=5e-4):
    return abs(a - b) < tol
