"""Figures for /library/neyman-pearson-lemma.

Self-contained: the constants below are the ones tools/experiments/statistics/neyman-pearson-lemma.py
computes from the NHANES files and asserts (p1 = 261/822; null mean 126.36, standard deviation
21.024 and difference 10.4883 mm Hg for the adults aged 60 and over).
Run:  python tools/figures/neyman-pearson-lemma.py [png_dir]
"""
import math
import sys
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'neyman-pearson-lemma'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

P0, P1 = 0.224, 261 / 822
MU0, SIGMA, DELTA, N = 126.3598, 21.0240, 10.4883, 25


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def size_and_power():
    n = 10
    f0 = np.array([math.comb(n, x) * P0 ** x * (1 - P0) ** (n - x) for x in range(n + 1)])
    f1 = np.array([math.comb(n, x) * P1 ** x * (1 - P1) ** (n - x) for x in range(n + 1)])
    regions = np.array(list(product([0, 1], repeat=n + 1)), dtype=float)
    sizes, powers = regions @ f0, regions @ f1
    # the boundary: tests X >= c for c = 11, 10, ..., 0
    bs = np.concatenate([[0.0], np.cumsum(f0[::-1])])
    bp = np.concatenate([[0.0], np.cumsum(f1[::-1])])
    fig, (ax, az) = plt.subplots(1, 2, figsize=(8.6, 3.9), gridspec_kw={'width_ratios': [1.25, 1]})
    for a in (ax, az):
        a.scatter(sizes, powers, s=5, color=C.series[0], alpha=0.55, linewidths=0, zorder=2)
        a.plot(bs, bp, color=C.series[1], linewidth=1.8, zorder=3)
        a.scatter(bs, bp, s=26, color=C.series[1], zorder=4, marker='D')
        a.axvline(0.05, color=C.muted, linewidth=1, linestyle='--')
    ax.plot([0, 1], [0, 1], color=C.muted, linewidth=1, linestyle=':')
    ax.set_xlabel('size (probability of rejecting when p = 0.224)')
    ax.set_ylabel('power at p = 0.3175')
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.text(0.05, 1.0, 'randomized\nNeyman-Pearson tests', color=C.series[1], fontsize=11, ha='left', va='top')
    ax.text(0.56, 0.17, 'all 2,048\nnonrandomized tests', color=C.series[0], fontsize=11, ha='left', va='top')
    # magnified panel near size 0.05
    az.set_xlim(0, 0.08)
    az.set_ylim(0, 0.26)
    az.set_xlabel('size (magnified)')
    g = (0.05 - bs[5]) / f0[5]
    pw = bp[5] + g * f1[5]
    az.scatter([0.05], [pw], s=60, facecolor='none', edgecolor=C.text, linewidth=1.4, zorder=5)
    az.annotate(f'size 0.05:\npower {pw:.4f}', (0.05, pw), xytext=(0.052, 0.225), color=C.text, fontsize=10, va='center')
    az.annotate('X ≥ 6', (bs[5], bp[5]), xytext=(0.014, 0.050), color=C.series[1], fontsize=10)
    az.annotate('X ≥ 5', (bs[6], bp[6]), xytext=(0.054, 0.165), color=C.series[1], fontsize=10)
    best = np.argmax(np.where(sizes <= 0.05, powers, -1))
    az.annotate('{5, 6, 8, 9, 10}', (sizes[best], powers[best]), xytext=(0.030, 0.105), color=C.series[0], fontsize=10,
                arrowprops={'arrowstyle': '-', 'color': C.muted, 'linewidth': 0.8})
    az.text(0.051, 0.012, 'α = 0.05', color=C.muted, fontsize=10)
    fig.tight_layout()
    out(fig, 'size-and-power.svg')


def three_power_curves():
    se = SIGMA / math.sqrt(N)
    z95, z975 = 1.6448536269514722, 1.959963984540054
    mu = np.linspace(MU0 - 16, MU0 + 16, 641)
    lam = (mu - MU0) / se
    up = np.array([Phi(v - z95) for v in lam])
    lo = np.array([Phi(-v - z95) for v in lam])
    two = np.array([Phi(v - z975) + Phi(-v - z975) for v in lam])
    fig, ax = new(7.5, 3.9)
    ax.plot(mu, two, color=C.series[0], linewidth=2.2)
    ax.plot(mu, up, color=C.series[1], linewidth=1.8, linestyle='--')
    ax.plot(mu, lo, color=C.series[2], linewidth=1.8, linestyle=':')
    ax.axhline(0.05, color=C.muted, linewidth=1)
    ax.axvline(MU0, color=C.muted, linewidth=1)
    for m in (MU0 - DELTA, MU0 + DELTA):
        ax.axvline(m, color=C.grid, linewidth=1)
    ax.text(MU0 + 13.2, 0.985, 'upper-tailed', color=C.series[1], fontsize=11, ha='center', va='bottom')
    ax.text(MU0 - 13.2, 0.985, 'lower-tailed', color=C.series[2], fontsize=11, ha='center', va='bottom')
    ax.text(MU0 + 4.3, 0.12, 'two-sided', color=C.series[0], fontsize=11, ha='left', va='center')
    ax.text(MU0 + DELTA + 0.4, 0.60, '0.8022\n0.7035', color=C.text, fontsize=10, ha='left', va='center')
    ax.text(MU0 - DELTA - 0.4, 0.60, '0.8022\n0.7035', color=C.text, fontsize=10, ha='right', va='center')
    ax.text(MU0 - 15.6, 0.065, 'α = 0.05', color=C.muted, fontsize=10)
    ax.set_xticks([MU0 - DELTA, MU0, MU0 + DELTA])
    ax.set_xticklabels(['115.87', '126.36', '136.85'])
    ax.set_xlabel('true mean systolic pressure (mm Hg)')
    ax.set_ylabel('power (n = 25, σ = 21.02)')
    ax.set_ylim(0, 1.08)
    ax.set_xlim(MU0 - 16, MU0 + 16)
    out(fig, 'three-power-curves.svg')


size_and_power()
three_power_curves()
