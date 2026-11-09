"""How far shard-local idf drifts from global idf, for /wiki/search-at-scale.

Reuters-21578 (NLTK ApteMod, 10,788 stories; loader in ../indexing/reuters_data.py)
is split at random into S equal shards. For every term and every shard on which the
term occurs, compare the shard's idf, log10(N_s / df_s), with the global idf,
log10(N / df). Terms are grouped by global document frequency. 30 seeds; reports
the median over seeds of each band's median absolute error, with the interquartile
range over seeds, and the share of (term, shard) pairs whose error exceeds 0.1.

Run (NLTK_DATA_DIR set as in ../indexing/README.md):
    python tools/experiments/foundations/shard_statistics.py
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'indexing'))
from reuters_data import documents, build_index  # noqa: E402

BANDS = [(1, 9), (10, 99), (100, 999), (1000, 10**9)]
SEEDS = range(30)


def quartiles(xs):
    q = statistics.quantiles(xs, n=4, method='inclusive')
    return q[0], statistics.median(xs), q[2]


def run(index, n, shards, seed):
    rng = random.Random(seed)
    ids = list(range(1, n + 1))
    rng.shuffle(ids)
    shard_of = {d: i % shards for i, d in enumerate(ids)}
    sizes = [0] * shards
    for d in ids:
        sizes[shard_of[d]] += 1
    errs = {b: [] for b in BANDS}
    for term, plist in index.items():
        df = len(plist)
        band = next(b for b in BANDS if b[0] <= df <= b[1])
        local = [0] * shards
        for d in plist:
            local[shard_of[d]] += 1
        g = math.log10(n / df)
        for s in range(shards):
            if local[s]:
                errs[band].append(abs(math.log10(sizes[s] / local[s]) - g))
    return errs


if __name__ == '__main__':
    docs = documents()
    n = len(docs)
    index = build_index(docs)
    print('documents:', n, ' terms:', len(index))
    for b in BANDS:
        print(f'  terms with df in {b}:', sum(1 for p in index.values() if b[0] <= len(p) <= b[1]))
    for shards in (8, 64):
        print(f'\nS = {shards} shards ({n // shards} or so stories each); 30 seeds')
        per_band_median = {b: [] for b in BANDS}
        per_band_big = {b: [] for b in BANDS}
        for seed in SEEDS:
            errs = run(index, n, shards, seed)
            for b in BANDS:
                per_band_median[b].append(statistics.median(errs[b]))
                per_band_big[b].append(sum(e > 0.1 for e in errs[b]) / len(errs[b]))
        for b in BANDS:
            q1, m, q3 = quartiles(per_band_median[b])
            f1, fm, f3 = quartiles(per_band_big[b])
            print(f'  df {b[0]}-{b[1] if b[1] < 10**9 else "max"}: median |idf error| {m:.3f} '
                  f'(IQR {q1:.3f}-{q3:.3f}); share > 0.1: {fm:.3f} (IQR {f1:.3f}-{f3:.3f})')
