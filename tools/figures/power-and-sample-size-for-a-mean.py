"""Figures for /wiki/power-and-sample-size-for-a-mean.

Reads tools/experiments/applied-statistics/data/power-and-sample-size-for-a-mean.json
(run tools/experiments/applied-statistics/power-and-sample-size-for-a-mean.py first).
Run:  python tools/figures/power-and-sample-size-for-a-mean.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'power-and-sample-size-for-a-mean'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def power_curves():
    d = np.array(D['diffs'])
    fig, ax = new(7, 3.5)
    styles = {'10': (C.series[0], '-'), '25': (C.series[1], '--'), '50': (C.series[2], '-.')}
    for n, (col, ls) in styles.items():
        p = np.array(D['curves'][n])
        ax.plot(d, p, color=col, linestyle=ls, label=f'n = {n}')
    ax.legend(loc='upper center', frameon=False, fontsize=11)
    ax.axhline(0.05, color=C.muted, linewidth=1, linestyle=':')
    ax.axvline(10.49, color=C.series[3], linewidth=1.2, linestyle=':')
    ax.text(10.7, 0.18, 'aged 60+:\n10.5 mm Hg', color=C.text, fontsize=11)
    ax.set_xlim(-15, 15)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('true mean minus μ₀ (mm Hg), σ = 21.0')
    ax.set_ylabel('power, two-sided t test, α = 0.05')
    out(fig, 'power-curves.svg')


def power_vs_n():
    ns = np.array(D['ns'])
    fig, ax = new(7, 3.4)
    p5 = np.array(D['pn']['5'])
    pd = np.array(D['pn']['delta'])
    ax.plot(ns, pd, color=C.series[1])
    ax.plot(ns, p5, color=C.series[0], linestyle='--')
    ax.axhline(0.8, color=C.muted, linewidth=1, linestyle=':')
    ax.text(119, 0.82, 'power 0.80', color=C.text, fontsize=11, ha='right')
    ax.scatter([34], [pd[ns == 34][0]], color=C.series[1], s=40, zorder=4)
    ax.text(36, pd[ns == 34][0] - 0.1, 'n = 34', color=C.text, fontsize=11)
    ax.text(62, 0.86, 'difference 10.5 mm Hg', color=C.text, fontsize=11)
    ax.text(80, 0.28, 'difference 5 mm Hg\n(80% needs n = 141)', color=C.text, fontsize=11)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel('sample size n')
    ax.set_ylabel('power, two-sided t test, α = 0.05')
    out(fig, 'power-vs-n.svg')


power_curves()
power_vs_n()
