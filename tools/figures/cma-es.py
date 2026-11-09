"""Figures for /wiki/cma-es.

  snapshots.svg     the 2-D rotated ellipse run of the demo (seed 1, cmaes_2d.py) at six generations
  path-length.svg   |p_sigma| / E|N(0,I)| on the sphere (n = 10, seed 0), from a good and from a
                    far too small sigma0, and under random selection (cmaes_components.py, part B)
  learned-axes.svg  the principal axis lengths of C on the ellipsoid (n = 10, seed 0; part C)

Run: python tools/figures/cma-es.py [png-dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from cmaes_2d import CMA2, f_value, FUNCS  # noqa: E402
from cmaes_components import trace_sphere_path, trace_random_selection, trace_ellipsoid_axes  # noqa: E402

SLUG = 'cma-es'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def ellipse_pts(m, sigma, B, D, k=1.0):
    t = np.linspace(0, 2 * np.pi, 120)
    c = np.array([D[0] * np.cos(t), D[1] * np.sin(t)]) * k
    B = np.array(B)
    return np.array(m)[:, None] + sigma * (B @ c)


def snapshots():
    es = CMA2('ellipse', 1)
    show = {1, 3, 6, 12, 25, 45}
    states = []
    trail = [list(es.m)]
    for g in range(1, 46):
        before = (list(es.m), es.sigma, [r[:] for r in es.B], tuple(es.D))
        d = es.step()
        trail.append(list(es.m))
        if g in show:
            states.append((g, before, d, list(es.m), es.sigma, [r[:] for r in es.B], tuple(es.D), list(trail)))
    fig, axes = new(7.0, 5.0, nrows=2, ncols=3)
    for ax, (g, before, d, m, sigma, B, D, tr) in zip(axes.flat, states):
        if g <= 6:
            v = (-3, 3, -3, 3)
        else:
            h = 4 * sigma * D[0]
            v = (m[0] - h, m[0] + h, m[1] - h, m[1] + h)
        xs = np.linspace(v[0], v[1], 160)
        ys = np.linspace(v[2], v[3], 160)
        X, Y = np.meshgrid(xs, ys)
        Fv = np.vectorize(lambda a, b: f_value('ellipse', (a, b)))(X, Y)
        lo, hi = np.log10(Fv.min() + 1e-300), np.log10(Fv.max())
        levels = 10 ** (lo + (hi - lo) * (np.arange(9) + 0.5) / 9)
        ax.contour(X, Y, Fv, levels=levels, colors=C.muted, linewidths=0.6, alpha=0.6)
        tr = np.array(tr)
        if g <= 6:
            ax.plot(tr[:, 0], tr[:, 1], color=C.accent, lw=1, alpha=0.8)
        e0 = ellipse_pts(before[0], before[1], before[2], before[3])
        ax.plot(e0[0], e0[1], color=C.series[0], lw=1.2, ls='--')
        Xs = np.array(d['X'])
        sel = d['sel']
        rej = [k for k in range(len(Xs)) if k not in sel]
        ax.scatter(Xs[rej, 0], Xs[rej, 1], s=14, facecolors='none', edgecolors=C.muted, linewidths=1)
        ax.scatter(Xs[sel, 0], Xs[sel, 1], s=16, color=C.series[1], zorder=3)
        e1 = ellipse_pts(m, sigma, B, D)
        ax.plot(e1[0], e1[1], color=C.series[0], lw=1.8)
        ax.plot([m[0]], [m[1]], 'o', color=C.series[2], ms=4, zorder=4)
        ax.set_xlim(v[0], v[1])
        ax.set_ylim(v[2], v[3])
        ax.set_aspect('equal')
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        zoom = '' if g <= 6 else f', zoom ×{6 / (v[1] - v[0]):.0f}'
        ax.set_title(f'generation {g}{zoom}\naxis ratio {D[0] / D[1]:.1f}', fontsize=10)
    fig.tight_layout()
    out(fig, 'snapshots.svg')


def path_length():
    a = trace_sphere_path()
    b = trace_sphere_path(sigma0=1.2e-3)
    r = trace_random_selection()
    fig, (a1, a2) = new(7.0, 5.6, nrows=2)
    g = np.arange(1, 151)
    a1.axhline(1, color=C.muted, lw=1, ls=':')
    a1.plot(g, a['ratio'], color=C.series[0], lw=1.5)
    a1.plot(g, b['ratio'], color=C.series[1], lw=1.5, ls='--')
    a1.text(149, 0.06, 'σ₀ = 1.2: path shorter than random, σ shrinks', color=C.series[0], fontsize=10, ha='right', va='bottom')
    a1.text(14, 2.25, 'σ₀ = 0.0012: path longer than random, σ grows', color=C.series[1], fontsize=10)
    a1.text(150, 1.04, 'random-selection level', color=C.muted, fontsize=10, ha='right', va='bottom')
    a1.set_ylim(0, 2.6)
    a1.set_xlim(0, 150)
    a1.set_xlabel('generation')
    a1.set_ylabel('|p_σ| / E|N(0, I)|')
    a1.set_title('Sphere, n = 10, seed 0', fontsize=11)
    gg = np.arange(1, 1001)
    a2.axhline(1, color=C.muted, lw=1, ls=':')
    a2.plot(gg, r['ratio'], color=C.series[2], lw=0.9)
    a2.set_ylabel('|p_σ| / E|N(0, I)|', color=C.series[2])
    a2.set_ylim(0, 2.6)
    a3 = a2.twinx()
    a3.plot(np.arange(0, 1001), np.log10(r['sigma']), color=C.series[3], lw=1.6, ls='--')
    a3.set_ylabel('log10 σ', color=C.series[3])
    a3.grid(False)
    a3.spines['right'].set_visible(True)
    a3.set_ylim(-2, 3)
    a2.set_xlim(0, 1000)
    a2.set_xlabel('generation')
    a2.set_title('Random selection: path ratio (solid) and log10 σ (dashed)', fontsize=11)
    fig.tight_layout()
    out(fig, 'path-length.svg')


def learned_axes():
    t = trace_ellipsoid_axes()
    D = np.log10(t['D'])
    g = np.arange(len(D))
    shape = D - D.mean(axis=1, keepdims=True)
    fig, (a1, a2) = new(7.0, 5.4, nrows=2, sharex=True)
    for i in range(10):
        a1.plot(g, shape[:, i], color=C.seq[i], lw=1.3)
        a1.plot([g[-1] + 12], [1.5 - 3 * i / 9], marker='<', color=C.seq[i], ms=6, clip_on=False)
    a1.set_ylabel('log10 (axis / geometric mean)')
    a1.set_title('CMA-ES on the ellipsoid, n = 10, seed 0: the ten principal axes of C', fontsize=11)
    a1.set_ylim(-1.9, 1.9)
    a2.plot(g[1:], np.log10(t['fbest']), color=C.series[1], lw=1.6, ls='--')
    a2.plot(g, np.log10(t['sigma']), color=C.series[0], lw=1.6)
    a2.plot(g, D[:, 0] - D[:, -1], color=C.series[2], lw=1.6, ls='-.')
    a2.text(120, 4.6, 'best f of the generation', color=C.series[1], fontsize=10)
    a2.text(380, 3.3, 'log10 (longest / shortest axis)', color=C.series[2], fontsize=10)
    a2.text(30, -2.6, 'step size σ', color=C.series[0], fontsize=10)
    a2.set_ylabel('log10')
    a2.set_xlabel('generation (10 evaluations each)')
    a2.set_xlim(0, g[-1] + 12)
    fig.tight_layout()
    out(fig, 'learned-axes.svg')


if __name__ == '__main__':
    snapshots()
    path_length()
    learned_axes()
