"""Figures for /wiki/central-limit-theorem.

Reads tools/experiments/applied-statistics/data/central-limit-theorem.json
(run tools/experiments/applied-statistics/central-limit-theorem.py first).
Run:  python tools/figures/central-limit-theorem.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'central-limit-theorem'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def phi(z):
    return np.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def exponential():
    fig, ax = new(7, 3.8)
    z = np.array(D['dens']['z'])
    ax.plot(z, phi(z), color=C.text, linewidth=1.5, linestyle='--')
    labels = {'1': (0.25, 0.80), '5': (-1.45, 0.47), '30': (1.15, 0.36)}
    for i, n in enumerate(('1', '5', '30')):
        ax.plot(z, D['dens'][n], color=C.series[i], linewidth=1.8)
        x, y = labels[n]
        ax.text(x, y, f'n = {n}', color=C.series[i], fontsize=11)
    ax.text(2.2, 0.12, 'standard normal\n(dashed)', color=C.text, fontsize=11)
    ax.set_xlim(-3.5, 4.5)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(r'standardized mean  $\sqrt{n}\,(\bar{X} - \mu)/\sigma$')
    ax.set_ylabel('density')
    out(fig, 'exponential-means.svg')


def berry():
    rows = np.array(D['exp_rows'])
    n, dist, bound = rows[:, 0], rows[:, 1], rows[:, 3]
    fig, ax = new(7, 3.8)
    ax.loglog(n, bound, 'o-', color=C.series[1], linewidth=1.8, markersize=5)
    ax.loglog(n, dist, 'o-', color=C.series[0], linewidth=1.8, markersize=5)
    ax.text(12, 0.55, 'Berry–Esseen bound  0.4748 ρ / √n', color=C.series[1], fontsize=11)
    ax.text(1.3, 0.012, 'exact largest gap between the\ndistribution functions', color=C.series[0], fontsize=11)
    ax.set_xlabel('sample size n')
    ax.set_ylabel(r'$\sup_z\,|F_n(z) - \Phi(z)|$')
    ax.set_ylim(5e-4, 2)
    out(fig, 'berry-esseen.svg')


def crp():
    fig, (a1, a2) = new(7, 5.6, nrows=2)
    c = np.array(D['crp_counts'])
    a1.bar(np.arange(len(c)), c, width=1, align='edge', color=C.series[0], edgecolor=C.bg, linewidth=0.4)
    a1.axvline(D['crp_mean'], color=C.series[3], linewidth=1.5)
    a1.text(8, c.max() * 0.6, f'C-reactive protein, 5,146 adults\nmean {D["crp_mean"]:.2f} mg/L (line), skewness 7.9\n'
            f'{D["crp_beyond"]} adults above 60 mg/L not shown', color=C.text, fontsize=11)
    a1.set_xlabel('hs-CRP (mg/L)')
    a1.set_ylabel('adults')
    a1.set_xlim(0, 60)
    e = np.array(D['nh_edges'])
    mid = (e[:-1] + e[1:]) / 2
    w = e[1] - e[0]
    for i, n in enumerate(('30', '400')):
        h = np.array(D['nh_hist'][f'crp_{n}']) / (10_000 * w)
        a2.step(mid, h, where='mid', color=C.series[1 + i], linewidth=1.8)
    zz = np.linspace(-4, 4, 400)
    a2.plot(zz, phi(zz), color=C.text, linestyle='--', linewidth=1.5)
    a2.text(1.6, 0.45, 'n = 30', color=C.series[1], fontsize=11)
    a2.text(-3.9, 0.30, 'n = 400', color=C.series[2], fontsize=11)
    a2.text(3.0, 0.12, 'standard normal (dashed)', color=C.text, fontsize=11)
    a2.set_xlim(-4, 6.5)
    a2.set_xlabel(r'standardized sample mean  $(\bar{x} - \mu)/(\sigma/\sqrt{n})$')
    a2.set_ylabel('density')
    fig.tight_layout()
    out(fig, 'crp-means.svg')


def tails():
    fig, ax = new(7, 3.8)
    n = np.array([1, 10, 100, 1000])
    labels = {'exponential': ('exponential (finite variance)', 0), 'pareto': ('Pareto, shape 1.5 (infinite variance)', 1),
              'cauchy': ('Cauchy (no mean)', 2)}
    pos = {'exponential': (1.3, 0.03), 'pareto': (40, 1.0), 'cauchy': (1.3, 2.6)}
    for k, (lab, i) in labels.items():
        ax.loglog(n, D['iqr'][k], 'o-', color=C.series[i], linewidth=1.8, markersize=5)
        ax.text(*pos[k], lab, color=C.series[i], fontsize=11)
    ax.set_ylim(0.02, 5)
    ax.set_xlabel('sample size n')
    ax.set_ylabel('interquartile range of the sample mean')
    out(fig, 'heavy-tails.svg')


exponential()
berry()
crp()
tails()
