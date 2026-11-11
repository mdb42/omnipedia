"""Figure for /wiki/congruence-modulo-n: the integers wound around a circle of 7 positions.

The integers -7 to 27 on a spiral that makes one turn per 7 integers. Each ray is one
congruence class modulo 7; numbers on a ray differ by multiples of 7 (classes as listed by
tools/experiments/abstract-algebra/congruence-modulo-n.py).

    python tools/figures/congruence-modulo-n.py [png_dir]
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'congruence-modulo-n'
N = 7
LO, HI = -7, 27


def pos(t):
    """Angle: class t mod 7 at a fixed direction (0 at the top, clockwise); radius grows with t."""
    ang = math.pi / 2 - 2 * math.pi * t / N
    r = 2.4 + 0.42 * (t - LO)
    return r * math.cos(ang), r * math.sin(ang)


fig, ax = new(7.0, 7.0)
ax.set_aspect('equal')
ax.axis('off')
ts = np.linspace(LO, HI, 800)
xy = np.array([pos(t) for t in ts])
ax.plot(xy[:, 0], xy[:, 1], color=C.grid, lw=1.2)
for r in range(N):
    col = C.series[r]
    ends = [pos(t) for t in (LO + ((r - LO) % N), HI - ((HI - r) % N))]
    ax.plot([0, ends[1][0] * 1.09], [0, ends[1][1] * 1.09], color=col, lw=1, alpha=0.45)
    ex, ey = ends[1][0] * 1.17, ends[1][1] * 1.17
    ax.text(ex, ey, f'[{r}]', ha='center', va='center', fontsize=13, color=col, fontweight='bold')
for t in range(LO, HI + 1):
    x, y = pos(t)
    col = C.series[t % N]
    ax.plot(x, y, 'o', ms=17, color=col, alpha=0.25, mec=col, mew=1.2)
    ax.text(x, y, str(t), ha='center', va='center', fontsize=9.5, color=C.text)
lim = 1.22 * (2.4 + 0.42 * (HI - LO))
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'spiral-mod-7.png', dpi=90, facecolor=C.bg)
save(fig, SLUG, 'spiral-mod-7.svg')
