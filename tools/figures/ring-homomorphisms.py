"""Figure for /wiki/ring-homomorphisms: the homomorphism Z[w] -> Z_7, a + bw -> a + 2b mod 7,
where w = (-1 + sqrt(-3))/2 and w^2 = -1 - w (the Eisenstein integers).

Each Eisenstein integer a + bw of absolute value at most R is drawn at its place in the
complex plane, (a - b/2, b sqrt(3)/2), and labelled with its image. The points sent to 0
(orange) form the triangular lattice spanned by 2 - w and 1 + 3w = w(2 - w), as checked by
tools/experiments/abstract-algebra/ring-homomorphisms.py.

(The integrity sweep of November 2026 replaced the earlier figure of Z[i] -> Z_5.)

    python tools/figures/ring-homomorphisms.py [png_dir]
"""
import sys
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'ring-homomorphisms'
R = 4.6
H = sqrt(3) / 2


def pos(a, b):
    """Position of a + bw in the plane."""
    return a - b / 2, b * H


fig, ax = new(5.8, 5.8)
ax.set_aspect('equal')
ax.grid(False)
for s in ('left', 'bottom'):
    ax.spines[s].set_visible(False)
ax.set_xticks([])
ax.set_yticks([])
ax.axhline(0, color=C.grid, lw=1, zorder=0)
ax.axvline(0, color=C.grid, lw=1, zorder=0)

# Kernel lattice: lines through the multiples of 2 - w = (2, -1) and 1 + 3w = (1, 3).
u, v = pos(2, -1), pos(1, 3)
for k in range(-6, 7):
    for (p, q) in ((u, v), (v, u)):
        x0, y0 = k * p[0], k * p[1]
        xs = [x0 - 8 * q[0], x0 + 8 * q[0]]
        ys = [y0 - 8 * q[1], y0 + 8 * q[1]]
        ax.plot(xs, ys, color=C.series[1], lw=0.7, alpha=0.35, zorder=1)

for a in range(-8, 9):
    for b in range(-8, 9):
        x, y = pos(a, b)
        if x * x + y * y > R * R:
            continue
        val = (a + 2 * b) % 7
        zero = val == 0
        ax.add_patch(plt.Circle((x, y), 0.34, facecolor=C.series[1] if zero else C.surface2,
                                edgecolor=C.series[1] if zero else C.muted, lw=0.8, zorder=2,
                                alpha=0.9 if zero else 1))
        ax.text(x, y, str(val), ha='center', va='center', fontsize=10.5, zorder=3,
                color=C.bg if zero else C.text, fontweight='bold' if zero else 'normal')

for (a, b), lab, corner, ha in [((2, -1), '2 − ω', (R + 0.2, -R + 0.1), 'right'),
                                ((1, 3), '1 + 3ω', (-R + 0.1, R + 0.4), 'left')]:
    x, y = pos(a, b)
    ax.annotate('', xy=(x * 0.88, y * 0.88), xytext=(x * 0.14, y * 0.14),
                arrowprops=dict(arrowstyle='->', color=C.text, lw=1.4), zorder=4)
    # Label outside the disk of points, joined to the lattice point by a dotted leader.
    ax.annotate(lab, xy=(x, y), xytext=corner, ha=ha, va='center', fontsize=10.5, color=C.text, zorder=5,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8, linestyle=':', shrinkB=9))

ax.text(R + 0.5, 0, 'Re', ha='left', va='center', fontsize=9, color=C.muted)
ax.text(0, R + 0.5, 'Im', ha='center', va='bottom', fontsize=9, color=C.muted)
ax.set_xlim(-R - 0.6, R + 1.3)
ax.set_ylim(-R - 0.6, R + 1.0)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'eisenstein-mod-7.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'eisenstein-mod-7.svg')
