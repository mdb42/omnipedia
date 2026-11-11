"""Figures for /wiki/dihedral-groups.

1. reflection-axes.svg: the regular heptagon and octagon with their mirror lines. Vertex k
   sits at angle 2 pi k / n; the reflection r^k s (x -> k - x mod n) has its axis at angle
   pi k / n, as computed in tools/experiments/abstract-algebra/dihedral-groups.py.
2. rs-versus-sr.svg: an asymmetric marker on the octagon moved by rs (s first, then r) and by
   sr (r first, then s), with r the rotation by 45 degrees and s the reflection in the
   horizontal axis.
3. cayley-d8.svg: the Cayley table of D_8 coloured by rotation / reflection, with the
   entries computed from the rule (r^a s^i)(r^b s^j) = r^(a + (-1)^i b) s^(i + j).

    python tools/figures/dihedral-groups.py [png_dir]
"""
import sys
from math import cos, sin, pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'dihedral-groups'
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def polygon(ax, n, rad=1.0, label=True, col=None):
    pts = [(rad * cos(2 * pi * k / n), rad * sin(2 * pi * k / n)) for k in range(n)]
    ax.add_patch(plt.Polygon(pts, closed=True, facecolor=C.surface2, edgecolor=col or C.text, lw=1.6))
    if label:
        for k, (x, y) in enumerate(pts):
            ax.plot([x], [y], 'o', color=C.text, ms=4)
            ax.text(1.17 * x, 1.17 * y, str(k), ha='center', va='center', fontsize=11, color=C.text)
    return pts


def clean(ax, lim=1.45):
    ax.set_aspect('equal')
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.axis('off')


# ---------------------------------------------------------------- 1. mirror lines
fig, axes = new(7.4, 3.9, ncols=2)
for ax, n in zip(axes, (7, 8)):
    clean(ax, 1.5)
    for k in range(n):
        th = pi * k / n
        through_vertex = (n % 2 == 1) or (k % 2 == 0)
        col = C.series[0] if through_vertex else C.series[1]
        ls = '-' if through_vertex else '--'
        if n % 2 == 1:
            col, ls = C.series[0], '-'
        ax.plot([-1.32 * cos(th), 1.32 * cos(th)], [-1.32 * sin(th), 1.32 * sin(th)], color=col, lw=1.3, ls=ls, zorder=3)
    polygon(ax, n)
    if n == 7:
        ax.set_title('Heptagon: 7 mirror lines,\neach through a vertex and a side midpoint', fontsize=10)
    else:
        ax.set_title('Octagon: 4 lines through two vertices (solid),\n4 through two side midpoints (dashed)', fontsize=10)
fig.tight_layout()
if png:
    fig.savefig(png / 'reflection-axes.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'reflection-axes.svg')

# ---------------------------------------------------------------- 2. rs versus sr
MARK = [(0.15, -0.1), (0.75, -0.1), (0.75, 0.05), (0.3, 0.05), (0.3, 0.2), (0.6, 0.2), (0.6, 0.33),
        (0.3, 0.33), (0.3, 0.45), (0.15, 0.45)]
R = ((cos(pi / 4), -sin(pi / 4)), (sin(pi / 4), cos(pi / 4)))
S = ((1, 0), (0, -1))


def mat(M, pts):
    return [(M[0][0] * x + M[0][1] * y, M[1][0] * x + M[1][1] * y) for x, y in pts]


def mm(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))


panels = [('the marker', None, C.muted),
          ('rs: first s, then r', mm(R, S), C.series[0]),
          ('sr: first r, then s', mm(S, R), C.series[1])]
fig, axes = new(7.6, 2.9, ncols=3)
for ax, (title, M, col) in zip(axes, panels):
    clean(ax, 1.4)
    polygon(ax, 8)
    ax.axhline(0, color=C.muted, lw=0.6, ls=':', zorder=0)
    if M is None:
        ax.add_patch(plt.Polygon(MARK, closed=True, facecolor=col, alpha=0.8, edgecolor=col))
    else:
        ax.add_patch(plt.Polygon(MARK, closed=True, facecolor='none', edgecolor=C.muted, lw=1, ls='--'))
        ax.add_patch(plt.Polygon(mat(M, MARK), closed=True, facecolor=col, alpha=0.8, edgecolor=col))
    ax.set_title(title, fontsize=10)
fig.tight_layout()
if png:
    fig.savefig(png / 'rs-versus-sr.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'rs-versus-sr.svg')

# ---------------------------------------------------------------- 3. Cayley table of D_8
n = 8
elts = [(0, a) for a in range(n)] + [(1, a) for a in range(n)]


def prod_(f, g):
    (i, a), (j, b) = f, g
    return ((i + j) % 2, (a + (-1) ** i * b) % n)


def lab(f):
    i, a = f
    base = '1' if a == 0 else ('r' if a == 1 else f'r$^{a}$')
    if i == 0:
        return base
    return 's' if a == 0 else ('rs' if a == 1 else f'r$^{a}$s')


fig, ax = new(6.6, 6.6)
ax.set_aspect('equal')
ax.axis('off')
size = 2 * n
for r_, f in enumerate(elts):
    for c_, g in enumerate(elts):
        h = prod_(f, g)
        col = C.series[0] if h[0] == 0 else C.series[1]
        shade = 0.25 + 0.6 * h[1] / (n - 1)
        ax.add_patch(plt.Rectangle((c_, size - 1 - r_), 1, 1, facecolor=col, alpha=shade, edgecolor=C.bg, lw=0.6))
        ax.text(c_ + 0.5, size - 0.5 - r_, lab(h), ha='center', va='center', fontsize=6.5, color='#ffffff')
for k, f in enumerate(elts):
    ax.text(k + 0.5, size + 0.45, lab(f), ha='center', va='center', fontsize=7.5, color=C.text)
    ax.text(-0.55, size - 0.5 - k, lab(f), ha='center', va='center', fontsize=7.5, color=C.text)
ax.plot([n, n], [0, size], color=C.text, lw=1.2)
ax.plot([0, size], [n, n], color=C.text, lw=1.2)
ax.set_xlim(-1.2, size + 0.1)
ax.set_ylim(-0.1, size + 1)
ax.text(size / 2, -0.7, 'row element times column element (column applied first); blue = rotation, orange = reflection',
        ha='center', va='center', fontsize=8.5, color=C.muted)
if png:
    fig.savefig(png / 'cayley-d8.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'cayley-d8.svg')
