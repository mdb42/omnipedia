"""Figures for /wiki/rates-in-public-health and /wiki/crude-rates-and-their-precision.

Reads tools/experiments/applied-statistics/data/rates-in-public-health.json
(run tools/experiments/applied-statistics/rates-in-public-health.py first).
Run:  python tools/figures/rates-in-public-health.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'rates-in-public-health'
# Two of the figures belong to /wiki/crude-rates-and-their-precision, which was split out of this
# article; they are drawn from the same data file and saved under that article's folder.
MOVED = {'age-structure.svg': 'crude-rates-and-their-precision',
         'poisson-coverage.svg': 'crude-rates-and-their-precision'}
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())
AGES = ['<1', '1-4', '5-14', '15-24', '25-34', '35-44', '45-54', '55-64', '65-74', '75-84', '85+']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, MOVED.get(name, SLUG), name)


def age_structure():
    fig, (a1, a2) = new(7, 6.2, nrows=2, sharex=True)
    x = np.arange(len(AGES))
    r = np.array(D['us2019']['rates'])
    a1.plot(x, r, color=C.series[0], marker='o')
    a1.set_yscale('log')
    a1.set_ylabel('deaths per 100,000\n(log scale)')
    a1.set_title('U.S. death rates by age, 2019', loc='left')
    for i in (2, 10):
        a1.annotate(f'{r[i]:,.1f}', (x[i], r[i]), textcoords='offset points', xytext=(0, 8),
                    ha='center', color=C.text, fontsize=11)
    m = np.array(D['states']['Maine']['share']) * 100
    a = np.array(D['states']['Alaska']['share']) * 100
    a2.bar(x - 0.2, m, width=0.4, color=C.series[1], label='Maine')
    a2.bar(x + 0.2, a, width=0.4, color=C.series[2], label='Alaska', hatch='//', edgecolor=C.bg)
    a2.set_ylabel('percent of population')
    a2.set_title('Age structure, 2021', loc='left')
    a2.legend(loc='upper left', fontsize=11)
    a2.set_xticks(x)
    a2.set_xticklabels(AGES, rotation=45)
    a2.set_xlabel('age group (years)')
    fig.tight_layout()
    out(fig, 'age-structure.svg')


def person_time():
    rows = D['cohort']
    fig, ax = new(7, 3.8)
    style = {'case': ('o', C.series[1], 'case'), 'end of study': ('|', C.muted, 'study closes'),
             'lost to follow-up': ('x', C.series[3], 'lost to follow-up'),
             'died of another cause': ('s', C.series[4], 'died of another cause')}
    seen = set()
    n = len(rows)
    for i, r in enumerate(rows):
        y = n - i
        ax.plot([r['entry'], r['exit']], [y, y], color=C.series[0], linewidth=3, solid_capstyle='butt')
        mk, col, lab = style[r['outcome']]
        ax.plot([r['exit']], [y], marker=mk, color=col, markersize=9, linestyle='none',
                markeredgewidth=2, label=None if lab in seen else lab)
        seen.add(lab)
        ax.text(5.2, y, f"{r['exit'] - r['entry']:.1f}", va='center', color=C.text, fontsize=11)
    ax.text(5.2, n + 0.9, 'years', va='center', color=C.muted, fontsize=11)
    ax.set_yticks(range(1, n + 1))
    ax.set_yticklabels([f'person {n - k + 1}' for k in range(1, n + 1)])
    ax.set_xlim(-0.1, 5.8)
    ax.set_ylim(0.3, n + 1.3)
    ax.set_xlabel('years since the study opened')
    ax.grid(axis='y', visible=False)
    ax.legend(loc='upper center', bbox_to_anchor=(0.45, -0.22), ncol=2, fontsize=11)
    out(fig, 'person-time.svg')


def coverage():
    c = D['coverage']
    fig, ax = new(7, 3.6)
    ax.plot(c['mu'], c['normal'], color=C.series[1], linewidth=1.2, label='normal: D ± 1.96√D')
    ax.plot(c['mu'], c['exact'], color=C.series[0], linewidth=1.2, label='exact (gamma) limits')
    ax.axhline(0.95, color=C.muted, linewidth=1, linestyle='--')
    ax.axvline(100, color=C.muted, linewidth=1, linestyle=':')
    ax.set_xscale('log')
    ax.set_xticks([1, 2, 5, 10, 20, 50, 100, 150])
    ax.set_xticklabels(['1', '2', '5', '10', '20', '50', '100', '150'])
    ax.set_ylim(0.6, 1.0)
    ax.set_xlabel('expected number of deaths μ (log scale)')
    ax.set_ylabel('coverage of 95% interval')
    ax.legend(loc='lower center', fontsize=11)
    out(fig, 'poisson-coverage.svg')


age_structure()
person_time()
coverage()
