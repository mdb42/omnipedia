"""Figures for /wiki/map-elites-and-novelty-search.

Uses tools/experiments/evolution/map_elites.py (the planar-arm experiment) and
tools/experiments/evolution/novelty_maze.py (the deceptive maze). Also prints the numbers
quoted in the article for the equal-angle arcs and the maze runs drawn.

Run: python tools/figures/map-elites-and-novelty-search.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import ListedColormap, Normalize
from matplotlib.patches import Circle, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import map_elites as me  # noqa: E402
import novelty_maze as nm  # noqa: E402

SLUG = 'map-elites-and-novelty-search'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
CMAP = ListedColormap(C.seq)  # dark (low q) to light (high q)
QMIN = 0.6


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


def draw_archive(ax, q, title):
    grid = q.reshape(me.GRID, me.GRID).T  # rows = y index, cols = x index
    masked = np.ma.masked_invalid(np.where(np.isfinite(grid), grid, np.nan))
    ax.imshow(masked, origin='lower', extent=(-1, 1, -1, 1), cmap=CMAP,
              norm=Normalize(QMIN, 1.0), interpolation='nearest')
    ax.add_patch(Circle((0, 0), 1, fill=False, ec=C.muted, lw=0.8, ls='--'))
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    filled = np.isfinite(q)
    ax.set_title(title, fontsize=11)
    ax.text(0, -1.22, f'{filled.sum():,} cells, QD {q[filled].sum():,.0f}', ha='center',
            va='top', fontsize=10.5, color=C.text)


def arm_points(x):
    y = 2 * np.pi * (np.asarray(x) - 0.5)
    cum = np.cumsum(y)
    px = np.concatenate([[0], np.cumsum(me.LINK * np.cos(cum))])
    py = np.concatenate([[0], np.cumsum(me.LINK * np.sin(cum))])
    return px, py


def fig_archive_filling():
    cps = (1_000, 10_000, 100_000)
    m = me.run_map_elites(0, checkpoints=cps, snapshots=True)
    g = me.run_ga(0, checkpoints=cps, snapshots=True)
    r = me.run_random(0, checkpoints=cps, snapshots=True)
    fig, axes = plt.subplots(2, 3, figsize=(7.0, 5.4))
    panels = [(m[1_000], 'MAP-Elites, 1,000'), (m[10_000], 'MAP-Elites, 10,000'),
              (m[100_000], 'MAP-Elites, 100,000'), (g[10_000], 'GA, 10,000'),
              (g[100_000], 'GA, 100,000'), (r[100_000], 'Random, 100,000')]
    for ax, (snap, title) in zip(axes.flat, panels):
        draw_archive(ax, snap['q'], title)
        print(f'  {title}: {np.isfinite(snap["q"]).sum()} cells, QD {snap["qd"]:.1f}')
    fig.subplots_adjust(wspace=0.08, hspace=0.42, right=0.86)
    cax = fig.add_axes([0.89, 0.2, 0.022, 0.6])
    sm = plt.cm.ScalarMappable(norm=Normalize(QMIN, 1.0), cmap=CMAP)
    cb = fig.colorbar(sm, cax=cax)
    cb.set_label('quality q of the elite (below 0.6 drawn as 0.6)')
    cb.outline.set_visible(False)
    out(fig, 'archive-filling.svg')
    return m[100_000]


def fig_curves():
    cps = tuple(range(1_000, 100_001, 1_000))
    runs = {
        'MAP-Elites': [me.run_map_elites(s, checkpoints=cps) for s in me.SEEDS],
        'GA': [me.run_ga(s, checkpoints=cps) for s in me.SEEDS],
        'Random': [me.run_random(s, checkpoints=cps) for s in me.SEEDS],
    }
    x = np.array(cps) / 1000
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 3.3))
    measures = [('coverage', 'Coverage', lambda v: v),
                ('qd', 'QD-score', lambda v: v),
                ('max_q', '1 − best q (log)', lambda v: 1 - v)]
    styles = {'MAP-Elites': ('-', C.series[0]), 'GA': ('--', C.series[1]), 'Random': (':', C.series[2])}
    for ax, (key, label, tf) in zip(axes, measures):
        for name, rs in runs.items():
            vals = np.array([[tf(rr[cp][key]) for cp in cps] for rr in rs])
            if key == 'max_q':
                vals = np.maximum(vals, 1e-6)
            q1, med, q3 = np.percentile(vals, [25, 50, 75], axis=0)
            ls, col = styles[name]
            ax.fill_between(x, q1, q3, color=col, alpha=0.25, lw=0)
            ax.plot(x, med, ls=ls, color=col, label=name)
            if key == 'qd':
                print(f'  {name}: median QD at 1k {med[0]:.1f}, 10k {med[9]:.1f}, 100k {med[-1]:.1f}')
        ax.set_title(label)
        ax.set_xlabel('evaluations (thousands)')
        if key == 'max_q':
            ax.set_yscale('log')
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc='upper center', ncol=3, fontsize=10, handlelength=2.2,
               bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(w_pad=1.2)
    out(fig, 'qd-curves.svg')


def fig_arms(final):
    """Final MAP-Elites archive of seed 0 with a few elites drawn, and the equal-angle arcs."""
    fig, ax = new(7.0, 4.6)
    q = final['q']
    xs = final['x']
    grid = q.reshape(me.GRID, me.GRID).T
    ax.imshow(np.ma.masked_invalid(grid), origin='lower', extent=(-1, 1, -1, 1), cmap=CMAP,
              norm=Normalize(QMIN, 1.0), interpolation='nearest', alpha=0.55)
    # equal-angle arcs: every joint bends by alpha, so q = 1
    alphas = np.linspace(-np.pi, np.pi, 2001)
    ends = np.array([me.LINK * np.array([np.cos(a * np.arange(1, 13)).sum(),
                                         np.sin(a * np.arange(1, 13)).sum()]) for a in alphas])
    ax.plot(ends[:, 0], ends[:, 1], color=C.series[3], lw=1.6, ls='--')
    ax.text(0.60, 0.80, 'ends of the\nequal-angle arcs (q = 1)', color=C.series[3], fontsize=10.5)
    targets = [(0.9, 0.0), (0.0, 0.6), (-0.5, 0.3), (-0.3, -0.7), (0.4, -0.4), (0.15, 0.15)]
    for k, (tx, ty) in enumerate(targets):
        ix = min(int((tx + 1) / 2 * me.GRID), me.GRID - 1)
        iy = min(int((ty + 1) / 2 * me.GRID), me.GRID - 1)
        c = ix * me.GRID + iy
        px, py = arm_points(xs[c])
        ax.plot(px, py, color=C.text, lw=1.6, marker='o', ms=2.5)
        ax.plot(px[-1], py[-1], marker='s', ms=6, color=C.series[1], ls='none')
        ax.text(px[-1] + 0.04, py[-1] + 0.04, f'q = {q[c]:.3f}', fontsize=10, color=C.text)
        print(f'  elite near ({tx}, {ty}): end ({px[-1]:.3f}, {py[-1]:.3f}), q {q[c]:.4f}')
    ax.add_patch(Circle((0, 0), 1, fill=False, ec=C.muted, lw=0.8, ls='--'))
    ax.plot(0, 0, marker='o', ms=7, color=C.series[0])
    ax.set_xlim(-1.08, 1.08)
    ax.set_ylim(-1.08, 1.08)
    ax.set_aspect('equal')
    ax.set_xlabel('end-effector x')
    ax.set_ylabel('end-effector y')
    out(fig, 'arm-elites.svg')


def arc_table():
    print('Equal-angle arcs (all 12 joints bent by alpha): end point and cell')
    for deg in (0, 15, 30, 60, 90):
        a = np.radians(deg)
        k = np.arange(1, 13)
        bx, by = me.LINK * np.cos(a * k).sum(), me.LINK * np.sin(a * k).sum()
        print(f'  alpha {deg:>3} deg: b = ({bx:.4f}, {by:.4f}), |b| = {np.hypot(bx, by):.4f}')
    # a worked arm: alternating bends
    y = np.array([0.3, -0.3] * 6)
    cum = np.cumsum(y)
    b = (me.LINK * np.cos(cum).sum(), me.LINK * np.sin(cum).sum())
    print(f'  alternating +-0.3 rad: b = ({b[0]:.4f}, {b[1]:.4f}), var {y.var():.4f}, '
          f'q = {1 - y.var() / np.pi ** 2:.4f}')


def draw_maze(ax):
    for (x0, y0, x1, y1) in nm.WALLS:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=C.muted, lw=0))
    ax.plot(*nm.START, marker='o', ms=9, color=C.series[2], ls='none')
    ax.plot(*nm.GOAL, marker='*', ms=13, color=C.series[3], ls='none')
    ax.set_xlim(-0.3, 10.3)
    ax.set_ylim(-0.3, 10.3)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


def fig_maze():
    # one typical seed per method: the first seed in which fitness fails and novelty succeeds
    pick = None
    for s in nm.SEEDS:
        uf, lf = nm.run(s, 'fitness', record=True)
        un, ln = nm.run(s, 'novelty', record=True)
        if uf is None and un is not None:
            pick = (s, lf, un, ln)
            break
    s, lf, un, ln = pick
    print(f'Maze figure: seed {s}; novelty solved after {un:,} evaluations; '
          f'fitness unsolved after {nm.POP * nm.GENS:,}')
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.9))
    for ax, log, title, col in ((axes[0], lf, f'Fitness: {len(lf["ends"]) * nm.POP:,} evaluations, unsolved', C.series[1]),
                                (axes[1], ln, f'Novelty: solved after {un:,}', C.series[0])):
        ends = np.vstack(log['ends'])
        draw_maze(ax)
        ax.scatter(ends[:, 0], ends[:, 1], s=2.5, color=col, alpha=0.35, lw=0)
        ax.set_title(title, fontsize=11)
        dg = np.sqrt(((ends - nm.GOAL) ** 2).sum(1))
        print(f'  {title}: {len(ends):,} end points; share within 1.5 of the dead end '
              f'(9, 5.85): {np.mean(np.hypot(ends[:, 0] - 9, ends[:, 1] - 5.85) < 1.5):.3f}; '
              f'min distance to goal {dg.min():.3f}')
    axes[0].annotate('dead end', xy=(9.0, 5.7), xytext=(6.2, 4.3), color=C.text, fontsize=10.5,
                     arrowprops=dict(arrowstyle='->', color=C.text, lw=0.8))
    axes[1].text(nm.START[0] + 0.4, nm.START[1] + 0.15, 'start', fontsize=10.5, color=C.text)
    axes[1].text(nm.GOAL[0] - 2.0, nm.GOAL[1] + 0.35, 'goal', fontsize=10.5, color=C.text)
    fig.tight_layout(w_pad=1.0)
    out(fig, 'maze-endpoints.svg')
    # paths of the solving individual and of fitness's closest individual
    fig, ax = new(4.2, 4.6)
    draw_maze(ax)
    for log, col, ls, lab in ((lf, C.series[1], '--', 'closest to the goal, fitness run'),
                              (ln, C.series[0], '-', 'solution found by novelty search')):
        _, path = nm.simulate(log['closest'][None, :], keep_path=True)
        ax.plot(path[0, :, 0], path[0, :, 1], color=col, ls=ls, lw=1.8, label=lab)
    ax.legend(loc='upper left', bbox_to_anchor=(0.0, -0.01), fontsize=10, ncol=1)
    out(fig, 'maze-paths.svg')


if __name__ == '__main__':
    arc_table()
    final = fig_archive_filling()
    fig_arms(final)
    fig_curves()
    fig_maze()
