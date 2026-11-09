"""Figures for the article multi-objective-evolutionary-algorithms.

spread-comparison.svg reads tools/experiments/evolution/data/moea_comparison.json (written by
moea_comparison.py); the other figures recompute their data with the functions of
many_objective.py.

Run: python tools/figures/multi-objective-evolutionary-algorithms.py [png-dir]
"""
import json
import os
import sys
from math import comb

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EVO = os.path.join(HERE, '..', 'experiments', 'evolution')
sys.path.insert(0, HERE)
sys.path.insert(0, EVO)
from wikifig import plt, C, new, save  # noqa: E402
import many_objective as mo  # noqa: E402

SLUG = 'multi-objective-evolutionary-algorithms'
PNG = sys.argv[1] if len(sys.argv) > 1 else None
MARK = ['o', 's', '^']


def done(fig, name):
    if PNG:
        fig.savefig(os.path.join(PNG, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight', pad_inches=0.08)
    save(fig, SLUG, name)


def front_curve(prob, x):
    return 1 - np.sqrt(x) if prob == 'ZDT1' else 1 - x ** 2


def spread_comparison():
    with open(os.path.join(EVO, 'data', 'moea_comparison.json')) as fh:
        D = json.load(fh)
    W = np.array(D['weights'])
    algs = ['NSGA-II', 'MOEA/D', 'IBEA']
    fig, axes = plt.subplots(2, 3, figsize=(7, 5.2), sharex=True, sharey=True)
    xs = np.linspace(0, 1, 300)
    for r, prob in enumerate(['ZDT1', 'ZDT2']):
        for c, an in enumerate(algs):
            ax = axes[r, c]
            ax.plot(xs, front_curve(prob, xs), color=C.muted, lw=1, ls='--', zorder=1)
            if an == 'MOEA/D':
                # Tchebycheff optimum for weight w lies on the ray from z* (about the origin) with
                # direction (1/w1, 1/w2); draw the rays of the interior weights
                for w in W:
                    if w.min() == 0:
                        continue
                    d = np.array([1 / w[0], 1 / w[1]])
                    d = d / d.max() * 1.2
                    ax.plot([0, d[0]], [0, d[1]], color=C.grid, lw=0.8, zorder=0)
            F = np.array(D[prob][an]['front'])
            ax.scatter(F[:, 0], F[:, 1], s=22, marker=MARK[c], color=C.series[c], zorder=3,
                       edgecolor=C.bg, lw=0.4)
            st = D[prob][an]['stats']
            ax.text(0.97, 0.97, f"{len(F)} points\nHV {st['HV'][1]:.3f}", transform=ax.transAxes,
                    ha='right', va='top', fontsize=10, color=C.text)
            ax.set_xlim(-0.03, 1.08)
            ax.set_ylim(-0.03, 1.08)
            ax.set_aspect('equal')
            if r == 0:
                ax.set_title(an, fontsize=11)
            if r == 1:
                ax.set_xlabel('f1')
        axes[r, 0].set_ylabel(f'{prob}: f2')
    fig.tight_layout()
    done(fig, 'spread-comparison.svg')


def nondominated_fraction():
    Ms = [2, 3, 5, 10, 15]
    med, q1, q3 = [], [], []
    for M in Ms:
        fr = [mo.nondominated_mask(np.random.default_rng(s).random((mo.N, M))).mean() for s in range(mo.RUNS)]
        a, b, c = np.percentile(fr, [25, 50, 75])
        q1.append(a)
        med.append(b)
        q3.append(c)
    Mx = np.arange(1, 16)
    exact = [mo.expected_maxima(mo.N, int(M)) / mo.N for M in Mx]
    fig, ax = new(7, 3.6)
    ax.plot(Mx, exact, color=C.series[0], lw=1.6, label='exact expectation', zorder=2)
    med, q1, q3 = map(np.array, (med, q1, q3))
    ax.errorbar(Ms, med, yerr=[med - q1, q3 - med], fmt='s', color=C.series[1], ms=6, capsize=3,
                lw=1.2, zorder=3, label='30 samples: median and IQR')
    for M, m in zip(Ms, med):
        ax.annotate(f'{m:.2f}', (M, m), (M + 0.25, m - 0.06), fontsize=10, color=C.text)
    ax.set_xlabel('number of objectives M')
    ax.set_ylabel('non-dominated fraction')
    ax.set_xticks([1, 2, 3, 5, 10, 15])
    ax.set_ylim(0, 1.05)
    ax.set_xlim(0.5, 15.8)
    ax.legend(loc='lower right')
    done(fig, 'nondominated-fraction.svg')


def reference_points():
    fig = plt.figure(figsize=(7, 4.3))
    # barycentric projection of the simplex w1 + w2 + w3 = 1 into the plane
    corners = np.array([[0, 0], [1, 0], [0.5, np.sqrt(3) / 2]])

    def proj(Wt):
        return Wt @ corners

    for k, (p, title) in enumerate([(12, f'M = 3, p = 12: H = {comb(14, 12)}'),
                                    (2, f'M = 3, p = 2: H = {comb(4, 2)}')]):
        ax = fig.add_subplot(1, 2, k + 1)
        Wt = mo.das_dennis(3, p)
        P = proj(Wt)
        tri = np.vstack([corners, corners[:1]])
        ax.plot(tri[:, 0], tri[:, 1], color=C.muted, lw=1)
        inner = np.all(Wt > 0, axis=1)
        ax.scatter(P[~inner, 0], P[~inner, 1], s=22, marker='o', color=C.series[1], zorder=3,
                   label=f'on the boundary ({(~inner).sum()})')
        if inner.any():
            ax.scatter(P[inner, 0], P[inner, 1], s=22, marker='s', color=C.series[0], zorder=3,
                       label=f'strictly inside ({inner.sum()})')
        for (x, y), lab, ha, dy in zip(corners, ['w = (1, 0, 0)', 'w = (0, 1, 0)', 'w = (0, 0, 1)'], ['right', 'left', 'center'],
                                        [-0.07, -0.07, 0.04]):
            ax.text(x + (-0.03 if ha == 'right' else (0.03 if ha == 'left' else 0)), y + dy, lab,
                    ha=ha, fontsize=10, color=C.text)
        if p == 2:
            for w, (x, y) in zip(Wt, P):
                if w.max() == 1:
                    continue
                if y == 0:
                    tx, ty, ha = x, y - 0.1, 'center'
                elif x < 0.5:
                    tx, ty, ha = x - 0.05, y, 'right'
                else:
                    tx, ty, ha = x + 0.05, y, 'left'
                ax.annotate('(' + ', '.join(f'{v:g}' for v in w) + ')', (x, y), (tx, ty), fontsize=10,
                            color=C.text, ha=ha, va='center')
        ax.set_title(title, fontsize=11)
        ax.set_aspect('equal')
        ax.set_xlim(-0.42, 1.42)
        ax.set_ylim(-0.3, 1.0)
        ax.axis('off')
        ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.12), fontsize=10, ncol=1)
    fig.tight_layout()
    done(fig, 'reference-points.svg')


def main():
    spread_comparison()
    nondominated_fraction()
    reference_points()


if __name__ == '__main__':
    main()
