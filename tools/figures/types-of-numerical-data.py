"""Figures for /wiki/types-of-numerical-data.

Reads tools/experiments/applied-statistics/data/types-of-numerical-data.json and
tables-and-graphs-for-data.json (run both experiment scripts first).
Run:  python tools/figures/types-of-numerical-data.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'types-of-numerical-data'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
D = json.loads((DATA / f'{SLUG}.json').read_text())
T = json.loads((DATA / 'tables-and-graphs-for-data.json').read_text())
HEALTH = ['Excellent', 'Very good', 'Good', 'Fair', 'Poor']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def three_levels():
    """The same blood pressure measurements at three levels of detail."""
    fig, (a1, a2, a3) = new(7.6, 3.4, ncols=3, gridspec_kw={'width_ratios': [2.2, 1.6, 1.2]})
    e = np.array(T['freq']['edges'])
    c = np.array(T['freq']['counts'])
    a1.bar(e[:-1], c, width=10, align='edge', color=C.series[0], edgecolor=C.bg, linewidth=0.8)
    a1.set_xlabel('systolic (mm Hg)')
    a1.set_ylabel('adults')
    a1.set_title('continuous', fontsize=11)
    a1.set_xlim(70, 240)
    cats = D['bpcat']
    a2.bar(range(4), cats, color=C.series[1], width=0.7)
    a2.set_xticks(range(4), ['Normal', 'Ele-\nvated', 'Stage\n1', 'Stage\n2'], fontsize=10)
    a2.set_title('ordinal: 4 categories', fontsize=11)
    a2.grid(axis='x', visible=False)
    hyp = cats[2] + cats[3]
    a3.bar([0, 1], [sum(cats) - hyp, hyp], color=C.series[2], width=0.7)
    a3.set_xticks([0, 1], ['below\n130/80', '130/80\nor above'], fontsize=10)
    a3.set_title('binary', fontsize=11)
    a3.grid(axis='x', visible=False)
    for a in (a2, a3):
        a.set_ylim(0, 3300)
    fig.tight_layout()
    out(fig, 'three-levels.svg')


def cumulative():
    """Cumulative distributions of self-rated health: one pair that never crosses, one that does."""
    fig, (a1, a2) = new(7.2, 3.4, ncols=2, sharey=True)
    pairs = [(a1, 'Age 18-39', 'Age 60+', 'ages 18-39 and 60+'),
             (a2, 'Age 60-69', 'Age 70+', 'ages 60-69 and 70+')]
    k = np.arange(1, 6)
    for ax, g1, g2, title in pairs:
        for g, col, mk, ls in ((g1, C.series[0], 'o', '-'), (g2, C.series[1], 's', '--')):
            cum = D['groups'][g]['cum']
            ax.plot(k, cum, color=col, marker=mk, linestyle=ls, markersize=6, label=g)
        ax.set_xticks(k, ['Exc.', 'V. good', 'Good', 'Fair', 'Poor'], fontsize=10)
        ax.set_title(title, fontsize=11)
        ax.legend(loc='lower right', fontsize=10)
        ax.set_ylim(0, 1.04)
    a1.set_ylabel('share at this rating or better')
    fig.tight_layout()
    out(fig, 'cumulative-health.svg')


three_levels()
cumulative()
