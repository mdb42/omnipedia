"""Figure for /wiki/basic-properties-of-groups: powers of an element a of order 18.

The 18 distinct powers a^0, ..., a^17 sit around a circle (a^j at position j). Stepping by k,
from a^0 to a^k to a^(2k) and so on, returns to a^0 after 18 / gcd(18, k) steps, which is the
order of a^k. Panels: k = 4 (order 9), k = 15 (order 6), k = 6 (order 3). Orders checked by
tools/experiments/abstract-algebra/basic-properties-of-groups.py.

    python tools/figures/basic-properties-of-groups.py [png_dir]
"""
import sys
from math import cos, sin, pi, gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'basic-properties-of-groups'
N = 18
panels = [(4, C.series[0]), (15, C.series[1]), (6, C.series[2])]

fig, axes = new(9.0, 3.5, ncols=3)
for ax, (k, col) in zip(axes, panels):
    ax.set_aspect('equal')
    ax.axis('off')
    pts = [(sin(2 * pi * j / N), cos(2 * pi * j / N)) for j in range(N)]
    visited = []
    j = 0
    while True:
        visited.append(j)
        j = (j + k) % N
        if j == 0:
            break
    for a, b in zip(visited, visited[1:] + visited[:1]):
        (x0, y0), (x1, y1) = pts[a], pts[b]
        ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle='-|>', color=col, lw=1.4, shrinkA=6, shrinkB=6, mutation_scale=10))
    for j, (x, y) in enumerate(pts):
        on = j in visited
        ax.plot([x], [y], 'o', ms=8 if on else 5, color=col if on else C.muted, zorder=3)
        ax.text(1.2 * x, 1.2 * y, str(j), ha='center', va='center', fontsize=10,
                color=C.text if on else C.muted)
    order = N // gcd(N, k)
    ax.set_title(f'powers of $a^{{{k}}}$\norder 18 / gcd(18, {k}) = {order}', fontsize=11, color=C.text)
    ax.set_xlim(-1.4, 1.4)
    ax.set_ylim(-1.4, 1.4)

if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'powers-of-an-element.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'powers-of-an-element.svg')
