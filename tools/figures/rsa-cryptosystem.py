"""Figure for /wiki/rsa-cryptosystem: encryption as a permutation of Z_3053.

The article's key: p = 43, q = 71, n = 3053, e = 13 (values printed by
tools/experiments/abstract-algebra/rsa-cryptosystem.py). Each message M in 0..n-1 is
plotted against its ciphertext M^e mod n.

    python tools/figures/rsa-cryptosystem.py [png_dir]
"""
import sys
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'rsa-cryptosystem'
p, q, e = 43, 71, 13
n = p * q

M = list(range(n))
Cs = [pow(m, e, n) for m in M]
shared = [m for m in M if gcd(m, n) > 1]

fig, ax = new(7.0, 6.2)
ax.scatter(M, Cs, s=1.2, color=C.series[0], linewidths=0, label='a message M and its ciphertext')
ax.scatter(shared, [Cs[m] for m in shared], s=9, marker='s', color=C.series[1], linewidths=0,
           label='M a multiple of 43 or 71 (113 messages)')
ax.scatter([2026], [Cs[2026]], s=70, facecolors='none', edgecolors=C.text, linewidths=1.4)
ax.annotate('M = 2026, C = 1280', (2026, Cs[2026]), xytext=(2150, 1750), color=C.text, fontsize=10,
            arrowprops=dict(arrowstyle='-', color=C.text, lw=0.8))
ax.set_xlim(-30, n + 30)
ax.set_ylim(-30, n + 30)
ax.set_aspect('equal')
ax.set_xlabel('message M')
ax.set_ylabel('ciphertext C = M^13 mod 3053')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=1, frameon=False, fontsize=10,
          markerscale=4)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'encryption-permutation.png', dpi=110, facecolor=C.bg,
                bbox_inches='tight')
save(fig, SLUG, 'encryption-permutation.svg')
