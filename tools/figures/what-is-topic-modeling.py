"""Figure for the What Is Topic Modeling article (/wiki/what-is-topic-modeling).

Run with the system python:  python tools/figures/what-is-topic-modeling.py [png_dir]
factorization.svg shows the five-term example as word frequencies per document, approximated
by topics times mixtures, using the best pLSA fit found by tools/experiments/topics/plsa_trace.py
(the fixed start traced in the pLSA article, run for 200 iterations).
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'topics'))
from wikifig import plt, C, new, save  # noqa: E402
import plsa_trace as P  # noqa: E402

SLUG = 'what-is-topic-modeling'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


pw = np.array([[0.30, 0.15], [0.20, 0.15], [0.20, 0.20], [0.15, 0.30], [0.15, 0.20]])
pd = np.full((2, 6), 0.5)
for _ in range(200):
    _, _, pw, pd = P.em_step(pw, pd)
freq = P.C / P.C.sum(0)
fit = pw @ pd
print('topics:\n', np.round(pw, 3)); print('mixtures:\n', np.round(pd, 3)); print('product:\n', np.round(fit, 3))
print('observed:\n', np.round(freq, 3))

fig = plt.figure(figsize=(8.6, 3.2))
# widths proportional to columns: 6, 6, 2, 6 plus gaps for symbols
gs = fig.add_gridspec(1, 7, width_ratios=[6, 0.9, 6, 0.9, 2, 0.9, 6], wspace=0.05)
panels = [(gs[0], freq, 'observed word\nfrequencies', P.terms, [f'$d_{j + 1}$' for j in range(6)]),
          (gs[2], fit, 'fitted $P(w \\mid d)$', None, [f'$d_{j + 1}$' for j in range(6)]),
          (gs[4], pw, 'topics\n$P(w \\mid z)$', None, ['sea', 'travel']),
          (gs[6], pd, 'mixtures $P(z \\mid d)$', ['sea', 'travel'], [f'$d_{j + 1}$' for j in range(6)])]
axes = []
for spec, M, title, ylab, xlab in panels:
    ax = fig.add_subplot(spec)
    ax.imshow(M, cmap='Blues', vmin=0, vmax=1, aspect='equal')
    ax.grid(False)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            ax.text(j, i, '0' if v < 0.005 else ('1' if v > 0.995 else f'{v:.2f}'.lstrip('0')), ha='center', va='center', fontsize=10,
                    color='#ffffff' if v > 0.5 else '#0f0f13')
    ax.set_xticks(range(M.shape[1])); ax.set_xticklabels(xlab, fontsize=10, rotation=90 if xlab[0] == 'sea' else 0)
    if ylab and ylab[0] == 'sea':
        ax.yaxis.tick_right()
    ax.set_yticks(range(M.shape[0])); ax.set_yticklabels(ylab if ylab else [], fontsize=10)
    ax.set_title(title, fontsize=10)
    ax.tick_params(length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    axes.append(ax)
for spec, sym in ((gs[1], '≈'), (gs[3], '='), (gs[5], '×')):
    ax = fig.add_subplot(spec); ax.axis('off')
    ax.text(0.5, 0.5, sym, ha='center', va='center', fontsize=18, color=C.text, transform=ax.transAxes)
finish(fig, 'factorization.svg')
