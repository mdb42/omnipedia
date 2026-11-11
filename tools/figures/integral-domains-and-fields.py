"""Figure for /wiki/integral-domains-and-fields: multiplication in Z_3[i] and Z_5[i].

Z_n[i] = {a + bi : a, b in Z_n} with i^2 = -1, as in
tools/experiments/abstract-algebra/integral-domains-and-fields.py. Left: the full
multiplication table of Z_3[i]. Right: the 25 x 25 table of Z_5[i] with only the products
equal to 0 and to 1 marked.

    python tools/figures/integral-domains-and-fields.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'integral-domains-and-fields'


def elements(n):
    return [(a, b) for b in range(n) for a in range(n)]  # 0, 1, ..., n-1, then i, 1+i, ...


def mul(z, w, n):
    return ((z[0] * w[0] - z[1] * w[1]) % n, (z[0] * w[1] + z[1] * w[0]) % n)


def name(z):
    a, b = z
    if b == 0:
        return str(a)
    bi = 'i' if b == 1 else f'{b}i'
    return bi if a == 0 else f'{a}+{bi}'


fig, axes = new(7.6, 4.4, ncols=2, gridspec_kw={'width_ratios': [1.15, 1]})
# Z_3[i], full table
ax = axes[0]
ax.set_aspect('equal')
ax.axis('off')
E = elements(3)
N = len(E)
for r, z in enumerate(E):
    for c, w in enumerate(E):
        v = mul(z, w, 3)
        x, y = c + 1.4, N - r - 1
        fc = C.series[1] if v == (0, 0) else C.series[0] if v == (1, 0) else 'none'
        ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=fc, alpha=0.38 if fc != 'none' else 1,
                                   edgecolor=C.grid, lw=0.6))
        ax.text(x + 0.5, y + 0.5, name(v), ha='center', va='center', fontsize=6.3, color=C.text,
                fontweight='bold' if v == (1, 0) else 'normal')
    ax.text(0.85, N - r - 0.5, name(z), ha='center', va='center', fontsize=6.8, color=C.muted)
    ax.text(r + 1.9, N + 0.5, name(z), ha='center', va='center', fontsize=6.3, color=C.muted, rotation=90)
ax.set_title('Z₃[i]: a field', fontsize=11.5)
ax.set_xlim(-0.1, N + 1.5)
ax.set_ylim(-0.1, N + 1.4)
# Z_5[i], only 0 and 1 marked
ax = axes[1]
ax.set_aspect('equal')
ax.axis('off')
E = elements(5)
N = len(E)
for r, z in enumerate(E):
    for c, w in enumerate(E):
        v = mul(z, w, 5)
        fc = C.series[1] if v == (0, 0) else C.series[0] if v == (1, 0) else 'none'
        ax.add_patch(plt.Rectangle((c, N - r - 1), 1, 1, facecolor=fc, alpha=0.75 if fc != 'none' else 1,
                                   edgecolor=C.grid, lw=0.3))
for lab, idx in (('0', 0), ('i', 5), ('2+i', 7), ('4i', 20)):
    ax.text(-0.5, N - idx - 0.5, lab, ha='right', va='center', fontsize=7.5, color=C.muted)
ax.set_title('Z₅[i]: zero divisors', fontsize=11.5)
ax.set_xlim(-3.2, N + 0.2)
ax.set_ylim(-0.2, N + 0.6)
fig.text(0.5, 0.0, 'Orange: products equal to 0.   Blue: products equal to 1.   '
         'Both tables list 0, 1, ..., then i, 1+i, ..., in the same order.',
         ha='center', va='bottom', fontsize=8.8, color=C.text)
fig.tight_layout(rect=(0, 0.05, 1, 1))
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'z3i-z5i.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'z3i-z5i.svg')
