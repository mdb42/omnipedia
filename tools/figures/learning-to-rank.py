"""Figures for the learning-to-rank article, from tools/experiments/cranfield/data/ltr.json
(written by ltr_example.py).

textbook-line.svg: the seven training examples of Manning, Raghavan and Schutze (2008, Table 15.3)
    in the plane of cosine score and window width, with the separating line 100 * cosine - omega = -1.
cranfield-runs.svg: MAP of the four learned linear rankers in 5-fold cross-validation over the
    Cranfield queries, one dot per fold assignment (30 seeds), with BM25 alone as a reference line.

Run: python tools/figures/learning-to-rank.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'ltr.json').read_text(encoding='utf-8'))

# 1. textbook example
fig, ax = new(5.6, 3.6)
for a, o, r, q, s in g['textbook']:
    ax.scatter([a], [o], s=70, marker='o' if r else 'X', color=C.series[0] if r else C.series[1],
               edgecolors='none', zorder=3)
    left = q in ('kernel layer',)
    ax.annotate(q, (a, o), xytext=(-6 if left else 6, 4), textcoords='offset points', fontsize=10,
                color=C.text, ha='right' if left else 'left')
xs = np.linspace(0, 0.05, 2)
ax.plot(xs, 100 * xs + 1, color=C.muted, linestyle='--', linewidth=1.2)
ax.text(0.0375, 4.0, r'$100\,\alpha - \omega = -1$', fontsize=10, color=C.muted)
ax.set_xlim(0, 0.05)
ax.set_ylim(1, 6)
ax.set_xlabel(r'cosine score $\alpha$')
ax.set_ylabel(r'window width $\omega$')
ax.scatter([], [], marker='o', color=C.series[0], label='relevant')
ax.scatter([], [], marker='X', color=C.series[1], label='nonrelevant')
ax.legend(loc='upper left', fontsize=10)
fig.tight_layout()
if png:
    fig.savefig(png / 'ltr-textbook.png', dpi=110, facecolor=C.bg)
save(fig, 'learning-to-rank', 'textbook-line.svg')

# 2. Cranfield runs
names = {'pointwise': 'pointwise\n(logistic)', 'ranknet': 'RankNet\n(pairwise)',
         'lambdarank': 'LambdaRank\n(pairwise)', 'listnet': 'ListNet\n(listwise)'}
fig, ax = new(6.4, 3.4)
rng = np.random.default_rng(5)   # horizontal jitter only
bm = dict((n, v) for n, v, _ in g['single'])['BM25']
for i, m in enumerate(names):
    ys = [a for a, _ in g['runs'][m]]
    ax.scatter(i + rng.uniform(-0.15, 0.15, len(ys)), ys, s=14, color=C.series[0], alpha=0.7, edgecolors='none')
    med = float(np.median(ys))
    ax.plot([i - 0.3, i + 0.3], [med, med], color=C.series[3], linewidth=2.5)
    ax.text(i + 0.33, med, f'{med:.3f}', fontsize=10, color=C.text, va='center')
ax.axhline(bm, color=C.series[1], linestyle='--', linewidth=1.2)
ax.text(-0.45, bm + 0.0003, f'BM25 alone {bm:.3f}', fontsize=10, color=C.series[1], va='bottom')
ax.set_ylim(bm - 0.002, 0.3175)
ax.set_xticks(range(len(names)))
ax.set_xticklabels(list(names.values()), fontsize=10)
ax.set_xlim(-0.5, len(names) - 0.3)
ax.set_ylabel('MAP, 225 held-out queries')
ax.grid(axis='x', visible=False)
fig.tight_layout()
if png:
    fig.savefig(png / 'ltr-runs.png', dpi=110, facecolor=C.bg)
save(fig, 'learning-to-rank', 'cranfield-runs.svg')
