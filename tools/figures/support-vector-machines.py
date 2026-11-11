"""Figures for /library/support-vector-machines.

Reads tools/experiments/data-science/data/support-vector-machines.json
(run tools/experiments/data-science/support-vector-machines.py first).
Run:  python tools/figures/support-vector-machines.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'support-vector-machines'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
POS, NEG = C.series[1], C.series[0]


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def line(ax, w, b, level, xs, **kw):
    """Plot w.x + b = level for x1 in xs (w[1] != 0)."""
    ax.plot(xs, (level - b - w[0] * xs) / w[1], **kw)


def toy():
    t = D['toy']
    X, y, w, b = np.array(t['X']), np.array(t['y']), np.array(t['w']), t['b']
    a = np.array(t['alpha'])
    fig, ax = new(5.6, 5.2)
    xs = np.linspace(-1, 6, 10)
    line(ax, w, b, 0, xs, color=C.text, lw=2)
    line(ax, w, b, 1, xs, color=C.muted, lw=1.2, ls='--')
    line(ax, w, b, -1, xs, color=C.muted, lw=1.2, ls='--')
    for lab, col, mk, name in [(1, POS, '^', 'class +1'), (-1, NEG, 'o', 'class −1')]:
        m = y == lab
        ax.scatter(X[m, 0], X[m, 1], s=70, color=col, marker=mk, edgecolors=C.bg, zorder=3, label=name)
    sv = a > 0
    ax.scatter(X[sv, 0], X[sv, 1], s=260, facecolors='none', edgecolors=C.text, lw=1.4, zorder=4)
    for (px, py), al in zip(X[sv], a[sv]):
        ax.text(px + 0.22, py - 0.42, f'α = {al:.3f}', fontsize=10, color=C.text)
    # margin width arrow from (1,1) to (2.5,2.5)
    ax.annotate('', xy=(2.5, 2.5), xytext=(1, 1), arrowprops=dict(arrowstyle='<->', color=C.series[2], lw=1.5))
    ax.text(1.0, 2.05, 'margin\n2/‖w‖ = 2.121', color=C.series[2], fontsize=10, ha='center')
    ax.text(4.2, 0.2, '$w \\cdot x + b = 0$', color=C.text, fontsize=11)
    ax.text(4.6, -0.75, '$= -1$', color=C.muted, fontsize=11)
    ax.text(5.0, 1.0, '$= +1$', color=C.muted, fontsize=11)
    ax.set_xlim(-1, 6)
    ax.set_ylim(-1, 5.5)
    ax.set_aspect('equal')
    ax.set_xlabel('$x_1$')
    ax.set_ylabel('$x_2$')
    ax.legend(loc='upper left', fontsize=10, framealpha=0.85, facecolor=C.surface)
    out(fig, 'maximal-margin.svg')


def soft():
    pts = D['soft_points']
    Z, y = np.array(pts['Z']), np.array(pts['y'])
    rows = {r['C']: r for r in D['soft']}
    fig, axes = new(8.0, 4.0, ncols=2, sharey=True)
    xs = np.linspace(-3, 4, 10)
    for ax, Cv in zip(axes, (0.01, 10)):
        r = rows[Cv]
        w, b = np.array(r['w']), r['b']
        f = Z @ w + b
        sv = y * f < 1 + 1e-6
        for lab, col, mk in [(1, POS, '^'), (-1, NEG, 'o')]:
            m = y == lab
            ax.scatter(Z[m & ~sv, 0], Z[m & ~sv, 1], s=12, color=col, marker=mk, alpha=0.45, linewidths=0)
            ax.scatter(Z[m & sv, 0], Z[m & sv, 1], s=20, color=col, marker=mk, edgecolors=C.text, linewidths=0.6)
        line(ax, w, b, 0, xs, color=C.text, lw=2)
        line(ax, w, b, 1, xs, color=C.muted, lw=1.2, ls='--')
        line(ax, w, b, -1, xs, color=C.muted, lw=1.2, ls='--')
        ax.set_title(f'C = {Cv:g}: width {r["width"]:.2f}, {r["nsv"]} support vectors', fontsize=11)
        ax.set_xlim(-2.3, 4)
        ax.set_ylim(-2.6, 4.2)
        ax.set_xlabel('mean radius (standardized)')
    axes[0].set_ylabel('mean texture (standardized)')
    axes[0].text(-2.2, 3.7, '▲ malignant  ● benign', fontsize=10, color=C.text)
    fig.tight_layout()
    out(fig, 'soft-margin.svg')


def lift():
    x = np.array([-3, -2.5, -2, -1.6, -1, -0.6, -0.2, 0.3, 0.8, 1.2, 1.7, 2.2, 2.6, 3.0])
    y = np.where(np.abs(x) > 1.4, 1, -1)
    fig, (a1, a2) = new(8.0, 3.4, ncols=2)
    for lab, col, mk in [(1, POS, '^'), (-1, NEG, 'o')]:
        m = y == lab
        a1.scatter(x[m], np.zeros(m.sum()), s=60, color=col, marker=mk, edgecolors=C.bg, zorder=3)
        a2.scatter(x[m], x[m] ** 2, s=60, color=col, marker=mk, edgecolors=C.bg, zorder=3)
    a1.set_yticks([])
    a1.set_ylim(-1, 1)
    a1.set_xlabel('$x$')
    a1.set_title('one input: no single threshold separates', fontsize=11)
    a2.axhline(1.96, color=C.text, lw=2)
    a2.text(1.55, 0.35, 'a line in the\nlifted space', fontsize=10, color=C.text)
    a2.set_xlabel('$x$')
    a2.set_ylabel('$x^2$')
    a2.set_title('lifted to $(x, x^2)$: a line separates', fontsize=11)
    for ax in (a1, a2):
        ax.axvline(-1.4, color=C.muted, lw=1, ls=':')
        ax.axvline(1.4, color=C.muted, lw=1, ls=':')
    fig.tight_layout()
    out(fig, 'lifting.svg')


def mixture():
    g = D['mix_grid']
    x, yy = np.array(g['x']), np.array(g['y'])
    X, Y = np.meshgrid(x, yy)
    tr, lab = np.array(g['train']), np.array(g['lab'])
    sv = np.zeros(len(lab), bool)
    sv[g['sv']] = True
    fig, ax = new(6.4, 5.6)
    ax.contour(X, Y, np.array(g['bayes']), levels=[0.5], colors=[C.text], linewidths=2, linestyles='--')
    ax.contour(X, Y, np.array(g['rbf']), levels=[0], colors=[C.series[3]], linewidths=2)
    ax.contour(X, Y, np.array(g['rbf']), levels=[-1, 1], colors=[C.series[3]], linewidths=1, linestyles=':')
    ax.contour(X, Y, np.array(g['linear']), levels=[0], colors=[C.series[2]], linewidths=1.6)
    for k, (col, mk) in enumerate([(NEG, 'o'), (POS, '^')]):
        m = lab == k
        ax.scatter(tr[m & ~sv, 0], tr[m & ~sv, 1], s=16, color=col, marker=mk, alpha=0.5, linewidths=0)
        ax.scatter(tr[m & sv, 0], tr[m & sv, 1], s=24, color=col, marker=mk, edgecolors=C.text, linewidths=0.7)
    ax.text(-2.9, 4.15, 'Bayes boundary (dashed)', color=C.text, fontsize=11)
    ax.text(-2.9, 3.8, 'RBF SVM, C = 100, γ = 0.1 (margins dotted)', color=C.series[3], fontsize=11)
    ax.text(-2.9, 3.45, 'linear SVM', color=C.series[2], fontsize=11)
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(yy[0], yy[-1])
    ax.set_xlabel('$x_1$')
    ax.set_ylabel('$x_2$')
    ax.grid(False)
    out(fig, 'mixture-rbf.svg')


def gamma():
    g = D['mix_grid']
    x, yy = np.array(g['x']), np.array(g['y'])
    X, Y = np.meshgrid(x, yy)
    tr, lab = np.array(g['train']), np.array(g['lab'])
    rows = D['gamma']
    fig, axes = new(8.0, 7.6, nrows=2, ncols=2, sharex=True, sharey=True)
    from matplotlib.colors import ListedColormap
    for ax, gm in zip(axes.ravel(), ('0.1', '1', '10', '100')):
        key = 'g' + gm if gm != '1' else 'g1'
        F = np.array(g[key])
        ax.contourf(X, Y, (F > 0).astype(float), levels=[-0.5, 0.5, 1.5],
                    cmap=ListedColormap(['#16243a', '#3a2216']), zorder=0)
        ax.contour(X, Y, F, levels=[0], colors=[C.series[3]], linewidths=1.4)
        ax.contour(X, Y, np.array(g['bayes']), levels=[0.5], colors=[C.text], linewidths=1.2, linestyles='--')
        for k, (col, mk) in enumerate([(NEG, 'o'), (POS, '^')]):
            m = lab == k
            ax.scatter(tr[m, 0], tr[m, 1], s=10, color=col, marker=mk, linewidths=0)
        r = rows[gm if gm in rows else str(float(gm))]
        ax.set_title(f'γ = {gm}: train {r[0]:.3f}, test {r[1]:.3f}', fontsize=11)
        ax.set_xlim(x[0], x[-1])
        ax.set_ylim(yy[0], yy[-1])
        ax.grid(False)
    for ax in axes[1]:
        ax.set_xlabel('$x_1$')
    for ax in axes[:, 0]:
        ax.set_ylabel('$x_2$')
    fig.tight_layout()
    out(fig, 'rbf-gamma.svg')


toy()
soft()
lift()
mixture()
gamma()
