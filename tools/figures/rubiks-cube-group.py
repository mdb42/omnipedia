"""Figure for /wiki/rubiks-cube-group: the cube unfolded into a net, with the facets moved by
a quarter turn U (left) and by R U R' U' (right), coloured by the cycle each facet belongs to.

The facet model is the one in tools/experiments/abstract-algebra/rubiks-cube-group.py
(x right = R, y up = U, z toward the viewer = F; a clockwise quarter turn of the face with
outward normal a is the rotation v -> -(a x v) + a (a . v) of its layer; MN = M, then N).

    python tools/figures/rubiks-cube-group.py [png_dir]
"""
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'rubiks-cube-group'
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None

FACE = {'R': (1, 0, 0), 'L': (-1, 0, 0), 'U': (0, 1, 0), 'D': (0, -1, 0), 'F': (0, 0, 1), 'B': (0, 0, -1)}
NAME = {v: k for k, v in FACE.items()}


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def rot(a, v):
    c, d = cross(a, v), dot(a, v)
    return tuple(-c[i] + a[i] * d for i in range(3))


FACETS = [(p, n) for p in product((-1, 0, 1), repeat=3) if sum(1 for c in p if c) >= 2
          for n in FACE.values() if dot(p, n) == 1]
INDEX = {f: i for i, f in enumerate(FACETS)}
N = len(FACETS)


def turn(face):
    a = FACE[face]
    return tuple(INDEX[(rot(a, p), rot(a, n))] if dot(p, a) == 1 else INDEX[(p, n)] for p, n in FACETS)


def then(m1, m2):
    return tuple(m2[m1[i]] for i in range(N))


def inv(m):
    r = [0] * N
    for i, j in enumerate(m):
        r[j] = i
    return tuple(r)


def parse(s):
    m = tuple(range(N))
    for tok in s.split():
        g = turn(tok[0])
        if tok.endswith("'"):
            g = inv(g)
        elif tok.endswith('2'):
            g = then(g, g)
        m = then(m, g)
    return m


def cycles(m):
    seen, out = set(), []
    for i in range(N):
        if i in seen or m[i] == i:
            continue
        c, j = [], i
        while j not in seen:
            seen.add(j)
            c.append(j)
            j = m[j]
        out.append(c)
    return out


# Net coordinates: F at the centre, U above, D below, L left, R right, B to the right of R.
OFFSET = {'F': (0, 0), 'U': (0, 3), 'D': (0, -3), 'L': (-3, 0), 'R': (3, 0), 'B': (6, 0)}


def net_xy(p, n):
    x, y, z = p
    f = NAME[n]
    u, v = {'F': (x, y), 'U': (x, -z), 'D': (x, z), 'R': (-z, y), 'L': (z, y), 'B': (-x, y)}[f]
    ox, oy = OFFSET[f]
    return ox + u, oy + v


def draw(ax, m, title):
    colour = {}
    for k, c in enumerate(sorted(cycles(m), key=len, reverse=True)):
        for i in c:
            colour[i] = (C.series[k % len(C.series)], len(c))
    for f, (ox, oy) in OFFSET.items():
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                cx, cy = ox + du, oy + dv
                ax.add_patch(plt.Rectangle((cx - 0.46, cy - 0.46), 0.92, 0.92, facecolor=C.surface2,
                                           edgecolor=C.grid, lw=0.8))
        ax.text(ox, oy, f, ha='center', va='center', fontsize=11, color=C.text, weight='bold')
    for i, (p, n) in enumerate(FACETS):
        if i in colour:
            cx, cy = net_xy(p, n)
            col, L = colour[i]
            ax.add_patch(plt.Rectangle((cx - 0.46, cy - 0.46), 0.92, 0.92, facecolor=col, edgecolor=C.bg, lw=0.8))
            ax.text(cx, cy, str(L), ha='center', va='center', fontsize=8, color='#ffffff')
    ax.set_xlim(-4.7, 7.7)
    ax.set_ylim(-4.7, 4.7)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, fontsize=10)


fig, axes = new(7.0, 7.4, nrows=2)
draw(axes[0], parse('U'), 'U: five cycles of length 4 on the 20 facets it moves')
draw(axes[1], parse("R U R' U'"), "R U R' U': two cycles of length 6 (corner facets)\nand two of length 3 (edge facets), 18 facets in all")
fig.tight_layout()
if png:
    fig.savefig(png / 'cube-net-cycles.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'cube-net-cycles.svg')
