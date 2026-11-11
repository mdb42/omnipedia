"""Figures for /wiki/confidence-intervals-for-a-proportion.

Reads tools/experiments/applied-statistics/data/confidence-intervals-for-a-proportion.json
(run tools/experiments/applied-statistics/confidence-intervals-for-a-proportion.py first).
Run:  python tools/figures/confidence-intervals-for-a-proportion.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'confidence-intervals-for-a-proportion'

PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def by_n():
    c = D['covn']
    fig, ax = new(7.5, 3.6)
    ax.plot(c['n'], c['Wald'], color=C.series[1], label='Wald', linewidth=1.4)
    ax.plot(c['n'], c['Wilson'], color=C.series[0], linestyle='--', label='Wilson', linewidth=1.4)
    ax.plot(c['n'], c['Clopper-Pearson'], color=C.series[2], linestyle=':', label='Clopper–Pearson',
            linewidth=1.8)
    ax.axhline(0.95, color=C.muted, linewidth=1)
    ax.set_ylim(0.8, 1.0)
    ax.set_xlim(10, 200)
    ax.legend(frameon=False, fontsize=11, ncol=3, loc='lower right')
    ax.set_xlabel('sample size n')
    ax.set_ylabel('exact coverage, p = 0.229')
    out(fig, 'coverage-by-n.svg')


def by_p():
    c = D['covp']
    p = np.array(c['p'])
    fig, axes = plt.subplots(2, 2, figsize=(8, 5.2), sharex=True, sharey=True)
    for ax, (m, col) in zip(axes.flat, (('Wald', C.series[1]), ('Wilson', C.series[0]),
                                        ('Agresti-Coull', C.series[3]), ('Clopper-Pearson', C.series[2]))):
        ax.plot(p, c[m], color=col, linewidth=1)
        ax.axhline(0.95, color=C.muted, linewidth=1)
        ax.set_title(m.replace('-', '–'), fontsize=12, color=C.text)
        ax.set_ylim(0.8, 1.0)
        ax.set_xlim(0, 1)
    for ax in axes[1]:
        ax.set_xlabel('true proportion p')
    for ax in axes[:, 0]:
        ax.set_ylabel('coverage, n = 40')
    fig.tight_layout()
    out(fig, 'coverage-by-p.svg')


by_n()
by_p()
