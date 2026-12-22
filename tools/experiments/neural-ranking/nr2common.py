"""Helpers shared by three scripts of the part Neural Ranking and Hybrid Retrieval
(late-interaction-and-colbert.py, learned-sparse-retrieval.py, hybrid-retrieval.py). No model is loaded here.

    cran()                  tools/experiments/cranfield/cranexp.py as a module (analyzer, postings, judgments)
    bm25_scores(q)          {doc_id: BM25 score} for an analyzed query, exactly cranexp.bm25's sum (k1 1.2, b 0.75)
    rank_of_scores(sc)      doc ids by score, ties by document number (cranexp's order)
    dense_scores()          (doc_ids, query_ids, S): the dense retriever's cosines (tools/experiments/dense/encode.py), S[query row, doc row]
    measure(rank, judged)   nDCG@10 (gain 5 - grade), recall@10/100/1000, AP@1000
    paired(a, b)            mean difference b - a, t, two-sided p of the paired t-test, randomization p (20,000
                            sign flips, seed 1), 95% bootstrap interval (10,000 resamples, seed 20261113), wins/losses
    Checks, half_up         from tools/experiments/dense/siteruns.py (each shown number asserted against the page)

Needs the repository environment (.venv: NumPy, SciPy, NLTK, ir_datasets).
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DENSE = ROOT / 'tools' / 'experiments' / 'dense'
for p in (str(DENSE), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import encode  # noqa: E402
import siteruns as SR  # noqa: E402

Checks, half_up, fmean = SR.Checks, SR.half_up, SR.fmean
cran = SR.cran


def bm25_scores(q, k1=1.2, b=0.75):
    C = cran()
    sc = {}
    for t in q:
        if t not in C.postings:
            continue
        idf = math.log(1 + (C.N - C.df[t] + 0.5) / (C.df[t] + 0.5))
        for d, c in C.postings[t].items():
            sc[d] = sc.get(d, 0.0) + idf * c * (k1 + 1) / (c + k1 * (1 - b + b * C.dlen[d] / C.avgdl))
    return sc


def rank_of_scores(sc):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


def dense_scores():
    cv = encode.cranfield_vectors()
    return cv['doc_ids'], cv['query_ids'], (cv['queries'] @ cv['docs'].T).astype(np.float64)


def measure(rank, judged):
    C = cran()
    return {'ndcg10': SR.ndcg_cran(rank, judged, 10), 'r10': SR.recall_cran(rank, judged, 10),
            'r100': SR.recall_cran(rank, judged, 100), 'r1000': SR.recall_cran(rank, judged, 1000),
            'ap': C.ap(rank[:1000], judged)}


def paired(a, b):
    from scipy import stats
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    n = len(d)
    mean = math.fsum(d) / n
    sd = math.sqrt(math.fsum((x - mean) ** 2 for x in d) / (n - 1))
    t = mean / (sd / math.sqrt(n)) if sd > 0 else float('nan')
    p = 2 * stats.t.sf(abs(t), n - 1) if sd > 0 else float('nan')
    _, lo, hi, _ = SR.paired_boot(a, b)
    return {'diff': mean, 't': t, 'p': p, 'p_rand': SR.randtest(a, b), 'lo': lo, 'hi': hi,
            'wins': int((d > 1e-12).sum()), 'losses': int((d < -1e-12).sum()), 'sd': sd}
