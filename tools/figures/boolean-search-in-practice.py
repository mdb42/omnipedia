"""Figure for the boolean-search-in-practice article: the curves along which a two-term
p-norm AND (left) and OR (right) score exactly 0.5, for p = 1, 2, 5 and infinity, with the five
example documents of tools/experiments/boolean/pnorm.py plotted by their term weights.

Run: python tools/figures/boolean-search-in-practice.py [png_dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'boolean'))
from wikifig import plt, C, new, save  # noqa: E402
from pnorm import DOCS, p_and, p_or  # noqa: E402

g = np.linspace(0, 1, 401)
W1, W2 = np.meshgrid(g, g)
fig, axes = new(7, 3.7, ncols=2)
ps = [(1, '-'), (2, '--'), (5, '-.'), (math.inf, ':')]
for ax, f, title in ((axes[0], p_and, 'AND: score 0.5'), (axes[1], p_or, 'OR: score 0.5')):
    for n, (p, ls) in enumerate(ps):
        Z = np.vectorize(lambda a, b: f((a, b), p))(W1, W2)
        cs = ax.contour(W1, W2, Z, levels=[0.5], colors=[C.series[n]], linestyles=[ls], linewidths=2)
    for d, (a, b) in DOCS.items():
        ax.plot(a, b, 'o', color=C.text, markersize=5, zorder=5)
        ax.annotate(d, (a, b), xytext=(5, 4), textcoords='offset points', fontsize=11, color=C.text,
                    zorder=5, clip_on=False)
    ax.set_xlim(0, 1.06)
    ax.set_ylim(0, 1.06)
    ax.set_aspect('equal')
    ax.set_xlabel('weight of term 1')
    ax.set_title(title)
axes[0].set_ylabel('weight of term 2')
handles = [plt.Line2D([], [], color=C.series[n], linestyle=ls, linewidth=2,
                      label='p = ∞' if math.isinf(p) else f'p = {p}') for n, (p, ls) in enumerate(ps)]
fig.legend(handles=handles, loc='lower center', ncol=4, fontsize=11, bbox_to_anchor=(0.5, -0.04))
fig.tight_layout(rect=(0, 0.07, 1, 1))
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'pnorm.png', dpi=110, facecolor=C.bg)
save(fig, 'boolean-search-in-practice', 'pnorm-contours.svg')
