"""Figures for /library/single-layer-perceptron.

Reads tools/experiments/data-science/data/single-layer-perceptron.json
(run tools/experiments/data-science/single-layer-perceptron.py first).
Run:  python tools/figures/single-layer-perceptron.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.datasets import load_iris

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'single-layer-perceptron'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def line(ax, w, b, color, **kw):
    """Plot w0 x + w1 y + b = 0 on the current limits."""
    xs = np.linspace(*ax.get_xlim(), 200)
    if abs(w[1]) > 1e-12:
        ax.plot(xs, -(w[0] * xs + b) / w[1], color=color, **kw)
    else:
        ax.axvline(-b / w[0], color=color, **kw)


def and_trace():
    tr = D['and_trace']
    ends = {}
    for t in tr:
        ends[t['epoch']] = (t['w_after'], t['b_after'])
    fig, axes = plt.subplots(1, 3, figsize=(9.0, 3.3), sharey=True)
    show = [1, 3, 6]
    for ax, ep in zip(axes, show):
        ax.set_xlim(-0.4, 1.4)
        ax.set_ylim(-0.4, 1.4)
        ax.set_aspect('equal')
        w, b = ends[ep]
        if any(w):
            gx, gy = np.meshgrid(np.linspace(-0.4, 1.4, 200), np.linspace(-0.4, 1.4, 200))
            ax.contourf(gx, gy, (w[0] * gx + w[1] * gy + b >= 0).astype(float), levels=[0.5, 1.5],
                        colors=[C.series[1]], alpha=0.16)
            line(ax, w, b, C.series[1], lw=1.6)
        for (x1, x2), yv in zip([(0, 0), (0, 1), (1, 0), (1, 1)], [0, 0, 0, 1]):
            if yv:
                ax.scatter([x1], [x2], marker='^', s=90, color=C.series[1], zorder=3)
            else:
                ax.scatter([x1], [x2], marker='o', s=80, facecolor='none', edgecolor=C.text, lw=1.5, zorder=3)
        ax.set_title(f'after epoch {ep}: $w = ({w[0]:g}, {w[1]:g})$, $b = {b:g}$', fontsize=10)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xlabel('$x_1$')
    axes[0].set_ylabel('$x_2$')
    fig.tight_layout()
    out(fig, 'and-trace.svg')


def iris_bound():
    iris = load_iris()
    X = iris.data[:, 2:4]
    y = iris.target == 0
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 3.8), gridspec_kw={'width_ratios': [1.3, 1]})
    a1.scatter(X[y, 0], X[y, 1], s=16, marker='^', color=C.series[1], label='setosa', zorder=3)
    a1.scatter(X[~y, 0], X[~y, 1], s=14, marker='o', color=C.series[0], label='versicolor, virginica', zorder=3)
    a1.set_xlim(0, 7.5)
    a1.set_ylim(-1.6, 2.8)
    u = D['bound_iris_raw']['u']
    line(a1, u[:2], u[2], C.text, lw=1.6, ls='-', label='boundary of u, margin γ')
    w = D['iris_w_seed0']
    line(a1, w[:2], w[2], C.series[3], lw=1.6, ls='--', label='perceptron (one run)')
    a1.set_xlabel('petal length (cm)')
    a1.set_ylabel('petal width (cm)')
    a1.legend(loc='lower left', fontsize=9)
    cases = [('raw', D['bound_iris_raw']), ('centred', D['bound_iris_centred'])]
    rng = np.random.default_rng(0)
    for i, (name, c) in enumerate(cases):
        m = np.array(c['mistakes'], float)
        jitter = rng.uniform(-0.15, 0.15, len(m))
        a2.scatter(i + jitter, np.maximum(m, 0.8), s=14, color=C.series[0], alpha=0.8, zorder=3)
        a2.plot([i - 0.3, i + 0.3], [c['bound']] * 2, color=C.series[1], lw=2)
        a2.text(i, c['bound'] * 1.35, f'bound {c["bound"]:.0f}', ha='center', fontsize=9, color=C.series[1])
    a2.set_yscale('log')
    a2.set_ylim(0.6, 3000)
    a2.set_xlim(-0.6, 1.6)
    a2.set_xticks([0, 1])
    a2.set_xticklabels(['raw inputs', 'centred inputs'])
    a2.set_ylabel('mistakes before convergence')
    a2.set_title('30 random orders', fontsize=10, color=C.muted)
    fig.tight_layout()
    out(fig, 'iris-bound.svg')


def bc_mistakes():
    c = D['bc']['curve0']
    fig, ax = new(7.0, 3.2)
    ax.plot(np.arange(1, len(c) + 1), c, color=C.series[0], lw=1.4)
    ax.set_xlabel('epoch')
    ax.set_ylabel('mistakes in the epoch')
    ax.set_ylim(0, max(c) + 2)
    ax.set_xlim(0, len(c) + 1)
    ax.text(len(c) * 0.98, max(c) * 0.9, f'398 training tumors; separable,\nbut {D["bc_margin"]["epochs"]} epochs to converge',
            ha='right', va='top', fontsize=9, color=C.muted)
    out(fig, 'bc-mistakes.svg')


and_trace()
iris_bound()
bc_mistakes()
