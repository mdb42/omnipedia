"""Figures for /wiki/fermats-little-theorem: tables of powers modulo 13 and modulo 21.

Row a, column k holds a^k reduced mod n; entries equal to 1 are shaded. The values are
those printed by tools/experiments/abstract-algebra/fermats-little-theorem.py.

    python tools/figures/fermats-little-theorem.py [png_dir]
"""
import sys
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'fermats-little-theorem'
K = 12  # exponents 1..12


def order(a, n):
    k, x = 1, a % n
    while x != 1:
        x = x * a % n
        k += 1
    return k


def table(n, name, height, notes):
    rows = list(range(1, n))
    R = len(rows)
    fig, ax = new(7.0, height)
    ax.set_aspect('equal')
    ax.axis('off')
    for i, a in enumerate(rows):
        unit = gcd(a, n) == 1
        y = R - i - 1
        for k in range(1, K + 1):
            v = pow(a, k, n)
            x = k + 1.6
            fc = C.series[0] if v == 1 else ('none')
            ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=fc, alpha=0.4 if v == 1 else 1,
                                       edgecolor=C.grid, lw=0.5))
            ax.text(x + 0.5, y + 0.5, str(v), ha='center', va='center', fontsize=7.5,
                    color=C.text, fontweight='bold' if v == 1 else 'normal')
        col = C.text if unit else C.series[1]
        ax.text(1.4, y + 0.5, str(a), ha='right', va='center', fontsize=8, color=col, fontweight='bold')
        lab = f'order {order(a, n)}' if unit else 'never 1'
        ax.text(K + 2.8, y + 0.5, lab, ha='left', va='center', fontsize=8,
                color=C.muted if unit else C.series[1])
    for k in range(1, K + 1):
        ax.text(k + 2.1, R + 0.5, str(k), ha='center', va='center', fontsize=8, color=C.muted)
    ax.text(1.4, R + 0.5, f'a \\ k', ha='right', va='center', fontsize=8, color=C.muted)
    for j, line in enumerate(notes):
        ax.text(0.2, -0.9 - j, line, ha='left', va='center', fontsize=10, color=C.text)
    ax.set_xlim(-0.2, K + 6.2)
    ax.set_ylim(-0.6 - len(notes), R + 1.1)
    if len(sys.argv) > 1:
        fig.savefig(Path(sys.argv[1]) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


table(13, 'powers-mod-13.svg', 6.6,
      ['Row a, column k: a^k mod 13. Shaded blue, bold: entries equal to 1.',
       'Column 12 is all 1s (Fermat), and each order divides 12.'])
table(21, 'powers-mod-21.svg', 9.6,
      ['Row a, column k: a^k mod 21. Shaded blue, bold: entries equal to 1.',
       'The 12 units reach 1 by k = 6; the 8 zero divisors',
       '(orange labels, marked never 1) never do.'])
