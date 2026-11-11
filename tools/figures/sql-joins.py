"""Figures for /library/sql-joins.

Reads tools/experiments/data-science/data/sql-joins.json
(run tools/experiments/data-science/sql-joins.py first).
Run:  python tools/figures/sql-joins.py
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import Circle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'sql-joins'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
V = D['venn']


def venn_panels():
    panels = [('INNER JOIN', V['inner'], 'inner'),
              ('LEFT JOIN', V['left'], 'left'),
              ('RIGHT JOIN', V['right'], 'right'),
              ('FULL JOIN', V['full'], 'full'),
              ('anti-join', V['smoking_only'], 'anti')]
    fig, grid = new(7.2, 4.6, nrows=2, ncols=3)
    axes = list(grid.flat)
    r, ca, cb = 1.0, (-0.55, 0.0), (0.55, 0.0)
    fill = '#2e69b0'   # series blue at 75% over the page background, opaque so overlaps match
    for ax in axes:
        ax.set_aspect('equal')
        ax.axis('off')
        ax.set_xlim(-1.8, 1.8)
        ax.set_ylim(-1.75, 1.45)
    for ax, (title, n, kind) in zip(axes, panels):
        a = Circle(ca, r, fc='none', ec='none')
        ax.add_patch(a)
        if kind in ('left', 'full', 'anti'):
            ax.add_patch(Circle(ca, r, fc=fill, ec='none'))
        if kind in ('right', 'full'):
            ax.add_patch(Circle(cb, r, fc=fill, ec='none'))
        if kind == 'inner':
            lens = Circle(cb, r, fc=fill, ec='none')
            ax.add_patch(lens)
            lens.set_clip_path(a)
        if kind == 'anti':
            hole = Circle(cb, r, fc=C.bg, ec='none')
            ax.add_patch(hole)
            hole.set_clip_path(a)
        for c in (ca, cb):
            ax.add_patch(Circle(c, r, fc='none', ec=C.text, lw=1.0))
        ax.text(-1.15, 1.08, 'smoking', ha='center', fontsize=8.5, color=C.muted)
        ax.text(1.15, 1.08, 'lab', ha='center', fontsize=8.5, color=C.muted)
        ax.text(0.0, -1.15, f'{title}: {n:,} rows', ha='center', va='top', fontsize=9.5, color=C.text)
    key = axes[5]
    for c in (ca, cb):
        key.add_patch(Circle(c, r, fc='none', ec=C.text, lw=1.0))
    key.text(-1.05, 0.0, f'{V["smoking_only"]:,}', ha='center', va='center', fontsize=9, color=C.text)
    key.text(0.0, 0.0, f'{V["inner"]:,}', ha='center', va='center', fontsize=9, color=C.text)
    key.text(1.05, 0.0, f'{V["lab_only"]:,}', ha='center', va='center', fontsize=9, color=C.text)
    key.text(-1.15, 1.08, 'smoking', ha='center', fontsize=8.5, color=C.muted)
    key.text(1.15, 1.08, 'lab', ha='center', fontsize=8.5, color=C.muted)
    key.text(0.0, -1.15, 'people in each region', ha='center', va='top', fontsize=9.5, color=C.text)
    save(fig, SLUG, 'join-types.svg')


venn_panels()
