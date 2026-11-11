"""Figures for /library/sql-aggregate-functions.

Reads tools/experiments/data-science/data/sql-aggregate-functions.json
(run tools/experiments/data-science/sql-aggregate-functions.py first).
Run:  python tools/figures/sql-aggregate-functions.py
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'sql-aggregate-functions'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
N = D['steps']


def logical_order():
    written = [('SELECT d.name, COUNT(DISTINCT p.seqn) AS people', 4),
               ('FROM prescription AS p', 0),
               ('  JOIN drug AS d USING (drug_id)', 0),
               ('  JOIN person AS pe USING (seqn)', 0),
               ('WHERE pe.age >= 60', 1),
               ('GROUP BY d.name', 2),
               ('HAVING COUNT(DISTINCT p.seqn) >= 100', 3),
               ('ORDER BY people DESC', 5),
               ('LIMIT 5', 6)]
    steps = [('1  FROM and JOIN', f'{N["from"]:,} rows'),
             ('2  WHERE', f'{N["where"]:,} rows'),
             ('3  GROUP BY', f'{N["group"]:,} groups'),
             ('4  HAVING', f'{N["having"]:,} groups'),
             ('5  SELECT and window functions', f'{N["having"]:,} rows'),
             ('6  ORDER BY', f'{N["having"]:,} rows, sorted'),
             ('7  LIMIT', f'{N["limit"]:,} rows')]
    fig, ax = new(7.6, 4.2)
    ax.axis('off')
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0.5, 9.4)
    ax.text(0.0, 9.1, 'As written', fontsize=10.5, color=C.muted)
    ax.text(6.5, 9.1, 'As it takes effect', fontsize=10.5, color=C.muted)
    ys_written = [8.4 - i * 0.92 for i in range(len(written))]
    ys_steps = [8.3 - i * 1.18 for i in range(len(steps))]
    ends = {}
    for (txt, k), y in zip(written, ys_written):
        ax.text(0.0, y, txt, fontsize=8.0, family='DejaVu Sans Mono', color=C.text, va='center')
        ends.setdefault(k, []).append(y)
    for i, ((name, count), y) in enumerate(zip(steps, ys_steps)):
        ax.add_patch(FancyBboxPatch((6.5, y - 0.42), 4.0, 0.84, boxstyle='round,pad=0.02,rounding_size=0.08',
                                    fc=C.surface2, ec=C.series[0], lw=1.1))
        ax.text(6.65, y + 0.14, name, fontsize=9.2, color=C.text, va='center')
        ax.text(6.65, y - 0.2, count, fontsize=8.6, color=C.series[2], va='center')
        if i:
            ax.add_patch(FancyArrowPatch((8.5, ys_steps[i - 1] - 0.43), (8.5, y + 0.43), arrowstyle='-|>',
                                         mutation_scale=9, color=C.muted, lw=1.0))
    for k, ys in ends.items():
        y = sum(ys) / len(ys)
        ax.add_patch(FancyArrowPatch((5.7, y), (6.45, ys_steps[k]), arrowstyle='-', color=C.series[1],
                                     lw=1.0, alpha=0.85, connectionstyle='arc3,rad=0.0'))
    save(fig, SLUG, 'logical-order.svg')


logical_order()
