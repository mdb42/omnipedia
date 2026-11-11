"""Figures for /library/inference-for-proportions-and-means.

Reads tools/experiments/data-science/data/inference-for-proportions-and-means.json
(run tools/experiments/data-science/inference-for-proportions-and-means.py first).
Run:  python tools/figures/inference-for-proportions-and-means.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'inference-for-proportions-and-means'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def intervals():
    o = D['one_prop']
    order = [('statsmodels normal', 'proportion_confint, default (Wald)'),
             ('statsmodels wilson', "proportion_confint 'wilson'"),
             ('statsmodels agresti_coull', "proportion_confint 'agresti_coull'"),
             ('statsmodels jeffreys', "proportion_confint 'jeffreys'"),
             ('statsmodels beta', "proportion_confint 'beta' (Clopper-Pearson)"),
             ('scipy exact', 'binomtest().proportion_ci, default (exact)'),
             ('scipy wilsoncc', "proportion_ci 'wilsoncc'")]
    fig, ax = new(7, 3.6)
    for i, (k, lab) in enumerate(order):
        y = len(order) - 1 - i
        lo, hi = o['cis'][k]
        col = C.series[1] if 'default' in lab else C.series[0]
        ax.plot([lo, hi], [y, y], color=col, linewidth=3, solid_capstyle='butt')
        ax.text(0.785, y, f'{lo:.3f} to {hi:.3f}', va='center', fontsize=10, color=col)
    ph = o['x'] / o['n']
    ax.axvline(ph, color=C.text, linewidth=1)
    ax.axvline(o['p0'], color=C.muted, linewidth=1, linestyle='--')
    ax.text(o['p0'] - 0.002, len(order) - 0.35, 'H0: 0.545', ha='right', fontsize=10, color=C.muted)
    ax.text(ph + 0.002, len(order) - 0.35, f'sample 53/80 = {ph:.3f}', fontsize=10, color=C.text)
    ax.axvline(o['truth'], color=C.series[2], linewidth=1, linestyle=':')
    ax.text(o['truth'] + 0.002, -0.55, f"population {o['truth']:.3f}", fontsize=10, color=C.series[2])
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([lab for _, lab in order][::-1], fontsize=10)
    ax.set_xlim(0.53, 0.86)
    ax.set_ylim(-0.6, len(order) + 0.1)
    ax.set_xlabel('95% interval for the proportion with hypertension')
    ax.grid(axis='y', visible=False)
    out(fig, 'proportion-intervals.svg')


intervals()
