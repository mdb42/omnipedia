"""Figures for the library article benchmarking-vector-indexes.

Run with the system python:  python tools/figures/benchmarking-vector-indexes.py [png_dir]
Data: tools/experiments/vectors/data/benchmarking-vector-indexes.json (written by
tools/experiments/vectors/benchmarking-vector-indexes.py) and data/hnsw-runs-base.json (written by
hnsw_runs.py for the article hnsw). GloVe-100, the 5,000 most frequent base words, 1,000 queries, 30 seeds.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'benchmarking-vector-indexes'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'tools' / 'experiments' / 'vectors' / 'data'
D = json.load(open(DATA / f'{SLUG}.json'))
H = json.load(open(DATA / 'hnsw-runs-base.json'))
NQ = 1000


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def med(rows):
    return np.median(np.array(rows, dtype=float), axis=0)


def frontier(cost, rec):
    """Points not dominated (no other point with recall >= and cost <=), sorted by cost."""
    order = np.lexsort((-rec, cost))
    keep, best = [], -1.0
    for i in order:
        if rec[i] > best:
            keep.append(i)
            best = rec[i]
    return cost[keep], rec[keep]


b = D['n5000']
N, K = b['n'], b['K']
curves = []
# IVF-Flat
runs = b['ivf']['runs']
curves.append(('IVF-Flat, K = 71', med([r['dist'] for r in runs]) / NQ, med([r['hits'] for r in runs]) / (NQ * 10)))
# product quantization with re-ranking: equivalents = 256 + R + N/10
runs = b['pq']['runs']
RS = sorted(int(R) for R in runs[0]['hits'])
curves.append(('PQ, re-ranked', np.array([256 + R + N / 10 for R in RS], dtype=float),
               med([[r['hits'][str(R)] for R in RS] for r in runs]) / (NQ * 10)))
# IVFADC with re-ranking: equivalents = K + 256 w + min(R, codes) + codes / 10
runs = b['ivfadc']['runs']
names = list(runs[0]['hits'])
cost, rec = [], []
for name in names:
    w, R = (int(v) for v in name.split(','))
    codes = np.median([r['codes'][str(w)] for r in runs]) / NQ
    cost.append(K + 256 * w + min(R, codes) + codes / 10)
    rec.append(np.median([r['hits'][name] for r in runs]) / (NQ * 10))
curves.append(('IVFADC, re-ranked', np.array(cost), np.array(rec)))
# LSH
for r_ in b['lsh_rs']:
    runs = b[f'lsh{r_}']['runs']
    T = sorted(int(t) for t in runs[0]['hits'])
    curves.append((f'LSH, r = {r_}', med([[r['dist'][str(t)] for t in T] for r in runs]) / NQ,
                   med([[r['hits'][str(t)] for t in T] for r in runs]) / (NQ * 10)))
# k-d tree with a leaf budget
kd = b['kdtree']
pts = [p for k, p in kd['points'].items()]
curves.append(('k-d tree, stopped early', np.array([p['dist'] / kd['queries'] for p in pts], dtype=float),
               np.array([p['hits'] / (kd['queries'] * 10) for p in pts], dtype=float)))
# HNSW (from the hnsw article's runs)
seeds = [H['seeds'][k] for k in sorted(H['seeds'], key=int)]
efs = sorted(int(e) for e in seeds[0]['searches'])
curves.append(('HNSW, M = 16', med([[s['searches'][str(e)]['dist_comps'] for e in efs] for s in seeds]) / NQ,
               med([[s['searches'][str(e)]['hits'] for e in efs] for s in seeds]) / (NQ * 10)))

order = ['HNSW, M = 16', 'IVF-Flat, K = 71', 'PQ, re-ranked', 'IVFADC, re-ranked'] + \
        [f'LSH, r = {r_}' for r_ in b['lsh_rs']] + ['k-d tree, stopped early']
styles = [('-', 'o'), ('--', 's'), ('-.', 'D'), (':', '^'), ('-', 'v'), ('--', 'P'), (':', 'X')]
fig, ax = new(7, 4.6)
for i, name in enumerate(order):
    _, cost, rec = next(c for c in curves if c[0] == name)
    x, y = frontier(np.asarray(cost, dtype=float), np.asarray(rec, dtype=float))
    keep = x <= 4 * N
    ls, mk = styles[i]
    ax.plot(x[keep], y[keep], ls=ls, marker=mk, ms=4, lw=1.8, color=C.series[i], label=name,
            markevery=4 if name.startswith('IVF-Flat') else 1)
ax.axvline(N, color=C.muted, ls='--', lw=1)
ax.text(N * 0.93, 0.03, 'exact scan: 5,000', rotation=90, ha='right', va='bottom', fontsize=10, color=C.muted)
ax.set_xscale('log')
ax.set_xlim(10, 4 * N)
ax.set_ylim(0, 1.02)
ax.set_xlabel('Distance computations per query (equivalents for PQ and IVFADC)')
ax.set_ylabel('Recall@10')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.17), fontsize=9, ncol=4)
finish(fig, 'recall-cost-5000.svg')
