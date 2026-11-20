"""Shared module for writer A's articles of the unit Study Design, Sampling and Causal Inference
(potential-outcomes, randomized-experiments, factorial-and-block-designs). Not run.

NumPy only; works under the system Python and the repository environment.

- science(): the Cranfield science table written by build_cranfield_science_table.py
  (data/cranfield-science-table.json): 225 queries, AP under the eight BM25 configurations keyed
  'stem norm stop' as '111', '011', ..., the TF-IDF AP and the number of relevant documents.
- stemming(): the running treatment of the unit, Y(1) = AP with Porter stemming ('111', the "BM25"
  run of the retrieval-evaluation articles), Y(0) = AP without it ('011', "BM25 unstemmed").
- var1(x): finite-population variance with divisor n - 1, summed with math.fsum.
- neyman(y1, y0, n1): the exact variance of the difference in means under complete randomization,
  S1^2/n1 + S0^2/n0 - Stau^2/n, and the expectation of Neyman's estimator, S1^2/n1 + S0^2/n0.
- assignments(rng, n, n1, size): a (size x n) 0/1 array, each row a uniformly random assignment of
  exactly n1 treated units (complete randomization).
- diff_means(W, y1, y0): difference in means for each row of W; neyman_hat(W, y1, y0): s1^2/n1 + s0^2/n0.
- med_iqr(values): median and quartiles (NumPy's default linear interpolation), as floats.
"""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TABLE = HERE / 'data' / 'cranfield-science-table.json'


def science():
    d = json.loads(TABLE.read_text(encoding='utf-8'))
    out = {
        'qids': list(d['queries']),
        'ap': {k: np.array(v, dtype=float) for k, v in d['ap'].items()},
        'tfidf': np.array(d['tfidf_ap'], dtype=float),
        'nrel': np.array(d['n_relevant'], dtype=float),
        'qterms': np.array(d['query_terms'], dtype=float),
    }
    assert len(out['qids']) == 225 and all(len(v) == 225 for v in out['ap'].values())
    return out


def stemming(sc=None):
    sc = sc or science()
    return sc['ap']['111'].copy(), sc['ap']['011'].copy()


def mean(x):
    return math.fsum(x) / len(x)


def var1(x):
    m = mean(x)
    return math.fsum((v - m) ** 2 for v in x) / (len(x) - 1)


def cov1(x, y):
    mx, my = mean(x), mean(y)
    return math.fsum((a - mx) * (b - my) for a, b in zip(x, y)) / (len(x) - 1)


def neyman(y1, y0, n1):
    n = len(y1)
    n0 = n - n1
    s1, s0, st = var1(y1), var1(y0), var1(np.asarray(y1) - np.asarray(y0))
    return s1 / n1 + s0 / n0 - st / n, s1 / n1 + s0 / n0


def assignments(rng, n, n1, size):
    keys = rng.random((size, n))
    ranks = np.argsort(np.argsort(keys, axis=1), axis=1)
    return (ranks < n1).astype(np.int8)


def permuted_assignments(rng, n, n1, size):
    """Like assignments(), drawn by shuffling a vector of n1 ones and n - n1 zeros in each row
    (Generator.permuted); faster, used for the reference draws of randomization tests."""
    base = np.zeros((size, n), dtype=np.int8)
    base[:, :n1] = 1
    return rng.permuted(base, axis=1)


def diff_means(W, y1, y0):
    W = np.asarray(W, dtype=float)
    n1 = W.sum(axis=1)
    n0 = W.shape[1] - n1
    return (W @ y1) / n1 - ((1 - W) @ y0) / n0


def neyman_hat(W, y1, y0):
    W = np.asarray(W, dtype=float)
    n1 = W.sum(axis=1)
    n0 = W.shape[1] - n1
    m1 = (W @ y1) / n1
    m0 = ((1 - W) @ y0) / n0
    ss1 = (W @ (y1 ** 2)) - n1 * m1 ** 2
    ss0 = ((1 - W) @ (y0 ** 2)) - n0 * m0 ** 2
    return ss1 / (n1 - 1) / n1 + ss0 / (n0 - 1) / n0


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    return float(np.median(a)), float(np.percentile(a, 25)), float(np.percentile(a, 75))
