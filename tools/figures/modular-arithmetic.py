"""Figure for /wiki/modular-arithmetic: the addition and multiplication tables of Z_13.

Entries match tools/experiments/abstract-algebra/modular-arithmetic.py (for example the
rows of 5). Cells equal to 0 and to 1 are marked.

    python tools/figures/modular-arithmetic.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'modular-arithmetic'
N = 13


def table(ax, op, sym, title):
    ax.set_aspect('equal')
    ax.axis('off')
    for i in range(N):
        for j in range(N):
            v = op(i, j) % N
            x, y = j + 1, N - i - 1
            fc, ec, tc, fw = 'none', C.grid, C.text, 'normal'
            if v == 0:
                fc, tc = C.series[1], C.text
            elif v == 1:
                fc, tc, fw = C.series[0], C.text, 'bold'
            ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=fc, alpha=0.38 if fc != 'none' else 1,
                                       edgecolor=ec, lw=0.6))
            ax.text(x + 0.5, y + 0.5, str(v), ha='center', va='center', fontsize=7.5, color=tc, fontweight=fw)
        ax.text(0.5, N - i - 0.5, str(i), ha='center', va='center', fontsize=7.5, color=C.muted)
        ax.text(i + 1.5, N + 0.5, str(i), ha='center', va='center', fontsize=7.5, color=C.muted)
    ax.text(0.5, N + 0.5, sym, ha='center', va='center', fontsize=10, color=C.text)
    ax.set_title(title, fontsize=12)
    ax.set_xlim(-0.1, N + 1.1)
    ax.set_ylim(-0.1, N + 1.1)


fig, axes = new(7.4, 4.2, ncols=2)
table(axes[0], lambda a, b: a + b, '+', 'Addition in Z₁₃')
table(axes[1], lambda a, b: a * b, '\u00d7', 'Multiplication in Z₁₃')
fig.text(0.5, 0.0, 'Shaded orange: entries equal to 0.   Shaded blue, bold: entries equal to 1.',
         ha='center', va='bottom', fontsize=10, color=C.text)
fig.tight_layout(rect=(0, 0.04, 1, 1))
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'z13-tables.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'z13-tables.svg')
