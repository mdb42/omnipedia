"""Exact analysis of the convex combination f(alpha) = alpha * s + (1 - alpha) * l of two per-query score vectors,
for hybrid-retrieval.py. NumPy only.

For one query, every document's fused score is a straight line in alpha. Two facts make the analysis exact:

1. (dominance) A document can be in the top k for some alpha in [0, 1] only if fewer than k documents beat it on
   both scores. If l_j > l_d and s_j > s_d then f_j(alpha) > f_d(alpha) for every alpha in [0, 1], since a convex
   combination of two strict inequalities is strict.
2. (breakpoints) Two lines cross at most once, so the order of the candidates changes only at the crossings
   alpha* = (l_b - l_a) / ((s_a - s_b) - (l_a - l_b)) that fall in (0, 1). Between consecutive crossings any
   measure of the top k is constant.

    candidates(l, s, k)          -> indices of the documents that can reach the top k
    steps(l, s, ids, metric, k)  -> (breakpoints b_1 < ... < b_m, values v_0..v_m): metric of the top-k list on
                                    (0, b_1), (b_1, b_2), ..., (b_m, 1); ties in score broken by document number,
                                    as in every script of the part
    mean_step(list of steps)     -> (breakpoints, mean values): the mean over queries as a step function
    value_at(step, alpha)        -> the step function's value at alpha (alpha not a breakpoint)
"""
import math

import numpy as np


def candidates(l, s, k=10):
    l = np.asarray(l, float)
    s = np.asarray(s, float)
    n = len(l)
    # number of documents strictly better on both scores, for every document
    order = np.argsort(-l, kind='stable')
    dom = np.zeros(n, int)
    # O(n^2) in blocks is fine for n = 1,400
    for start in range(0, n, 256):
        idx = np.arange(start, min(n, start + 256))
        dom[idx] = ((l[None, :] > l[idx, None]) & (s[None, :] > s[idx, None])).sum(axis=1)
    return np.nonzero(dom < k)[0]


def _topk(l, s, ids_int, alpha, k):
    f = alpha * s + (1 - alpha) * l
    order = np.lexsort((ids_int, -f))
    return order[:k]


def steps(l, s, docnum, metric, k=10):
    """l, s: scores of all documents of one query; docnum: integer document numbers (tie order);
    metric(list of document indices in rank order) -> float. Returns (breakpoints, values)."""
    l = np.asarray(l, float)
    s = np.asarray(s, float)
    cand = candidates(l, s, k)
    lc, sc, dc = l[cand], s[cand], np.asarray(docnum)[cand]
    a, b = np.triu_indices(len(cand), 1)
    den = (sc[a] - sc[b]) - (lc[a] - lc[b])
    num = lc[b] - lc[a]
    with np.errstate(divide='ignore', invalid='ignore'):
        x = num / den
    ok = (den != 0) & (x > 0) & (x < 1)
    bps = np.unique(x[ok])
    edges = np.concatenate([[0.0], bps, [1.0]])
    mids = (edges[:-1] + edges[1:]) / 2
    vals = []
    for m in mids:
        top = _topk(lc, sc, dc, m, k)
        vals.append(metric([int(i) for i in cand[top]]))
    vals = np.array(vals)
    # merge equal neighbours
    keep = np.concatenate([[True], vals[1:] != vals[:-1]])
    bps_kept = bps[keep[1:]]
    return bps_kept, vals[keep]


def value_at(step, alpha):
    bps, vals = step
    return float(vals[np.searchsorted(bps, alpha, side='right')])


def endpoint(l, s, docnum, metric, alpha, k=10):
    """The metric at alpha exactly (alpha = 0 or 1 included), ties by document number."""
    l = np.asarray(l, float)
    s = np.asarray(s, float)
    top = _topk(l, s, np.asarray(docnum), alpha, k)
    return metric([int(i) for i in top])


def mean_step(step_list):
    """Mean over queries of step functions, exactly: events (breakpoint, change) summed in order."""
    n = len(step_list)
    base = math.fsum(float(v[0]) for _, v in step_list)
    ev_x, ev_d = [], []
    for bps, vals in step_list:
        if len(bps):
            ev_x.append(bps)
            ev_d.append(np.diff(vals))
    if not ev_x:
        return np.array([]), np.array([base / n])
    x = np.concatenate(ev_x)
    d = np.concatenate(ev_d)
    o = np.argsort(x, kind='stable')
    x, d = x[o], d[o]
    ux, start = np.unique(x, return_index=True)
    sums = np.add.reduceat(d, start)
    totals = base + np.concatenate([[0.0], np.cumsum(sums)])
    return ux, totals / n


def best_interval(step):
    """(lo, hi, value) of the best interval of a step function on (0, 1); ties go to the lowest alpha."""
    bps, vals = step
    edges = np.concatenate([[0.0], bps, [1.0]])
    i = int(np.argmax(vals))
    return float(edges[i]), float(edges[i + 1]), float(vals[i])
