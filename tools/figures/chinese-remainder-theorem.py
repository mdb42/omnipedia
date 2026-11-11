"""Figure for /wiki/chinese-remainder-theorem: counting 0, 1, 2, ... in two grids.

Left: a in Z_45 placed at row a mod 5, column a mod 9. Every one of the 45 cells is filled.
Right: a in Z_54 placed at row a mod 6, column a mod 9. The count returns to (0, 0) at 18,
so only 18 of the 54 cells are reached. Values from
tools/experiments/abstract-algebra/chinese-remainder-theorem.py.

    python tools/figures/chinese-remainder-theorem.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'chinese-remainder-theorem'
fig, axes = new(8.6, 3.9, ncols=2, gridspec_kw={'width_ratios': [1, 1], 'wspace': 0.12})


def panel(ax, m, n, title):
    ax.set_aspect('equal')
    ax.axis('off')
    first = {}
    for a in range(m * n):
        cell = (a % m, a % n)
        first.setdefault(cell, a)
    for r in range(m):
        for c in range(n):
            x, y = c, m - 1 - r
            hit = (r, c) in first
            ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=C.series[0] if hit else 'none',
                                       alpha=0.35 if hit else 1, edgecolor=C.muted, lw=0.7))
            if hit:
                a = first[(r, c)]
                ax.text(x + 0.5, y + 0.5, str(a), ha='center', va='center', fontsize=8.5, color=C.text,
                        fontweight='bold' if a < 10 else 'normal')
    for r in range(m):
        ax.text(-0.35, m - 1 - r + 0.5, str(r), ha='center', va='center', fontsize=8, color=C.muted)
    for c in range(n):
        ax.text(c + 0.5, m + 0.35, str(c), ha='center', va='center', fontsize=8, color=C.muted)
    ax.text(n / 2, m + 1.15, title, ha='center', va='center', fontsize=10, color=C.text)
    ax.set_xlim(-0.9, n + 0.2)
    ax.set_ylim(-0.3, m + 1.6)


panel(axes[0], 5, 9, 'Z₄₅: rows a mod 5, columns a mod 9')
panel(axes[1], 6, 9, 'Z₅₄: rows a mod 6, columns a mod 9')
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'crt-grids.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'crt-grids.svg')
