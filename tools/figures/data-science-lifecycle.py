"""Figures for /library/data-science-lifecycle.

A diagram of the six CRISP-DM phases (Chapman et al., 2000, Figure 2, redrawn in the site's
style with the dependencies the guide's text describes), annotated with the articles of this
collection that cover each phase. No data file is needed.
Run:  python tools/figures/data-science-lifecycle.py
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'data-science-lifecycle'

PHASES = [  # name, where this collection covers it
    ('Business\nunderstanding', 'the question and\nwhat counts as success'),
    ('Data\nunderstanding', 'collection, provenance,\nexploration'),
    ('Data\npreparation', 'cleaning, structuring,\nenriching'),
    ('Modeling', 'regression, trees,\nensembles, networks'),
    ('Evaluation', 'held-out data and\nthe original question'),
    ('Deployment', 'use, monitoring,\nmaintenance'),
]


def box(ax, xy, text, edge, w=2.3, h=1.0):
    x, y = xy
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12',
                                fc=C.surface2, ec=edge, lw=1.4, zorder=3))
    ax.text(x, y, text, ha='center', va='center', fontsize=10, color=C.text, zorder=4)


def arrow(ax, p, q, colour, rad=0.0, lw=1.3, style='-|>', shrink=34):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=13, color=colour, lw=lw,
                                 connectionstyle=f'arc3,rad={rad}', shrinkA=shrink, shrinkB=shrink, zorder=2))


def cycle():
    fig, ax = new(7.2, 6.6)
    ax.axis('off')
    ax.set_aspect('equal')
    ax.set_xlim(-6.2, 6.2)
    ax.set_ylim(-5.0, 5.6)
    R = 3.4
    # phases clockwise from the top left, as in the guide's figure
    angles = np.deg2rad([120, 60, 0, -60, -120, 180])
    pos = [(R * np.cos(a), R * np.sin(a)) for a in angles]
    ax.add_patch(Circle((0, 0), 1.05, fc=C.surface, ec=C.muted, lw=1.2, zorder=2))
    ax.text(0, 0, 'data', ha='center', va='center', fontsize=11, color=C.text, zorder=3)
    for k, ((name, note), p) in enumerate(zip(PHASES, pos)):
        box(ax, p, name, C.series[k % len(C.series)])
        # the note sits outside the ring of boxes, on the same radius
        a = angles[k]
        nx, ny = 5.35 * np.cos(a), 5.05 * np.sin(a)
        ha = 'center' if abs(np.cos(a)) < 0.6 else ('left' if np.cos(a) > 0 else 'right')
        if abs(np.cos(a)) >= 0.6:
            nx = (4.1 if np.cos(a) > 0 else -4.1)
            ny = ny - 1.0 if abs(np.sin(a)) < 0.1 else ny
        ax.text(nx, ny, note, ha=ha, va='center', fontsize=8.5, color=C.muted, zorder=4)
    # main sequence, clockwise (the forward arrows of the guide's figure)
    seq = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)]
    for i, j in seq:
        arrow(ax, pos[i], pos[j], C.text, rad=-0.12, shrink=34 if (i, j) != (0, 1) else 50)
    # the guide's two-way dependencies: business <-> data understanding, preparation <-> modeling
    arrow(ax, pos[1], pos[0], C.series[1], rad=-0.12, shrink=50)
    arrow(ax, pos[3], pos[2], C.series[1], rad=-0.12)
    # evaluation back to business understanding
    arrow(ax, pos[4], pos[0], C.series[1], rad=0.0)
    ax.text(-1.2, 1.25, 'back to the\nquestion', ha='center', va='center', fontsize=8.5,
            color=C.series[1], zorder=4)
    # the outer cycle: a deployed result raises new questions
    arrow(ax, pos[5], pos[0], C.muted, rad=-0.35)
    ax.text(-4.35, 2.55, 'new\nquestions', ha='center', va='center', fontsize=8.5, color=C.muted, zorder=4)
    save(fig, SLUG, 'crisp-dm-cycle.svg')


cycle()
