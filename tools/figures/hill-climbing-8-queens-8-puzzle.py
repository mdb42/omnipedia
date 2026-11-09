"""Figures for the article hill-climbing-8-queens-8-puzzle.

Data come from tools/experiments/evolution/puzzles_examples.py (the h = 17 example board,
its descent trace, the h = 1 strict local minimum, and the exhaustive 8-puzzle statistics).

Run: python tools/figures/hill-climbing-8-queens-8-puzzle.py [png-dir]
"""
import os
import sys

import matplotlib.patheffects as pe
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EVO = os.path.join(HERE, '..', 'experiments', 'evolution')
sys.path.insert(0, HERE)
sys.path.insert(0, EVO)
from wikifig import plt, C, new, save  # noqa: E402
import puzzles_examples as px  # noqa: E402
from hill_climbing_puzzles import bfs_distances, h1, h2, neighbors, queens_h  # noqa: E402

SLUG = 'hill-climbing-8-queens-8-puzzle'
PNG = sys.argv[1] if len(sys.argv) > 1 else None
QUEEN = '♛'
FILES = 'abcdefgh'


def done(fig, name):
    if PNG:
        fig.savefig(os.path.join(PNG, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight', pad_inches=0.08)
    save(fig, SLUG, name)


def board(ax, coords=True):
    for c in range(8):
        for r in range(8):
            ax.add_patch(plt.Rectangle((c, r), 1, 1, color=C.surface2 if (c + r) % 2 else C.surface, lw=0))
    ax.add_patch(plt.Rectangle((0, 0), 8, 8, fill=False, ec=C.muted, lw=0.8))
    ax.set_xlim(-0.05, 8.05)
    ax.set_ylim(-0.05, 8.05)
    ax.set_aspect('equal')
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    if coords:
        ax.set_xticks(np.arange(8) + 0.5)
        ax.set_xticklabels(range(8))
        ax.set_yticks(np.arange(8) + 0.5)
        ax.set_yticklabels(range(8))
        ax.tick_params(length=0, labelsize=9.5)
    else:
        ax.set_xticks([])
        ax.set_yticks([])


def queens(ax, state, size=17, color=None):
    for c, r in enumerate(state):
        ax.text(c + 0.5, r + 0.47, QUEEN, ha='center', va='center', fontsize=size,
                color=color or C.text, zorder=5)


def attacks(ax, state):
    for kind, i, cs in px.lines(state):
        col = C.series[1] if kind == 'row' else C.series[0] if kind == 'diag /' else C.series[3]
        ls = '-' if kind == 'row' else '--' if kind == 'diag /' else '-.'
        pts = [(c + 0.5, state[c] + 0.5) for c in cs]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=2, ls=ls, zorder=3, alpha=0.9)


def numbers(ax, state, highlight=True):
    g = px.neighbor_h(state)
    vals = [v for row in g for v in row if v is not None]
    best = min(vals)
    for c in range(8):
        for r in range(8):
            v = g[r][c]
            if v is None:
                continue
            isb = highlight and v == best
            # the dark halo keeps a number legible where an attack line crosses its square
            ax.text(c + 0.5, r + 0.5, str(v), ha='center', va='center', fontsize=10.5,
                    color=C.series[2] if isb else C.text, fontweight='bold' if isb else 'normal', zorder=4,
                    path_effects=[pe.withStroke(linewidth=3, foreground=C.bg)])
            if isb:
                ax.add_patch(plt.Rectangle((c + 0.08, r + 0.08), 0.84, 0.84, fill=False, ec=C.series[2],
                                           lw=1.6, zorder=4))


def example_board():
    s = px.EXAMPLE
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.9))
    board(a)
    attacks(a, s)
    queens(a, s)
    a.set_title(f'(a) h = {queens_h(s)}: 15 + 1 + 1 attacking pairs', fontsize=10.5)
    a.set_xlabel('column')
    a.set_ylabel('row')
    board(b)
    queens(b, s, 15, C.muted)
    numbers(b, s)
    b.set_title('(b) h after each of the 56 moves', fontsize=10.5)
    b.set_xlabel('column')
    fig.tight_layout()
    done(fig, 'queens-example.svg')


def descent():
    rows = px.descent_trace(px.EXAMPLE)
    fig, axes = plt.subplots(1, len(rows), figsize=(7, 2.15))
    for k, (ax, (h, nt, best, mv, st)) in enumerate(zip(axes, rows)):
        board(ax, coords=False)
        attacks(ax, st)
        queens(ax, st, 8.5)
        if k > 0:
            pc, pr, nr = rows[k - 1][3]
            ax.add_patch(plt.Rectangle((pc, pr), 1, 1, fill=False, ec=C.series[2], lw=1.2, ls=':'))
            ax.add_patch(plt.Rectangle((pc, nr), 1, 1, fill=False, ec=C.series[2], lw=1.6))
        ax.set_title(f'h = {h}', fontsize=10.5)
        lab = f'next: col {mv[0]}, {mv[1]}→{mv[2]}' if mv else f'stuck (best {best})'
        ax.set_xlabel(lab, fontsize=9.5)
    fig.tight_layout(w_pad=0.6)
    done(fig, 'queens-descent.svg')


def local_min():
    s = px.LOCAL_MIN
    fig, ax = new(3.6, 3.7)
    board(ax)
    attacks(ax, s)
    queens(ax, s, 15, C.muted)
    numbers(ax, s, highlight=False)
    ax.set_title(f'h = {queens_h(s)}; every move gives h ≥ 2', fontsize=10.5)
    ax.set_xlabel('column')
    ax.set_ylabel('row')
    fig.tight_layout()
    done(fig, 'queens-local-min.svg')


def puzzle_by_distance(dist):
    t = px.by_distance(dist)
    d = np.array(sorted(t))
    m1 = np.array([t[k][1] for k in d])
    m2 = np.array([t[k][2] for k in d])
    s1 = np.array([t[k][3] for k in d]) * 100
    s2 = np.array([t[k][4] for k in d]) * 100
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.6))
    a.plot(d, d, color=C.muted, ls=(0, (1, 2)), lw=1)
    a.text(20.5, 23.5, 'h = true distance', color=C.muted, fontsize=10, rotation=36, ha='center')
    a.plot(d, m1, color=C.series[0], marker='o', ms=3.5, label='h1')
    a.plot(d, m2, color=C.series[1], ls='--', marker='s', ms=3.5, label='h2')
    a.text(24, 3.2, 'h1 (misplaced)', color=C.series[0], fontsize=10.5, ha='center')
    a.text(25, 10.2, 'h2 (Manhattan)', color=C.series[1], fontsize=10.5, ha='center')
    a.set_xlabel('true distance to the goal')
    a.set_ylabel('mean heuristic value')
    a.set_title('(a) both heuristics underestimate', fontsize=10.5)
    a.set_xlim(0, 31.5)
    a.set_ylim(0, 31.5)
    a.set_aspect('equal')
    ok = d > 0
    b.plot(d[ok], s1[ok], color=C.series[0], marker='o', ms=3.5)
    b.plot(d[ok], s2[ok], color=C.series[1], ls='--', marker='s', ms=3.5)
    b.text(10, 80, 'h1', color=C.series[0], fontsize=10.5)
    b.text(23.5, 50, 'h2', color=C.series[1], fontsize=10.5)
    b.set_xlabel('true distance to the goal')
    b.set_ylabel('% of states with no improving move')
    b.set_title('(b) where strict descent stops at once', fontsize=10.5)
    b.set_xlim(0, 31.5)
    b.set_ylim(0, 102)
    fig.tight_layout()
    done(fig, 'puzzle-by-distance.svg')


def tiles(ax, s, x0, title):
    for i, v in enumerate(s):
        r, c = divmod(i, 3)
        if v:
            ax.add_patch(plt.Rectangle((x0 + c + 0.05, 2 - r + 0.05), 0.9, 0.9, color=C.surface2, ec=C.muted,
                                       lw=0.8))
            ax.text(x0 + c + 0.5, 2 - r + 0.5, str(v), ha='center', va='center', fontsize=13, color=C.text)
    ax.add_patch(plt.Rectangle((x0, 0), 3, 3, fill=False, ec=C.muted, lw=1))
    ax.text(x0 + 1.5, -0.35, title, ha='center', va='top', fontsize=10.5, color=C.text)


def puzzle_example(dist):
    s = px.puzzle_example(dist)
    nb = list(neighbors(s))
    fig, ax = new(7, 2.9)
    items = [(nb[0], 0)] + [(s, 4.6)] + [(t, 9.2) for t in nb[1:]]
    for st, x0 in items:
        tiles(ax, st, x0, f'h1 = {h1(st)}, h2 = {h2(st)}\ndistance {dist[st]}')
    for x0, lab in ((3.15, '1 left'), (7.75, '3 up')):
        ax.annotate('', (x0 + 1.3 if x0 > 5 else x0, 1.5), (x0 + 0.05 if x0 > 5 else x0 + 1.3, 1.5),
                    arrowprops=dict(arrowstyle='->', color=C.muted, lw=1.3))
        ax.text(x0 + 0.65, 1.75, lab, ha='center', fontsize=9.5, color=C.muted)
    ax.text(6.1, 3.25, 'current state', ha='center', fontsize=10.5, color=C.series[2])
    ax.text(1.5, 3.25, 'neighbor', ha='center', fontsize=10.5, color=C.muted)
    ax.text(10.7, 3.25, 'neighbor', ha='center', fontsize=10.5, color=C.muted)
    ax.set_xlim(-0.2, 12.4)
    ax.set_ylim(-1.5, 3.6)
    ax.set_aspect('equal')
    ax.axis('off')
    fig.tight_layout()
    done(fig, 'puzzle-local-min.svg')


if __name__ == '__main__':
    example_board()
    descent()
    local_min()
    dist = bfs_distances()
    puzzle_by_distance(dist)
    puzzle_example(dist)
