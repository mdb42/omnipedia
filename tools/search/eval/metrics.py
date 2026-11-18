"""Query sets, relevance judgments, metrics and bootstrap intervals.

Known-item metrics, per query, from the rank r of the one target page
(None if it is not in the returned list):
    RR = 1/r (0 if missing); S@k = 1 if r <= k.
Topical metrics, per query, from graded judgments (qrels.tsv, grades 0-3):
    nDCG@10 with gain 2^g - 1 and discount 1/log2(rank + 1), normalized by the
    ideal ordering of all judged pages for the query; unjudged pages count as 0.
    R@20 = share of the query's relevant pages (grade >= 2) in the top 20.
    J@10 = share of the top 10 that is judged (pool coverage; not a quality measure).
Several judges per pair: grades are averaged unless a judge is chosen.

Bootstrap: queries are resampled with replacement (default 10,000 times, seeded);
the interval is the 2.5th to 97.5th percentile of the resampled means. The
paired version resamples the per-query differences between two rankers.
"""
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEARCH = HERE.parent
RESAMPLES = 10_000
SEED = 20261113
REL = 2  # grade at or above which a page counts as relevant for recall


def read_text(path, at=None):
    """A file's text; with at=<commit>, as it was at that commit (from git), so that a script can keep
    reporting the judgments it was written from after qrels.tsv or pool.tsv grow."""
    if at is None:
        return Path(path).read_text(encoding='utf-8')
    import subprocess
    root = HERE.parents[2]
    rel = Path(path).resolve().relative_to(root).as_posix()
    return subprocess.run(['git', '-C', str(root), 'show', f'{at}:{rel}'], capture_output=True, check=True).stdout.decode('utf-8')


def read_tsv(path, at=None):
    lines = [l for l in read_text(path, at).splitlines() if l.strip() and not l.startswith('#')]
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:]]


def legacy_set():
    """tools/search/queries.tsv: first half tune, second half held (as in the original evaluate.py)."""
    rows = [l.split('\t') for l in (SEARCH / 'queries.tsv').read_text(encoding='utf-8').splitlines()
            if l.strip() and not l.startswith('#')]
    half = len(rows) // 2
    return [{'qid': f'L{i + 1:02d}', 'query': q, 'slug': t, 'split': 'tune' if i < half else 'held',
             'section': 'wiki'} for i, (q, t) in enumerate(rows)]


def known_set():
    return read_tsv(HERE / 'known_items.tsv')


def topical_set():
    return read_tsv(HERE / 'topical.tsv')


def qrels(judge=None, at=None):
    """{qid: {slug: grade}}; grades averaged over judges unless judge is given; at=<commit> reads the
    judgments as they were at that commit."""
    path = HERE / 'qrels.tsv'
    if at is None and not path.exists():
        return {}
    acc = defaultdict(lambda: defaultdict(list))
    for r in read_tsv(path, at):
        if judge and r.get('judge') != judge:
            continue
        acc[r['qid']][r['slug']].append(float(r['grade']))
    return {q: {s: sum(g) / len(g) for s, g in d.items()} for q, d in acc.items()}


# ---- per-query metrics ----------------------------------------------------
def known_item(slugs, target):
    r = slugs.index(target) + 1 if target in slugs else None
    return {'rank': r, 'RR': 1 / r if r else 0.0,
            'S@1': float(bool(r and r <= 1)), 'S@3': float(bool(r and r <= 3)), 'S@10': float(bool(r and r <= 10))}


def dcg(gains):
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))


def topical(slugs, judged):
    """judged: {slug: grade} for one query (may be empty)."""
    top = slugs[:10]
    ideal = dcg(sorted(judged.values(), reverse=True)[:10])
    rel = {s for s, g in judged.items() if g >= REL}
    out = {'nDCG@10': dcg([judged.get(s, 0.0) for s in top]) / ideal if ideal > 0 else float('nan'),
           'J@10': sum(s in judged for s in top) / 10}
    out['R@20'] = len(rel & set(slugs[:20])) / len(rel) if rel else float('nan')
    return out


# ---- bootstrap ------------------------------------------------------------
def resample_index(n, resamples=RESAMPLES, seed=SEED):
    """One (resamples x n) matrix of query indices, shared by every metric of a split."""
    return np.random.default_rng(seed).integers(0, n, size=(resamples, n))


def ci(values, idx):
    """Mean and 95% percentile interval of values (NaNs dropped, with idx redrawn for the rest)."""
    v = np.asarray(values, dtype=float)
    keep = ~np.isnan(v)
    if not keep.all():
        v = v[keep]
        if len(v) == 0:
            return float('nan'), float('nan'), float('nan'), 0
        idx = resample_index(len(v), idx.shape[0])
    means = v[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(v.mean()), float(lo), float(hi), len(v)


def paired(a, b, idx):
    """Mean of b - a, its 95% interval, and the share of resamples with b - a <= 0."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    keep = ~(np.isnan(a) | np.isnan(b))
    d = (b - a)[keep]
    if len(d) == 0:
        return float('nan'), float('nan'), float('nan'), float('nan'), 0
    if not keep.all():
        idx = resample_index(len(d), idx.shape[0])
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi), float((means <= 0).mean()), len(d)


def weighted_kappa(pairs, k=4):
    """Quadratic-weighted Cohen's kappa for pairs of integer grades 0..k-1."""
    if not pairs:
        return float('nan')
    obs = np.zeros((k, k))
    for x, y in pairs:
        obs[int(x), int(y)] += 1
    obs /= obs.sum()
    exp = np.outer(obs.sum(1), obs.sum(0))
    w = np.array([[(i - j) ** 2 for j in range(k)] for i in range(k)]) / (k - 1) ** 2
    return float(1 - (w * obs).sum() / (w * exp).sum()) if (w * exp).sum() else float('nan')
