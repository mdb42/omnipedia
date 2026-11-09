"""Figures for the article escaping-local-optima.

Data come from tools/experiments/evolution/escaping_examples.py (acceptance probabilities,
the exact annealing chain on the 1-D landscape, the instrumented kroA100 annealing run, the
12-city tabu trace, and the 8-queens restart trials). The exact chain takes about 90 s.

Run: python tools/figures/escaping-local-optima.py [png-dir]
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EVO = os.path.join(HERE, '..', 'experiments', 'evolution')
sys.path.insert(0, HERE)
sys.path.insert(0, EVO)
from wikifig import plt, C, new, save  # noqa: E402
import escaping_examples as ex  # noqa: E402
from hill_climbing_examples import LANDSCAPE_1D  # noqa: E402

SLUG = 'escaping-local-optima'
PNG = sys.argv[1] if len(sys.argv) > 1 else None
LS = ['-', '--', '-.', ':']
MK = ['o', 's', '^', 'D']


def done(fig, name):
    if PNG:
        fig.savefig(os.path.join(PNG, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight', pad_inches=0.08)
    save(fig, SLUG, name)


# ---------------------------------------------------------------- acceptance
def acceptance():
    T = np.logspace(0, 3.3, 300)
    fig, ax = new(7, 3.6)
    for k, d in enumerate(ex.DELTAS):
        ax.plot(T, np.exp(-d / T), color=C.series[k], ls=LS[k], label=f'Δ = {d}')
        ax.plot(ex.TEMPS, [math.exp(-d / t) for t in ex.TEMPS], ls='none', marker=MK[k],
                color=C.series[k], ms=6)
        Tl = d / math.log(2)
        ax.text(Tl * 1.08, 0.5, f'Δ = {d}', color=C.series[k], fontsize=10.5, va='top')
    ax.set_xscale('log')
    ax.set_xlim(1, 2000)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('temperature T (log scale)')
    ax.set_ylabel('probability of accepting\na move that worsens by Δ')
    fig.tight_layout()
    done(fig, 'acceptance.svg')


# ---------------------------------------------------------------- SA run on kroA100
def sa_run():
    rows, best = ex.sa_trace()
    r = np.array(rows, float)
    step = r[:, 0] / 1e6
    fig, axes = plt.subplots(3, 1, figsize=(7, 6.2), sharex=True)
    a, b, c = axes
    a.plot(step, r[:, 1], color=C.series[0])
    a.set_yscale('log')
    a.set_ylabel('temperature T')
    a.set_yticks([1, 3, 10, 30, 100])
    a.set_yticklabels(['1', '3', '10', '30', '100'])
    b.plot(step, r[:, 2] / 1000, color=C.series[1], ls='--', label='current tour')
    b.plot(step, r[:, 3] / 1000, color=C.series[2], label='best so far')
    b.axhline(21.282, color=C.muted, ls=(0, (1, 2)), lw=1)
    b.text(1.98, 21.282 - 0.2, 'optimum', color=C.muted, fontsize=10, ha='right', va='top')
    b.set_ylim(20.5, 27)
    b.set_ylabel('length (thousands)')
    b.text(0.12, 25.6, 'current', color=C.series[1], fontsize=10.5)
    b.text(0.33, 22.6, 'best so far', color=C.series[2], fontsize=10.5)
    c.plot(step, 100 * r[:, 4], color=C.series[3])
    c.set_ylim(0, 1.4)
    c.set_yticks([0, 0.5, 1.0])
    c.set_yticklabels(['0%', '0.5%', '1%'])
    c.set_ylabel('worsening moves\naccepted')
    c.set_xlabel('step (millions); each point summarizes 20,000 steps')
    fig.align_ylabels(axes)
    fig.tight_layout()
    done(fig, 'sa-run.svg')
    return rows, best


# ---------------------------------------------------------------- Hajek on the 1-D landscape
def depth_figure():
    f = LANDSCAPE_1D
    x = np.arange(len(f))
    fig, ax = new(7, 3.3)
    ax.plot(x, f, color=C.text, lw=1.6, marker='o', ms=2.8)
    # depth arrows: local max at 8 (11) down to 5 at 14; flat max (18) down to 15 at 42;
    # edge max at 60 (16) down to 12 at 56
    for (xm, top, xv, low, lab, k) in ((8, 11, 14, 5, 'depth 6', 0), (47.5, 18, 42, 15, 'depth 3', 1),
                                       (60, 16, 56, 12, 'depth 4', 2)):
        col = C.series[k]
        ax.plot([xm, xv], [top, top], color=col, lw=1, ls=(0, (2, 2)))
        ax.annotate('', (xv, low), (xv, top), arrowprops=dict(arrowstyle='<->', color=col, lw=1.5,
                                                               shrinkA=0, shrinkB=0))
        # label under the valley floor, where no part of the curve runs
        ax.text(xv, low - 0.9, lab, color=col, fontsize=10.5, va='top', ha='center')
    ax.text(36, 21.8, 'global maximum', ha='center', fontsize=10.5, color=C.text)
    ax.set_xlim(-1, 61)
    ax.set_ylim(0, 24)
    ax.set_xlabel('state x')
    ax.set_ylabel('f(x)')
    fig.tight_layout()
    done(fig, 'depths-1d.svg')


def schedules():
    res = ex.chain_results()
    names = list(ex.SCHEDULES)
    labels = {'log c=6': 'logarithmic, c = 6 = d*', 'log c=2': 'logarithmic, c = 2 < d*',
              'geometric 10 to 0.1': 'geometric, 10 to 0.1', 'fixed T=0.5': 'fixed T = 0.5'}
    fig, (a, b) = plt.subplots(1, 2, figsize=(7, 3.7))
    ks = np.array(ex.CHECKS_1D)
    for i, nm in enumerate(names):
        T = [ex.SCHEDULES[nm](int(k)) for k in ks]
        a.plot(ks, T, color=C.series[i], ls=LS[i])
        b.plot(ks, [res[nm][int(k)][36] for k in ks], color=C.series[i], ls=LS[i], marker=MK[i],
               markevery=4, ms=5, label=labels[nm])
    a.set_xscale('log')
    a.set_yscale('log')
    a.set_xlabel('step k')
    a.set_ylabel('temperature T_k')
    a.set_title('(a) schedules', fontsize=11)
    b.set_xscale('log')
    b.set_ylim(0, 1.02)
    b.set_xlabel('step k')
    b.set_ylabel('P(at the global maximum)')
    b.set_title('(b) exact probability, uniform start', fontsize=11)
    fig.legend(*b.get_legend_handles_labels(), loc='lower center', ncol=2, fontsize=9.5,
               bbox_to_anchor=(0.5, -0.02), handlelength=3)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    done(fig, 'schedules-1d.svg')
    return res


# ---------------------------------------------------------------- tabu trace
def tabu_fig():
    D, t0, start, rows3 = ex.tabu_example(ex.TABU_TENURE, 12)
    rows0 = ex.tabu_example(0, 12)[3]
    L0 = ex.tour_len(D, start)
    opt = ex.held_karp(D)
    fig, ax = new(7, 3.4)
    for k, (rows, lab) in enumerate(((rows0, 'tenure 0 (no memory)'), (rows3, 'tenure 3'))):
        its = [0] + [r['it'] for r in rows]
        ls = [L0] + [r['length'] for r in rows]
        ax.plot(its, ls, color=C.series[k], ls=LS[k], marker=MK[k], ms=5)
        ax.text(12.3, ls[-1] + (0 if k else -8), lab, color=C.series[k], fontsize=10.5, va='center')
    ax.axhline(opt, color=C.muted, lw=1, ls=(0, (1, 2)))
    ax.text(0.1, opt - 6, f'optimum {opt:,}', color=C.muted, fontsize=10, va='top')
    ax.text(0.1, L0 - 12, f'start: local\noptimum {L0:,}', color=C.muted, fontsize=10, va='top')
    ax.set_xlim(-0.3, 15.8)
    ax.set_ylim(opt - 60, max(r['length'] for r in rows3) + 40)
    ax.set_xticks(range(0, 13))
    ax.set_xlabel('iteration')
    ax.set_ylabel('tour length')
    fig.tight_layout()
    done(fig, 'tabu-trace.svg')


# ---------------------------------------------------------------- restarts
def restarts():
    out = ex.report_restarts()
    fig, ax = new(7, 3.6)
    ks = np.arange(1, 31)
    for i, sw in enumerate((0, 100)):
        p = ex.P_QUEENS[sw]
        runs = out[sw]
        ax.plot(ks, 1 - (1 - p) ** ks, color=C.series[i], ls=LS[i])
        ax.plot(ks, [np.mean(runs <= k) for k in ks], ls='none', marker=MK[i], color=C.series[i], ms=5,
                mfc='none', mew=1.3)
    ax.text(2.2, 0.92, 'up to 100 sideways\nmoves, p = 0.9428', color=C.series[1], fontsize=10.5, va='top')
    ax.text(10.5, 0.62, 'no sideways moves, p = 0.1402', color=C.series[0], fontsize=10.5)
    ax.text(29.5, 0.08, 'lines: 1 - (1 - p)^k\nmarkers: 10,000 restart trials', color=C.muted, fontsize=10,
            ha='right')
    ax.set_xlim(0, 30.5)
    ax.set_ylim(0, 1.08)
    ax.set_xlabel('number of climbs k')
    ax.set_ylabel('P(solved within k climbs)')
    fig.tight_layout()
    done(fig, 'restarts.svg')


# ---------------------------------------------------------------- double bridge
def double_bridge():
    n = 16
    ang = np.pi / 2 - np.linspace(0, 2 * np.pi, n + 1)[:-1]
    P = np.c_[np.cos(ang), np.sin(ang)]
    seg = {'A': range(0, 4), 'B': range(4, 8), 'C': range(8, 12), 'D': range(12, 16)}
    after = list(seg['A']) + list(seg['C']) + list(seg['B']) + list(seg['D'])
    before = list(range(n))
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.6))
    cols = {s: C.series[i] for i, s in enumerate('ABCD')}
    owner = {c: s for s, r in seg.items() for c in r}
    for ax, tour, title in ((axes[0], before, '(a) tour A B C D'), (axes[1], after, '(b) after the kick: A C B D')):
        for k in range(n):
            u, v = tour[k], tour[(k + 1) % n]
            same = owner[u] == owner[v]
            ax.plot(*P[[u, v]].T, color=cols[owner[u]] if same else C.text,
                    lw=2.2 if same else 1.4, ls='-' if same else (0, (3, 2)), zorder=1)
        for s, r in seg.items():
            ax.scatter(*P[list(r)].T, s=40, color=cols[s], zorder=3, marker=MK['ABCD'.index(s)])
            mid = P[list(r)].mean(axis=0) * 1.32
            ax.text(*mid, s, ha='center', va='center', fontsize=12, color=cols[s], fontweight='bold')
        ax.set_title(title, fontsize=11)
        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.set_aspect('equal')
        ax.axis('off')
    fig.text(0.5, 0.02, 'dashed: the four edges between segments; in (b) all four are new',
             ha='center', fontsize=10, color=C.muted)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    done(fig, 'double-bridge.svg')


if __name__ == '__main__':
    acceptance()
    depth_figure()
    tabu_fig()
    double_bridge()
    restarts()
    sa_run()
    schedules()
