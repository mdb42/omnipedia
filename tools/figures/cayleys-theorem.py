"""Figure for /wiki/cayleys-theorem: left multiplication in Z_12 as permutations.

The twelve elements of the additive group Z_12 sit around a circle in order, and an arrow runs
from x to g + x. For g = 2 the arrows form two 6-cycles, for g = 3 three 4-cycles, for g = 4 four
3-cycles: always |G|/|g| cycles of length |g|. Checked by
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
N = 12
ring = list(range(N))
pos = {v: (sin(2 * pi * v / N), cos(2 * pi * v / N)) for v in ring}
fig, axes = new(9.6, 3.9, ncols=3)
for ax, g, title in zip(axes, (2, 3, 4), ('two cycles of length 6', 'three cycles of length 4',
                                          'four cycles of length 3')):
    rad = 0.15 if g == 2 else -0.12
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
            y = (g + x) % N
            ax.add_patch(FancyArrowPatch(pos[x], pos[y], connectionstyle=f'arc3,rad={rad}', arrowstyle='-|>',
                                         mutation_scale=10, color=col, lw=1.5, shrinkA=9, shrinkB=9))
            x = y
    for v, (px, py) in pos.items():
        ax.plot([px], [py], 'o', ms=14, color=C.surface2, mec=C.muted, mew=1.0, zorder=3)
        ax.text(px, py, str(v), ha='center', va='center', fontsize=9, color=C.text, zorder=4)
    ax.set_title(f'$x \\mapsto {g} + x$\n{title}', fontsize=11, color=C.text)
    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-1.45, 1.45)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'left-multiplication-z12.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'left-multiplication-z12.svg')
