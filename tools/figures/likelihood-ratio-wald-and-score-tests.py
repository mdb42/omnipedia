"""Figures for /library/likelihood-ratio-wald-and-score-tests.

Self-contained binomial arithmetic; the numbers annotated are the ones that
tools/experiments/statistics/likelihood-ratio-wald-and-score-tests.py computes and asserts.
Run:  python tools/figures/likelihood-ratio-wald-and-score-tests.py [png_dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'likelihood-ratio-wald-and-score-tests'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
Q95 = 1.959963984540054 ** 2


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def loglik(x, n, p):
    return x * np.log(p) + (n - x) * np.log(1 - p)


def three_distances():
    x, n, p0 = 15, 60, 0.40
    ph = x / n
    p = np.linspace(0.12, 0.50, 761)
    top = loglik(x, n, ph)
    ell = loglik(x, n, p) - top
    wald_par = -0.5 * (n / (ph * (1 - ph))) * (p - ph) ** 2
    u0 = n * (ph - p0) / (p0 * (1 - p0))
    i0 = n / (p0 * (1 - p0))
    ell0 = float(loglik(x, n, p0) - top)
    score_par = ell0 + u0 * (p - p0) - 0.5 * i0 * (p - p0) ** 2
    lr = -2 * ell0
    wald = n * (ph - p0) ** 2 / (ph * (1 - ph))
    score = u0 ** 2 / i0
    peak_s = p0 + u0 / i0

    fig, ax = new(7.6, 4.3)
    ax.plot(p, ell, color=C.series[0], linewidth=2.2)
    ax.plot(p, wald_par, color=C.series[1], linewidth=1.6, linestyle='--')
    ax.plot(p, score_par, color=C.series[2], linewidth=1.6, linestyle=':')
    ax.axvline(p0, color=C.muted, linewidth=1)
    ax.axvline(ph, color=C.grid, linewidth=1)
    ax.axhline(0, color=C.grid, linewidth=1)
    # the three drops, drawn as vertical bars to the right of the null value
    bars = [(0.415, 0.0, ell0, C.series[0], f'likelihood ratio\n2 × {-ell0:.3f} = {lr:.3f}'),
            (0.440, 0.0, -wald / 2, C.series[1], f'Wald\n2 × {wald / 2:.3f} = {wald:.3f}'),
            (0.465, ell0 + score / 2, ell0, C.series[2], f'score\n2 × {score / 2:.3f} = {score:.3f}')]
    for xb, y1, y2, col, _ in bars:
        ax.plot([xb, xb], [y1, y2], color=col, linewidth=3, solid_capstyle='butt')
        ax.plot([xb - 0.004, xb + 0.004], [y1, y1], color=col, linewidth=1.2)
        ax.plot([xb - 0.004, xb + 0.004], [y2, y2], color=col, linewidth=1.2)
    ax.text(0.128, -4.35, bars[0][4], color=C.series[0], fontsize=10, ha='left', va='center')
    ax.text(0.228, -4.35, bars[1][4], color=C.series[1], fontsize=10, ha='left', va='center')
    ax.text(0.322, -4.35, bars[2][4], color=C.series[2], fontsize=10, ha='left', va='center')
    ax.plot([peak_s], [ell0 + score / 2], marker='o', color=C.series[2], markersize=5)
    ax.plot([p0], [ell0], marker='o', color=C.text, markersize=5)
    ax.plot([ph], [0], marker='o', color=C.text, markersize=5)
    ax.text(ph, 0.16, 'estimate 0.25', color=C.text, fontsize=10, ha='center', va='bottom')
    ax.text(p0 - 0.004, 0.16, 'null value 0.40', color=C.text, fontsize=10, ha='center', va='bottom')
    ax.text(0.25, -1.45, 'solid: log-likelihood', color=C.series[0], fontsize=10, ha='center', va='center')
    ax.text(0.25, -1.95, 'dashed: parabola fitted at the estimate', color=C.series[1], fontsize=10, ha='center', va='center')
    ax.text(0.25, -2.45, 'dotted: parabola fitted at the null value', color=C.series[2], fontsize=10, ha='center', va='center')
    ax.set_xlim(0.12, 0.50)
    ax.set_ylim(-5.0, 0.7)
    ax.set_xlabel('proportion p')
    ax.set_ylabel('log-likelihood minus its maximum')
    out(fig, 'three-distances.svg')


def inverting():
    x, n = 10, 40
    ph = x / n
    p = np.linspace(0.06, 0.50, 881)
    lr = 2 * (loglik(x, n, ph) - loglik(x, n, p))
    wald = n * (ph - p) ** 2 / (ph * (1 - ph))
    score = n * (ph - p) ** 2 / (p * (1 - p))
    fig, ax = new(7.6, 4.1)
    ax.plot(p, lr, color=C.series[0], linewidth=2.2)
    ax.plot(p, wald, color=C.series[1], linewidth=1.6, linestyle='--')
    ax.plot(p, score, color=C.series[2], linewidth=1.6, linestyle=':')
    ax.axhline(Q95, color=C.muted, linewidth=1)
    ax.text(0.497, Q95 + 0.12, '3.8415', color=C.muted, fontsize=10, ha='right', va='bottom')
    ax.axvline(ph, color=C.grid, linewidth=1)
    # the intervals as horizontal bars under the curves
    ivs = [('Wald', 0.1158, 0.3842, C.series[1], -0.55, '--'), ('likelihood ratio', 0.1340, 0.3970, C.series[0], -1.25, '-'),
           ('Wilson (score)', 0.1419, 0.4019, C.series[2], -1.95, ':')]
    for name, a, b, col, y, ls in ivs:
        ax.plot([a, b], [y, y], color=col, linewidth=2.4, linestyle=ls)
        ax.plot([a, a], [y - 0.18, y + 0.18], color=col, linewidth=1.4)
        ax.plot([b, b], [y - 0.18, y + 0.18], color=col, linewidth=1.4)
        ax.text(b + 0.008, y, f'{name}: {a:.4f} to {b:.4f}', color=col, fontsize=10, ha='left', va='center')
    ax.plot([0.1158, 0.1158], [0, 7.034], color=C.grid, linewidth=1)
    ax.plot([0.1158], [5.514], marker='o', color=C.series[0], markersize=5)
    ax.plot([0.1158], [7.034], marker='o', color=C.series[2], markersize=5)
    ax.text(0.150, 7.03, 'score 7.034', color=C.series[2], fontsize=10, ha='left', va='center')
    ax.text(0.150, 5.51, 'likelihood ratio 5.514', color=C.series[0], fontsize=10, ha='left', va='center')
    ax.plot([0.1158, 0.147], [7.034, 7.034], color=C.grid, linewidth=1)
    ax.plot([0.1158, 0.147], [5.514, 5.514], color=C.grid, linewidth=1)
    ax.text(0.47, 6.35, 'Wald', color=C.series[1], fontsize=10, ha='left', va='center')
    ax.set_xlim(0.06, 0.70)
    ax.set_xticks([0.1, 0.2, 0.25, 0.3, 0.4, 0.5])
    ax.set_xticklabels(['0.10', '0.20', '0.25', '0.30', '0.40', '0.50'])
    ax.set_ylim(-2.5, 9)
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.set_xlabel('null value p')
    ax.set_ylabel('statistic for 10 of 40')
    out(fig, 'inverting-three-tests.svg')


three_distances()
inverting()
