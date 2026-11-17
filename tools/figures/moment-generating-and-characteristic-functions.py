"""Figure for /library/moment-generating-and-characteristic-functions.

Reads tools/experiments/statistics/data/moment-generating-and-characteristic-functions.json
(run tools/experiments/statistics/moment-generating-and-characteristic-functions.py first).
Run:  python tools/figures/moment-generating-and-characteristic-functions.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'moment-generating-and-characteristic-functions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def same_moments():
    u, f0, f1 = (np.array(D[k]) for k in ('u', 'f0', 'f1'))
    keep = (u >= -3.2) & (u <= 3.2)
    fig, ax = new(7, 3.8)
    ax.plot(u[keep], f0[keep], color=C.series[0], linewidth=2)
    ax.plot(u[keep], f1[keep], color=C.series[1], linewidth=1.8, linestyle='--')
    ax.text(-3.1, 0.50, 'lognormal (solid):\nln X is normal', color=C.series[0], fontsize=11)
    ax.text(0.95, 0.60, 'Heyde, a = 1 (dashed):\nX has the same\nmoments', color=C.series[1], fontsize=11)
    ax.set_xlim(-3.2, 3.2)
    ax.set_ylim(0, 0.82)
    ax.set_xlabel('u = ln x')
    ax.set_ylabel('density of ln X')
    out(fig, 'same-moments.svg')


same_moments()
