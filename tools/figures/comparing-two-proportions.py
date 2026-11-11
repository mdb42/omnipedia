"""Figures for /wiki/comparing-two-proportions.

Reads tools/experiments/applied-statistics/data/comparing-two-proportions.json
(run tools/experiments/applied-statistics/comparing-two-proportions.py first).
Run:  python tools/figures/comparing-two-proportions.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'comparing-two-proportions'

PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def power():
    s = D['power']
    fig, ax = new(7, 3.5)
    ax.plot(s['n'], s['exact'], color=C.series[0], label='exact', linewidth=1.6)
    ax.plot(s['n'], s['normal'], color=C.series[1], linestyle='--', label='normal approximation', linewidth=1.4)
    ax.axhline(0.8, color=C.muted, linewidth=1)
    ax.axvline(s['nplan'], color=C.series[3], linewidth=1, linestyle=':')
    ax.text(s['nplan'] + 2, 0.45, f"n = {s['nplan']} per group", color=C.text, fontsize=11)
    ax.set_xlim(20, 160)
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=11, loc='lower right')
    ax.set_xlabel('sample size per group')
    ax.set_ylabel('power, pooled z test')
    out(fig, 'power-by-n.svg')


power()
