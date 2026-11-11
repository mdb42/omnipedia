"""Figures for /library/ethics-in-data-science.

Reads tools/experiments/data-science/data/ethics-in-data-science.json
(run tools/experiments/data-science/ethics-in-data-science.py first).
Run:  python tools/figures/ethics-in-data-science.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'ethics-in-data-science'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def fairness():
    F, E = D['fairness'], D['equal_fpr']
    metrics = [('PPV', 'ppv'), ('false\npositive rate', 'fpr'), ('false\nnegative rate', 'fnr')]
    panels = [
        ('Same threshold, 0.5,\nfor both groups',
         {'A': [F['A'][k]['median'] for _, k in metrics], 'B': [F['B'][k]['median'] for _, k in metrics]}),
        ("Group B's threshold raised to\nmatch A's false positive rate",
         {'A': [F['A'][k]['median'] for _, k in metrics], 'B': [E[k + '_B']['median'] for _, k in metrics]}),
    ]
    fig, axes = new(7.2, 3.6, ncols=2, sharey=True)
    x = np.arange(len(metrics))
    w = 0.36
    for ax, (title, vals) in zip(axes, panels):
        for j, (g, colour, hatch) in enumerate([('A', C.series[0], None), ('B', C.series[1], '//')]):
            bars = ax.bar(x + (j - 0.5) * w, vals[g], w, color=colour, hatch=hatch,
                          edgecolor=C.bg if hatch else 'none', linewidth=0)
            for xi, v in zip(x + (j - 0.5) * w, vals[g]):
                ax.text(xi, v + 0.02, f'{v:.2f}', ha='center', va='bottom', fontsize=8.5, color=C.text)
            if ax is axes[0]:
                bars.set_label(f'group {g}')
        ax.set_xticks(x)
        ax.set_xticklabels([m for m, _ in metrics], fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.set_ylim(0, 1.0)
        ax.grid(axis='x', visible=False)
    axes[0].legend(loc='upper left', fontsize=9.5)
    axes[0].set_ylabel('median over 30 seeds')
    save(fig, SLUG, 'fairness-criteria.svg')


fairness()
