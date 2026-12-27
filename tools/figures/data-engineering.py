"""Figures for /library/data-engineering.

Reads tools/experiments/data-science/data/data-engineering.json
(run tools/experiments/data-science/data-engineering.py first).
Run:  python tools/figures/data-engineering.py
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'data-engineering'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def sizes():
    L = D['layout']
    items = [('CSV file as published', L['csv']),
             ('compressed as one stream of rows', L['row_z']),
             ('rows quoted only where needed, compressed', L['row_mq']),
             ('each column compressed separately', L['col_z']),
             ('one column (All Cause), compressed', L['one_col'])]
    fig, ax = new(7.0, 3.1)
    ax.grid(False)
    for i, (lab, b) in enumerate(items):
        y = len(items) - 1 - i
        ax.barh(y, b / 1e3, color=C.series[0], height=0.6)
        ax.text(b / 1e3 + 30, y, f'{b / 1e3:,.0f} kB', va='center', fontsize=10, color=C.text)
        ax.text(-30, y, lab, va='center', ha='right', fontsize=10, color=C.text)
    ax.set_yticks([])
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlim(0, 3500)
    save(fig, SLUG, 'row-and-column-sizes.svg')


def box(ax, x, y, w, h, text, edge):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.1', fc=C.surface2, ec=edge, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=9.5, color=C.text)


def arrow(ax, x0, x1, y, label=None):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle='-|>', mutation_scale=12, color=C.muted, lw=1.2))
    if label:
        ax.text((x0 + x1) / 2, y + 0.75, label, ha='center', fontsize=9, color=C.muted)


def etl_elt():
    fig, ax = new(7.4, 3.0)
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.6)
    for row, (title, steps) in enumerate([
        ('ETL', ['source\nsystems', 'staging area:\ntransform', 'warehouse:\nclean tables']),
        ('ELT', ['source\nsystems', 'warehouse or lake:\nraw tables', 'warehouse:\nclean tables\n(SQL transforms)'])]):
        y = 2.9 - row * 2.3
        ax.text(0.05, y + 0.55, title, fontsize=11, color=C.text, va='center')
        xs = [0.8, 4.0, 7.4]
        for k, (x, s) in enumerate(zip(xs, steps)):
            box(ax, x, y, 2.3, 1.1, s, C.series[k])
        labels = (['extract', 'load'] if row == 0 else ['extract + load', 'transform'])
        arrow(ax, 3.15, 3.95, y + 0.55, labels[0])
        arrow(ax, 6.35, 7.35, y + 0.55, labels[1])
    save(fig, SLUG, 'etl-and-elt.svg')


sizes()
etl_elt()
