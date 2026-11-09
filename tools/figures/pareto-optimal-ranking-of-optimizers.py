"""Figures for the article pareto-optimal-ranking-of-optimizers.

Data come from tools/experiments/evolution/pareto_ranking.py (imported, so the numbers are the
ones the article reports): the hand-made two-algorithm example (part 4), the fifty simulated
runs of five hypothetical algorithms (part 3), and the paper's Table IV level counts (part 2).

Run: python tools/figures/pareto-optimal-ranking-of-optimizers.py [png-dir]
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'experiments', 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import pareto_ranking as pr  # noqa: E402

SLUG = 'pareto-optimal-ranking-of-optimizers'
PNG = sys.argv[1] if len(sys.argv) > 1 else None
MARK = ['o', 's', '^', 'D', 'v']


def done(fig, name):
    if PNG:
        fig.savefig(os.path.join(PNG, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight', pad_inches=0.08)
    save(fig, SLUG, name)


def staircase(ax, P, color, ls, lim):
    """Draw the boundary of the region dominated by the points P (minimization) up to lim."""
    P = P[np.argsort(P[:, 0])]
    xs, ys = [P[0, 0]], [lim[1]]
    for k in range(len(P)):
        xs += [P[k, 0], P[k, 0]]
        ys += [ys[-1], P[k, 1]]
        nxt = P[k + 1, 0] if k + 1 < len(P) else lim[0]
        xs.append(nxt)
        ys.append(P[k, 1])
    ax.plot(xs[1:], ys[1:], color=color, ls=ls, lw=1.2, zorder=1)


# ---------------------------------------------------------------- small example
def small_example():
    V = np.array([[g, i] for _, _, g, i in pr.SMALL_RUNS])
    lv = pr.nondominated_levels(V)
    fig, ax = new(7, 4.2)
    lim = (0.47, 0.5)
    styles = ['-', '--', ':', '-.']
    for L in range(lv.max() + 1):
        staircase(ax, V[lv == L], C.muted, styles[L], lim)
    offs = {'x1': (0.008, 0.008), 'x2': (0.008, 0.008), 'x3': (0.008, 0.012), 'x4': (-0.075, 0.012),
            'y1': (-0.035, -0.03), 'y2': (0.012, 0.0), 'y3': (0.008, -0.03), 'y4': (-0.02, 0.014)}
    for (a, r, g, i), L in zip(pr.SMALL_RUNS, lv):
        k = 0 if a == 'X' else 1
        ax.scatter(g, i, s=70, marker=MARK[k], color=C.series[k], zorder=3, edgecolor=C.bg, lw=0.8)
        dx, dy = offs[r]
        ax.annotate(f'{r} (L{L + 1})', (g, i), (g + dx, i + dy), fontsize=10, color=C.text)
    for L, (x, y) in enumerate([(0.465, 0.035), (0.465, 0.105), (0.465, 0.305), (0.465, 0.455)]):
        ax.text(x, y, f'level {L + 1}', color=C.muted, fontsize=10, ha='right', va='bottom')
    ax.scatter([], [], marker='o', color=C.series[0], label='algorithm X')
    ax.scatter([], [], marker='s', color=C.series[1], label='algorithm Y')
    ax.legend(loc='upper left')
    ax.set_xlim(0, lim[0])
    ax.set_ylim(0, lim[1])
    ax.set_xlabel('GD of the run (smaller is better)')
    ax.set_ylabel('IGD of the run (smaller is better)')
    done(fig, 'small-example.svg')


# ---------------------------------------------------------------- five generators
def example_runs(runs, owner):
    names = [n for n, _ in pr.ALGORITHMS]
    fig, axes = plt.subplots(2, 3, figsize=(7, 4.9), sharex=True, sharey=True)
    axes = axes.ravel()
    for a, n in enumerate(names):
        ax = axes[a]
        ax.plot([0, 1], [1, 0], color=C.muted, lw=1, ls='--', zorder=1)
        idx = np.flatnonzero(owner == a)
        for k, r in enumerate(idx):
            P = runs[r]
            if k == 0:
                ax.scatter(P[:, 0], P[:, 1], s=26, marker=MARK[a], color=C.series[a], zorder=3,
                           label='run 1')
            else:
                ax.scatter(P[:, 0], P[:, 1], s=7, marker=MARK[a], color=C.series[a], alpha=0.35,
                           zorder=2, lw=0)
        ax.set_title(n, fontsize=11)
        ax.set_xlim(-0.03, 1.2)
        ax.set_ylim(-0.03, 1.2)
        ax.set_aspect('equal')
    axes[5].axis('off')
    axes[5].text(0.0, 0.75, 'Dashed line: the true front\nf1 + f2 = 1.\n\nLarge markers: run 1.\n'
                 'Small faint markers: the\nother nine runs.', fontsize=10, color=C.text,
                 transform=axes[5].transAxes, va='top')
    for ax in axes[3:5]:
        ax.set_xlabel('f1')
    for ax in (axes[0], axes[3]):
        ax.set_ylabel('f2')
    fig.tight_layout()
    done(fig, 'example-runs.svg')


# ---------------------------------------------------------------- indicator space
def indicator_space(scores, owner):
    names = [n for n, _ in pr.ALGORITHMS]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7, 3.9))
    HV, GD, IGD = scores[:, 0], scores[:, 1], scores[:, 2]
    for a, n in enumerate(names):
        m = owner == a
        a1.scatter(GD[m], IGD[m], s=26, marker=MARK[a], color=C.series[a], label=n, zorder=3,
                   edgecolor=C.bg, lw=0.5)
        a2.scatter(HV[m], IGD[m], s=26, marker=MARK[a], color=C.series[a], zorder=3,
                   edgecolor=C.bg, lw=0.5)
    narrow = owner == 0
    gmax = GD[narrow].max()
    a1.axvline(gmax * 1.25, color=C.muted, ls=':', lw=1)
    a1.set_xscale('log')
    a1.set_xlabel('GD (log scale)')
    a1.set_ylabel('IGD')
    a1.set_title('GD against IGD, all 50 runs', fontsize=11)
    a1.text(gmax * 1.4, 0.335, 'Narrow runs all lie\nleft of this line', fontsize=10, color=C.text)
    a1.set_ylim(0.03, 0.37)
    # HV and IGD only: levels of the two-indicator sort
    V = np.column_stack([-HV, IGD])
    lv = pr.nondominated_levels(V)
    top = np.flatnonzero(lv < 3)
    print('HV-IGD levels 1-3:', [(names[owner[r]], int(lv[r]) + 1) for r in top])
    cx, cy = HV[top].mean(), IGD[top].mean()
    a2.annotate(f'levels 1 to 3:\n{len(top)} Erratic runs', (cx, cy), (0.6, 0.15), fontsize=10, color=C.text,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    a2.set_xlim(0.66, 0.3)
    a2.set_ylim(0.03, 0.37)
    a2.set_xlabel('HV (reversed: better to the left)')
    a2.set_title(f'HV against IGD: {lv.max() + 1} levels', fontsize=11)
    fig.legend(*a1.get_legend_handles_labels(), loc='upper center', ncol=5, fontsize=10,
               columnspacing=0.8, handletextpad=0.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    done(fig, 'indicator-space.svg')
    return lv


# ---------------------------------------------------------------- Table IV
def table_iv():
    T = pr.TABLE_IV
    names = pr.PAPER_ALGS
    order = np.argsort([pr.all_ranks(T)['Average'][i] for i in range(10)], kind='stable')
    groups = [('level 1', slice(0, 1)), ('level 2', slice(1, 2)), ('level 3', slice(2, 3)),
              ('levels 4 to 6', slice(3, 6)), ('levels 7 to 18', slice(6, 18))]
    shades = [C.seq[5], C.seq[8], C.series[3], C.series[1], C.series[4]]
    hatches = ['', '', '//', '..', 'xx']
    fig, ax = new(7, 4.8)
    for row, i in enumerate(order):
        left = 0
        for (lab, sl), col, h in zip(groups, shades, hatches):
            w = T[i, sl].sum()
            ax.barh(row, w, left=left, color=col, hatch=h, edgecolor=C.bg, lw=0.5,
                    label=lab if row == 0 else None)
            left += w
        ax.text((400 + T[i, 0]) / 2, row, str(T[i, 0]), va='center', ha='center', fontsize=10, color='#0f0f13')
        tail = T[i, 6:].sum()
        ax.text(903, row, f'{tail}', va='center', fontsize=10, color=C.text)
    ax.text(903, -1.1, 'runs on\nlevel 7+', fontsize=10, color=C.muted, va='center')
    ax.set_yticks(range(10))
    ax.set_yticklabels([f'{names[i]} ({pr.all_ranks(T)["Average"][i]})' for i in order])
    ax.invert_yaxis()
    ax.set_xlim(400, 960)
    ax.set_xticks([400, 500, 600, 700, 800, 900])
    ax.set_xlabel('runs, cumulative over levels (axis starts at 400)')
    ax.grid(axis='y', visible=False)
    ax.legend(loc='upper center', bbox_to_anchor=(0.45, -0.16), ncol=5, fontsize=10, columnspacing=0.8,
              handletextpad=0.3)
    done(fig, 'table-iv-levels.svg')


def main():
    small_example()
    runs, scores, owner = pr.simulate()
    example_runs(runs, owner)
    lv = indicator_space(scores, owner)
    print('HV-IGD levels:', lv.max() + 1)
    table_iv()


if __name__ == '__main__':
    main()
