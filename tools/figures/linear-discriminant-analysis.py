"""Figure for /library/linear-discriminant-analysis.

Reads tools/experiments/statistics/data/linear-discriminant-analysis.json
(run tools/experiments/statistics/linear-discriminant-analysis.py first).
Run:  python tools/figures/linear-discriminant-analysis.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'linear-discriminant-analysis'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def boundaries():
    """The 20 men and 20 women (height, weight) with the fitted LDA line and QDA curve."""
    s = D['sample']
    X = np.array(s['X'])
    y = np.array(s['y'])
    w = np.array(s['w'])
    c = s['c']
    fig, ax = new(6.6, 4.6)
    ax.scatter(X[y == 0, 0], X[y == 0, 1], marker='o', s=34, color=C.series[0], label='men', zorder=3)
    ax.scatter(X[y == 1, 0], X[y == 1, 1], marker='^', s=40, color=C.series[1], label='women', zorder=3)
    x0, x1 = 145, 196
    y0, y1 = 30, 165
    # LDA line: w0 h + w1 wt + c = 0
    hh = np.linspace(x0, x1, 200)
    wt = -(w[0] * hh + c) / w[1]
    keep = (wt >= y0) & (wt <= y1)
    ax.plot(hh[keep], wt[keep], color=C.text, lw=1.8)
    # QDA curve: zero set of the score
    gh, gw = np.meshgrid(np.linspace(x0, x1, 400), np.linspace(y0, y1, 400))
    P = np.column_stack([gh.ravel(), gw.ravel()])
    sc = []
    for m, Si, ld, lp in s['qda']:
        m, Si = np.array(m), np.array(Si)
        Dd = P - m
        sc.append(-0.5 * ld - 0.5 * np.einsum('ij,jk,ik->i', Dd, Si, Dd) + lp)
    Z = (sc[1] - sc[0]).reshape(gh.shape)
    cs = ax.contour(gh, gw, Z, levels=[0], colors=[C.series[2]], linewidths=1.8, linestyles='--')
    ax.text(hh[keep][-1] + 0.5, y1 - 4, 'LDA', color=C.text, fontsize=11, ha='left', va='top')
    ax.text(x0 + 1, y1 - 4, 'QDA', color=C.series[2], fontsize=11, ha='left', va='top')
    ax.text(189, 45, 'men', color=C.series[0], fontsize=11)
    ax.text(147, 45, 'women', color=C.series[1], fontsize=11)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_xlabel('height (cm)')
    ax.set_ylabel('weight (kg)')
    fig.tight_layout()
    out(fig, 'boundaries.svg')


if __name__ == '__main__':
    boundaries()
