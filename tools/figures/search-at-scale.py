"""Figures for /wiki/search-at-scale.

Run with the system python:  python tools/figures/search-at-scale.py [png_dir]
1. partitioning.svg: one small term-document matrix divided by document and by term.
2. fan-out.svg: P(at least one of S shards is slow) = 1 - (1 - p)^S, the model plotted in
   Dean and Barroso (2013, pp. 76-77), with the idealized hedged curve p -> p^2.
   Numbers checked in tools/experiments/foundations/scale_arithmetic.py.
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'search-at-scale'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# ---- 1. partitioning ---------------------------------------------------
TERMS = ['arctic', 'climate', 'ice', 'model', 'sea', 'warm']
QUERY = {'arctic', 'climate'}
DOCS = 8
M = np.array([
    [1, 1, 0, 1, 0, 0, 1, 0],   # arctic
    [1, 1, 1, 0, 1, 1, 0, 1],   # climate
    [1, 0, 0, 0, 0, 1, 1, 0],   # ice
    [0, 0, 1, 0, 1, 0, 0, 1],   # model
    [1, 0, 0, 1, 0, 1, 0, 0],   # sea
    [1, 1, 1, 0, 0, 1, 0, 1],   # warm
])
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.1))


def grid(ax, owner, title, n_machines, by):
    ax.set_xlim(-2.2, DOCS + 1.3)
    ax.set_ylim(len(TERMS) + 0.9, -1.6)
    ax.set_aspect('equal')
    ax.axis('off')
    for i, t in enumerate(TERMS):
        q = t in QUERY
        ax.text(-0.15, i + 0.5, t, ha='right', va='center', fontsize=11,
                color=C.text if q else C.muted, fontweight='bold' if q else 'normal')
        for j in range(DOCS):
            m = owner(i, j)
            read = q
            ax.add_patch(Rectangle((j, i), 1, 1, facecolor=C.series[m] if read else C.surface2,
                                   alpha=0.85 if read else 1, edgecolor=C.grid, lw=1))
            if M[i, j]:
                ax.plot(j + 0.5, i + 0.5, 'o', color=C.text if read else C.muted, ms=4)
    for j in range(DOCS):
        ax.text(j + 0.5, -0.25, f'd{j + 1}', ha='center', va='bottom', fontsize=10, color=C.muted)
    # machine boundaries and labels
    if by == 'doc':
        for k in range(n_machines):
            x0 = k * DOCS / n_machines
            ax.add_patch(Rectangle((x0, 0), DOCS / n_machines, len(TERMS), fill=False,
                                   edgecolor=C.text, lw=2))
            ax.text(x0 + DOCS / n_machines / 2, len(TERMS) + 0.45, f'M{k + 1}', ha='center',
                    va='center', fontsize=11, color=C.text)
    else:
        rows = len(TERMS) // n_machines
        for k in range(n_machines):
            ax.add_patch(Rectangle((0, k * rows), DOCS, rows, fill=False, edgecolor=C.text, lw=2))
            ax.text(DOCS + 0.1, k * rows + rows / 2, f'M{k + 1}', ha='left', va='center',
                    fontsize=11, color=C.text)
    ax.text(DOCS / 2 - 1, -1.25, title, ha='center', va='center', fontsize=12, color=C.text)


grid(axes[0], lambda i, j: j // 2, 'by document: 4 shards', 4, 'doc')
grid(axes[1], lambda i, j: i // 2, 'by term: 3 machines', 3, 'term')
fig.text(0.5, 0.0, 'query: arctic climate   (coloured cells are the postings the query reads)',
         ha='center', fontsize=11, color=C.text)
fig.subplots_adjust(wspace=0.02, bottom=0.06, top=0.98, left=0.0, right=1.0)
finish(fig, 'partitioning.svg')

# ---- 2. fan-out --------------------------------------------------------
S = np.arange(1, 2001)
fig, ax = new(7, 4.0)
styles = [(1e-2, '-', '1 in 100 slow'), (1e-3, '--', '1 in 1,000'), (1e-4, '-.', '1 in 10,000')]
for k, (p, ls, label) in enumerate(styles):
    y = 1 - (1 - p) ** S
    ax.plot(S, y, color=C.series[k], ls=ls, lw=2)
    xi = {0: 260, 1: 1250, 2: 1000}[k]
    ax.text(xi, 1 - (1 - p) ** xi + {0: -0.08, 1: -0.1, 2: 0.06}[k], label, color=C.series[k],
            fontsize=11)
ax.plot([100], [1 - 0.99 ** 100], 'o', color=C.text, ms=7)
ax.annotate('100 shards: 0.63', (100, 1 - 0.99 ** 100), xytext=(160, 0.52), color=C.text, fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=1))
ax.plot([2000], [1 - 0.9999 ** 2000], 's', color=C.text, ms=7)
ax.annotate('2,000 shards: 0.18', (2000, 1 - 0.9999 ** 2000), xytext=(1480, 0.3), color=C.text,
            fontsize=11, arrowprops=dict(arrowstyle='-', color=C.muted, lw=1))
ax.set_xlim(0, 2050)
ax.set_ylim(0, 1.02)
ax.set_xlabel('number of shards a query waits for, S')
ax.set_ylabel('P(at least one shard is slow)')
finish(fig, 'fan-out.svg')
