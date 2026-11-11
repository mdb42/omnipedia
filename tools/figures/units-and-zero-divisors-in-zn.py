"""Figure for /wiki/units-and-zero-divisors-in-zn: the multiplication table of Z_21.

Units (gcd(a, 21) = 1) and zero divisors as listed by
tools/experiments/abstract-algebra/units-and-zero-divisors-in-zn.py. Entries equal to 0
and to 1 are marked; row labels are coloured and marked by type.

    python tools/figures/units-and-zero-divisors-in-zn.py [png_dir]
"""
import sys
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'units-and-zero-divisors-in-zn'
N = 21

fig, ax = new(7.0, 7.6)
ax.set_aspect('equal')
ax.axis('off')
for i in range(N):
    unit = gcd(i, N) == 1
    if unit:
        lab_col, mark = C.series[0], 'u'
    elif i:
        lab_col, mark = C.series[1], 'z'
    else:
        lab_col, mark = C.muted, ''
    for j in range(N):
        v = i * j % N
        x, y = j + 1.6, N - i - 1
        if v == 0:
            fc = C.series[1]
        elif v == 1:
            fc = C.series[0]
        else:
            fc = 'none'
        ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=fc, alpha=0.38 if fc != 'none' else 1,
                                   edgecolor=C.grid, lw=0.5))
        ax.text(x + 0.5, y + 0.5, str(v), ha='center', va='center', fontsize=6.5,
                color=C.text, fontweight='bold' if v == 1 else 'normal')
    ax.text(1.0, N - i - 0.5, str(i), ha='center', va='center', fontsize=7.5, color=lab_col,
            fontweight='bold')
    ax.text(0.2, N - i - 0.5, mark, ha='center', va='center', fontsize=7.5, color=lab_col)
    ax.text(i + 2.1, N + 0.5, str(i), ha='center', va='center', fontsize=7.5, color=C.muted)
ax.text(1.0, N + 0.5, '×', ha='center', va='center', fontsize=10, color=C.text)
ax.text(0, -0.9, 'Row labels: u = unit (12 of them, gcd(a, 21) = 1), z = zero divisor (8 of them).',
        ha='left', va='center', fontsize=10, color=C.text)
ax.text(0, -1.9, 'Shaded blue, bold: entries equal to 1.   Shaded orange: entries equal to 0.',
        ha='left', va='center', fontsize=10, color=C.text)
ax.set_xlim(-0.3, N + 1.8)
ax.set_ylim(-2.4, N + 1.1)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'z21-table.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'z21-table.svg')
