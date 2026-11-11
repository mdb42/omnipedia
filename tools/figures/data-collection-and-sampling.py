"""Figures for /library/data-collection-and-sampling.

Reads tools/experiments/data-science/data/data-collection-and-sampling.json
(run tools/experiments/data-science/data-collection-and-sampling.py first).
Run:  python tools/figures/data-collection-and-sampling.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'data-collection-and-sampling'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def designs():
    rows = D['designs']
    order = ['Stratified by age', 'Systematic, sorted by age', 'Simple random', 'Two-stage cluster']
    rows = sorted(rows, key=lambda r: order.index(r['design']))
    fig, ax = new(7, 2.9)
    for i, r in enumerate(rows):
        med, q1, q3 = r['se']
        ax.plot([q1, q3], [i, i], color=C.series[0], linewidth=5, solid_capstyle='butt')
        ax.plot([med], [i], 'o', color=C.series[0], markersize=7)
        ax.text(q3 + 0.0006, i, f'{med:.4f}', va='center', color=C.text, fontsize=11)
    ax.axvline(D['srs_formula'], color=C.series[1], linestyle='--', linewidth=1.4)
    ax.text(D['srs_formula'] + 0.0004, len(rows) - 0.45, 'simple random\nformula 0.0279', color=C.series[1], fontsize=11)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r['design'] for r in rows])
    ax.set_ylim(-0.6, len(rows) + 0.3)
    ax.set_xlim(0.022, 0.0375)
    ax.set_xlabel('standard error of the estimated prevalence (n = 300)')
    ax.grid(axis='y', visible=False)
    out(fig, 'designs.svg')


def composition():
    age = D['composition']['age']
    race = D['composition']['race']
    labels = [a[0] for a in age] + [r[0] for r in race]
    unw = [a[1] for a in age] + [r[1] for r in race]
    wtd = [a[2] for a in age] + [r[2] for r in race]
    short = {'Mexican American': 'Mexican American', 'Other Hispanic': 'Other Hispanic',
             'Non-Hispanic White': 'NH White', 'Non-Hispanic Black': 'NH Black',
             'Non-Hispanic Asian': 'NH Asian', 'Other or multiracial': 'Other, multiracial',
             '18-39': 'Age 18-39', '40-59': 'Age 40-59', '60+': 'Age 60+'}
    y = np.arange(len(labels))[::-1].astype(float)
    y[:3] += 0.6
    fig, ax = new(7, 4.4)
    ax.barh(y + 0.19, unw, height=0.36, color=C.series[1], label='sample, unweighted')
    ax.barh(y - 0.19, wtd, height=0.36, color=C.series[0], label='weighted (US adults)')
    for yi, u, w in zip(y, unw, wtd):
        ax.text(max(u, w) + 0.01, yi, f'{100 * u:.1f}% / {100 * w:.1f}%', va='center', fontsize=10, color=C.text)
    ax.set_yticks(y)
    ax.set_yticklabels([short[l] for l in labels])
    ax.set_xlim(0, 0.8)
    ax.set_xlabel('share of the 5,182 adults')
    ax.legend(loc='lower right')
    ax.grid(axis='y', visible=False)
    out(fig, 'weighted-composition.svg')


def experiment():
    e = D['experiment_seed0']
    s, r = np.array(e['self']), np.array(e['rand'])
    fig, ax = new(7, 3.2)
    bins = np.linspace(-12, 24, 73)
    ax.hist(r, bins=bins, color=C.series[0], alpha=0.75)
    ax.hist(s, bins=bins, color=C.series[1], alpha=0.75)
    ax.axvline(0, color=C.muted, linewidth=1)
    ax.set_ylim(0, 215)
    ax.text(-11.5, 150, 'random\nassignment', color=C.series[0], fontsize=11)
    ax.text(16.5, 150, 'self-selected:\nolder adults\nopt in', color=C.series[1], fontsize=11)
    ax.set_xlabel('treated minus control, mean systolic pressure (mm Hg)')
    ax.set_ylabel('experiments (of 2,000)')
    out(fig, 'self-selection.svg')


designs()
composition()
experiment()
