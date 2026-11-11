"""Figures for /wiki/symmetric-groups.

1. cycle-diagram.svg: the running example sigma in S_8 (two-line bottom row 5 8 6 4 2 7 3 1)
   drawn as arrows i -> sigma(i); its cycles (1 5 2 8), (3 6 7) and the fixed point 4.
2. transposition-cycles.svg: multiplying sigma on the left by a transposition. (1 2) sigma
   = (1 5)(2 8)(3 6 7) splits a cycle; (1 3) sigma = (1 5 2 8 3 6 7) merges two cycles.
   Values from tools/experiments/abstract-algebra/symmetric-groups.py.

    python tools/figures/symmetric-groups.py [png_dir]
"""
import sys
from math import cos, sin, pi
from pathlib import Path

from matplotlib.patches import FancyArrowPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'symmetric-groups'
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def mul(s, t):
    return {x: s[t[x]] for x in t}


def from_cycles(n, *cycs):
    p = {i: i for i in range(1, n + 1)}
    for c in cycs:
        for a, b in zip(c, c[1:] + c[:1]):
            p[a] = b
    return p


def cycles(s):
    seen, out = set(), []
    for i in sorted(s):
        if i in seen:
            continue
        c, j = [], i
        while j not in seen:
            seen.add(j)
            c.append(j)
            j = s[j]
        out.append(c)
    return out


sigma = {1: 5, 2: 8, 3: 6, 4: 4, 5: 2, 6: 7, 7: 3, 8: 1}


def draw(ax, s, title, highlight=(), width=None):
    cs = cycles(s)
    # lay the cycles out left to right; longer cycles get bigger circles
    x0 = 0.0
    pos = {}
    for k, c in enumerate(cs):
        L = len(c)
        rad = 0.0 if L == 1 else 0.45 + 0.12 * L
        cx = x0 + rad
        for i, v in enumerate(c):
            ang = pi / 2 - 2 * pi * i / L
            pos[v] = (cx + rad * cos(ang), rad * sin(ang))
        x0 = cx + rad + 0.9
    col_of = {}
    for k, c in enumerate(cs):
        for v in c:
            col_of[v] = C.series[k % len(C.series)] if len(c) > 1 else C.muted
    for v, (x, y) in pos.items():
        w = s[v]
        col = col_of[v]
        if w == v:
            ax.add_patch(FancyArrowPatch((x - 0.12, y + 0.14), (x + 0.12, y + 0.14), connectionstyle='arc3,rad=-1.8',
                                         arrowstyle='-|>', mutation_scale=10, color=col, lw=1.2))
        else:
            ax.add_patch(FancyArrowPatch(pos[v], pos[w], connectionstyle='arc3,rad=-0.25', arrowstyle='-|>',
                                         mutation_scale=12, color=col, lw=1.5, shrinkA=11, shrinkB=11))
    for v, (x, y) in pos.items():
        ring = C.series[3] if v in highlight else C.text
        ax.add_patch(plt.Circle((x, y), 0.17, facecolor=C.surface2, edgecolor=ring, lw=1.6 if v in highlight else 1, zorder=3))
        ax.text(x, y, str(v), ha='center', va='center', fontsize=11, color=C.text, zorder=4)
    xs = [p[0] for p in pos.values()]
    lo = min(xs) - 0.5
    ax.set_xlim(lo, lo + width if width else max(xs) + 0.5)
    ax.set_ylim(-1.5, 1.65)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, fontsize=10)


fig, ax = new(6.2, 2.4)
draw(ax, sigma, 'σ = (1 5 2 8)(3 6 7): an arrow from i to σ(i); 4 is fixed')
if png:
    fig.savefig(png / 'cycle-diagram.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'cycle-diagram.svg')

t12 = from_cycles(8, [1, 2])
t13 = from_cycles(8, [1, 3])
fig, axes = new(6.4, 7.0, nrows=3)
W = 8.8
draw(axes[0], sigma, 'σ = (1 5 2 8)(3 6 7): 3 cycles, counting the fixed point 4', highlight=(1, 2, 3), width=W)
draw(axes[1], mul(t12, sigma), '(1 2)σ = (1 5)(2 8)(3 6 7): 1 and 2 shared a cycle, which splits: 4 cycles',
     highlight=(1, 2), width=W)
draw(axes[2], mul(t13, sigma), '(1 3)σ = (1 5 2 8 3 6 7): 1 and 3 were in different cycles, which merge: 2 cycles',
     highlight=(1, 3), width=W)
fig.tight_layout()
if png:
    fig.savefig(png / 'transposition-cycles.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'transposition-cycles.svg')
