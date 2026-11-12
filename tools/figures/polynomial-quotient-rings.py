"""Figure for /wiki/polynomial-quotient-rings: where the products equal 0 and 1 in the
multiplication tables of the two sixteen-element rings Z_2[x]/(x^4 + x^3 + 1) and Z_2[x]/(x^4 + 1).

Entries are computed with polyarith (the same values as
tools/experiments/abstract-algebra/polynomial-quotient-rings.py). Each class is labeled by the
four coefficients of its representative of degree less than 4, from x^3 down to the constant
term. Only cells equal to 0 and to 1 are marked; the other products are left blank.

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
# classes in the order of the binary number b3 b2 b1 b0
ELS = [P(K2, [c[3], c[2], c[1], c[0]]) for c in product(range(2), repeat=4)]
N = len(ELS)


def label(f):
    coeffs = list(f) + [0] * (4 - len(f))
    return ''.join(str(coeffs[e]) for e in range(3, -1, -1))


def table(ax, p, title):
    ax.set_aspect('equal')
    ax.axis('off')
    for i, a in enumerate(ELS):
        for j, b in enumerate(ELS):
            v = divmod_poly(K2, mul(K2, a, b), p)[1]
            x, y = j + 1.6, N - i - 1
            fc = 'none'
            if v == ():
                fc = C.series[1]
            elif v == (1,):
                fc = C.series[0]
            ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=fc, alpha=0.75 if fc != 'none' else 1,
                                       edgecolor=C.grid, lw=0.5))
        ax.text(1.45, N - i - 0.5, label(a), ha='right', va='center', fontsize=6.5, color=C.muted,
                family='monospace')
        ax.text(i + 2.1, N + 0.25, label(a), ha='center', va='bottom', fontsize=6.5, color=C.muted,
                family='monospace', rotation=90)
    ax.text((N + 3.2) / 2, N + 2.9, title, ha="center", va="bottom", fontsize=11, color=C.text)
    ax.set_xlim(-1.4, N + 1.7)
    ax.set_ylim(-0.1, N + 4.2)


fig, axes = new(7.6, 4.9, ncols=2)
table(axes[0], P(K2, [1, 0, 0, 1, 1]), 'Z₂[x]/(x⁴ + x³ + 1)')
table(axes[1], P(K2, [1, 0, 0, 0, 1]), 'Z₂[x]/(x⁴ + 1)')
fig.text(0.5, 0.0, 'Orange: products equal to 0.   Blue: products equal to 1.   '
         'Labels: coefficients of x³, x², x, 1.',
         ha='center', va='bottom', fontsize=9.5, color=C.text)
fig.tight_layout(rect=(0, 0.04, 1, 1))
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'sixteen-element-tables.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'sixteen-element-tables.svg')
