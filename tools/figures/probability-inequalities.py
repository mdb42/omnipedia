"""Figure for /library/probability-inequalities.

Reads tools/experiments/statistics/data/probability-inequalities.json
(run tools/experiments/statistics/probability-inequalities.py first).
Run:  python tools/figures/probability-inequalities.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'probability-inequalities'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def tail_bounds():
    a = np.array(D['grid'])
    cv = D['curves']
    fig, ax = new(7, 4.4)
    style = {'markov': (C.series[3], '-', "Markov", (196, 0.75)),
             'chebyshev': (C.series[1], '--', 'Chebyshev (dashed)', (196, 0.105)),
             'one_sided': (C.series[2], '-', 'one-sided Chebyshev', None),
             'fourth': (C.series[4], '-.', 'fourth moment', (204, 0.031)),
             'chernoff': (C.series[6], ':', 'Chernoff', (217, 0.0028))}
    for key, (color, ls, label, pos) in style.items():
        y = np.minimum(np.array(cv[key]), 1.6)
        ax.semilogy(a, y, color=color, linestyle=ls, linewidth=1.8)
        if pos:
            ax.text(pos[0], pos[1], label, color=color, fontsize=11)
        else:
            i = int(np.searchsorted(a, 152))
            ax.annotate(label, xy=(a[i], y[i]), xytext=(133, 0.004), color=color, fontsize=11,
                        arrowprops={'arrowstyle': '-', 'color': color, 'linewidth': 0.8})
    true = np.array(cv['true'])
    keep = true > 0
    ax.semilogy(a[keep], true[keep], color=C.series[0], linewidth=2.2)
    ax.text(150, 0.02, 'true share', color=C.series[0], fontsize=11)
    for cross in D['crossings']:
        ax.axvline(cross[0], color=C.muted, linewidth=0.8, linestyle=':')
    ax.set_xlim(130, 235)
    ax.set_ylim(4e-4, 1.6)
    ax.set_xlabel('threshold a, systolic pressure (mm Hg)')
    ax.set_ylabel(r'$P(X \geq a)$ and bounds on it')
    out(fig, 'tail-bounds.svg')


tail_bounds()
