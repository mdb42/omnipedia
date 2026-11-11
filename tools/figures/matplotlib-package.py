"""Figures for /library/matplotlib.

Reads tools/experiments/data-science/data/matplotlib.json
(run tools/experiments/data-science/matplotlib-package.py first).
Run:  python tools/figures/matplotlib-package.py
(Not matplotlib.py: a file of that name here would shadow the real matplotlib for wikifig and
every other figure script.)
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'matplotlib'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
NL = '\n'


def anatomy():
    age, sbp = np.array(D['age']), np.array(D['sbp'])
    b0, b1 = D['fit']
    fig = plt.figure(figsize=(8.6, 5.0))
    ax = fig.add_axes([0.11, 0.13, 0.52, 0.72])
    ax.scatter(age, sbp, s=3, color=C.series[0], alpha=0.35, linewidths=0, label='adults')
    ax.plot([18, 80], [b0 + b1 * 18, b0 + b1 * 80], color=C.series[1], label='least squares')
    ax.set_xlabel('Age (years)')
    ax.set_ylabel('Mean systolic pressure (mm Hg)')
    ax.set_title(f'{len(age):,} NHANES adults')
    ax.set_xlim(15, 83)
    ax.set_ylim(60, 250)
    ax.legend(loc='upper left', markerscale=3)
    # the Figure's own background patch, outlined so that its extent is visible
    fig.patches.append(Rectangle((0.004, 0.004), 0.992, 0.992, transform=fig.transFigure,
                                 fill=False, edgecolor=C.muted, linestyle='--', linewidth=1))
    col = C.text
    arrow = dict(arrowstyle='-', color=C.accent, linewidth=1)

    def note(text, xy, xytext, coords='data'):
        ax.annotate(text, xy=xy, xycoords=coords, xytext=xytext, textcoords='figure fraction',
                    fontsize=9.5, color=col, va='center', arrowprops=arrow, annotation_clip=False)

    note('Figure: the whole image (dashed);' + NL + 'holds every Artist', (0.996, 0.9), (0.69, 0.94), 'figure fraction')
    note('Axes.title (Text)', (0.78, 1.035), (0.69, 0.85), 'axes fraction')
    note('Legend', (0.37, 0.9), (0.69, 0.77), 'axes fraction')
    note('PathCollection from ax.scatter:' + NL + f'{len(age):,} points in one Artist', (76, 196), (0.69, 0.66))
    note('Line2D from ax.plot', (78, b0 + b1 * 78), (0.69, 0.55))
    note('Axes: the plotting region,' + NL + 'with its own data coordinates', (0.99, 0.33), (0.69, 0.44), 'axes fraction')
    note('Spine (the axis line)', (0.84, 0.0), (0.69, 0.30), 'axes fraction')
    note('XTick: a tick mark (Line2D)' + NL + 'and its label (Text)', (80, 60), (0.69, 0.19))
    note('XAxis: ticks, tick labels' + NL + 'and axis label', (0.66, -0.12), (0.69, 0.07), 'axes fraction')
    note('YAxis', (-0.07, 0.97), (0.015, 0.95), 'axes fraction')
    save(fig, SLUG, 'anatomy.svg')


def layers():
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.75)
    ax.axis('off')
    rows = [
        ('Scripting layer', 'matplotlib.pyplot', ['plt.scatter(age, sbp) finds or creates the', 'current Figure and Axes, then calls', 'ax.scatter(age, sbp) on them'], C.series[2]),
        ('Artist layer', 'Figure, Axes, Axis, Line2D, Text, ...', ['ax.scatter creates a PathCollection and', 'adds it to the Axes; every Artist knows', 'how to draw itself with a Renderer'], C.series[0]),
        ('Backend layer', 'FigureCanvas, Renderer, Event', ['Agg paints pixels (PNG files, notebook', 'images, windows); the SVG and PDF', 'backends write vector files'], C.series[1]),
    ]
    for i, (title, sub, body, colr) in enumerate(rows):
        y = 2.6 - i * 1.25
        ax.add_patch(FancyBboxPatch((0.1, y), 9.8, 1.05, boxstyle='round,pad=0.02,rounding_size=0.08',
                                    facecolor=C.surface2, edgecolor=colr, linewidth=1.6))
        ax.text(0.35, y + 0.68, title, va='center', fontsize=11, color=colr, fontweight='bold')
        ax.text(0.35, y + 0.33, sub, va='center', fontsize=9.5, color=C.muted)
        ax.text(5.0, y + 0.525, NL.join(body), va='center', fontsize=9.5, color=C.text, linespacing=1.3)
    save(fig, SLUG, 'layers.svg')


if __name__ == '__main__':
    anatomy()
    layers()
