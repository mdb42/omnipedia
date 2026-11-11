"""Figures for /library/descriptive-statistics.

Reads tools/experiments/data-science/data/descriptive-statistics.json
(run tools/experiments/data-science/descriptive-statistics.py first).
Run:  python tools/figures/descriptive-statistics.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'descriptive-statistics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def quantiles():
    x = np.array(D['quantiles']['ten'])
    q = D['quantiles']['q']
    names = ['inverted_cdf', 'averaged_inverted_cdf', 'closest_observation', 'interpolated_inverted_cdf',
             'hazen', 'weibull', 'linear', 'median_unbiased', 'normal_unbiased']
    fig, ax = new(7, 3.9)
    for v in x:
        if 115 < v < 165:
            ax.axvline(v, color=C.muted, linewidth=1, linestyle=':')
    ax.text(124.67, 9.15, '124.67', ha='center', fontsize=10, color=C.muted)
    ax.text(130.0, 9.15, '130.00', ha='center', fontsize=10, color=C.muted)
    ax.text(145.33, 9.15, '145.33', ha='center', fontsize=10, color=C.muted)
    for i, m in enumerate(names):
        y = len(names) - 1 - i
        col = C.series[1] if m == 'linear' else C.series[0]
        q1, q3 = q[m]
        ax.plot([q1], [y], 'o', color=col, markersize=7)
        ax.plot([q3], [y], 's', color=col, markersize=6)
        ax.text(162, y, f'IQR {q3 - q1:.1f}', va='center', fontsize=10, color=col)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([f'{m} (type {i + 1})' for i, m in enumerate(names)][::-1])
    ax.set_xlim(120, 168)
    ax.set_ylim(-0.6, 10.2)
    ax.set_xlabel('first quartile (circles) and third quartile (squares), mm Hg')
    ax.grid(axis='y', visible=False)
    out(fig, 'quantile-methods.svg')


quantiles()
