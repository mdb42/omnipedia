"""Figures for the article hill-climbing.

Data come from tools/experiments/evolution/hill_climbing_examples.py (the 1-D and 2-D
landscapes, the ridge, and the kroA100 traces from the seed-0 start).

Run: python tools/figures/hill-climbing.py [png-dir]
"""
import os
import sys

import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
EVO = os.path.join(HERE, '..', 'experiments', 'evolution')
sys.path.insert(0, HERE)
sys.path.insert(0, EVO)
from wikifig import plt, C, new, save  # noqa: E402
import hill_climbing_examples as hx  # noqa: E402

SLUG = 'hill-climbing'
PNG = sys.argv[1] if len(sys.argv) > 1 else None


def done(fig, name):
    if PNG:
        fig.savefig(os.path.join(PNG, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight', pad_inches=0.08)
    save(fig, SLUG, name)


# ---------------------------------------------------------------- 1-D landscape
def landscape_1d():
    f = hx.LANDSCAPE_1D
    x = hx.X1
    # basins of strict steepest ascent (lower x on ties), grouped by what stops the climb
    groups = [(0, 14, 'stops at the\nlocal maximum'), (15, 25, 'stops on\nthe shoulder'),
              (26, 42, 'reaches the\nglobal maximum'), (43, 56, 'stops on the\nflat maximum'),
              (57, 60, 'edge\nmaximum')]
    fig, ax = new(7, 3.9)
    for k, (a, b, lab) in enumerate(groups):
        col = C.series[k]
        xs = np.arange(a, b + 1)
        ax.bar(xs, f[a:b + 1], width=1.0, color=col, alpha=0.30, edgecolor=col, lw=0)
        ax.text((a + b) / 2, -2.2, lab, ha='center', va='top', fontsize=10, color=col)
        ax.plot([a - 0.4, b + 0.4], [-1.0, -1.0], color=col, lw=2, clip_on=False)
    ax.plot(x, f, color=C.text, lw=1.6, zorder=3)
    ax.scatter(x, f, s=9, color=C.text, zorder=4)
    notes = [(8, 11, 'local maximum', (3, 16.5)), (23, 11, 'shoulder', (18, 15.5)),
             (36, 21, 'global maximum', (33, 23.2)), (47.5, 18, 'flat local maximum', (50, 22.4)),
             (60, 16, 'local maximum', (57.5, 19.5))]
    for xp, yp, lab, (tx, ty) in notes:
        ax.annotate(lab, (xp, yp), (tx, ty), ha='center', fontsize=10.5, color=C.text,
                    arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8, shrinkA=1, shrinkB=3))
    ax.set_xlim(-1, 61.5)
    ax.set_ylim(0, 25)
    ax.set_yticks(range(0, 25, 5))
    ax.set_xticks([])
    ax.set_xlabel('state x, from 0 to 60 (neighbors: x - 1 and x + 1)', labelpad=52)
    ax.set_ylabel('f(x)')
    for xt in range(0, 61, 10):
        ax.text(xt, 0.4, str(xt), ha='center', va='bottom', fontsize=9.5, color=C.text, zorder=5)
    ax.grid(axis='x', visible=False)
    fig.tight_layout()
    done(fig, 'landscape-1d.svg')


# ---------------------------------------------------------------- 2-D basins
PEAK_NAMES = {(5, 18): 'A', (17, 19): 'B', (11, 6): 'C', (21, 6): 'D'}


def grid_basins():
    f = hx.GRID_2D
    G = hx.G
    peaks = sorted(PEAK_NAMES)
    start = (17, 4)
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.9), sharey=True)
    cols = [C.series[0], C.series[1], C.series[2], C.series[3]]
    for ax, rule, title in ((axes[0], 'steepest', '(a) steepest ascent'),
                            (axes[1], 'first', '(b) first improvement')):
        end = hx.basins_2d(rule)
        lab = np.zeros((G, G), dtype=int)
        for x in range(G):
            for y in range(G):
                lab[x, y] = peaks.index(tuple(int(v) for v in end[x, y]))
        ax.imshow(lab.T, origin='lower', cmap=ListedColormap(cols), alpha=0.42,
                  extent=(-0.5, G - 0.5, -0.5, G - 0.5), interpolation='nearest')
        ax.contour(np.arange(G), np.arange(G), f.T, levels=np.arange(100, 1100, 100),
                   colors=C.text, linewidths=0.5, alpha=0.55)
        for (px, py), name in PEAK_NAMES.items():
            ax.scatter(px, py, marker='^', s=60, color=C.text, edgecolor=C.bg, zorder=5)
            ax.text(px + 0.6, py + 0.6, f'{name} {f[px, py]}', fontsize=10.5,
                    color=C.text, zorder=6, fontweight='bold')
        path = hx.climb_2d(*start, rule)
        xs = [p[0] for p in path]
        ys = [p[1] for p in path]
        ax.plot(xs, ys, color=C.bg, lw=3.4, zorder=6)
        ax.plot(xs, ys, color=C.text, lw=1.6, zorder=7, marker='o', ms=3.5)
        ax.scatter([start[0]], [start[1]], s=55, marker='s', color=C.text, edgecolor=C.bg, zorder=8)
        ax.text(start[0] + 0.7, start[1] - 1.6, 'start', fontsize=10, color=C.text, zorder=8)
        ax.set_title(title, fontsize=11)
        ax.set_xlim(-0.5, G - 0.5)
        ax.set_ylim(-0.5, G - 0.5)
        ax.set_aspect('equal')
        ax.grid(False)
        ax.set_xlabel('x')
        sizes = {peaks[i]: int((lab == i).sum()) for i in range(4)}
        txt = '  '.join(f'{PEAK_NAMES[p]} {sizes[p]}' for p in peaks)
        ax.text(0.5, -0.24, 'basin sizes: ' + txt, transform=ax.transAxes, ha='center',
                fontsize=9.5, color=C.muted)
    axes[0].set_ylabel('y')
    fig.tight_layout()
    done(fig, 'grid-basins.svg')


# ---------------------------------------------------------------- ridge
def ridge():
    xs = np.arange(11)
    Z = np.array([[hx.ridge(x, y) for x in xs] for y in xs])
    fig, ax = new(5.2, 4.3)
    im = ax.imshow(np.clip(Z, -60, 20), origin='lower', cmap='Blues_r', vmin=-60, vmax=20,
                   extent=(-0.5, 10.5, -0.5, 10.5))
    ax.plot(xs, xs, color=C.series[1], lw=1.2, ls='--')
    for k in xs:
        ax.text(k, k, f'{2 * k}', ha='center', va='center', fontsize=9.5, color=C.bg, fontweight='bold')
    kx = 4
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ax.add_patch(FancyArrowPatch((kx, kx), (kx + 0.8 * dx, kx + 0.8 * dy), arrowstyle='-|>',
                                     mutation_scale=9, color=C.series[1], lw=1.2, zorder=5))
    ax.text(kx + 1.05, kx - 0.1, '-1', fontsize=9.5, color=C.bg, fontweight='bold', va='center')
    ax.text(kx - 1.0, kx + 0.05, '-3', fontsize=9.5, color=C.bg, fontweight='bold', va='center', ha='right')
    ax.text(kx + 0.1, kx + 1.15, '-1', fontsize=9.5, color=C.bg, fontweight='bold', ha='center')
    ax.text(kx + 0.1, kx - 1.35, '-3', fontsize=9.5, color=C.bg, fontweight='bold', ha='center')
    ax.set_xticks(range(0, 11, 2))
    ax.set_yticks(range(0, 11, 2))
    ax.grid(False)
    ax.set_xlabel('x')
    ax.set_ylabel('y')
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cb.set_label('f(x, y), clipped below at -60', color=C.text)
    cb.ax.tick_params(colors=C.muted, labelcolor=C.text)
    cb.outline.set_edgecolor(C.muted)
    fig.tight_layout()
    done(fig, 'ridge.svg')


# ---------------------------------------------------------------- 2-opt move
def two_opt():
    ang = np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8
    P = np.c_[np.cos(ang), np.sin(ang)]
    names = 'ABCDEFGH'
    before = list(range(8))
    # move (i, j) = (1, 5): remove (B, C) and (F, G); reverse C..F
    after = [0, 1, 5, 4, 3, 2, 6, 7]
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.4))
    for ax, tour, title, bad, new_e in (
            (axes[0], before, '(a) before: remove B-C and F-G', {(1, 2), (5, 6)}, set()),
            (axes[1], after, '(b) after: add B-F and C-G, C..F reversed', set(), {(1, 5), (2, 6)})):
        for k in range(8):
            a, b = tour[k], tour[(k + 1) % 8]
            e = tuple(sorted((a, b)))
            if e in bad:
                ax.plot(*P[[a, b]].T, color=C.series[1], lw=2.2, ls=(0, (3, 2)), zorder=2)
            elif e in new_e:
                ax.plot(*P[[a, b]].T, color=C.series[2], lw=2.6, zorder=2)
            else:
                ax.plot(*P[[a, b]].T, color=C.muted, lw=1.6, zorder=1)
        ax.scatter(*P.T, s=150, color=C.surface2, edgecolor=C.text, lw=1.2, zorder=3)
        for k in range(8):
            ax.text(*(P[k]), names[k], ha='center', va='center', fontsize=10.5, color=C.text, zorder=4)
        seq = ' '.join(names[t] for t in tour)
        ax.text(0, -1.42, 'tour: ' + seq, ha='center', fontsize=10.5, color=C.text)
        ax.set_title(title, fontsize=10.5)
        ax.set_xlim(-1.35, 1.35)
        ax.set_ylim(-1.6, 1.3)
        ax.set_aspect('equal')
        ax.axis('off')
    fig.tight_layout()
    done(fig, 'two-opt.svg')


# ---------------------------------------------------------------- kroA100
def coords():
    pts, on = [], False
    with open(os.path.join(EVO, 'data', 'kroA100.tsp')) as fh:
        for line in fh:
            line = line.strip()
            if line.startswith('NODE_COORD_SECTION'):
                on = True
            elif line == 'EOF' or not line:
                on = False
            elif on:
                _, x, y = line.split()
                pts.append((float(x), float(y)))
    return np.array(pts)


def kroa(tr):
    order = [('steepest', 'steepest ascent', '-', 'o'), ('simple', 'first improvement', '--', 's'),
             ('first-choice', 'first-choice', '-.', '^'), ('stochastic', 'stochastic', ':', 'D')]
    fig, ax = new(7, 4.9)
    for k, (rule, lab, ls, mk) in enumerate(order):
        t = np.array(tr[rule]['trace'], float)   # last point: the final, confirming scan
        e = np.maximum(t[:, 0], 1)
        fin = tr[rule]['trace'][-1]
        # steps-post: the length changes only when a move is made, so a straight segment between
        # trace points would show steepest ascent descending during its first 4,850-evaluation scan
        ax.plot(e, t[:, 1] / 1000, color=C.series[k], ls=ls, lw=1.8, marker=mk, drawstyle='steps-post',
                markevery=[len(e) - 1], ms=7,
                label=f'{lab}: {len(t) - 2} moves, {fin[0]:,} evaluations, {fin[1]:,}')
    ax.legend(loc='upper center', fontsize=9.5, handlelength=3, bbox_to_anchor=(0.45, -0.2), ncol=1)
    ax.axhline(tr['opt'] / 1000, color=C.muted, lw=1, ls=(0, (1, 2)))
    ax.text(1.3, tr['opt'] / 1000 - 9, 'optimum 21,282', fontsize=10, color=C.muted)
    ax.set_xscale('log')
    ax.set_xlim(1, 4e6)
    ax.set_ylim(0, 185)
    ax.set_xlabel('evaluations (log scale)')
    ax.set_ylabel('tour length (thousands)')
    fig.tight_layout()
    done(fig, 'kroa100-climbs.svg')

    P = coords()
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.7))
    for ax, tour, title in ((axes[0], tr['start'], 'random start'),
                            (axes[1], tr['steepest']['tour'], 'steepest-ascent local optimum')):
        t = list(tour) + [tour[0]]
        L = tr['steepest']['trace'][0][1] if title == 'random start' else tr['steepest']['trace'][-1][1]
        ax.plot(P[t, 0], P[t, 1], color=C.series[0], lw=1.0)
        ax.scatter(P[:, 0], P[:, 1], s=9, color=C.text, zorder=3)
        ax.set_title(f'{title}: {L:,}', fontsize=10.5)
        ax.set_aspect('equal')
        ax.axis('off')
    fig.tight_layout()
    done(fig, 'kroa100-tours.svg')


if __name__ == '__main__':
    landscape_1d()
    grid_basins()
    ridge()
    two_opt()
    kroa(hx.kro_traces())
