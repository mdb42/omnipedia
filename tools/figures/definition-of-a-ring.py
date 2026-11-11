"""Figure for /wiki/definition-of-a-ring: matrix multiplication is not commutative.

A = rotation by 90 degrees, B = reflection in the x-axis, as in
tools/experiments/abstract-algebra/definition-of-a-ring.py: AB = [[0, 1], [1, 0]] (reflect,
then rotate) and BA = [[0, -1], [-1, 0]] (rotate, then reflect). Both are applied to a
letter F, which has no symmetry, so different matrices give visibly different images.

    python tools/figures/definition-of-a-ring.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'definition-of-a-ring'

# The letter F as a polygon, in the first quadrant.
F = [(0.2, 0.2), (0.6, 0.2), (0.6, 1.0), (1.2, 1.0), (1.2, 1.35), (0.6, 1.35), (0.6, 1.7),
     (1.5, 1.7), (1.5, 2.05), (0.2, 2.05)]


def apply(M, pts):
    return [(M[0][0] * x + M[0][1] * y, M[1][0] * x + M[1][1] * y) for x, y in pts]


AB = ((0, 1), (1, 0))
BA = ((0, -1), (-1, 0))
panels = [
    ('The letter F', F, C.muted, None),
    ('AB: reflect, then rotate', apply(AB, F), C.series[0], 'AB = [[0, 1], [1, 0]]'),
    ('BA: rotate, then reflect', apply(BA, F), C.series[1], 'BA = [[0, −1], [−1, 0]]'),
]
fig, axes = new(7.4, 3.0, ncols=3)
for ax, (title, pts, col, sub) in zip(axes, panels):
    ax.set_aspect('equal')
    ax.set_xlim(-2.4, 2.4)
    ax.set_ylim(-2.4, 2.4)
    ax.axhline(0, color=C.muted, lw=0.8)
    ax.axvline(0, color=C.muted, lw=0.8)
    ax.set_xticks([-2, -1, 1, 2])
    ax.set_yticks([-2, -1, 1, 2])
    ax.tick_params(labelsize=8)
    if sub:
        ax.add_patch(plt.Polygon(F, closed=True, facecolor='none', edgecolor=C.muted, lw=1, ls='--'))
    ax.add_patch(plt.Polygon(pts, closed=True, facecolor=col, alpha=0.55, edgecolor=col, lw=1.5))
    ax.set_title(title + '\n' + (sub or ' '), fontsize=10)
    for s in ('left', 'bottom'):
        ax.spines[s].set_visible(False)
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'rotate-reflect.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'rotate-reflect.svg')
