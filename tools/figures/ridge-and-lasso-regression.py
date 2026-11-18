"""Figures for /library/ridge-and-lasso-regression.

Reads tools/experiments/statistics/data/ridge-and-lasso-regression.json
(run tools/experiments/statistics/ridge-and-lasso-regression.py first).
Run:  python tools/figures/ridge-and-lasso-regression.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'ridge-and-lasso-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())
NAMES = D['names']
SHOW = {'BMI': 0, 'S5': 1, 'BP': 2, 'S1': 4, 'S2': 6, 'S3': 3, 'sex': 5}


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def paths():
    fig, (ax, az) = new(7.6, 4.0, ncols=2)
    for axis, kap, path, title in ((ax, D['ridge_kappa'], D['ridge_path'], 'ridge'),
                                   (az, D['lasso_kappa'], D['lasso_path'], 'lasso')):
        kap = np.array(kap)
        B = np.array(path)
        labels = []
        for j, nm in enumerate(NAMES):
            col = C.series[SHOW[nm]] if nm in SHOW else C.muted
            lw = 1.6 if nm in SHOW else 0.8
            axis.plot(kap, B[:, j], color=col, lw=lw)
            if nm in SHOW:
                labels.append([B[np.argmin(kap), j], nm, col])
        labels.sort()
        for i in range(1, len(labels)):           # keep labels at least 3.6 units apart
            labels[i][0] = max(labels[i][0], labels[i - 1][0] + 3.6)
        for yv, nm, col in labels:
            axis.text(kap.min() * 0.8, yv, nm, color=col, fontsize=10, ha='left', va='center')
        axis.set_xscale('log')
        axis.invert_xaxis()
        axis.axhline(0, color=C.grid, lw=0.8)
        axis.set_xlabel(r'$\kappa = \lambda/n$ (log scale), weaker to the right')
        axis.set_title(title, fontsize=11)
    ax.axvline(D['ridge_loo_kappa'], color=C.text, lw=0.8, ls=':')
    az.axvline(D['lasso_1se'], color=C.text, lw=0.8, ls=':')
    az.axvline(D['lasso_min'], color=C.text, lw=0.8, ls='--')
    ax.set_ylabel('coefficient (per standard deviation of input)')
    for axis in (ax, az):
        lo, hi = axis.get_xlim()
        axis.set_xlim(lo, hi / 30)
    fig.tight_layout()
    out(fig, 'coefficient-paths.svg')


def hoerl_kennard():
    fig, ax = new(6.4, 3.6)
    k = np.array(D['hk_kappa'])
    v, b2 = np.array(D['hk_var']), np.array(D['hk_bias2'])
    ax.plot(k, v + b2, color=C.series[0], lw=1.8)
    ax.plot(k, v, color=C.series[2], lw=1.3, ls='--')
    ax.plot(k, b2, color=C.series[1], lw=1.3, ls='-.')
    ax.text(2e-5, (v + b2)[0] * 1.03, 'total mean squared error', color=C.series[0], fontsize=10, va='bottom')
    ax.text(0.3, v[np.searchsorted(k, 0.3)] * 1.15, 'variance', color=C.series[2], fontsize=10)
    ax.text(0.3, b2[np.searchsorted(k, 0.3)] * 0.85, 'squared bias', color=C.series[1], fontsize=10, va='top')
    ax.axvline(D['hk_kstar'], color=C.text, lw=0.8, ls=':')
    ax.axvline(D['hk_bound'], color=C.series[3], lw=0.8)
    ax.text(D['hk_bound'] * 0.85, (v + b2).max() * 0.55, 'guaranteed\nimprovement\nbelow here', color=C.series[3],
            fontsize=10, ha='right')
    ax.set_xscale('log')
    ax.set_xlabel(r'penalty $\kappa = \lambda/n$ (log scale)')
    ax.set_ylabel('sum over the ten coefficients')
    fig.tight_layout()
    out(fig, 'hoerl-kennard.svg')


def geometry():
    """RSS contours for the two-input fit (BMI, BP) with the lasso diamond and ridge disk."""
    G = np.array(D['two']['G'])
    c = np.array(D['two']['c'])
    b_ols = np.linalg.solve(G, c)

    def rss(b):
        return b @ G @ b - 2 * b @ c

    # lasso solution of the constraint form with budget t, by the KKT path in two dimensions
    t = 15.0
    # bisection on lambda for |b_lasso(lambda)|_1 = t
    def lasso(lam):
        b = np.zeros(2)
        for _ in range(5000):
            for j in range(2):
                z = c[j] - G[j] @ b + G[j, j] * b[j]
                b[j] = np.sign(z) * max(abs(z) - lam, 0) / G[j, j]
        return b
    lo, hi = 0.0, np.abs(c).max()
    for _ in range(80):
        mid = (lo + hi) / 2
        if np.abs(lasso(mid)).sum() > t:
            lo = mid
        else:
            hi = mid
    bl = lasso(hi)
    lo, hi = 0.0, 1e7
    for _ in range(200):
        mid = (lo + hi) / 2
        br = np.linalg.solve(G + mid * np.eye(2), c)
        if np.linalg.norm(br) > t:
            lo = mid
        else:
            hi = mid
    br = np.linalg.solve(G + hi * np.eye(2), c)
    fig, axes = new(7.6, 3.9, ncols=2)
    gx = np.linspace(-20, 45, 300)
    gy = np.linspace(-20, 45, 300)
    XX, YY = np.meshgrid(gx, gy)
    Z = (G[0, 0] * XX ** 2 + 2 * G[0, 1] * XX * YY + G[1, 1] * YY ** 2 - 2 * (c[0] * XX + c[1] * YY))
    for ax, sol, title in ((axes[0], bl, 'lasso'), (axes[1], br, 'ridge')):
        levels = sorted({rss(sol) + d for d in (0.0,)} | {rss(b_ols) + (rss(sol) - rss(b_ols)) * f for f in (0.3, 1.8)})
        ax.contour(XX, YY, Z, levels=levels, colors=[C.series[2]], linewidths=1.0)
        if title == 'lasso':
            ax.fill([t, 0, -t, 0], [0, t, 0, -t], color=C.series[0], alpha=0.35, lw=0)
        else:
            th = np.linspace(0, 2 * np.pi, 300)
            ax.fill(t * np.cos(th), t * np.sin(th), color=C.series[0], alpha=0.35, lw=0)
        ax.plot(*b_ols, 'o', color=C.text, ms=4)
        ax.text(b_ols[0] + 1, b_ols[1] + 1, 'least squares', color=C.text, fontsize=10)
        ax.plot(*sol, 'o', color=C.series[1], ms=6)
        ax.text(sol[0] + 1.2, sol[1] - 2.5, f'({sol[0]:.1f}, {sol[1]:.1f})', color=C.series[1], fontsize=10)
        ax.axhline(0, color=C.grid, lw=0.8)
        ax.axvline(0, color=C.grid, lw=0.8)
        ax.set_aspect('equal')
        ax.set_xlim(-20, 45)
        ax.set_ylim(-20, 45)
        ax.set_xlabel('coefficient of BMI')
        ax.set_title(title, fontsize=11)
    axes[0].set_ylabel('coefficient of BP')
    fig.tight_layout()
    out(fig, 'constraint-geometry.svg')
    print('two-input: ols', b_ols, 'budget', t, 'lasso', bl, 'ridge', br)


if __name__ == '__main__':
    paths()
    hoerl_kennard()
    geometry()
