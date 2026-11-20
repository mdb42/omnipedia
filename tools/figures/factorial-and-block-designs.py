"""Figure for the library article factorial-and-block-designs.

Reads tools/experiments/statistics/data/cranfield-science-table.json through causaldata.py. The first
224 Cranfield queries; for each, the unit level a_i = 2(Y_i(1) + Y_i(0)) of the stemming comparison
(p = 1/2), plotted against the query's rank in TF-IDF average precision with the eight blocks of 28
used in the article, and the same values grouped into the "dealt" blocks (every eighth query in
TF-IDF order). System Python (matplotlib). Deterministic: the jitter uses a fixed seed.
"""
import sys
from pathlib import Path

import numpy as np

from wikifig import C, plt, save

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'statistics'))
import causaldata as cd  # noqa: E402

sc = cd.science()
n = 224
y1, y0 = (v[:n] for v in cd.stemming(sc))
x = sc['tfidf'][:n]
a = 2 * (y1 + y0)
order = np.lexsort((np.arange(n), x))          # as in the experiment script
a_sorted = a[order]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.0, 3.9), sharey=True,
                               gridspec_kw={'width_ratios': [1.6, 1]})
ranks = np.arange(1, n + 1)
ax1.scatter(ranks, a_sorted, s=8, color=C.series[0], alpha=0.7)
for k in range(8):
    lo, hi = k * 28, (k + 1) * 28
    if k:
        ax1.axvline(lo + 0.5, color=C.muted, lw=0.9, ls=':')
    ax1.plot([lo + 1, hi], [a_sorted[lo:hi].mean()] * 2, color=C.series[1], lw=2)
ax1.set_xlabel('rank in TF-IDF average precision (1 = lowest)')
ax1.grid(axis='x', visible=False)
ax1.set_ylabel(r'unit level $a_i = 2(Y_i(1) + Y_i(0))$')
ax1.set_title('8 blocks of adjacent ranks', fontsize=11)
ax1.text(6, 3.6, 'block means', color=C.series[1], fontsize=10)

rng = np.random.default_rng(7)
for k in range(8):
    members = a[order[k::8]]
    jit = rng.uniform(-0.25, 0.25, len(members))
    ax2.scatter(k + 1 + jit, members, s=8, color=C.series[0], alpha=0.7)
    ax2.plot([k + 0.6, k + 1.4], [members.mean()] * 2, color=C.series[1], lw=2)
ax2.set_xticks(range(1, 9))
ax2.set_xlabel('dealt block')
ax2.set_title('every eighth rank (dealt)', fontsize=11)
fig.tight_layout()
save(fig, 'factorial-and-block-designs', 'blocks.svg')
