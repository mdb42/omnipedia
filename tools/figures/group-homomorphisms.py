"""Figure for /wiki/group-homomorphisms: U(32) laid out as Z_2 x Z_8.

The cell in row i (0 or 1) and column j (0..7) holds (-1)^i 3^j mod 32. Every one of the 16 units
modulo 32 appears exactly once, which is the bijectivity of the isomorphism
(i, j) -> (-1)^i 3^j; the residues modulo 8 separate the two rows (1, 3 on top; 7, 5 below).
Values checked by tools/experiments/abstract-algebra/group-homomorphisms.py.

    python tools/figures/group-homomorphisms.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'group-homomorphisms'
fig, ax = new(8.0, 2.9)
ax.set_aspect('equal')
ax.axis('off')
for i in range(2):
    for j in range(8):
        v = (pow(-1, i) * pow(3, j, 32)) % 32
        col = C.series[0] if i == 0 else C.series[1]
        y = 1 - i
        ax.add_patch(Rectangle((j, y), 0.92, 0.92, facecolor=C.surface2, edgecolor=col, lw=1.4))
        ax.text(j + 0.46, y + 0.55, str(v), ha='center', va='center', fontsize=14, color=C.text)
        ax.text(j + 0.46, y + 0.2, f'{v % 8} mod 8', ha='center', va='center', fontsize=8.5, color=C.muted)
for j in range(8):
    ax.text(j + 0.46, 2.15, f'j = {j}', ha='center', va='center', fontsize=10, color=C.muted)
ax.text(-0.15, 1.46, '$3^j$', ha='right', va='center', fontsize=12, color=C.text)
ax.text(-0.15, 0.46, '$-3^j$', ha='right', va='center', fontsize=12, color=C.text)
ax.annotate('', xy=(7.92, 2.45), xytext=(0, 2.45),
            arrowprops=dict(arrowstyle='-|>', color=C.muted, lw=1.0))
ax.text(3.96, 2.65, 'multiply by 3: one step right (wrapping around after 8)', ha='center', va='center',
        fontsize=9.5, color=C.muted)
ax.text(3.96, -0.3, 'multiply by $-1$ = 31: switch rows', ha='center', va='center', fontsize=9.5, color=C.muted)
ax.set_xlim(-1.1, 8.1)
ax.set_ylim(-0.55, 2.85)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'u32-grid.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'u32-grid.svg')
