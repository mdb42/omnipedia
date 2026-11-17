"""Shared NumPy code for the articles lambdarank-and-lambdamart, listwise-losses and learning-from-clicks.

Notation follows the unit (see the topic page learning-to-rank-methods): for one query, documents i = 1..n with
labels y_i (larger is better), gains g_i, scores s_i, ranks r_i (1-based, by decreasing score, ties broken by
position in the list), discount 1/log2(1 + r_i). lambda_i = dC/ds_i is NEGATIVE for a document whose score should
rise, as in the course article learning-to-rank and in Burges (2010).

Queries are held in padded arrays: X (Q, n, m), g (Q, n), mask (Q, n) with True for real documents.

    pad(groups)                         list of (X_q, g_q) -> X, g, mask
    ranks(s, mask)                      1-based ranks, ties by position
    ndcg(s, g, mask, k)                 nDCG@k per query (nan where no document has a positive gain)
    lambdas(s, g, mask, k, sigma, weighted)   lambda_i and the diagonal second derivatives w_i
    listnet_grad, listmle_grad          gradients of the two listwise losses with respect to the scores
    fit_tree, tree_predict              least-squares regression tree grown best-first to L leaves
    LambdaMART                          boosting with those trees and a Newton step in each leaf

Needs NumPy only; gives the same numbers under the system Python 3.13 and the repository's 3.11.
"""
import math

import numpy as np

BIG = 10 ** 9


def pad(groups):
    """groups: list of (X_q (n_q, m), g_q (n_q,)). Returns X (Q, n, m), g (Q, n), mask (Q, n)."""
    n = max(len(g) for _, g in groups)
    m = groups[0][0].shape[1]
    X = np.zeros((len(groups), n, m))
    g = np.zeros((len(groups), n))
    mask = np.zeros((len(groups), n), dtype=bool)
    for q, (Xq, gq) in enumerate(groups):
        X[q, :len(gq)] = Xq
        g[q, :len(gq)] = gq
        mask[q, :len(gq)] = True
    return X, g, mask


def ranks(s, mask):
    """1-based rank of every document by decreasing score; equal scores keep their list order. Padding ranks last."""
    key = np.where(mask, -s, np.inf)
    order = np.argsort(key, axis=1, kind="stable")
    r = np.empty_like(order)
    np.put_along_axis(r, order, np.arange(1, s.shape[1] + 1)[None, :].repeat(len(s), 0), axis=1)
    return r


def discount(r, k):
    return np.where(r <= k, 1.0 / np.log2(1.0 + r), 0.0)


def max_dcg(g, mask, k):
    ideal = -np.sort(-np.where(mask, g, 0.0), axis=1)[:, :k]
    return (ideal / np.log2(np.arange(2, ideal.shape[1] + 2))[None, :]).sum(axis=1)


def ndcg(s, g, mask, k=10, maxdcg=None):
    """nDCG@k per query; nan where the ideal DCG is zero. maxdcg may be supplied (e.g. from all judged documents)."""
    r = ranks(s, mask)
    dcg = (np.where(mask, g, 0.0) * discount(r, k)).sum(axis=1)
    z = max_dcg(g, mask, k) if maxdcg is None else maxdcg
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(z > 0, dcg / np.where(z > 0, z, 1.0), np.nan)


def average_precision(s, g, mask):
    """AP per query with every positive gain counted as relevant; nan where nothing is relevant."""
    order = np.argsort(np.where(mask, -s, np.inf), axis=1, kind="stable")
    rel = np.take_along_axis((g > 0) & mask, order, axis=1).astype(float)
    hits = np.cumsum(rel, axis=1)
    prec = hits / np.arange(1, s.shape[1] + 1)[None, :]
    R = rel.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(R > 0, (prec * rel).sum(axis=1) / np.where(R > 0, R, 1.0), np.nan)


def lambdas(s, g, mask, k=10, sigma=1.0, weighted=True, maxdcg=None, chunk=64):
    """LambdaRank gradients. Returns (lam, w, cost):
    lam[q, i] = sum over pairs (i, j) in I of lam_ij minus sum over pairs (j, i) in I of lam_ji, where
    I = {(i, j): g_i > g_j} and lam_ij = -sigma |dZ_ij| / (1 + exp(sigma (s_i - s_j)));
    w[q, i]   = sum over every pair containing i of sigma^2 |dZ_ij| rho_ij (1 - rho_ij), rho_ij = 1/(1 + exp(sigma (s_i - s_j)));
    cost[q]   = sum over I of |dZ_ij| log(1 + exp(-sigma (s_i - s_j))), with the ranks held fixed.
    |dZ_ij| = |g_i - g_j| |1/log2(1 + r_i) - 1/log2(1 + r_j)| / maxDCG@k if weighted, else 1 (RankNet)."""
    Q, n = s.shape
    lam = np.zeros((Q, n))
    w = np.zeros((Q, n))
    cost = np.zeros(Q)
    z = max_dcg(g, mask, k) if maxdcg is None else maxdcg
    gm = np.where(mask, g, 0.0)
    top = np.argsort(-gm, axis=1, kind="stable")          # a pair (i, j) in I needs g_i > g_j >= 0, so only
    npos = (gm > 0).sum(axis=1)                            # documents with a positive gain can come first
    for a in range(0, Q, chunk):
        sl = slice(a, a + chunk)
        R = int(npos[sl].max()) if len(npos[sl]) else 0
        if R == 0:
            continue
        sc, gc, mc = s[sl], gm[sl], mask[sl]
        ii = top[sl, :R]                                                       # (c, R) candidate first members
        si, gi = np.take_along_axis(sc, ii, 1), np.take_along_axis(gc, ii, 1)
        pair = (gi[:, :, None] > gc[:, None, :]) & mc[:, None, :]
        diff = si[:, :, None] - sc[:, None, :]
        rho = 1.0 / (1.0 + np.exp(np.clip(sigma * diff, -500, 500)))
        if weighted:
            d = discount(ranks(sc, mc), k)
            di = np.take_along_axis(d, ii, 1)
            zc = np.where(z[sl] > 0, z[sl], 1.0)
            dz = np.abs(gi[:, :, None] - gc[:, None, :]) * np.abs(di[:, :, None] - d[:, None, :]) / zc[:, None, None]
        else:
            dz = np.ones_like(diff)
        dz = np.where(pair, dz, 0.0)
        lij = -sigma * dz * rho
        hij = sigma * sigma * dz * rho * (1.0 - rho)
        lc, wc = -lij.sum(axis=1), hij.sum(axis=1)                             # as second member of a pair
        first_l, first_w = np.zeros_like(lc), np.zeros_like(wc)
        np.put_along_axis(first_l, ii, lij.sum(axis=2), 1)                     # as first member
        np.put_along_axis(first_w, ii, hij.sum(axis=2), 1)
        lam[sl], w[sl] = lc + first_l, wc + first_w
        cost[sl] = (dz * np.logaddexp(0.0, -sigma * diff)).sum(axis=(1, 2))
    return lam, w, cost


def softmax(a, mask):
    a = np.where(mask, a, -np.inf)
    a = a - a.max(axis=1, keepdims=True)
    e = np.exp(a)
    return e / e.sum(axis=1, keepdims=True)


def listnet_grad(s, y, mask):
    """ListNet top one cross entropy -sum_j P_y(j) log P_s(j) and its gradient P_s - P_y, per query."""
    ps, py = softmax(s, mask), softmax(y, mask)
    with np.errstate(divide="ignore", invalid="ignore"):
        loss = -np.where(mask, py * np.log(np.where(mask, ps, 1.0)), 0.0).sum(axis=1)
    return ps - py, loss


def listmle_grad(s, perm, mask, length=None):
    """ListMLE: minus the log Plackett-Luce probability of the permutation perm (Q, n: document index at each
    position, padding last), and its gradient with respect to the scores. With length (Q,) given, only the first
    length[q] factors are used: minus the log probability that those documents fill the first positions in order."""
    Q, n = s.shape
    sp = np.take_along_axis(np.where(mask, s, -np.inf), perm, axis=1)        # scores in permutation order
    mx = sp.max(axis=1, keepdims=True)
    e = np.exp(sp - mx)
    tail = np.cumsum(e[:, ::-1], axis=1)[:, ::-1]                              # sum over k >= j of exp(s_pi(k))
    nq = mask.sum(axis=1)
    L = nq if length is None else np.minimum(length, nq)
    use = np.arange(n)[None, :] < L[:, None]                                   # factors that enter the loss
    with np.errstate(divide="ignore", invalid="ignore"):
        loss = np.where(use, np.log(np.where(use, tail, 1.0)) - (sp - mx), 0.0).sum(axis=1)
        inv = np.where(use, 1.0 / np.where(use, tail, 1.0), 0.0)
    gp = e * np.cumsum(inv, axis=1) - use                                      # d loss / d s_pi(j)
    gp = np.where(np.isfinite(sp), gp, 0.0)
    grad = np.zeros((Q, n))
    np.put_along_axis(grad, perm, gp, axis=1)
    return grad, loss


def label_permutation(y, mask, rng=None):
    """A permutation sorted by decreasing label; ties in random order if rng is given, else in list order."""
    tie = rng.random(y.shape) if rng is not None else np.zeros(y.shape)
    key = np.where(mask, -y, np.inf)
    order = np.lexsort((tie, key), axis=1)
    return order


# ---- regression trees -------------------------------------------------------------------------------------------

def fit_tree(X, t, leaves, min_leaf=1, orders=None):
    """Least-squares regression tree on targets t, grown best-first (the leaf whose best split lowers the squared
    error most is split next) until it has `leaves` leaves. Splits are at midpoints between consecutive distinct
    values. Returns (nodes, leaf_of_row): nodes is a list of dicts {feature, threshold, left, right} or {leaf: id}."""
    N, m = X.shape
    if orders is None:
        orders = np.argsort(X, axis=0, kind="stable").T                      # (m, N)

    def best_split(member):
        cnt = int(member.sum())
        if cnt < 2 * min_leaf:
            return None
        idx = orders[member[orders]].reshape(m, cnt)                          # rows of the node, sorted per feature
        vals = X[idx, np.arange(m)[:, None]]
        cs = np.cumsum(t[idx], axis=1)
        tot = cs[:, -1:]
        nl = np.arange(1, cnt)[None, :]
        gain = cs[:, :-1] ** 2 / nl + (tot - cs[:, :-1]) ** 2 / (cnt - nl) - tot ** 2 / cnt
        ok = (vals[:, :-1] < vals[:, 1:]) & (nl >= min_leaf) & (cnt - nl >= min_leaf)
        gain = np.where(ok, gain, -np.inf)
        f, p = np.unravel_index(int(np.argmax(gain)), gain.shape)
        if not np.isfinite(gain[f, p]) or gain[f, p] <= 1e-12:
            return None
        return float(gain[f, p]), int(f), float((vals[f, p] + vals[f, p + 1]) / 2)

    nodes = [{"leaf": 0}]
    members = {0: np.ones(N, dtype=bool)}
    cand = {0: best_split(members[0])}
    n_leaves = 1
    while n_leaves < leaves:
        open_ = [(c[0], -i) for i, c in cand.items() if c is not None]
        if not open_:
            break
        i = -max(open_)[1]
        _, f, thr = cand.pop(i)
        mem = members.pop(i)
        left, right = mem & (X[:, f] <= thr), mem & (X[:, f] > thr)
        li, ri = len(nodes), len(nodes) + 1
        nodes[i] = {"feature": f, "threshold": thr, "left": li, "right": ri}
        nodes += [{"leaf": 0}, {"leaf": 0}]
        members[li], members[ri] = left, right
        cand[li], cand[ri] = best_split(left), best_split(right)
        n_leaves += 1
    leaf_of_row = np.zeros(N, dtype=int)
    for k, (i, mem) in enumerate(sorted(members.items())):
        nodes[i] = {"leaf": k}
        leaf_of_row[mem] = k
    return nodes, leaf_of_row


def tree_leaf(nodes, X):
    """Leaf id of every row of X."""
    out = np.zeros(len(X), dtype=int)
    stack = [(0, np.arange(len(X)))]
    while stack:
        i, rows = stack.pop()
        nd = nodes[i]
        if "leaf" in nd:
            out[rows] = nd["leaf"]
        else:
            go = X[rows, nd["feature"]] <= nd["threshold"]
            stack.append((nd["left"], rows[go]))
            stack.append((nd["right"], rows[~go]))
    return out


class LambdaMART:
    """Gradient boosting on the LambdaRank gradients (Wu, Burges, Svore and Gao 2010; Burges 2010, section 7).
    Each round: lambda_i and w_i for every training document from the current scores; a least-squares tree with
    `leaves` leaves fitted to -lambda_i; leaf value gamma = -sum(lambda_i) / sum(w_i) over the documents in the leaf;
    scores += eta * gamma. weighted=False drops |dZ| (boosted RankNet)."""

    def __init__(self, trees=100, leaves=8, eta=0.1, k=10, sigma=1.0, weighted=True, min_leaf=1):
        self.trees, self.leaves, self.eta, self.k = trees, leaves, eta, k
        self.sigma, self.weighted, self.min_leaf = sigma, weighted, min_leaf
        self.model = []

    def fit(self, X, g, mask, maxdcg=None, watch=None):
        """X (Q, n, m) padded. watch: optional function called after every tree with (number of trees, self)."""
        flat = X[mask]
        orders = np.argsort(flat, axis=0, kind="stable").T
        s = np.zeros(mask.shape)
        self.model = []
        for b in range(self.trees):
            lam, w, _ = lambdas(s, g, mask, self.k, self.sigma, self.weighted, maxdcg)
            nodes, leaf = fit_tree(flat, -lam[mask], self.leaves, self.min_leaf, orders)
            nl = leaf.max() + 1
            num = np.bincount(leaf, weights=-lam[mask], minlength=nl)
            den = np.bincount(leaf, weights=w[mask], minlength=nl)
            gamma = np.where(den > 1e-12, num / np.where(den > 1e-12, den, 1.0), 0.0)
            self.model.append((nodes, gamma))
            s[mask] += self.eta * gamma[leaf]
            if watch is not None:
                watch(b + 1, self)
        return self

    def predict(self, X, mask, upto=None):
        flat = X[mask]
        out = np.zeros(len(flat))
        for nodes, gamma in self.model[:upto]:
            out += self.eta * gamma[tree_leaf(nodes, flat)]
        s = np.zeros(mask.shape)
        s[mask] = out
        return s


def half_up(x, places):
    """Round a non-negative float half up at `places` decimals through its repr (for display)."""
    from decimal import Decimal, ROUND_HALF_UP
    return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def median_iqr(xs):
    q1, med, q3 = np.percentile(np.asarray(xs, dtype=float), [25, 50, 75])
    return float(med), float(q1), float(q3)


def fsum(xs):
    return math.fsum(float(v) for v in xs)
