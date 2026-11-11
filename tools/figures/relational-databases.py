"""Figures for /library/relational-databases.

Reads tools/experiments/data-science/data/relational-databases.json
(run tools/experiments/data-science/relational-databases.py first).
Run:  python tools/figures/relational-databases.py
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'relational-databases'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
S = D['schema']

LINE = 0.34   # height of one text line
W = 2.45      # box width
COLS = [0.0, 2.72, 5.44, 8.16]
ROWS = {'A': 10.3, 'B': 6.6, 'C': 3.4}
PLACE = {'race': (0, 'A'), 'person': (1, 'A'), 'exam': (2, 'A'), 'lab': (3, 'A'),
         'smoking': (0, 'B'), 'questionnaire': (1, 'B'), 'prescription': (2, 'B'), 'bp_reading': (3, 'B'),
         'drug': (1, 'C'), 'rx_reason': (2, 'C'), 'condition': (3, 'C')}


def schema():
    fig, ax = new(7.6, 6.4)
    ax.axis('off')
    ax.set_xlim(-0.1, 10.7)
    ax.set_ylim(0.8, 10.4)
    boxes = {}
    for t, (c, r) in PLACE.items():
        info = S[t]
        fk_cols = {f[0] for f in info['fks']}
        n = len(info['cols'])
        h = LINE * (n + 2) + 0.12
        x, top = COLS[c], ROWS[r]
        ax.add_patch(FancyBboxPatch((x, top - h), W, h, boxstyle='round,pad=0.02,rounding_size=0.08',
                                    fc=C.surface2, ec=C.series[0], lw=1.1))
        ax.text(x + 0.1, top - LINE * 0.62, t, fontsize=10, color=C.text, fontweight='bold', va='center')
        ax.text(x + 0.1, top - LINE * 1.45, f'{info["rows"]:,} rows', fontsize=8, color=C.muted, va='center')
        ax.plot([x + 0.04, x + W - 0.04], [top - LINE * 1.9] * 2, color=C.grid, lw=0.8)
        for i, (name, _typ, pk) in enumerate(info['cols']):
            y = top - LINE * (i + 2.42)
            ax.text(x + 0.12, y, name, fontsize=9, color=C.text, va='center')
            if name in fk_cols:
                ax.text(x + W - 0.08, y, 'FK', fontsize=8, va='center', ha='right', color=C.series[2])
            if pk:
                ax.text(x + W - (0.42 if name in fk_cols else 0.08), y, 'PK', fontsize=8, va='center',
                        ha='right', color=C.series[1])
        boxes[t] = (x, top - h, W, h)

    def anchor(t, side):
        x, y, w, h = boxes[t]
        return {'l': (x, y + h - 0.85), 'r': (x + w, y + h - 0.85), 't': (x + w / 2, y + h),
                'b': (x + w / 2, y), 'tl': (x + 0.3, y + h), 'tr': (x + w - 0.3, y + h),
                'bl': (x + 0.3, y), 'br': (x + w - 0.3, y)}[side]

    links = [('person', 'l', 'race', 'r'), ('exam', 'l', 'person', 'r'), ('lab', 'l', 'exam', 'r'),
             ('bp_reading', 'tl', 'exam', 'br'), ('smoking', 'tr', 'person', 'bl'),
             ('questionnaire', 't', 'person', 'b'), ('prescription', 'tl', 'person', 'br'),
             ('prescription', 'bl', 'drug', 'tr'), ('rx_reason', 't', 'prescription', 'b'),
             ('rx_reason', 'r', 'condition', 'l')]
    for a, sa, b, sb in links:
        ax.add_patch(FancyArrowPatch(anchor(a, sa), anchor(b, sb), arrowstyle='-|>', mutation_scale=11,
                                     color=C.muted, lw=1.1, shrinkA=1, shrinkB=1))
    ax.text(0.0, 0.95, 'PK primary key, FK foreign key; arrows point from a foreign key to the key it references.\n'
            'Row counts are for the NHANES 2017-2018 files.',
            fontsize=8.5, color=C.muted)
    save(fig, SLUG, 'nhanes-schema.svg')


schema()
