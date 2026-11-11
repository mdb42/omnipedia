"""Figure for /wiki/congruence-modulo-a-polynomial: the 64 polynomials of degree less than 6
over Z_2 sorted into the 8 congruence classes modulo p(x) = x^3 + x^2 + 1.

Column r(x) (a remainder of degree < 3), row k(x) (a multiplier of degree < 3): the cell holds
r(x) + k(x) p(x), drawn as its six coefficients from x^5 (left) to the constant (right), a
filled square for 1. Every polynomial of degree < 6 appears exactly once (checked in
tools/experiments/abstract-algebra/congruence-modulo-a-polynomial.py).

    python tools/figures/congruence-modulo-a-polynomial.py [png_dir]
"""
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

from wikifig import plt, C, new, save  # noqa: E402
from polyarith import P, Zmod, add, mul  # noqa: E402

SLUG = 'congruence-modulo-a-polynomial'
K2 = Zmod(2)
p = P(K2, [1, 0, 1, 1])
SUP = {2: '²', 3: '³', 4: '⁴', 5: '⁵'}


def label(f):
    if not f:
        return '0'
    parts = []
    for e in range(len(f) - 1, -1, -1):
        if f[e]:
            parts.append('1' if e == 0 else ('x' if e == 1 else 'x' + SUP[e]))
    return '+'.join(parts)


# order remainders and multipliers by degree, then lexicographically
small = sorted((P(K2, list(c)) for c in product(range(2), repeat=3)), key=lambda f: (len(f), f[::-1]))

fig, ax = new(7.4, 6.6)
ax.set_aspect('equal')
ax.axis('off')
CW, CH = 1.0, 0.62
seen = set()
for j, r in enumerate(small):
    ax.text(j * CW + 0.5, 0.55, label(r), ha='center', va='bottom', fontsize=8.5, color=C.series[0],
            rotation=0)
    for i, k in enumerate(small):
        poly = add(K2, r, mul(K2, k, p))
        seen.add(poly)
        coeffs = [poly[e] if e < len(poly) else 0 for e in range(5, -1, -1)]
        y0 = -(i + 1) * CH
        ax.add_patch(plt.Rectangle((j * CW + 0.03, y0 + 0.04), CW - 0.06, CH - 0.08, facecolor='none',
                                   edgecolor=C.grid, lw=0.6))
        for t, c in enumerate(coeffs):
            x = j * CW + 0.11 + t * 0.135
            ax.add_patch(plt.Rectangle((x, y0 + 0.2), 0.105, 0.22,
                                       facecolor=C.series[0] if c else 'none',
                                       edgecolor=C.muted, lw=0.4, alpha=0.9 if c else 1))
for i, k in enumerate(small):
    ax.text(-0.12, -(i + 1) * CH + CH / 2, label(k) + ' ·p', ha='right', va='center', fontsize=8.5,
            color=C.series[1])
ax.text(-0.12, 0.62, 'k(x)  \\  r(x)', ha='right', va='bottom', fontsize=8.5, color=C.text)
assert len(seen) == 64
ax.set_xlim(-1.9, 8 * CW + 0.05)
ax.set_ylim(-8 * CH - 0.75, 0.85)
ax.text(4 * CW, -8 * CH - 0.2, 'Cell in column r, row k: the polynomial r(x) + k(x)p(x), p(x) = x³ + x² + 1, as its coefficients of',
        ha='center', va='top', fontsize=8.5, color=C.text)
ax.text(4 * CW, -8 * CH - 0.48, 'x⁵, x⁴, x³, x², x, 1 from left to right (filled = 1). Each column is one congruence class.',
        ha='center', va='top', fontsize=8.5, color=C.text)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'classes-mod-p.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'classes-mod-p.svg')
