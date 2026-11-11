"""Figure for /wiki/equivalence-relations-and-partitions: fractions as classes of pairs.

The pairs (a, b) with |a| <= 6 and 1 <= b <= 6, and the classes of 1/2, 2/3, -1/3 and 0
under (a, b) ~ (c, d) iff ad = bc, as listed by
tools/experiments/abstract-algebra/equivalence-relations-and-partitions.py.

    python tools/figures/equivalence-relations-and-partitions.py [png_dir]
"""
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'equivalence-relations-and-partitions'
SHOW = {Fraction(1, 2): (C.series[0], '1/2'), Fraction(2, 3): (C.series[1], '2/3'),
        Fraction(-1, 3): (C.series[2], '\u22121/3'), Fraction(0): (C.series[3], '0')}

# label positions chosen so that the four labels do not overlap
LABEL = {Fraction(0): (0, 6.75, 'center', 'bottom'), Fraction(-1, 3): (-2.3, 6.75, 'right', 'bottom'),
         Fraction(1, 2): (3.3, 6.75, 'center', 'bottom'), Fraction(2, 3): (4.6, 6.4, 'left', 'center')}

fig, ax = new(7.0, 4.4)
ax.set_aspect('equal')
pts = [(a, b) for a in range(-6, 7) for b in range(1, 7)]
for a, b in pts:
    q = Fraction(a, b)
    if q in SHOW:
        continue
    ax.plot(a, b, 'o', color=C.muted, ms=4, alpha=0.7)
for q, (col, lab) in SHOW.items():
    # the ray from the origin through the class, out to the edge of the window
    if q == 0:
        xe, ye = 0, 6.6
    else:
        ye = min(6.6, 6.6 / abs(float(q)))
        xe = float(q) * ye
    ax.plot([0, xe], [0, ye], color=col, lw=1.6, alpha=0.75)
    mem = [(a, b) for a, b in pts if Fraction(a, b) == q]
    ax.plot([a for a, b in mem], [b for a, b in mem], 'o', color=col, ms=8, zorder=5)
    tx, ty, ha, va = LABEL[q]
    ax.text(tx, ty, f'class of {lab}', ha=ha, va=va, fontsize=11, color=col)
ax.plot([0], [0], 'o', ms=5, color=C.text, mfc='none')
ax.text(0.2, -0.05, 'origin', fontsize=11, color=C.muted, va='top')
ax.set_xlim(-7, 7)
ax.set_ylim(-0.6, 7.6)
ax.set_xticks(range(-6, 7))
ax.set_yticks(range(0, 7))
ax.set_xlabel('a (numerator)')
ax.set_ylabel('b (denominator)')
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'fraction-classes.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'fraction-classes.svg')
