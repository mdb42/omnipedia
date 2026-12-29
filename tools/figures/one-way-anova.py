"""Figures for /wiki/one-way-anova.

Reads tools/experiments/applied-statistics/data/one-way-anova.json
(run tools/experiments/applied-statistics/one-way-anova.py first).
Run:  python tools/figures/one-way-anova.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'one-way-anova'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())
NAMES = ['18–29', '30–44', '45–59', '60+']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def populations():
    pops = [np.array(p) for p in D['pops']]
    fig, ax = new(7, 3.4)
    bp = ax.boxplot(pops, vert=False, widths=0.55, whis=(5, 95), showfliers=False, patch_artist=True,
                    medianprops=dict(color=C.text, linewidth=2), whiskerprops=dict(color=C.muted),
                    capprops=dict(color=C.muted))
    for i, b in enumerate(bp['boxes']):
        b.set_facecolor(C.series[0])
        b.set_alpha(0.55)
    for i, p in enumerate(pops):
        ax.plot(p.mean(), i + 1, marker='D', color=C.series[1], markersize=7, zorder=4)
        ax.text(186, i + 1, f'mean {p.mean():.1f}, SD {p.std():.1f}  (N = {len(p):,})', va='center',
                color=C.text, fontsize=11)
    ax.set_yticks(range(1, 5), NAMES)
    ax.set_xlim(80, 280)
    ax.set_xticks(range(80, 200, 20))
    ax.spines['bottom'].set_bounds(80, 180)
    ax.set_ylabel('age group')
    ax.set_xlabel('systolic blood pressure (mm Hg)')
    ax.grid(axis='y', visible=False)
    out(fig, 'age-group-populations.svg')


def worked():
    S = [np.array(x) for x in D['worked']]
    grand = np.concatenate(S).mean()
    fig, ax = new(7, 3.8)
    jit = np.linspace(-0.16, 0.16, 10)
    for i, x in enumerate(S):
        ax.scatter(i + jit, x, color=C.series[0], s=24, zorder=3)
        ax.hlines(x.mean(), i - 0.3, i + 0.3, color=C.series[1], linewidth=2.5, zorder=4)
        ax.annotate('', xy=(i + 0.36, x.mean()), xytext=(i + 0.36, grand),
                    arrowprops=dict(arrowstyle='->', color=C.series[1], lw=1.5))
    ax.axhline(grand, color=C.muted, linestyle='--', linewidth=1.3)
    ax.text(3.5, grand, f'grand mean\n{grand:.2f}', color=C.text, fontsize=11, va='center', ha='left')
    ax.set_xticks(range(4), [f'{nm}\nmean {x.mean():.1f}' for nm, x in zip(NAMES, S)])
    ax.set_xlim(-0.5, 4.2)
    ax.spines['bottom'].set_bounds(-0.5, 3.45)
    ax.set_xlabel('age group (10 adults each)')
    ax.set_ylabel('systolic blood pressure (mm Hg)')
    ax.grid(axis='x', visible=False)
    out(fig, 'worked-sample.svg')


def f_pdf(x, d1, d2):
    lb = math.lgamma(d1 / 2) + math.lgamma(d2 / 2) - math.lgamma((d1 + d2) / 2)
    return np.exp((d1 / 2) * np.log(d1 / d2) + (d1 / 2 - 1) * np.log(x) - ((d1 + d2) / 2) * np.log1p(d1 * x / d2) - lb)


def null_f():
    F = np.array(D['null_F'])
    fig, ax = new(7, 3.4)
    bins = np.arange(0, 7.01, 0.2)
    # 7 of the 10,000 lie above 7, the plotted range (the caption states it)
    ax.hist(F, bins=bins, density=True, color=C.series[0], alpha=0.55, label='simulated', dropped=7)
    x = np.linspace(0.01, 7, 400)
    ax.plot(x, f_pdf(x, 3, 36), color=C.text, linewidth=2)
    crit, obs = 2.8663, D['worked_F']
    ax.axvline(crit, color=C.series[3], linestyle='--', linewidth=1.6)
    ax.axvline(obs, color=C.series[1], linewidth=2)
    ax.text(crit + 0.08, 0.36, 'critical value 2.87:\n5% of the null\ndistribution lies beyond', color=C.text,
            fontsize=11)
    ax.text(obs + 0.08, 0.2, f'observed\nF = {obs:.2f}', color=C.text, fontsize=11)
    ax.text(3.2, 0.68, 'F density, 3 and 36 df (curve);\n10,000 simulated F (bars)', color=C.text, fontsize=11)
    ax.set_xlim(0, 7)
    ax.set_ylim(0, 0.8)
    ax.set_xlabel(r'$F = s_B^2 / s_W^2$ when all four population means are equal')
    ax.set_ylabel('density')
    out(fig, 'f-null-distribution.svg')


populations()
worked()
null_f()
