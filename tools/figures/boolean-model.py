"""Figures for the boolean-model article: the Venn diagram of Brutus, Caesar and Calpurnia
over the six plays of IIR Figure 1.1, with the region for Brutus AND Caesar AND NOT Calpurnia shaded.

Run: python tools/figures/boolean-model.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402

ROWS = {'Brutus': '110100', 'Caesar': '110111', 'Calpurnia': '010000'}
PLAYS = ['Antony and Cleopatra', 'Julius Caesar', 'The Tempest', 'Hamlet', 'Othello', 'Macbeth']

fig, ax = new(7, 5.2)
ax.set_aspect('equal')
ax.axis('off')
centers = {'Brutus': (-0.9, 0.55), 'Caesar': (0.9, 0.55), 'Calpurnia': (0.0, -0.95)}
R = 1.55

# shade the region Brutus AND Caesar AND NOT Calpurnia on a grid
xs, ys = np.meshgrid(np.linspace(-3, 3, 900), np.linspace(-3, 3, 900))
inside = {t: (xs - cx) ** 2 + (ys - cy) ** 2 <= R ** 2 for t, (cx, cy) in centers.items()}
region = inside['Brutus'] & inside['Caesar'] & ~inside['Calpurnia']
ax.contourf(xs, ys, region.astype(float), levels=[0.5, 1.5], colors=[C.series[0]], alpha=0.35)

styles = {'Brutus': (C.series[0], '-'), 'Caesar': (C.series[1], '--'), 'Calpurnia': (C.series[2], ':')}
for t, (cx, cy) in centers.items():
    col, ls = styles[t]
    ax.add_patch(Circle((cx, cy), R, fill=False, edgecolor=col, linewidth=2.2, linestyle=ls))
ax.text(-2.55, 1.95, 'Brutus', color=C.series[0], fontsize=13, ha='left')
ax.text(2.55, 1.95, 'Caesar', color=C.series[1], fontsize=13, ha='right')
ax.text(0, -2.75, 'Calpurnia', color=C.series[2], fontsize=13, ha='center')

# place each play in its region, computed from the incidence rows
spots = {(1, 1, 0): (0.0, 1.0), (1, 1, 1): (0.0, -0.2), (0, 1, 0): (1.75, 0.55),
         (0, 0, 0): (2.6, -1.9), (1, 0, 0): (-1.75, 0.55), (0, 0, 1): (0, -1.75),
         (1, 0, 1): (-0.95, -0.6), (0, 1, 1): (0.95, -0.6)}
groups = {}
for i, p in enumerate(PLAYS):
    sig = tuple(int(ROWS[t][i]) for t in ('Brutus', 'Caesar', 'Calpurnia'))
    groups.setdefault(sig, []).append(p)
for sig, (x, y) in spots.items():
    names = groups.get(sig)
    if names:
        label = '\n'.join(n.replace('Antony and ', 'Antony and\n').replace('Julius ', 'Julius\n') for n in names)
        ax.text(x, y, label, ha='center', va='center', fontsize=11, color=C.text,
                fontweight='bold' if sig == (1, 1, 0) else 'normal')
    else:
        ax.text(x, y, '(none)', ha='center', va='center', fontsize=11, color=C.muted)
ax.text(2.6, -1.45, 'outside all three', ha='center', fontsize=11, color=C.muted)
ax.set_xlim(-3.0, 3.3)
ax.set_ylim(-3.0, 2.3)
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'boolean-model-venn.png', dpi=110, facecolor=C.bg)
save(fig, 'boolean-model', 'venn.svg')
