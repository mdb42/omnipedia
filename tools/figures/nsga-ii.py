"""Figures for the article nsga-ii.

The nine-point example is computed here with the functions of
tools/experiments/evolution/nsga2.py; everything else is read from
tools/experiments/evolution/data/nsga2_trace.json, written by nsga2_trace.py.

Run: python tools/figures/nsga-ii.py [png-dir]
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EVO = os.path.join(HERE, '..', 'experiments', 'evolution')
sys.path.insert(0, HERE)
sys.path.insert(0, EVO)
from wikifig import plt, C, new, save  # noqa: E402
import nsga2 as ng  # noqa: E402

SLUG = 'nsga-ii'
PNG = sys.argv[1] if len(sys.argv) > 1 else None
MARK = ['o', 's', '^', 'D', 'v']
LS = ['-', '--', ':', '-.', (0, (1, 1))]
NAMES = list('ABCDEFGHI')
PTS = np.array([[1, 8], [2, 5], [4, 4], [6, 2], [9, 1], [3, 7], [5, 5], [7, 3], [8, 6]], float)


def done(fig, name):
    if PNG:
        fig.savefig(os.path.join(PNG, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight', pad_inches=0.08)
    save(fig, SLUG, name)


def staircase(ax, P, lim_x, lim_y, **kw):
    """Boundary of the region dominated by the points P (both objectives minimized)."""
    P = P[np.argsort(P[:, 0])]
    xs, ys = [P[0, 0]], [lim_y]
    for k in range(len(P)):
        xs += [P[k, 0]]
        ys += [P[k, 1]]
        xs.append(P[k + 1, 0] if k + 1 < len(P) else lim_x)
        ys.append(P[k, 1])
    ax.plot(xs, ys, **kw)


# ---------------------------------------------------------------- nine points
def nine_points():
    fronts = ng.fast_non_dominated_sort(PTS)
    front = {int(q): i for i, fr in enumerate(fronts) for q in fr}
    cd = {}
    for fr in fronts:
        for q, c in zip(fr, ng.crowding_distance(PTS[fr])):
            cd[int(q)] = c
    keep = set(int(q) for q in ng.survivor_selection(PTS, 7))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7, 3.7), sharey=True)
    for ax in (a1, a2):
        ax.set_xlim(0, 10.2)
        ax.set_ylim(0, 9.4)
        ax.set_xticks(range(0, 11, 2))
        ax.set_aspect('equal')
        ax.set_xlabel('f1 (minimize)')
    a1.set_ylabel('f2 (minimize)')
    # (a) fronts
    for i, fr in enumerate(fronts):
        staircase(a1, PTS[fr], 10.2, 9.4, color=C.series[i], ls=LS[i], lw=1.2, zorder=1)
    for q in range(9):
        i = front[q]
        a1.scatter(*PTS[q], s=55, marker=MARK[i], color=C.series[i], zorder=3, edgecolor=C.bg, lw=0.6)
        a1.annotate(NAMES[q], PTS[q], (PTS[q][0] + 0.25, PTS[q][1] + 0.25), fontsize=11, color=C.text)
    a1.text(9.9, 0.25, 'front 1', color=C.series[0], fontsize=10, ha='right')
    a1.text(9.9, 3.25, 'front 2', color=C.series[1], fontsize=10, ha='right')
    a1.text(9.9, 5.35, 'front 3', color=C.series[2], fontsize=10, ha='right')
    a1.set_title('(a) fronts', fontsize=11)
    # (b) cuboids and survivors
    for fr, col in [(fronts[0], C.series[0]), (fronts[1], C.series[1])]:
        order = sorted(fr, key=lambda q: PTS[q, 0])
        for k in range(1, len(order) - 1):
            lo, hi = PTS[order[k - 1]], PTS[order[k + 1]]
            a2.add_patch(plt.Rectangle((lo[0], hi[1]), hi[0] - lo[0], lo[1] - hi[1], fill=False,
                                       ec=col, ls='--', lw=1, zorder=1))
    for q in range(9):
        i = front[q]
        kept = q in keep
        a2.scatter(*PTS[q], s=55, marker=MARK[i], zorder=3,
                   color=C.series[i] if kept else C.bg, edgecolor=C.series[i], lw=1.4)
        lab = NAMES[q] + (' ∞' if np.isinf(cd[q]) else f' {cd[q]:.2f}')
        dx, dy = 0.25, 0.25
        if NAMES[q] in 'B':
            dx, dy = -0.5, -0.75
        if NAMES[q] == 'G':
            dx, dy = 0.25, 0.3
        a2.annotate(lab, PTS[q], (PTS[q][0] + dx, PTS[q][1] + dy), fontsize=10, color=C.text)
    a2.set_title('(b) crowding cuboids, survivors for N = 7', fontsize=11)
    a2.text(0.2, 0.2, 'filled: kept   hollow: rejected', fontsize=10, color=C.muted)
    fig.tight_layout()
    done(fig, 'sorting-example.svg')


# ---------------------------------------------------------------- one generation
OFFS = {'f': (0.03, 0.05), 'm': (-0.17, -0.45), 'c': (0.02, 0.15), 's': (-0.25, -0.3),
        'g': (-0.22, -0.62), 'r': (0.03, -0.3)}
ARROW = {'m', 's', 'g'}


def one_generation(D):
    P = D['points']
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7, 3.9), sharey=True)
    fronts = sorted(set(p['front'] for p in P))
    for p in P:
        f = p['front'] - 1
        m = 'o' if p['parent'] else '^'
        a1.scatter(*p['f'], s=48, marker=m, color=C.series[f], edgecolor=C.bg, lw=0.6, zorder=3)
        kept = p['kept']
        a2.scatter(*p['f'], s=48, marker=m, zorder=3,
                   color=C.series[f] if kept else C.bg, edgecolor=C.series[f] if kept else C.muted, lw=1.2,
                   alpha=1 if kept else 0.7)
    for f in fronts:
        Pf = np.array([p['f'] for p in P if p['front'] == f])
        staircase(a1, Pf, 1.0, 7.0, color=C.series[f - 1], ls=LS[f - 1], lw=1.1, zorder=1)
        top = Pf[np.argmin(Pf[:, 0])]
    for f in fronts:  # legend entries for the fronts (colour and line style)
        a1.plot([], [], color=C.series[f - 1], ls=LS[f - 1], lw=1.1, label=f'front {f}')
    split = [p for p in P if p['front'] == 2]
    for p in split:
        lab = p['name'] + (' ∞' if p['crowd'] is None else f" {p['crowd']:.2f}")
        dx, dy = OFFS.get(p['name'], (0.02, 0.12))
        a2.annotate(lab, p['f'], (p['f'][0] + dx, p['f'][1] + dy), fontsize=10, color=C.text,
                    arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.7, shrinkB=5)
                    if p['name'] in ARROW else None)
    for ax in (a1, a2):
        ax.set_xlim(-0.03, 1.08)
        ax.set_ylim(2.6, 7.0)
        ax.set_xlabel('f1')
    a1.set_ylabel('f2')
    a1.set_title('(a) R0 = P0 + Q0, sorted into fronts', fontsize=11)
    a2.set_title('(b) P1: front 1, then 3 of front 2', fontsize=11)
    a1.scatter([], [], marker='o', color=C.text, label='parent')
    a1.scatter([], [], marker='^', color=C.text, label='offspring')
    a1.legend(loc='upper right', fontsize=10, handletextpad=0.3, ncol=2, columnspacing=0.8, handlelength=1.8)
    a2.text(0.33, 6.4, 'hollow: rejected', fontsize=10, color=C.muted)
    fig.tight_layout()
    done(fig, 'one-generation.svg')


# ---------------------------------------------------------------- populations over time
def snapshots(D):
    S = D['snapshots']
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.8), sharey=True)
    xs = np.linspace(0, 1, 200)
    for ax, ops, title in zip(axes, ['reference', 'basic'], ['(a) reference operators', '(b) basic operators']):
        ax.plot(xs, 1 - np.sqrt(xs), color=C.text, lw=1.2, ls='--', zorder=1)
        for k, g in enumerate(['0', '10', '50', '250']):
            F = np.array(S[ops][g])
            ax.scatter(F[:, 0], F[:, 1], s=12, marker=MARK[k], color=C.series[k], lw=0, zorder=2 + k,
                       label=f'generation {g}')
        ax.set_title(title, fontsize=11)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(0, 6.5)
        ax.set_xlabel('f1')
    axes[0].set_ylabel('f2')
    axes[0].text(0.03, 0.15, 'front', color=C.text, fontsize=10)
    axes[1].legend(loc='upper right', fontsize=10, markerscale=1.6, handletextpad=0.2)
    fig.tight_layout()
    done(fig, 'zdt1-populations.svg')


def convergence(D):
    V = D['convergence']['variants']
    g = np.array(D['convergence']['gens'])
    fig, ax = new(7, 3.8)
    labels = {'reference': 'reference', 'basic': 'basic', 'basic+exchange': 'basic with exchange'}
    ypos = {}
    for k, ops in enumerate(['reference', 'basic', 'basic+exchange']):
        med, q1, q3 = (np.array(V[ops][s]) for s in ('median', 'q1', 'q3'))
        ax.fill_between(g, q1, q3, color=C.series[k], alpha=0.22, lw=0)
        ax.plot(g, med, color=C.series[k], ls=LS[k], lw=1.8)
        ypos[ops] = med[-1]
    ax.set_yscale('log')
    ax.set_xlim(0, 285)
    ax.set_xlabel('generation')
    ax.set_ylabel('GD of the first front (log scale)')
    for k, ops in enumerate(['reference', 'basic', 'basic+exchange']):
        y = ypos[ops] * (1.5 if ops == 'reference' else (0.62 if ops == 'basic+exchange' else 1))
        ax.text(252, y, labels[ops], color=C.series[k], fontsize=10, va='center')
    done(fig, 'gd-by-generation.svg')


def sbx(D):
    S = D['sbx']
    p1, p2 = np.array(S['p1']), np.array(S['p2'])
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.7), sharey=True)
    for ax, key, title in zip(axes, ['basic', 'basic+exchange'], ['(a) basic SBX', '(b) SBX with exchange']):
        Cs = np.array(S[key]['children'])
        ax.scatter(Cs[:, 0], Cs[:, 1], s=8, color=C.series[0], alpha=0.45, lw=0, zorder=2)
        for p, nm, dx in [(p1, 'p1', 0.03), (p2, 'p2', 0.03)]:
            ax.scatter(*p, s=110, marker='X', color=C.series[1], edgecolor=C.bg, lw=0.8, zorder=4)
            ax.annotate(nm, p, (p[0] + dx, p[1] + 0.05), fontsize=11, color=C.text)
        ax.add_patch(plt.Rectangle((0.2, 0.2), 0.5, 0.5, fill=False, ec=C.muted, ls=':', lw=1))
        q = S[key]['quadrants']
        ax.text(0.03, 0.03, f"near p1 in both: {q['near p1 in both']:.0%}\n"
                f"near p2 in one or both: {1 - q['near p1 in both']:.0%}", fontsize=10, color=C.text)
        ax.set_xlim(0, 0.95)
        ax.set_ylim(0, 0.95)
        ax.set_aspect('equal')
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('x1')
    axes[0].set_ylabel('x2')
    fig.tight_layout()
    done(fig, 'sbx-children.svg')


def main():
    nine_points()
    with open(os.path.join(EVO, 'data', 'nsga2_trace.json')) as fh:
        D = json.load(fh)
    one_generation(D['one_generation'])
    snapshots(D['convergence'])
    convergence(D)
    sbx(D)


if __name__ == '__main__':
    main()
