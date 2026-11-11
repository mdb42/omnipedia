"""Figure for /library/enriching-data.

Reads tools/experiments/data-science/data/enriching-data.json
(run tools/experiments/data-science/enriching-data.py first).
Run:  python tools/figures/enriching-data.py
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import Circle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'enriching-data'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())

j = D['first_join']
fig, ax = new(7.0, 3.4)
ax.axis('off')
ax.set_xlim(0, 10)
ax.set_ylim(-0.5, 5)
ax.set_aspect('equal')
ax.add_patch(Circle((3.6, 2.4), 2.1, fc='none', ec=C.series[0], lw=2))
ax.add_patch(Circle((6.4, 2.4), 2.1, fc='none', ec=C.series[1], lw=2))
ax.text(2.2, 4.75, 'weekly deaths, 2019\n(54 names)', ha='center', fontsize=10, color=C.text)
ax.text(7.8, 4.75, 'Census 2019 totals\n(57 names)', ha='center', fontsize=10, color=C.text)
ax.text(5.0, 2.7, f"both: {j['counts']['both']}", ha='center', fontsize=11, color=C.text)
ax.text(5.0, 0.05, 'both: the states, D.C., Puerto Rico and the U.S.', ha='center', va='top', fontsize=9, color=C.muted)
ax.text(2.5, 2.5, 'left only: 1', ha='center', fontsize=10.5, color=C.text)
ax.text(2.5, 2.05, 'New York\nCity', ha='center', va='top', fontsize=9, color=C.muted)
ax.text(7.5, 2.5, 'right only: 4', ha='center', fontsize=10.5, color=C.text)
ax.text(7.5, 2.05, 'Northeast,\nMidwest,\nSouth and\nWest Regions', ha='center', va='top', fontsize=9, color=C.muted)
save(fig, SLUG, 'join-indicator.svg')
