"""Figures for /wiki/sign-and-signed-rank-tests.

Reads tools/experiments/applied-statistics/data/sign-and-signed-rank-tests.json
(run tools/experiments/applied-statistics/sign-and-signed-rank-tests.py first).
Run:  python tools/figures/sign-and-signed-rank-tests.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'sign-and-signed-rank-tests'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def null9():
    nd = D['null9']
    w = np.array(nd['w'])
    p = np.array(nd['count']) / 512
    wp, wm = nd['wp'], nd['wm']
    fig, ax = new(7, 3.5)
    tail = (w <= wm) | (w >= wp)
    ax.bar(w[~tail], p[~tail], width=0.8, color=C.series[0], alpha=0.75)
    ax.bar(w[tail], p[tail], width=0.8, color=C.series[1])
    xs = np.linspace(-1, 46, 400)
    mu, sg = 22.5, math.sqrt(71.25)
    ax.plot(xs, np.exp(-(xs - mu) ** 2 / (2 * sg * sg)) / (sg * math.sqrt(2 * math.pi)), color=C.text,
            linewidth=1.4, linestyle='--')
    ax.annotate(f'observed W+ = {wp:.0f}', xy=(wp, p[int(wp)]), xytext=(33, 0.055), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.text(0, 0.057, 'orange: W+ ≤ 14 or W+ ≥ 31\n184 of 512 sign patterns, p = 0.359', color=C.text, fontsize=11)
    ax.text(0.5, 0.046, 'dashed: normal approx.', color=C.muted, fontsize=11)
    ax.set_xlim(-1, 46)
    ax.set_ylim(0, 0.068)
    ax.set_xlabel('W+, the sum of the ranks with a + sign (n = 9)')
    ax.set_ylabel('probability under H₀')
    ax.grid(axis='x', visible=False)
    out(fig, 'signed-rank-null.svg')


def population():
    pd = D['pop_d']
    v, p = np.array(pd['vals']), np.array(pd['p'])
    keep = np.abs(v) <= 30
    fig, ax = new(7, 3.4)
    cols = [C.series[1] if x > 0 else (C.muted if x == 0 else C.series[0]) for x in v[keep]]
    ax.bar(v[keep], p[keep], width=1.6, color=cols)
    ax.axvline(0.786, color=C.text, linestyle='--', linewidth=1.2)
    ax.text(1.8, 0.168, 'mean 0.79', color=C.text, fontsize=11)
    ax.text(-29, 0.13, 'negative: 37.5%', color=C.series[0], fontsize=11)
    ax.text(12, 0.13, 'positive: 46.7%', color=C.series[1], fontsize=11)
    ax.text(-30, 0.165, 'zero: 15.8% (the median)', color=C.muted, fontsize=11)
    ax.set_xlim(-31, 31)
    ax.set_ylim(0, 0.185)
    ax.set_xlabel('first minus third systolic reading (mm Hg)')
    ax.set_ylabel('share of adults')
    ax.grid(axis='x', visible=False)
    out(fig, 'reading-differences.svg')


def power():
    pw = D['power']
    names = list(pw)
    labels = {'normal': 'normal', 'logistic': 'logistic', 'Laplace': 'Laplace', 't3': 't, 3 df',
              'contaminated': 'contaminated\nnormal'}
    fig, ax = new(7, 3.6)
    x = np.arange(len(names))
    wdt = 0.26
    tests = ['paired t', 'signed-rank', 'sign']
    hatches = ['', '//', '..']
    for j, tname in enumerate(tests):
        vals = [pw[nm][1][j] for nm in names]
        ax.bar(x + (j - 1) * wdt, vals, width=wdt, color=C.series[j], hatch=hatches[j], edgecolor=C.bg,
               label=tname)
        for xi, vv in zip(x, vals):
            ax.text(xi + (j - 1) * wdt, vv + 0.015, f'{vv:.2f}', ha='center', va='bottom', rotation=90, fontsize=9, color=C.text)
    ax.set_xticks(x, [labels[n] for n in names])
    ax.set_ylim(0, 1.25)
    ax.set_ylabel('power, n = 20, α = 0.05')
    ax.legend(loc='upper left', ncols=3, frameon=False, fontsize=10)
    ax.grid(axis='x', visible=False)
    out(fig, 'power-by-shape.svg')


null9()
population()
power()
