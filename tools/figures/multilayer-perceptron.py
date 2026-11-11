"""Figures for /library/multilayer-perceptron.

Reads tools/experiments/data-science/data/multilayer-perceptron.json
(run tools/experiments/data-science/multilayer-perceptron.py first).
Run:  python tools/figures/multilayer-perceptron.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'multilayer-perceptron'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def node(ax, x, y, text, r=0.34, edge=C.accent, size=11):
    ax.add_patch(Circle((x, y), r, facecolor=C.surface2, edgecolor=edge, lw=1.4, zorder=3))
    ax.text(x, y, text, ha='center', va='center', fontsize=size, color=C.text, zorder=4)


def arrow(ax, p, q, r=0.34, color=C.muted, lw=1.2, ls='-'):
    p, q = np.array(p, float), np.array(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    ax.add_patch(FancyArrowPatch(p + d * r, q - d * r, arrowstyle='-|>', mutation_scale=11, color=color, lw=lw,
                                 zorder=2, linestyle=ls))


def hand_network():
    h = D['hand']
    fig, ax = new(9.0, 4.2)
    ax.set_axis_off()
    ax.set_xlim(-1.2, 11.2)
    ax.set_ylim(-0.9, 5.6)
    ax.set_aspect('equal')
    X1, X2 = (0.6, 3.3), (0.6, 1.1)
    H1, H2 = (4.8, 3.3), (4.8, 1.1)
    O = (8.6, 2.2)
    node(ax, *X1, '$x_1$', edge=C.series[0])
    node(ax, *X2, '$x_2$', edge=C.series[0])
    node(ax, *H1, '$h_1$')
    node(ax, *H2, '$h_2$')
    node(ax, *O, '$p$', edge=C.series[1])
    W1, W2 = h['W1'], h['W2']
    for (p, q, w) in [(X1, H1, W1[0][0]), (X2, H1, W1[1][0]), (X1, H2, W1[0][1]), (X2, H2, W1[1][1]),
                      (H1, O, W2[0][0]), (H2, O, W2[1][0])]:
        col = C.series[0] if w > 0 else C.series[1]
        arrow(ax, p, q, color=col, ls='-' if w > 0 else '--')
    lab = dict(fontsize=10, ha='center', va='center', bbox=dict(boxstyle='round,pad=0.12', facecolor=C.bg, edgecolor='none'))
    ax.text(2.7, 3.55, f'{W1[0][0]:g}', color=C.series[0], **lab)
    ax.text(1.85, 1.75, f'{W1[1][0]:g}', color=C.series[0], **lab)
    ax.text(1.85, 2.65, f'{W1[0][1]:g}', color=C.series[1], **lab)
    ax.text(2.7, 0.85, f'{W1[1][1]:g}', color=C.series[0], **lab)
    ax.text(6.7, 3.05, f'{W2[0][0]:g}', color=C.series[0], **lab)
    ax.text(6.7, 1.35, f'{W2[1][0]:g}', color=C.series[1], **lab)
    # forward values
    fw = dict(fontsize=9.5, color=C.text, ha='center')
    ax.text(X1[0], X1[1] + 0.55, f'{h["x"][0]:.4f}', **fw)
    ax.text(X2[0], X2[1] - 0.75, f'{h["x"][1]:.4f}', **fw)
    ax.text(H1[0], H1[1] + 0.55, f'$z$ = {h["z1"][0]:.4f}, $a$ = {h["a1"][0]:.4f}', **fw)
    ax.text(H2[0], H2[1] - 0.75, f'$z$ = {h["z1"][1]:.4f}, $a$ = 0 (ReLU off)', **fw)
    ax.text(O[0], O[1] + 0.55, f'$z$ = {h["z2"]:.4f}, $p$ = {h["p"]:.4f}', **fw)
    ax.text(O[0], O[1] - 0.75, f'$y$ = 1, loss = {h["loss"]:.4f}', **fw)
    # backward deltas
    bw = dict(fontsize=9.5, color=C.series[3], ha='center')
    ax.text(O[0] + 1.35, O[1] - 1.25, f'$\\delta$ = $p - y$ = {h["d2"]:.4f}', **bw)
    ax.text(H1[0], H1[1] + 1.05, f'$\\delta$ = {h["d1"][0]:.4f}', **bw)
    ax.text(H2[0], H2[1] - 1.25, f'$\\delta$ = 0', **bw)
    ax.text(-1.1, 5.35, 'forward values in white, backward errors $\\delta = \\partial L/\\partial z$ in yellow; biases: '
            f'$h_1$ {h["b1"][0]:g}, $h_2$ {h["b1"][1]:g}, output {h["b2"][0]:g}', fontsize=9, color=C.muted, ha='left')
    out(fig, 'hand-network.svg')


def predict(params, X):
    A = X
    W, b = params['W'], params['b']
    for l in range(len(W)):
        Z = A @ np.array(W[l]) + np.array(b[l])
        A = np.maximum(Z, 0) if l < len(W) - 1 else Z
    return A[:, 0]


def moons():
    m = D['moons']
    s0 = m['seed0']
    X = np.array(s0['Xtr'])
    y = np.array(s0['ytr'])
    gx, gy = np.meshgrid(np.linspace(-1.6, 2.6, 260), np.linspace(-1.2, 1.7, 200))
    G = np.column_stack([gx.ravel(), gy.ravel()])
    panels = [('logistic regression', G @ np.array(s0['lr']['coef']) + s0['lr']['intercept'], 'lr'),
              ('2 hidden units', predict(s0['h2'], G), 'h2'),
              ('8 hidden units', predict(s0['h8'], G), 'h8'),
              ('64 hidden units', predict(s0['h64'], G), 'h64')]
    fig, axes = plt.subplots(2, 2, figsize=(9.0, 6.0), sharex=True, sharey=True)
    for ax, (title, z, key) in zip(axes.ravel(), panels):
        Z = z.reshape(gx.shape)
        ax.contourf(gx, gy, (Z >= 0).astype(float), levels=[-0.5, 0.5, 1.5], colors=[C.series[0], C.series[1]], alpha=0.14)
        ax.contour(gx, gy, Z, levels=[0], colors=[C.text], linewidths=1.6)
        ax.scatter(X[y == 0, 0], X[y == 0, 1], s=10, color=C.series[0], marker='o')
        ax.scatter(X[y == 1, 0], X[y == 1, 1], s=12, color=C.series[1], marker='^')
        acc = m['acc'][key][0]
        med = np.median(m['acc'][key])
        ax.set_title(f'{title}: {acc:.3f} (median {med:.3f})', fontsize=10)
        ax.grid(False)
    for ax in axes[1]:
        ax.set_xlabel('$x_1$')
    for ax in axes[:, 0]:
        ax.set_ylabel('$x_2$')
    fig.tight_layout()
    out(fig, 'moons-boundaries.svg')


def loss_curves():
    of = D['overfit']
    c = of['curve0']
    tr, va = np.array(c['train']), np.array(c['val'])
    ep = np.arange(1, len(tr) + 1)
    best = int(np.argmin(va)) + 1
    fig, ax = new(7.2, 3.8)
    ax.plot(ep, tr, color=C.series[0], lw=1.6)
    ax.plot(ep, va, color=C.series[1], lw=1.6)
    ax.axvline(best, color=C.muted, ls='--', lw=1)
    ax.text(best * 1.08, 0.004, f'lowest validation loss,\nepoch {best}', color=C.muted, fontsize=9, va='center')
    ax.text(600, tr[599] * 2.2, 'training', color=C.series[0], fontsize=10)
    ax.text(600, va[599] * 1.3, 'validation', color=C.series[1], fontsize=10)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('epoch')
    ax.set_ylabel('cross-entropy')
    out(fig, 'loss-curves.svg')


def relu_approx():
    ua = D['ua']
    xs = np.linspace(0, 1, 801)
    f = np.sin(2 * np.pi * xs)
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.4), sharey=True)
    for ax, N in zip(axes, ('4', '16')):
        u = ua[N]
        kn, c = np.array(u['knots']), np.array(u['c'])
        approx = u['v0'] + np.maximum(xs[:, None] - kn[None, :], 0) @ c
        ax.plot(xs, f, color=C.muted, lw=1.2, ls='--')
        ax.plot(xs, approx, color=C.series[0], lw=1.8)
        ax.scatter(np.append(kn, 1.0), np.sin(2 * np.pi * np.append(kn, 1.0)), s=14, color=C.series[1], zorder=3)
        ax.set_title(f'{N} ReLU units: largest error {u["err"]:.3f}', fontsize=10)
        ax.set_xlabel('$x$')
    axes[0].set_ylabel('sin$(2\\pi x)$ and the network')
    fig.tight_layout()
    out(fig, 'relu-approximation.svg')


hand_network()
moons()
loss_curves()
relu_approx()
