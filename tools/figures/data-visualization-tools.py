"""Figures for /library/data-visualization-tools.

Reads tools/experiments/data-science/data/data-visualization-tools.json
(run tools/experiments/data-science/data-visualization-tools.py first).
Run:  python tools/figures/data-visualization-tools.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'data-visualization-tools'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def grammar():
    B = D['bp']
    names, cnt = B['names'], np.array(B['counts'], float)
    share = cnt / cnt.sum()
    cols = [C.seq[8], C.seq[6], C.seq[3], C.seq[0]]
    fig = plt.figure(figsize=(10.4, 3.9))
    # 1: stacked bar in Cartesian coordinates
    a1 = fig.add_subplot(1, 4, 1)
    bottom = 0
    for k in range(4):
        a1.bar(0, share[k], bottom=bottom, color=cols[k], width=0.6, edgecolor=C.bg)
        a1.text(0.38, bottom + share[k] / 2, names[k], va='center', fontsize=9)
        bottom += share[k]
    a1.set_xlim(-0.5, 1.3)
    a1.set_xticks([])
    a1.set_ylabel('Share of adults aged 40-59')
    a1.grid(axis='x', visible=False)
    a1.set_title('Stacked bar\n(Cartesian)', fontsize=10)
    # 2: same layer, polar coordinates with theta = y: a pie
    a2 = fig.add_subplot(1, 4, 2, projection='polar')
    start = 0
    for k in range(4):
        a2.bar(start + share[k] * np.pi, 1, width=share[k] * 2 * np.pi, color=cols[k], edgecolor=C.bg)
        start += share[k] * 2 * np.pi
    a2.set_title('Same bar, polar,\nangle = y: a pie', fontsize=10)
    # 3: same layer, polar with radius = y: a bullseye
    a3 = fig.add_subplot(1, 4, 3, projection='polar')
    bottom = 0
    for k in range(4):
        a3.bar(np.pi, share[k], width=2 * np.pi, bottom=bottom, color=cols[k], edgecolor='none')
        bottom += share[k]
    a3.set_title('Same bar, polar,\nradius = y: a bullseye', fontsize=10)
    # 4: dodged bars in polar coordinates: a coxcomb
    a4 = fig.add_subplot(1, 4, 4, projection='polar')
    th = np.arange(4) * np.pi / 2 + np.pi / 4
    a4.bar(th, share, width=np.pi / 2, color=cols, edgecolor=C.bg)
    a4.set_title('Side-by-side bars, polar:\na coxcomb', fontsize=10)
    for a in (a2, a3, a4):
        a.set_xticks([])
        a.set_yticks([])
        a.grid(False)
        a.spines['polar'].set_visible(False)
    fig.tight_layout()
    save(fig, SLUG, 'grammar-coordinates.svg')


grammar()
