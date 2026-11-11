"""Figure for /wiki/ring-homomorphisms: the homomorphism Z[i] -> Z_5, a + bi -> a + 2b mod 5.

Each Gaussian integer a + bi with |a|, |b| <= 4 is drawn at (a, b) and labelled with its
image. The points sent to 0 (orange) form the square lattice spanned by 2 - i and 1 + 2i,
as checked by tools/experiments/abstract-algebra/ring-homomorphisms.py.

    python tools/figures/ring-homomorphisms.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'ring-homomorphisms'
N = 4
fig, ax = new(5.6, 5.6)
ax.set_aspect('equal')
ax.grid(False)
for s in ('left', 'bottom'):
    ax.spines[s].set_visible(False)
ax.set_xticks([])
ax.set_yticks([])
ax.axhline(0, color=C.grid, lw=1, zorder=0)
ax.axvline(0, color=C.grid, lw=1, zorder=0)

# Kernel lattice: the lines through multiples of 2 - i and 1 + 2i.
for k in range(-6, 7):
    # points k(2 - i) + t(1 + 2i): line in direction (1, 2) through (2k, -k)
    xs = [2 * k + t * 1 for t in (-8, 8)]
    ys = [-k + t * 2 for t in (-8, 8)]
    ax.plot(xs, ys, color=C.series[1], lw=0.7, alpha=0.35, zorder=1)
    xs = [k + t * 2 for t in (-8, 8)]
    ys = [2 * k - t for t in (-8, 8)]
    ax.plot(xs, ys, color=C.series[1], lw=0.7, alpha=0.35, zorder=1)

for a in range(-N, N + 1):
    for b in range(-N, N + 1):
        v = (a + 2 * b) % 5
        zero = v == 0
        ax.add_patch(plt.Circle((a, b), 0.36, facecolor=C.series[1] if zero else C.surface2,
                                edgecolor=C.series[1] if zero else C.muted, lw=0.8, zorder=2,
                                alpha=0.9 if zero else 1))
        ax.text(a, b, str(v), ha='center', va='center', fontsize=10.5, zorder=3,
                color=C.bg if zero else C.text, fontweight='bold' if zero else 'normal')

for (x, y), lab, dx, dy in [((2, -1), '2 − i', 0.45, -0.42), ((1, 2), '1 + 2i', 0.42, 0.38)]:
    ax.annotate('', xy=(x * 0.86, y * 0.86), xytext=(x * 0.16, y * 0.16),
                arrowprops=dict(arrowstyle='->', color=C.text, lw=1.4), zorder=4)
    ax.text(x + dx, y + dy, lab, ha='left', va='center', fontsize=10, color=C.text, zorder=5)

ax.text(N + 0.7, 0, 'Re', ha='left', va='center', fontsize=9, color=C.muted)
ax.text(0, N + 0.7, 'Im', ha='center', va='bottom', fontsize=9, color=C.muted)
ax.set_xlim(-N - 0.8, N + 1.4)
ax.set_ylim(-N - 0.8, N + 1.2)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'gaussian-mod-5.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'gaussian-mod-5.svg')
