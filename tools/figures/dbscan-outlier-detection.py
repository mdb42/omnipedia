"""Figures for /library/dbscan-outlier-detection.

Reads tools/experiments/data-science/data/dbscan-outlier-detection.json
(run tools/experiments/data-science/dbscan-outlier-detection.py first).
Run:  python tools/figures/dbscan-outlier-detection.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'dbscan-outlier-detection'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
MK = ['o', '^', 's', 'D', 'v', 'P', 'X', '*']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def clusters(ax, X, L, s=12):
    X, L = np.array(X), np.array(L)
    for c in sorted(set(L.tolist()) - {-1}):
        m = L == c
        ax.scatter(X[m, 0], X[m, 1], s=s, color=C.series[c % 8], marker=MK[c % 8], linewidths=0, alpha=0.85)
    m = L == -1
    if m.any():
        ax.scatter(X[m, 0], X[m, 1], s=s * 2.2, marker='x', color=C.text, linewidths=1.2, zorder=4)


def toy():
    t = D['toy']
    A, lab, kind, eps = np.array(t['xy']), t['labels'], t['kind'], t['eps']
    fig, ax = new(6.6, 4.6)
    for (x, y), k, kd in zip(A, lab, kind):
        if kd == 'core':
            ax.add_patch(plt.Circle((x, y), eps, fill=False, color=C.muted, lw=0.8, ls=':'))
    style = {'core': dict(marker='o', s=90, color=C.series[0]),
             'border': dict(marker='s', s=80, color=C.series[1]),
             'noise': dict(marker='x', s=90, color=C.text)}
    for (x, y), k, kd in zip(A, lab, kind):
        ax.scatter(x, y, zorder=3, linewidths=1.6 if kd == 'noise' else 0, **style[kd])
        ax.text(x + 0.13, y + 0.13, k, fontsize=11, color=C.text, zorder=4)
    ax.text(-1.4, 5.35, '●  core    ■  border    ✕  noise      dotted circles: radius Eps = 1.5 around core points',
            fontsize=9.5, color=C.text)
    ax.set_xlim(-1.6, 7.6)
    ax.set_ylim(-0.7, 5.7)
    ax.set_aspect('equal')
    ax.set_xlabel('$x_1$')
    ax.set_ylabel('$x_2$')
    out(fig, 'toy.svg')


def shapes():
    s = D['shapes']
    fig, axes = new(8.0, 6.4, nrows=2, ncols=2)
    for r, nm in enumerate(('moons', 'rings')):
        X = s[nm]['X']
        clusters(axes[r, 0], X, s[nm]['km'], s=8)
        clusters(axes[r, 1], X, s[nm]['db'], s=8)
        axes[r, 0].set_title(f'{nm}: k-means, k = 2', fontsize=11)
        axes[r, 1].set_title(f'{nm}: DBSCAN, Eps = 0.2, MinPts = 4', fontsize=11)
        for a in axes[r]:
            a.set_aspect('equal')
            a.set_xticks([])
            a.set_yticks([])
            a.grid(False)
    fig.tight_layout()
    out(fig, 'shapes.svg')


def kdist():
    f = D['faithful']
    k4, k8 = np.array(f['kd4']), np.array(f['kd8'])
    i = np.arange(1, len(k4) + 1)
    fig, ax = new(6.8, 3.6)
    ax.plot(i, k4, color=C.series[0], label='3rd nearest neighbor (MinPts = 4)')
    ax.plot(i, k8, color=C.series[1], ls='--', label='7th nearest neighbor (MinPts = 8)')
    ax.axhline(f['eps'], color=C.text, lw=1, ls=':')
    ax.text(150, f['eps'] + 0.015, f'Eps = {f["eps"]}', fontsize=10, color=C.text)
    ax.set_xscale('log')
    ax.set_xlabel('eruptions, sorted by distance (rank, log scale)')
    ax.set_ylabel('distance (standardized units)')
    ax.legend(loc='lower left', fontsize=10, framealpha=0.85, facecolor=C.surface)
    out(fig, 'faithful-kdist.svg')


def faithful():
    f = D['faithful']
    F, L = np.array(f['F']), np.array(f['labels'])
    fig, ax = new(6.4, 4.2)
    clusters(ax, F, L, s=14)
    j = np.where(L == -1)[0]
    for k in j:
        ax.annotate(f'{F[k, 0]:.3g} min eruption,\n{F[k, 1]:.0f} min wait: noise', xy=F[k], xytext=(F[k, 0] - 0.15, F[k, 1] + 14),
                    fontsize=10, color=C.text, ha='center', arrowprops=dict(arrowstyle='-', color=C.muted, lw=1))
    ax.set_xlabel('eruption time (minutes)')
    ax.set_ylabel('waiting time to next eruption (minutes)')
    out(fig, 'faithful-dbscan.svg')


def density():
    d = D['density']
    X = d['X']
    fig, axes = new(8.4, 3.4, ncols=2, sharey=True)
    for a, eps in zip(axes, ('0.2', '0.5')):
        clusters(a, X, d['L'][eps], s=8)
        a.set_title(f'Eps = {eps}', fontsize=11)
        a.set_aspect('equal')
        a.set_xlabel('$x_1$')
    axes[0].set_ylabel('$x_2$')
    fig.tight_layout()
    out(fig, 'density.svg')


toy()
shapes()
kdist()
faithful()
density()
