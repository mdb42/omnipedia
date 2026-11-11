"""Figures for /library/k-nearest-neighbors.

Reads tools/experiments/data-science/data/k-nearest-neighbors.json
(run tools/experiments/data-science/k-nearest-neighbors.py first).
Run:  python tools/figures/k-nearest-neighbors.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'k-nearest-neighbors'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def toy():
    t = D['toy']
    q = t['q']
    rows = t['rows']
    fig, ax = new(5.6, 5.0)
    for k, ls in [(3, '--'), (5, ':')]:
        r = rows[k - 1]['euc']
        ax.add_patch(plt.Circle(q, r + 0.03, fill=False, color=C.muted, ls=ls, lw=1.2))
        ax.text(q[0] - 0.3, q[1] + r + 0.08, f'k = {k}', color=C.muted, fontsize=10, ha='right')
    for r in rows:
        col, mk = (C.series[0], 'o') if r['cls'] == 'A' else (C.series[1], '^')
        ax.scatter(*r['x'], s=80, color=col, marker=mk, edgecolors=C.bg, zorder=3)
        ax.text(r['x'][0] + 0.15, r['x'][1] + 0.15, str(r['i']), fontsize=10, color=C.text)
    ax.scatter(*q, s=120, marker='*', color=C.text, zorder=4)
    ax.text(q[0] + 0.15, q[1] - 0.35, 'query', fontsize=10, color=C.text)
    ax.text(-0.3, 7.0, '● class A   ▲ class B', fontsize=10, color=C.text)
    ax.set_xlim(-0.5, 7)
    ax.set_ylim(-0.5, 7.4)
    ax.set_aspect('equal')
    ax.set_xlabel('$x_1$')
    ax.set_ylabel('$x_2$')
    out(fig, 'toy-neighbors.svg')


def regions():
    g = D['regions']
    x, y = np.array(g['x']), np.array(g['y'])
    X, Y = np.meshgrid(x, y)
    tr, lab = np.array(g['train']), np.array(g['lab'])
    from matplotlib.colors import ListedColormap
    fig, axes = new(8.0, 4.2, ncols=2, sharey=True)
    for ax, k in zip(axes, (1, 101)):
        R = np.array(g[f'k{k}'], float)
        ax.contourf(X, Y, R, levels=[-0.5, 0.5, 1.5], cmap=ListedColormap(['#16243a', '#3a2216']), zorder=0)
        ax.contour(X, Y, np.array(g['bayes']), levels=[0.5], colors=[C.text], linewidths=1.4, linestyles='--')
        for c, (col, mk) in enumerate([(C.series[0], 'o'), (C.series[1], '^')]):
            m = lab == c
            ax.scatter(tr[m, 0], tr[m, 1], s=10, color=col, marker=mk, linewidths=0)
        te = D['curve']['one_te'][D['curve']['k'].index(k)]
        tr_e = D['curve']['one_tr'][D['curve']['k'].index(k)]
        ax.set_title(f'k = {k}: training error {tr_e:.3f}, test {te:.3f}', fontsize=11)
        ax.set_xlim(x[0], x[-1])
        ax.set_ylim(y[0], y[-1])
        ax.set_xlabel('$x_1$')
        ax.grid(False)
    axes[0].set_ylabel('$x_2$')
    fig.tight_layout()
    out(fig, 'knn-regions.svg')


def curve():
    c = D['curve']
    k = np.array(c['k'])
    fig, ax = new(6.8, 3.9)
    ax.plot(k, c['te'], color=C.series[0], label='test, equal votes')
    ax.plot(k, c['wt'], color=C.series[3], ls='--', label='test, distance-weighted')
    ax.plot(k, c['tr'], color=C.series[2], ls='-.', label='training, equal votes')
    ax.axhline(c['bayes'], color=C.text, lw=1, ls=':')
    ax.text(1.1, c['bayes'] - 0.018, f'Bayes error {c["bayes"]:.4f}', fontsize=10, color=C.text)
    ax.set_xscale('log')
    ax.set_xlabel('number of neighbors k (log scale)')
    ax.set_ylabel('error rate')
    ax.set_ylim(0, 0.32)
    ax.legend(loc='lower right', fontsize=10, framealpha=0.85, facecolor=C.surface)
    out(fig, 'error-vs-k.svg')


def curse():
    fig, (a1, a2) = new(8.0, 3.6, ncols=2)
    r = np.linspace(0.001, 1, 400)
    for i, p in enumerate((1, 2, 3, 10)):
        a1.plot(r, r ** (1 / p), color=C.series[i])
        yl = {1: 0.5, 2: 0.62 ** 0.5 - 0.09, 3: 0.62 ** (1 / 3) + 0.025, 10: 0.62 ** 0.1 + 0.025}[p]
        a1.text(0.6, yl, f'p = {p}', color=C.series[i], fontsize=10)
    a1.set_xlabel('fraction of the data captured, r')
    a1.set_ylabel('edge length of the sub-cube')
    a1.set_xlim(0, 0.7)
    a1.set_ylim(0, 1.02)
    con = D['contrast']
    ps = sorted(int(p) for p in con)
    a2.plot(ps, [con[str(p)][1] for p in ps], marker='o', color=C.series[0])
    a2.set_xscale('log')
    a2.set_yscale('log')
    a2.set_xlabel('dimension p (log scale)')
    a2.set_ylabel('farthest / nearest distance')
    for p in (1, 10, 1000):
        a2.text(p * 1.15, con[str(p)][1] * 1.08, f'{con[str(p)][1]:,.0f}' if con[str(p)][1] > 100 else f'{con[str(p)][1]:.3g}', fontsize=10, color=C.text)
    fig.tight_layout()
    out(fig, 'curse.svg')


def noise():
    n = D['noise']
    m = sorted(int(v) for v in n)
    fig, ax = new(6.4, 3.4)
    ax.plot(m, [n[str(v)][0] for v in m], marker='o', color=C.series[0], label='5 nearest neighbors')
    ax.plot(m, [n[str(v)][1] for v in m], marker='s', color=C.series[1], ls='--', label='logistic regression')
    ax.set_xlabel('pure-noise inputs added to the 13 wine measurements')
    ax.set_ylabel('10-fold CV accuracy')
    ax.legend(loc='lower left', fontsize=10, framealpha=0.85, facecolor=C.surface)
    out(fig, 'noise-inputs.svg')


toy()
regions()
curve()
curse()
noise()
