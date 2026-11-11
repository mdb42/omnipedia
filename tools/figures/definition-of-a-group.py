"""Figure for /wiki/definition-of-a-group: Cayley tables of U(9) (units of Z_9 under
multiplication) and Z_6 (under addition). U(9) is listed twice: in increasing order, and in
the order of the powers of 2 (2^0, ..., 2^5 = 1, 2, 4, 8, 7, 5), as computed in
tools/experiments/abstract-algebra/definition-of-a-group.py. Each colour is one element, so
every row and column shows every colour once, and in the second listing the colour pattern is
that of Z_6.

    python tools/figures/definition-of-a-group.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'definition-of-a-group'
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None

panels = [
    ('U(9), increasing order', [1, 2, 4, 5, 7, 8], lambda a, b: a * b % 9, [1, 2, 4, 8, 7, 5]),
    ('U(9), powers of 2', [1, 2, 4, 8, 7, 5], lambda a, b: a * b % 9, [1, 2, 4, 8, 7, 5]),
    ('Z$_6$ under addition', [0, 1, 2, 3, 4, 5], lambda a, b: (a + b) % 6, [0, 1, 2, 3, 4, 5]),
]
fig, axes = new(7.6, 2.9, ncols=3)
for ax, (title, elts, op, colour_order) in zip(axes, panels):
    n = len(elts)
    col = {e: C.series[k] for k, e in enumerate(colour_order)}
    for i, a in enumerate(elts):
        for j, b in enumerate(elts):
            v = op(a, b)
            ax.add_patch(plt.Rectangle((j, n - 1 - i), 1, 1, facecolor=col[v], alpha=0.85, edgecolor=C.bg, lw=1))
            ax.text(j + 0.5, n - 0.5 - i, str(v), ha='center', va='center', fontsize=10, color='#ffffff')
        ax.text(i + 0.5, n + 0.4, str(a), ha='center', va='center', fontsize=10, color=C.text)
        ax.text(-0.45, n - 0.5 - i, str(a), ha='center', va='center', fontsize=10, color=C.text)
    ax.set_xlim(-0.9, n + 0.1)
    ax.set_ylim(-0.1, n + 0.9)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, fontsize=10)
fig.tight_layout()
if png:
    fig.savefig(png / 'cayley-tables.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'cayley-tables.svg')
