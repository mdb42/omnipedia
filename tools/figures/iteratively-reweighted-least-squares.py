"""Figure for /library/iteratively-reweighted-least-squares.

Reads tools/experiments/statistics/data/iteratively-reweighted-least-squares.json
(run tools/experiments/statistics/iteratively-reweighted-least-squares.py first). System Python.
Run:  python tools/figures/iteratively-reweighted-least-squares.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'iteratively-reweighted-least-squares'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def convergence():
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.7), sharey=True)
    for ax, method, title in zip(axes, ['scoring', 'newton'], ['Fisher scoring', "Newton's method"]):
        for link, col, lab in [('logit', C.series[0], 'logit'), ('log', C.series[3], 'log'),
                               ('identity', C.series[4], 'identity')]:
            e = np.array(D[link][method])
            k = np.arange(len(e))
            keep = e > 1e-15
            ax.semilogy(k[keep], e[keep], marker='o', markersize=4, color=col, linewidth=1.6)
            last = k[keep][-1]
            ax.annotate(lab, (last, e[keep][-1]), xytext=(4, 0), textcoords='offset points',
                        fontsize=10, color=col, va='center')
        if method == 'scoring':
            rho = D['identity']['rho']
            e = np.array(D['identity']['scoring'])
            k = np.arange(4, 20)
            ax.semilogy(k, 0.02 * e[4] * rho ** (k - 4), color=C.muted, linestyle=(0, (3, 2)), linewidth=1.2)
            ax.text(10.5, 0.02 * e[4] * rho ** 12, f'factor {rho:.3f} per step', color=C.muted, fontsize=10, va='top')
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('iteration')
        ax.set_ylim(1e-15, 1)
    axes[0].set_ylabel('largest coefficient error')
    fig.tight_layout()
    out(fig, 'convergence.svg')


convergence()
