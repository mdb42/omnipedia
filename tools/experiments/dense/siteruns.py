"""Helpers shared by the scripts of the part Text Embeddings and Dense Retrieval, written for three of its articles:
hard-negatives-and-distillation, limits-of-single-vector-retrieval, evaluating-embedding-models.

Everything that touches a model goes through encode.py (the part's one encoder wrapper); this module only
adds the things those three scripts need in common:

    siteruns.site_index()                       the site's BM25F index (app.search.SearchIndex) on the snapshot pages
    siteruns.bm25f(index, query, limit)         -> [slug, ...]   the live ranker (spelling correction on)
    siteruns.dense_pages(qvec, V, passages)     -> [slug, ...]   pages by their best passage (MaxP), cosine
    siteruns.known_items()                      the 200 known-item queries whose target is in the snapshot
    siteruns.rank_of(slugs, target)             1-based rank or None
    siteruns.ndcg10_site(slugs, judged)         nDCG@10, gain 2^g - 1, as tools/search/eval/metrics.py
    siteruns.cran()                             Cranfield as tools/experiments/cranfield/cranexp.py reads it
    siteruns.ndcg_cran(rank, judged, k)         nDCG@k with gain 5 - grade (cranexp.ndcg, summed with fsum)
    siteruns.recall_cran(rank, judged, k)       share of the relevant documents in the top k
    siteruns.boot_ci / paired_boot / randtest   intervals and paired tests (fixed seeds, fsum)
    siteruns.half_up(x, places)                 exact half-up rounding of a Fraction or a float's exact value
    siteruns.Checks                             collects (value, shown) pairs and checks them against a page

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, NLTK,
ir_datasets, and the site's own packages. No model is loaded here.
"""
import importlib
import math
import os
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import encode  # noqa: E402

LIBRARY = ROOT / 'app' / 'content' / 'library'


# ---- rounding and page checks ---------------------------------------------------------------------------
def half_up(x, places=3):
    """x rounded half up at the given number of decimals, as a string. A float is taken at its exact
    binary value (Fraction(x)), so the result never depends on float formatting."""
    q = Fraction(x) * 10 ** places
    n = math.floor(q + Fraction(1, 2)) if q >= 0 else -math.floor(-q + Fraction(1, 2))
    s = f'{abs(n):0{places + 1}d}'
    out = (s[:-places] + '.' + s[-places:]) if places else s
    whole, _, frac = out.partition('.')
    whole = f'{int(whole):,}'
    out = whole + ('.' + frac if frac else '')
    return ('-' if n < 0 else '') + out


class Checks:
    """chk(value, shown) asserts that value rounds (half up) to the string shown; done(slug) then asserts
    that every shown string occurs on the page, so a number cannot be on the page without being computed
    here, nor be computed here and misquoted there."""

    def __init__(self):
        self.shown = []

    def __call__(self, value, shown, what=''):
        places = len(shown.split('.')[1]) if '.' in shown else 0
        got = half_up(value, places)
        if os.environ.get('DENSE_DRAFT'):       # drafting aid: report instead of failing
            if got != shown:
                print(f'      [draft] {what or "value"}: computed {got}, script says {shown}')
            return got
        assert got == shown, (what, got, shown)
        self.shown.append((shown, what))
        return shown

    def text(self, shown, what=''):
        """A string that must be on the page (a name, a query, an integer already asserted elsewhere)."""
        self.shown.append((shown, what))

    def done(self, slug):
        page = LIBRARY / f'{slug}.md'
        if not page.exists():
            print(f'\n(page {slug}.md not written yet: {len(self.shown)} values computed, none checked on the page)')
            return
        text = page.read_text(encoding='utf-8')
        missing = [(s, w) for s, w in self.shown if s not in text]
        assert not missing, f'not on the page: {missing}'
        print(f'\nall {len(self.shown)} checked values are on the page {slug}.md')


# ---- statistics -----------------------------------------------------------------------------------------
def fmean(xs):
    xs = list(xs)
    return math.fsum(xs) / len(xs)


def boot_ci(values, resamples=10_000, seed=20261113):
    """Mean and 95% percentile bootstrap interval over queries (the site's evaluation convention)."""
    v = np.asarray(values, dtype=float)
    idx = np.random.default_rng(seed).integers(0, len(v), size=(resamples, len(v)))
    means = v[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return fmean(v), float(lo), float(hi)


def paired_boot(a, b, resamples=10_000, seed=20261113):
    """Mean of b - a, its 95% percentile bootstrap interval, and the share of resamples with mean <= 0."""
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    idx = np.random.default_rng(seed).integers(0, len(d), size=(resamples, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return fmean(d), float(lo), float(hi), float((means <= 0).mean())


def randtest(a, b, trials=20_000, seed=1):
    """Two-sided paired randomization (sign-flip) test of mean(b - a) = 0, as cranexp.randtest, vectorized:
    b of the trials sign assignments have an absolute mean difference at least the observed one.
    Monte Carlo p-value (b + 1)/(B + 1): b of the B sampled sign assignments are at least as extreme as
    the observed one, which is counted as one more sample (Theorem 6 of the library article
    permutation-tests; b/B is not a valid p-value and can be exactly 0)."""
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    obs = abs(d.mean())
    signs = np.random.default_rng(seed).integers(0, 2, size=(trials, len(d))) * 2 - 1
    b = int((np.abs((signs * d).mean(axis=1)) >= obs - 1e-12).sum())
    return (b + 1) / (trials + 1)


def median_iqr(xs):
    q1, med, q3 = np.percentile(np.asarray(xs, dtype=float), [25, 50, 75])
    return float(med), float(q1), float(q3)


# ---- this site ------------------------------------------------------------------------------------------
_index = None


def site_index():
    global _index
    if _index is None:
        S = encode._app('search')
        _index = S.SearchIndex(encode.site_pages())
    return _index


def bm25f(index, query, limit=100):
    return [h['slug'] for h in index.search(query, limit=limit)['hits']]


def dense_pages(qvec, V, passages, limit=100):
    return [slug for slug, _, _ in encode.pages_from_passages(V @ qvec, passages, limit=limit)]


def known_items():
    """The known-item queries (tools/search/eval/known_items.tsv) whose target page is in the snapshot,
    read as they were at encode.EVAL_COMMIT, like the judgments: the working file has since lost a row
    (a page withdrawn on 2026-12-18), and these experiments stay fixed to their snapshot."""
    encode.site_topical()                      # puts tools/search/eval on the path
    M = importlib.import_module('metrics')
    slugs = {a['slug'] for a in encode.site_pages()}
    rows = M.read_tsv(M.HERE / 'known_items.tsv', encode.EVAL_COMMIT)
    kept = [r for r in rows if r['slug'] in slugs]
    return kept, len(rows)


def rank_of(slugs, target):
    return slugs.index(target) + 1 if target in slugs else None


def ndcg10_site(slugs, judged):
    """nDCG@10 with gain 2^g - 1 and discount 1/log2(r + 1), normalized by the ideal ordering of the judged
    pages; unjudged pages count as grade 0 (tools/search/eval/metrics.py: topical)."""
    def dcg(gs):
        return math.fsum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gs))
    ideal = dcg(sorted(judged.values(), reverse=True)[:10])
    return dcg([judged.get(s, 0.0) for s in slugs[:10]]) / ideal if ideal > 0 else float('nan')


# ---- Cranfield ------------------------------------------------------------------------------------------
_cran = None


def cran():
    """tools/experiments/cranfield/cranexp.py as a module (its analyzer, BM25, judgments, dev/test split)."""
    global _cran
    if _cran is None:
        p = str(ROOT / 'tools' / 'experiments' / 'cranfield')
        if p not in sys.path:
            sys.path.insert(0, p)
        _cran = importlib.import_module('cranexp')
    return _cran


def gain_cran(grade):
    return 5 - grade if grade > 0 else 0


def ndcg_cran(rank, judged, k=10):
    dcg = math.fsum(gain_cran(judged.get(d, 0)) / math.log2(i + 1) for i, d in enumerate(rank[:k], 1))
    ideal = sorted((gain_cran(g) for g in judged.values()), reverse=True)[:k]
    idcg = math.fsum(g / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg else 0.0


def recall_cran(rank, judged, k):
    rel = {d for d, g in judged.items() if g > 0}
    return len(rel & set(rank[:k])) / len(rel) if rel else float('nan')


def cran_split():
    """The seeded split of the 225 queries used by these pages (cranexp.py: random.Random(7), 112 development, 113 test)."""
    import random
    C = cran()
    qids = sorted(C.queries, key=int)
    sh = qids[:]
    random.Random(7).shuffle(sh)
    return sorted(sh[:112], key=int), sorted(sh[112:], key=int)
