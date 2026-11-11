"""Figure for /wiki/polynomial-quotient-rings: the multiplication tables of the two
eight-element rings Z_2[x]/(x^3 + x^2 + 1) and Z_2[x]/(x^3 + x).

Entries are least-degree representatives, computed with polyarith (the same values as
tools/experiments/abstract-algebra/polynomial-quotient-rings.py). Cells equal to 0 and to 1
are marked.

    python tools/figures/polynomial-quotient-rings.py [png_dir]
"""
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

from wikifig import plt, C, new, save  # noqa: E402
from polyarith import P, Zmod, mul, divmod_poly  # noqa: E402

SLUG = 'polynomial-quotient-rings'
K2 = Zmod(2)
SUP = {2: '²'}
ELS = sorted((P(K2, list(c)) for c in product(range(2), repeat=3)), key=lambda f: (len(f), f[::-1]))
N = len(ELS)


def label(f):
    if not f:
        return '0'
    parts = []
    for e in range(len(f) - 1, -1, -1):
        if f[e]:
            parts.append('1' if e == 0 else ('x' if e == 1 else 'x²'))
    return '+'.join(parts)


def table(ax, p, title):
    ax.set_aspect('equal')
    ax.axis('off')
    W = 1.35
    for i, a in enumerate(ELS):
        for j, b in enumerate(ELS):
            v = divmod_poly(K2, mul(K2, a, b), p)[1]
            x, y = (j + 1) * W, N - i - 1
            fc, fw = 'none', 'normal'
            if v == ():
                fc = C.series[1]
            elif v == (1,):
                fc, fw = C.series[0], 'bold'
            ax.add_patch(plt.Rectangle((x, y), W, 1, facecolor=fc, alpha=0.38 if fc != 'none' else 1,
                                       edgecolor=C.grid, lw=0.6))
            ax.text(x + W / 2, y + 0.5, label(v), ha='center', va='center', fontsize=7.5, color=C.text,
                    fontweight=fw)
        ax.text(W / 2, N - i - 0.5, label(a), ha='center', va='center', fontsize=7.5, color=C.muted)
        ax.text((i + 1.5) * W, N + 0.5, label(a), ha='center', va='center', fontsize=7.5, color=C.muted)
    ax.text(W / 2, N + 0.5, '×', ha='center', va='center', fontsize=10, color=C.text)
    ax.set_title(title, fontsize=11)
    ax.set_xlim(-0.1, (N + 1) * W + 0.1)
    ax.set_ylim(-0.1, N + 1.1)


fig, axes = new(7.6, 4.3, ncols=2)
table(axes[0], P(K2, [1, 0, 1, 1]), 'Z₂[x]/(x³ + x² + 1)')
table(axes[1], P(K2, [0, 1, 0, 1]), 'Z₂[x]/(x³ + x)')
fig.text(0.5, 0.0, 'Shaded orange: products equal to 0.   Shaded blue, bold: products equal to 1.',
         ha='center', va='bottom', fontsize=10, color=C.text)
fig.tight_layout(rect=(0, 0.04, 1, 1))
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'eight-element-tables.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'eight-element-tables.svg')
