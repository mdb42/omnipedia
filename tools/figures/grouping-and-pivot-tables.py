"""Figures for /library/grouping-and-pivot-tables.

Reads tools/experiments/data-science/data/grouping-and-pivot-tables.json
(run tools/experiments/data-science/grouping-and-pivot-tables.py first).
Run:  python tools/figures/grouping-and-pivot-tables.py
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'grouping-and-pivot-tables'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def box(ax, x, y, w, h, edge):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08',
                                fc=C.surface2, ec=edge, lw=1.2))


def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=12, color=C.muted, lw=1.2))


def split_apply_combine():
    rows = D['toy']['rows']
    means = D['toy']['means']
    groups = ['18-39', '40-59', '60+']
    col = {g: C.series[i] for i, g in enumerate(groups)}
    fig, ax = new(7.4, 4.6)
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 6.6)
    ax.axis('off')
    ax.text(1.1, 6.35, 'Data', ha='center', fontsize=11, color=C.text)
    ax.text(4.2, 6.35, 'Split by age group', ha='center', fontsize=11, color=C.text)
    ax.text(7.1, 6.35, 'Apply: mean', ha='center', fontsize=11, color=C.text)
    ax.text(10.0, 6.35, 'Combine', ha='center', fontsize=11, color=C.text)
    # data table, file order
    order = sorted(rows, key=lambda r: r['i'])
    box(ax, 0.05, 0.35, 2.15, 5.75, C.muted)
    for k, r in enumerate(order):
        y = 5.75 - k * 0.6
        ax.text(0.42, y, r['g'], fontsize=10, color=C.text, va='center')
        ax.text(2.1, y, f"{r['sbp']:.1f}", fontsize=10, color=C.text, va='center', ha='right')
        ax.plot([0.22], [y], marker='s', ms=6, color=col[r['g']])
    # split
    for gi, g in enumerate(groups):
        y0 = 4.55 - gi * 2.0
        box(ax, 3.25, y0 - 0.15, 1.9, 1.75, col[g])
        ax.text(3.4, y0 + 1.37, g, fontsize=10, color=C.text, va='center')
        for k, r in enumerate([r for r in rows if r['g'] == g]):
            ax.text(5.0, y0 + 0.95 - k * 0.42, f"{r['sbp']:.1f}", fontsize=10, color=C.text, ha='right', va='center')
        arrow(ax, 2.3, 3.2, 3.2, y0 + 0.7)
        box(ax, 6.35, y0 + 0.35, 1.5, 0.7, col[g])
        ax.text(7.1, y0 + 0.7, f'{means[g]:.2f}', fontsize=10.5, color=C.text, ha='center', va='center')
        arrow(ax, 5.2, y0 + 0.7, 6.3, y0 + 0.7)
        arrow(ax, 7.9, y0 + 0.7, 8.85, 3.2)
    box(ax, 8.9, 2.05, 2.2, 2.3, C.muted)
    for gi, g in enumerate(groups):
        y = 3.95 - gi * 0.7
        ax.text(9.05, y, g, fontsize=10, color=C.text, va='center')
        ax.text(10.95, y, f'{means[g]:.1f}', fontsize=10, color=C.text, va='center', ha='right')
    save(fig, SLUG, 'split-apply-combine.svg')


def reversal():
    r = D['reversal']
    names = ['No usual place', 'Usual place']
    groups = ['18-39', '40-59', '60+']
    fig, (ax1, ax2) = new(7.2, 3.6, ncols=2, gridspec_kw={'width_ratios': [3, 2]})
    for k, nm in enumerate(names):
        ys = [r['specific'][nm][g] for g in groups]
        xs = [i + (k - 0.5) * 0.18 for i in range(3)]
        ax1.plot(xs, ys, marker=['o', 's'][k], lw=0, ms=8, color=C.series[k], label=nm)
        for x, yv in zip(xs, ys):
            ax1.text(x + (0.12 if k else -0.12), yv, f'{yv:.1f}', fontsize=9, ha='left' if k else 'right', va='center', color=C.text)
    ax1.set_xticks(range(3), groups)
    ax1.set_xlim(-0.6, 2.6)
    ax1.set_ylabel('mean systolic (mm Hg)')
    ax1.set_title('Within each age group', loc='left')
    ax1.legend(loc='upper left', fontsize=9)
    for k, nm in enumerate(names):
        ax2.barh(k, [r['share'][nm][g] for g in groups][2], color=C.series[k], height=0.5)
        ax2.text(r['share'][nm]['60+'] + 0.01, k, f"{100 * r['share'][nm]['60+']:.1f}% aged 60+\ncrude mean {r['crude'][nm]:.1f}",
                 va='center', fontsize=9, color=C.text)
    ax2.set_yticks([0, 1], ['No usual\nplace', 'Usual\nplace'])
    ax2.set_xlim(0, 0.85)
    ax2.set_xticks([0, 0.2, 0.4])
    ax2.set_xticklabels(['0%', '20%', '40%'])
    ax2.set_title('Share aged 60 and over', loc='left')
    ax2.invert_yaxis()
    fig.tight_layout()
    save(fig, SLUG, 'crude-and-age-specific.svg')


split_apply_combine()
reversal()
