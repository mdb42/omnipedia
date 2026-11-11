"""Figures for /wiki/sample-size-for-comparing-two-means.

Reads tools/experiments/applied-statistics/data/sample-size-for-comparing-two-means.json
(run tools/experiments/applied-statistics/sample-size-for-comparing-two-means.py first).
Run:  python tools/figures/sample-size-for-comparing-two-means.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'sample-size-for-comparing-two-means'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def one_vs_two():
    cv = D['curves']
    ns = np.array(cv['ns'])
    one, two = np.array(cv['one']), np.array(cv['two'])
    n1, n2 = D['n80']['one'], D['n80']['two']
    fig, ax = new(7, 3.5)
    ax.plot(ns, one, color=C.series[0], label='one sample against a known mean')
    ax.plot(ns, two, color=C.series[1], linestyle='--', label='two independent groups (n in each)')
    ax.axhline(0.8, color=C.muted, linewidth=1, linestyle=':')
    ax.scatter([n1, n2], [0.8, 0.8], color=[C.series[0], C.series[1]], s=36, zorder=4)
    ax.text(n1 + 10, 0.74, f'n = {n1}', color=C.text, fontsize=11)
    ax.text(n2 + 10, 0.74, f'n = {n2} per group', color=C.text, fontsize=11)
    ax.legend(loc='lower right', fontsize=11)
    ax.set_xlim(0, 600)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel('sample size n')
    ax.set_ylabel('power, two-sided t test, α = 0.05')
    out(fig, 'one-vs-two-sample-power.svg')


def allocation():
    k, infl = np.array(D['alloc']['k']), np.array(D['alloc']['infl'])
    fig, ax = new(7, 3.2)
    ax.plot(k, infl, color=C.series[0])
    for kk, lab in ((2, '2:1, ×1.125'), (3, '3:1, ×1.333'), (4, '4:1, ×1.5625')):
        v = (1 + kk) ** 2 / (4 * kk)
        ax.scatter([kk], [v], color=C.series[0], s=30, zorder=4)
        ax.text(kk + 0.1, v - 0.09, lab, color=C.text, fontsize=11)
    ax.set_xlim(1, 6)
    ax.set_ylim(0.9, 2.1)
    ax.set_xlabel('allocation ratio k (larger group ÷ smaller group)')
    ax.set_ylabel('total sample ÷ total at 1:1')
    out(fig, 'allocation-ratio.svg')


one_vs_two()
allocation()
