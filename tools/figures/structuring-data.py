"""Figure for /library/structuring-data.

Reads tools/experiments/data-science/data/structuring-data.json
(run tools/experiments/data-science/structuring-data.py first).
Run:  python tools/figures/structuring-data.py
"""
import json
import math
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'structuring-data'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def fmt(v):
    return '' if v is None or (isinstance(v, float) and math.isnan(v)) else f'{v:.0f}'


def cell(ax, x, y, w, h, text, color=None, head=False):
    ax.add_patch(Rectangle((x, y), w, h, fc=C.surface2 if head else 'none', ec=C.grid, lw=1))
    if color:
        ax.add_patch(Rectangle((x, y), 0.08, h, fc=color, ec='none'))
    ax.text(x + w / 2, y + h / 2, text if text != '' else 'NaN', ha='center', va='center', fontsize=9.5,
            color=C.text if text != '' else C.muted)


def wide_long():
    rows = D['tidy']['first3']
    pcol = [C.series[0], C.series[1], C.series[2]]
    fig, ax = new(7.4, 5.0)
    ax.axis('off')
    ax.set_xlim(0, 11.2)
    ax.set_ylim(-0.2, 9.0)
    h = 0.5
    # wide
    heads = ['SEQN', 'sys_1', 'sys_2', 'sys_3', 'dia_1', 'dia_2', 'dia_3']
    ws = [1.1] + [0.82] * 6
    ax.text(0, 8.5, 'Wide: one row per adult (5,247 x 7)', fontsize=10.5, color=C.text)
    x = 0
    for hd, w in zip(heads, ws):
        cell(ax, x, 7.9, w, h, hd, head=True)
        x += w
    for i, r in enumerate(rows):
        x = 0
        y = 7.4 - i * h
        for hd, w in zip(heads, ws):
            v = r[hd]
            cell(ax, x, y, w, h, f'{int(v)}' if hd == 'SEQN' else fmt(v), color=pcol[i] if hd == 'SEQN' else None)
            x += w
    # long
    lh = ['SEQN', 'reading', 'sys', 'dia']
    lw = [1.1, 0.9, 0.75, 0.75]
    x0, y0 = 7.3, 7.9
    ax.text(x0, 8.5, 'Long: one row per reading\n(15,741 x 4)', fontsize=10.5, color=C.text)
    x = x0
    for hd, w in zip(lh, lw):
        cell(ax, x, y0, w, h, hd, head=True)
        x += w
    k = 0
    for i, r in enumerate(rows):
        for j in (1, 2, 3):
            y = y0 - (k + 1) * h
            vals = [f"{int(r['SEQN'])}", str(j), fmt(r[f'sys_{j}']), fmt(r[f'dia_{j}'])]
            x = x0
            for c_, (v, w) in enumerate(zip(vals, lw)):
                cell(ax, x, y, w, h, v, color=pcol[i] if c_ == 0 else None)
                x += w
            k += 1
    ax.add_patch(FancyArrowPatch((5.4, 6.4), (7.2, 5.6), arrowstyle='-|>', mutation_scale=14, color=C.muted, lw=1.4,
                                 connectionstyle='arc3,rad=0.2'))
    ax.text(5.6, 5.0, 'melt or\nwide_to_long', fontsize=9.5, color=C.muted, ha='center')
    ax.add_patch(FancyArrowPatch((7.2, 2.6), (2.8, 5.8), arrowstyle='-|>', mutation_scale=14, color=C.muted, lw=1.4,
                                 connectionstyle='arc3,rad=-0.3'))
    ax.text(3.6, 3.2, 'pivot', fontsize=9.5, color=C.muted, ha='center')
    save(fig, SLUG, 'wide-and-long.svg')


wide_long()
