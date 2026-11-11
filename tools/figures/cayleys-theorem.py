"""Figure for /wiki/cayleys-theorem: left multiplication in U(9) as permutations.

The six elements of U(9) sit around a circle in the order 1, 2, 4, 8, 7, 5 (the powers of 2), and
an arrow runs from x to g x. For g = 2 the arrows form one 6-cycle, for g = 4 two 3-cycles, for
g = 8 three 2-cycles: always |G|/|g| cycles of length |g|. Checked by
tools/experiments/abstract-algebra/cayleys-theorem.py.

    python tools/figures/cayleys-theorem.py [png_dir]
"""
import sys
from math import cos, sin, pi
from pathlib import Path

from matplotlib.patches import FancyArrowPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'cayleys-theorem'
ring = [1, 2, 4, 8, 7, 5]
pos = {v: (sin(2 * pi * i / 6), cos(2 * pi * i / 6)) for i, v in enumerate(ring)}
fig, axes = new(9.0, 3.4, ncols=3)
for ax, g, title in zip(axes, (2, 4, 8), ('one cycle of length 6', 'two cycles of length 3', 'three cycles of length 2')):
    ax.set_aspect('equal')
    ax.axis('off')
    seen, k = set(), 0
    for start in ring:
        if start in seen:
            continue
        col = C.series[k]
        k += 1
        x = start
        while x not in seen:
            seen.add(x)
            y = g * x % 9
            ax.add_patch(FancyArrowPatch(pos[x], pos[y], connectionstyle='arc3,rad=-0.18', arrowstyle='-|>',
                                         mutation_scale=12, color=col, lw=1.6, shrinkA=13, shrinkB=13))
            x = y
    for v, (px, py) in pos.items():
        ax.plot([px], [py], 'o', ms=20, color=C.surface2, mec=C.muted, mew=1.0, zorder=3)
        ax.text(px, py, str(v), ha='center', va='center', fontsize=12, color=C.text, zorder=4)
    ax.set_title(f'$x \\mapsto {g}x$: {title}', fontsize=11, color=C.text)
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.35, 1.35)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'left-multiplication-u9.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'left-multiplication-u9.svg')
