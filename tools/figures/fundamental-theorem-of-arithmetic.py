"""Figure for /library/fundamental-theorem-of-arithmetic: the sieve of Eratosthenes up to 120.

The primes and the counts match tools/experiments/abstract-algebra/fundamental-theorem-of-arithmetic.py
(30 primes up to 120; only 2, 3, 5 and 7 are needed to cross out every composite).

    python tools/figures/fundamental-theorem-of-arithmetic.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'fundamental-theorem-of-arithmetic'
N, COLS = 120, 10

spf = [0] * (N + 1)                     # the prime that crosses n out (its smallest prime factor)
for p in range(2, N + 1):
    if spf[p] == 0:
        for m in range(p * p, N + 1, p):
            if spf[m] == 0:
                spf[m] = p
COLOR = {2: C.series[0], 3: C.series[1], 5: C.series[2], 7: C.series[4]}

fig, ax = new(7.0, 8.2)
ax.set_aspect('equal')
ax.axis('off')
rows = N // COLS
for n in range(1, N + 1):
    i, j = (n - 1) // COLS, (n - 1) % COLS
    x, y = j, rows - 1 - i
    if n == 1:
        ax.add_patch(plt.Rectangle((x, y), 1, 1, fill=False, edgecolor=C.grid, lw=1))
        ax.text(x + 0.5, y + 0.5, '1', ha='center', va='center', fontsize=12, color=C.muted)
    elif spf[n] == 0:                    # prime: never crossed out
        ax.add_patch(plt.Rectangle((x + 0.04, y + 0.04), 0.92, 0.92, facecolor=C.surface2,
                                   edgecolor=C.text, lw=2))
        ax.text(x + 0.5, y + 0.5, str(n), ha='center', va='center', fontsize=13,
                color=C.text, fontweight='bold')
    else:
        p = spf[n]
        ax.add_patch(plt.Rectangle((x, y), 1, 1, facecolor=COLOR[p], alpha=0.28,
                                   edgecolor=C.grid, lw=1))
        ax.text(x + 0.5, y + 0.45, str(n), ha='center', va='center', fontsize=11, color=C.muted)
        ax.text(x + 0.93, y + 0.9, f'\u00f7{p}', ha='right', va='top', fontsize=8, color=C.text)
# key
ky = -0.75
ax.text(0, ky, 'Crossed out first by', ha='left', va='center', fontsize=11, color=C.text)
for k, p in enumerate((2, 3, 5, 7)):
    x0 = 3.6 + k * 1.35
    ax.add_patch(plt.Rectangle((x0, ky - 0.3), 0.6, 0.6, facecolor=COLOR[p], alpha=0.28, edgecolor=C.grid))
    ax.text(x0 + 0.75, ky, f'\u00f7{p}', ha='left', va='center', fontsize=11, color=C.text)
ax.set_xlim(-0.1, COLS + 0.1)
ax.set_ylim(-1.2, rows + 0.1)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'sieve.png', dpi=90, facecolor=C.bg)
save(fig, SLUG, 'sieve.svg')
