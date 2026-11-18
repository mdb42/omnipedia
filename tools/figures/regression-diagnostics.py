"""Figure for /library/regression-diagnostics.

Reads tools/experiments/statistics/data/regression-diagnostics.json
(run tools/experiments/statistics/regression-diagnostics.py first).
Run:  python tools/figures/regression-diagnostics.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'regression-diagnostics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def cook_curves(ax, p, levels, hmax, color):
    h = np.linspace(1e-6, hmax, 400)
    for lev in levels:
        r = np.sqrt(lev * p * (1 - h) / h)
        for sgn in (1, -1):
            ax.plot(h, sgn * r, color=color, lw=0.9, ls='--')
        # label at the right edge, upper branch
        rr = np.sqrt(lev * p * (1 - hmax) / hmax)
        ax.text(hmax, rr, f' D = {lev:g}', color=C.muted, fontsize=10, va='center', ha='left')


def influence_plots():
    fig, (ax, az) = new(7.6, 3.9, ncols=2)
    s = D['small']
    h, r = np.array(s['h']), np.array(s['r'])
    k = s['k']
    cook_curves(ax, s['p'], [0.5, 1.0], 0.7, C.muted)
    ax.scatter(h, r, s=26, color=C.series[0], zorder=3)
    ax.scatter([h[k]], [r[k]], s=160, facecolors='none', edgecolors=C.series[1], lw=1.6, zorder=4)
    ax.annotate('39-year-old woman', (h[k], r[k]), xytext=(0.12, -2.55), color=C.text, fontsize=10,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    j = int(np.argsort(-h)[1])
    ax.annotate('67-year-old woman', (h[j], r[j]), xytext=(0.30, 1.55), color=C.text, fontsize=10,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    ax.axhline(0, color=C.grid, lw=0.8)
    ax.set_xlim(0, 0.7)
    ax.set_ylim(-3.0, 3.0)
    ax.set_xlabel('leverage $h_{ii}$')
    ax.set_ylabel('studentized residual $r_i$')
    ax.set_title('twelve adults', fontsize=11)

    pp = D['pop']
    h, r = np.array(pp['h']), np.array(pp['r'])
    cook_curves(az, pp['p'], [0.005, 0.01], 0.012, C.muted)
    az.scatter(h, r, s=4, color=C.series[2], alpha=0.5, linewidths=0)
    az.axhline(0, color=C.grid, lw=0.8)
    az.axvline(2 * pp['p'] / pp['n'], color=C.series[3], lw=0.9)
    az.text(2 * pp['p'] / pp['n'], -5.6, ' 2p/n', color=C.series[3], fontsize=10)
    az.set_xlim(0, 0.012)
    az.set_xticks([0, 0.004, 0.008, 0.012])
    az.set_ylim(-6, 7)
    az.set_xlabel('leverage $h_{ii}$')
    az.set_title('5,176 adults', fontsize=11)
    fig.tight_layout()
    out(fig, 'influence-plots.svg')


if __name__ == '__main__':
    influence_plots()
