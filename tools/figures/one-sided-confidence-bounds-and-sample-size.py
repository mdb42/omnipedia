"""Figures for /library/one-sided-confidence-bounds-and-sample-size.

Reads tools/experiments/applied-statistics/data/one-sided-confidence-bounds-and-sample-size.json
(run tools/experiments/applied-statistics/one-sided-confidence-bounds-and-sample-size.py first).
Run:  python tools/figures/one-sided-confidence-bounds-and-sample-size.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'one-sided-confidence-bounds-and-sample-size'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def bounds():
    dbar, se, t95, t975 = D['dbar'], D['se'], D['t95'], D['t975']
    fig, ax = new(7, 2.6)
    lo2, hi2 = dbar - t975 * se, dbar + t975 * se
    lo1 = dbar - t95 * se
    hi1 = dbar + t95 * se
    rows = [
        (2.0, lo2, hi2, False, C.series[0], f'two-sided 95%: [{lo2:.2f}, {hi2:.2f}]'),
        (1.0, lo1, 4.6, True, C.series[1], f'one-sided 95% lower bound: {lo1:.2f}'),
        (0.0, -0.4, hi1, True, C.series[2], f'one-sided 95% upper bound: {hi1:.2f}'),
    ]
    for y, a, b, open_end, col, lab in rows:
        ax.plot([a, b], [y, y], color=col, linewidth=3, solid_capstyle='butt')
        if open_end:
            if b >= 4.6:
                ax.annotate('', xy=(4.8, y), xytext=(4.5, y), arrowprops=dict(arrowstyle='->', color=col, lw=2))
            else:
                ax.annotate('', xy=(-0.6, y), xytext=(-0.3, y), arrowprops=dict(arrowstyle='->', color=col, lw=2))
        ax.text(1.58, y + 0.32, lab, color=C.text, fontsize=11, ha='center')
    ax.axvline(dbar, color=C.series[3], linewidth=1.2, linestyle=':')
    ax.axvline(0, color=C.muted, linewidth=1)
    ax.set_yticks([])
    ax.set_ylim(-0.4, 2.7)
    ax.set_xlim(-0.7, 4.9)
    ax.set_xlabel('mean extra hours of sleep (drug 2 minus drug 1)')
    ax.grid(axis='y', visible=False)
    ax.spines['left'].set_visible(False)
    out(fig, 'sleep-bounds.svg')


def curve():
    cv = np.array(D['curve'])
    E = np.linspace(1, 10, 200)
    s = D['sigma_sbp']
    fig, ax = new(6.4, 3.4)
    ax.plot(E, (1.959964 * s / E) ** 2, color=C.series[0])
    ax.plot(E, (1.644854 * s / E) ** 2, color=C.series[1], linestyle='--')
    ax.scatter(cv[:, 0], cv[:, 1], color=C.series[0], s=22, zorder=3)
    ax.scatter(cv[:, 0], cv[:, 2], color=C.series[1], s=22, zorder=3, marker='s')
    ax.set_yscale('log')
    ax.set_xlabel('half-width E (mm Hg)')
    ax.set_ylabel('sample size n')
    ax.text(2.25, 420, 'two-sided 95% interval (solid), n = 389 at E = 2', color=C.text, fontsize=11)
    ax.text(1.15, 11.5, 'one-sided 95% bound (dashed),\nn = 274 at E = 2', color=C.text, fontsize=11)
    ax.set_yticks([10, 30, 100, 300, 1000])
    ax.set_yticklabels(['10', '30', '100', '300', '1000'])
    out(fig, 'sample-size-curve.svg')


bounds()
curve()
