"""Figures for /wiki/multiple-comparisons-and-bonferroni.

Reads tools/experiments/applied-statistics/data/multiple-comparisons-and-bonferroni.json
(run tools/experiments/applied-statistics/multiple-comparisons-and-bonferroni.py first).
Run:  python tools/figures/multiple-comparisons-and-bonferroni.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'multiple-comparisons-and-bonferroni'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def fwer():
    rows = D['fwer']
    k = np.array([r['k'] for r in rows])
    fig, ax = new(7, 3.6)
    ax.plot(k, [r['indep'] for r in rows], color=C.muted, linestyle=':', marker='', linewidth=1.6)
    ax.plot(k, [r['unadj'] for r in rows], color=C.series[1], marker='o')
    ax.plot(k, [r['bonf'] for r in rows], color=C.series[0], marker='s', linestyle='--')
    ax.plot(k, [r['tukey'] for r in rows], color=C.series[2], marker='^')
    ax.axhline(0.05, color=C.grid, linewidth=0)
    ax.text(6.1, 0.60, '1 − 0.95$^m$ (independent tests)', color=C.text, fontsize=11, ha='right')
    ax.text(6.55, 0.25, 'unadjusted pairwise\nt-tests (circles)', color=C.text, fontsize=11, ha='left')
    ax.text(8.1, 0.07, 'Tukey (triangles): 0.050\nBonferroni (squares): 0.036 to 0.042', color=C.text,
            fontsize=11, ha='right', va='bottom')
    ax.set_xticks(k, [f'{kk}\n({r["m"]})' for kk, r in zip(k, rows)])
    ax.set_ylim(-0.01, 0.8)
    ax.set_xlabel('number of groups k (number of pairs m)')
    ax.set_ylabel('family-wise error rate')
    out(fig, 'fwer-by-groups.svg')


def intervals():
    rows = D['worked']
    fig, ax = new(7, 5.0)
    y = np.arange(len(rows))[::-1]
    for yi, r in zip(y, rows):
        ax.plot(r['ci_u'], [yi + 0.25] * 2, color=C.series[1], linewidth=2.5, solid_capstyle='butt')
        ax.plot(r['ci_t'], [yi] * 2, color=C.series[2], linewidth=2.5, solid_capstyle='butt')
        ax.plot(r['ci_b'], [yi - 0.25] * 2, color=C.series[0], linewidth=2.5, solid_capstyle='butt')
        ax.plot([r['d']] * 3, [yi + 0.25, yi, yi - 0.25], linestyle='', marker='|', color=C.text, markersize=9)
    ax.axvline(0, color=C.muted, linewidth=1.2)
    ax.set_yticks(y, [r['pair'].replace('-', '–') for r in rows])
    top, r0 = y[0], rows[0]
    ax.text(r0['ci_u'][1] + 1.5, top + 0.25, 'unadjusted', color=C.text, fontsize=11, va='center')
    ax.text(r0['ci_t'][1] + 1.5, top, 'Tukey', color=C.text, fontsize=11, va='center')
    ax.text(r0['ci_b'][1] + 1.5, top - 0.25, 'Bonferroni', color=C.text, fontsize=11, va='center')
    ax.set_xlim(-16, 48)
    ax.spines['bottom'].set_bounds(-15, 40)
    ax.set_xlabel('difference in mean systolic blood pressure (mm Hg), 95% intervals')
    ax.grid(axis='y', visible=False)
    out(fig, 'simultaneous-intervals.svg')


fwer()
intervals()
