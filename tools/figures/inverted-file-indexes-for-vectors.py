"""Figures for the library article inverted-file-indexes-for-vectors.

Run with the system python:  python tools/figures/inverted-file-indexes-for-vectors.py [png_dir]
Data: tools/experiments/vectors/data/inverted-file-indexes-for-vectors.json, written by
tools/experiments/vectors/inverted-file-indexes-for-vectors.py (GloVe-100, 399,000 base vectors,
1,000 queries, 30 seeds).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'inverted-file-indexes-for-vectors'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
D = json.load(open(ROOT / 'tools' / 'experiments' / 'vectors' / 'data' / f'{SLUG}.json'))
N, NQ = 399_000, 1000


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def curve(key):
    b = D['glove'][key]
    K = b['K']
    rec = np.array([r['hits10'] for r in b['runs']]) / (NQ * 10)
    cost = K + np.array([r['scanned'] for r in b['runs']]) / NQ
    q = lambda a, p: np.percentile(a, p, axis=0)          # noqa: E731
    return np.array(b['ws']), q(cost, 50), q(rec, 50), q(rec, 25), q(rec, 75)


# 1. recall@10 against distance computations
fig, ax = new(7, 4.2)
styles = [('kmeans-632', C.series[0], '-', 'o', 'k-means, K = 632'),
          ('kmeans-158', C.series[1], '--', 's', 'k-means, K = 158'),
          ('kmeans-2528', C.series[3], '-.', 'D', 'k-means, K = 2,528'),
          ('leaders-632', C.series[2], ':', '^', 'random leaders, K = 632')]
marks = {1, 2, 4, 8, 16, 32, 64, 128, 256}
for key, color, ls, mk, label in styles:
    ws, cost, med, q1, q3 = curve(key)
    keep = cost <= N
    ax.fill_between(cost[keep], q1[keep], q3[keep], color=color, alpha=0.25, lw=0)
    ax.plot(cost[keep], med[keep], color=color, ls=ls, lw=2)
    sel = np.array([w in marks for w in ws]) & keep
    ax.plot(cost[sel], med[sel], ls='none', marker=mk, color=color, ms=5, label=label)
ws, cost, med, _, _ = curve('kmeans-632')
for w in (1, 8, 64):
    i = int(np.flatnonzero(ws == w)[0])
    ax.annotate(f'w = {w}', (cost[i], med[i]), textcoords='offset points', xytext=(8, -12), fontsize=10, color=C.text)
ax.axvline(N, color=C.muted, ls='--', lw=1)
ax.text(N * 0.93, 0.42, 'exact search: 399,000', rotation=90, ha='right', va='bottom', fontsize=10, color=C.muted)
ax.set_xscale('log')
ax.set_xlim(400, 600_000)
ax.set_ylim(0, 1.02)
ax.set_xlabel('Distance computations per query (K centroids + vectors scanned)')
ax.set_ylabel('Recall@10')
ax.legend(loc='lower right', bbox_to_anchor=(0.9, 0.0), fontsize=10)
finish(fig, 'recall-cost.svg')

# 2. where the true neighbours are: cumulative share by cell rank (K = 632, seed 0)
hist = np.array(D['trace']['rank_hist'], dtype=float)      # ranks 1..64, then 65 and beyond
share = hist / hist.sum()
cum = np.cumsum(share)
fig, ax = new(7, 3.8)
x = np.arange(1, 65)
ax.bar(x, share[:64], color=C.series[0], width=0.8)
ax.set_xlabel('Cell rank of a true neighbor (1 = the cell nearest the query)')
ax.set_ylabel('Share of the 10,000 true neighbors')
ax.set_xlim(0, 65)
ax2 = ax.twinx()
ax2.plot(x, cum[:64], color=C.series[1], lw=2, ls='--')
ax2.set_ylim(0, 1.02)
ax2.set_ylabel('Cumulative share (dashed)')
ax2.spines['right'].set_visible(True)
ax2.grid(False)
for w in (1, 8, 32, 64):
    ax2.annotate(f'{cum[w - 1]:.3f}', (w, cum[w - 1]), textcoords='offset points', xytext=(4 if w < 64 else -34, -14 if w > 1 else 6),
                 fontsize=10, color=C.series[1])
ax.text(40, share[0] * 0.8, f'beyond rank 64: {share[64]:.3f}', fontsize=10, color=C.text)
finish(fig, 'cell-ranks.svg')
