"""Figure for /wiki/first-isomorphism-theorem-for-groups: the fibers of Z_36 -> Z_9.

The 36 elements of Z_36 are laid out in a 4 x 9 grid, element a in row a // 9 and column a % 9,
so each column is a coset a + K of the kernel K = <9> = {0, 9, 18, 27}. Every column is sent to
a single element of Z_9, drawn below it, and different columns go to different elements: the
map from cosets to Z_9 is the isomorphism of the first isomorphism theorem. Values checked by
tools/experiments/abstract-algebra/first-isomorphism-theorem-for-groups.py.

    python tools/figures/first-isomorphism-theorem-for-groups.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'first-isomorphism-theorem-for-groups'
fig, ax = new(8.0, 4.4)
ax.set_aspect('equal')
ax.axis('off')
for j in range(9):
    col = C.series[1] if j == 0 else C.series[0]
    ax.add_patch(FancyBboxPatch((j - 0.04, 1.42), 0.92, 4.08, boxstyle='round,pad=0.02,rounding_size=0.12',
                                facecolor='none', edgecolor=col, lw=1.5))
    for i in range(4):
        a = 9 * i + j
        y = 4.5 - i
        ax.add_patch(Rectangle((j + 0.06, y + 0.04), 0.72, 0.84, facecolor=C.surface2, edgecolor='none'))
        ax.text(j + 0.42, y + 0.46, str(a), ha='center', va='center', fontsize=12.5, color=C.text)
    ax.annotate('', xy=(j + 0.42, 0.72), xytext=(j + 0.42, 1.38),
                arrowprops=dict(arrowstyle='-|>', color=C.muted, lw=1.0))
    ax.add_patch(Circle((j + 0.42, 0.38), 0.3, facecolor=C.surface2, edgecolor=col, lw=1.5))
    ax.text(j + 0.42, 0.38, str(j), ha='center', va='center', fontsize=12.5, color=C.text)
ax.text(-0.3, 3.45, '$\\mathbb{Z}_{36}$', ha='right', va='center', fontsize=13, color=C.text)
ax.text(-0.3, 0.38, '$\\mathbb{Z}_{9}$', ha='right', va='center', fontsize=13, color=C.text)
ax.text(0.42, 5.75, 'kernel $K$', ha='center', va='center', fontsize=10.5, color=C.series[1])
ax.text(4.9, 5.75, 'each column is a coset $a + K$; all of it goes to $a$ mod 9', ha='center', va='center',
        fontsize=10.5, color=C.muted)
ax.set_xlim(-1.3, 9.0)
ax.set_ylim(-0.05, 6.0)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'z36-fibers.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'z36-fibers.svg')
