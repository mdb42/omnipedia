"""Figures for /library/probability-fundamentals.

Reads tools/experiments/data-science/data/probability-fundamentals.json
(run tools/experiments/data-science/probability-fundamentals.py first).
Run:  python tools/figures/probability-fundamentals.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'probability-fundamentals'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def birthday():
    b = D['birthday']
    m = np.array(b['grid'])
    p = b['exact']
    fig, ax = new(7, 3.6)
    for t in b['traces']:
        ax.plot(m, t, color=C.series[0], linewidth=0.8, alpha=0.45)
    se = np.sqrt(p * (1 - p) / m)
    ax.plot(m, p + 2 * se, color=C.series[1], linewidth=1.4, linestyle='--')
    ax.plot(m, p - 2 * se, color=C.series[1], linewidth=1.4, linestyle='--')
    ax.axhline(p, color=C.text, linewidth=1)
    ax.set_xscale('log')
    ax.set_ylim(0.25, 0.8)
    ax.text(2.5e3, 0.63, 'exact 0.5073 $\\pm$ 2 Monte Carlo\nstandard errors', color=C.series[1], fontsize=11)
    ax.text(2.5e3, 0.38, 'running estimates,\n30 seeds', color=C.series[0], fontsize=11)
    ax.set_xlabel('number of simulated groups of 23 people')
    ax.set_ylabel('share with a shared birthday')
    out(fig, 'birthday-convergence.svg')


birthday()
