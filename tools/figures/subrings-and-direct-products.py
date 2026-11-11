"""Figure for /wiki/subrings-and-direct-products: Z_21 laid out as Z_3 x Z_7.

Each a in Z_21 sits in row (a mod 3) and column (a mod 7), as in the grid printed by
tools/experiments/abstract-algebra/subrings-and-direct-products.py. Every cell is used
exactly once; the units of Z_21 (gcd(a, 21) = 1) fill exactly the cells with both
coordinates nonzero.

    python tools/figures/subrings-and-direct-products.py [png_dir]
"""
import sys
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'subrings-and-direct-products'
fig, ax = new(6.6, 3.1)
ax.set_aspect('equal')
ax.axis('off')
for a in range(21):
    r, c = a % 3, a % 7
    x, y = c + 1, 2 - r
    unit = gcd(a, 21) == 1
    fc = C.series[0] if unit else (C.series[1] if a else 'none')
    ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=fc, alpha=0.38 if fc != 'none' else 1,
                               edgecolor=C.muted, lw=0.8))
    ax.text(x + 0.5, y + 0.5, str(a), ha='center', va='center', fontsize=11, color=C.text,
            fontweight='bold' if unit else 'normal')
for r in range(3):
    ax.text(0.55, 2 - r + 0.5, str(r), ha='center', va='center', fontsize=10, color=C.muted)
for c in range(7):
    ax.text(c + 1.5, 3.35, str(c), ha='center', va='center', fontsize=10, color=C.muted)
ax.text(1.0, 3.95, 'columns: a mod 7', ha='left', va='center', fontsize=9, color=C.muted)
ax.text(0.55, 3.35, 'a mod 3', ha='right', va='center', fontsize=9, color=C.muted)
ax.text(0.2, -0.45, 'Blue, bold: the 12 units of Z₂₁.   Orange: the 8 zero divisors.', ha='left',
        va='center', fontsize=9.5, color=C.text)
ax.set_xlim(-0.8, 8.2)
ax.set_ylim(-0.8, 4.2)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'z21-grid.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'z21-grid.svg')
