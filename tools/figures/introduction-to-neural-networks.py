"""Figures for /library/introduction-to-neural-networks.

Reads tools/experiments/data-science/data/introduction-to-neural-networks.json
(run tools/experiments/data-science/introduction-to-neural-networks.py first).
Run:  python tools/figures/introduction-to-neural-networks.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'introduction-to-neural-networks'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def node(ax, x, y, text, r=0.32, edge=C.accent, face=C.surface2, size=11, color=C.text):
    ax.add_patch(Circle((x, y), r, facecolor=face, edgecolor=edge, lw=1.4, zorder=3))
    ax.text(x, y, text, ha='center', va='center', fontsize=size, color=color, zorder=4)


def link(ax, p, q, r=0.32, color=C.muted, lw=1.2, label=None, frac=0.5, off=(0, 0.15), lcolor=None, ls='-'):
    p, q = np.array(p, float), np.array(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    a = FancyArrowPatch(p + d * r, q - d * r, arrowstyle='-|>', mutation_scale=11, color=color, lw=lw,
                        zorder=2, linestyle=ls)
    ax.add_patch(a)
    if label is not None:
        m = p + (q - p) * frac
        ax.text(m[0] + off[0], m[1] + off[1], label, ha='center', va='center', fontsize=10,
                color=lcolor or C.text, zorder=5,
                bbox=dict(boxstyle='round,pad=0.15', facecolor=C.bg, edgecolor='none'))


def neuron():
    n = D['neuron']
    w, b = n['w'], n['b']
    c = n['cases']['0']
    fig, ax = new(8.6, 3.4)
    ax.set_axis_off()
    ax.set_xlim(-0.6, 10.6)
    ax.set_ylim(-0.4, 3.6)
    ax.set_aspect('equal')
    ins = [(0.6, 2.8, '$x_1$'), (0.6, 1.6, '$x_2$'), (0.6, 0.4, '1')]
    desc = ['mean radius\n(standardized)', 'mean texture\n(standardized)', 'constant']
    for (x, y, t), dsc in zip(ins, desc):
        node(ax, x, y, t)
        ax.text(x - 0.45, y, dsc, ha='right', va='center', fontsize=9, color=C.muted)
    s = (4.4, 1.6)
    node(ax, *s, '$\\Sigma$', r=0.45)
    labels = [f'$w_1 = {w[0]:.2f}$', f'$w_2 = {w[1]:.2f}$', f'$b = {b:.2f}$']
    for (x, y, _), lab in zip(ins, labels):
        link(ax, (x, y), s, r=0.4, label=lab, frac=0.5, off=(0, 0.2))
    g = (7.0, 1.6)
    ax.add_patch(plt.Rectangle((g[0] - 0.55, g[1] - 0.45), 1.1, 0.9, facecolor=C.surface2, edgecolor=C.series[1],
                               lw=1.4, zorder=3))
    xs = np.linspace(-0.45, 0.45, 50)
    ax.plot(g[0] + xs, g[1] - 0.3 + 0.6 / (1 + np.exp(-xs * 12)), color=C.series[1], lw=1.6, zorder=4)
    link(ax, (s[0] + 0.1, s[1]), (g[0] - 0.25, g[1]), r=0.35, label=f'$z = {c["z"]:.2f}$', off=(0, 0.3))
    ax.text(g[0], g[1] - 0.75, 'activation $g$', ha='center', fontsize=10, color=C.muted)
    link(ax, (g[0] + 0.2, g[1]), (9.7, g[1]), r=0.35)
    ax.text(9.8, g[1], f'$p = {c["p"]:.2f}$', ha='left', va='center', fontsize=11, color=C.text)
    ax.text(4.4, 3.35, f'tumor 0: $x_1 = {c["x"][0]:.2f}$, $x_2 = {c["x"][1]:.2f}$', ha='center', fontsize=10,
            color=C.muted)
    out(fig, 'neuron.svg')


def neuron_boundary():
    n = D['neuron']
    X = np.array(n['X'])
    y = np.array(n['y'])
    mu, sd = np.array(n['mean']), np.array(n['sd'])
    R = X * sd + mu
    w, b = np.array(n['w']), n['b']
    fig, ax = new(7.0, 4.4)
    gx, gy = np.meshgrid(np.linspace(5, 30, 300), np.linspace(8, 41, 300))
    Z = ((gx - mu[0]) / sd[0]) * w[0] + ((gy - mu[1]) / sd[1]) * w[1] + b
    P = 1 / (1 + np.exp(-Z))
    cs = ax.contour(gx, gy, P, levels=[0.1, 0.5, 0.9], colors=[C.muted, C.text, C.muted],
                    linestyles=['--', '-', '--'], linewidths=[1, 1.8, 1])
    ax.clabel(cs, fmt={0.1: 'p = 0.1', 0.5: 'p = 0.5', 0.9: 'p = 0.9'}, fontsize=9, colors=C.text)
    ax.scatter(R[y == 0, 0], R[y == 0, 1], s=10, color=C.series[0], alpha=0.7, label='benign', marker='o')
    ax.scatter(R[y == 1, 0], R[y == 1, 1], s=12, color=C.series[1], alpha=0.8, label='malignant', marker='^')
    ax.set_xlabel('mean radius')
    ax.set_ylabel('mean texture')
    ax.set_xlim(5, 30)
    ax.set_ylim(8, 41)
    ax.legend(loc='upper right', markerscale=1.6)
    out(fig, 'neuron-boundary.svg')


def network():
    fig, ax = new(8.0, 4.4)
    ax.set_axis_off()
    ax.set_xlim(-1.4, 9.4)
    ax.set_ylim(-0.8, 6.0)
    ax.set_aspect('equal')
    layers = [(0.6, 4, 'input layer', ['$x_1$', '$x_2$', '$x_3$', '$x_4$']),
              (4.0, 5, 'hidden layer', ['$a_1$', '$a_2$', '$a_3$', '$a_4$', '$a_5$']),
              (7.4, 3, 'output layer', ['$p_1$', '$p_2$', '$p_3$'])]
    pos = []
    for x, k, name, labs in layers:
        ys = np.linspace(2.3 - 0.95 * (k - 1) / 2, 2.3 + 0.95 * (k - 1) / 2, k)[::-1]
        pos.append([(x, yy) for yy in ys])
        ax.text(x, 5.55, name, ha='center', fontsize=11, color=C.text)
    for a, bnext in zip(pos[:-1], pos[1:]):
        for p in a:
            for q in bnext:
                ax.plot([p[0] + 0.3, q[0] - 0.3], [p[1], q[1]], color=C.muted, lw=0.7, alpha=0.7, zorder=1)
    for (x, k, name, labs), ps in zip(layers, pos):
        for (px, py), lab in zip(ps, labs):
            node(ax, px, py, lab, r=0.3, edge=C.series[0] if x < 1 else (C.accent if x < 5 else C.series[1]))
    ax.text(2.3, -0.45, '$W^{(1)}$: 4 × 5 weights\n+ 5 biases', ha='center', fontsize=10, color=C.muted)
    ax.text(5.7, -0.45, '$W^{(2)}$: 5 × 3 weights\n+ 3 biases', ha='center', fontsize=10, color=C.muted)
    ax.text(4.0, 5.0, '$a = g(W^{(1)\\top} x + b^{(1)})$', ha='center', fontsize=10, color=C.muted)
    ax.text(7.4, 3.95, 'softmax', ha='center', fontsize=10, color=C.muted)
    out(fig, 'network.svg')


def xor():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 3.9), gridspec_kw={'width_ratios': [1.25, 1]})
    a1.set_axis_off()
    a1.set_xlim(-0.6, 6.6)
    a1.set_ylim(-0.3, 4.3)
    a1.set_aspect('equal')
    X1, X2, B = (0.4, 3.2), (0.4, 1.6), (0.4, 0.2)
    H1, H2 = (3.0, 3.2), (3.0, 1.0)
    O = (5.6, 2.1)
    for p, t in ((X1, '$x_1$'), (X2, '$x_2$'), (B, '1')):
        node(a1, *p, t, r=0.3)
    node(a1, *H1, '$h_1$', r=0.3, edge=C.series[2])
    node(a1, *H2, '$h_2$', r=0.3, edge=C.series[3])
    node(a1, *O, 'out', r=0.34, edge=C.series[1], size=10)
    pos, neg = C.series[0], C.series[1]
    link(a1, X1, H1, r=0.3, color=pos, label='+1', frac=0.45, off=(0, 0.18), lcolor=pos)
    link(a1, X2, H1, r=0.3, color=neg, ls='--', label='−1', frac=0.72, off=(-0.3, 0.0), lcolor=neg)
    link(a1, X1, H2, r=0.3, color=neg, ls='--', label='−1', frac=0.72, off=(0.3, 0.05), lcolor=neg)
    link(a1, X2, H2, r=0.3, color=pos, label='+1', frac=0.55, off=(0, -0.2), lcolor=pos)
    link(a1, B, H1, r=0.3, color=neg, ls='--', label='−0.5', frac=0.22, off=(-0.42, 0.12), lcolor=neg)
    link(a1, B, H2, r=0.3, color=neg, ls='--', label='−0.5', frac=0.6, off=(0.1, -0.22), lcolor=neg)
    link(a1, H1, O, r=0.32, color=pos, label='+1', off=(0, 0.2), lcolor=pos)
    link(a1, H2, O, r=0.32, color=pos, label='+1', off=(0, -0.2), lcolor=pos)
    a1.text(O[0], O[1] - 0.6, 'bias −0.5', ha='center', fontsize=10, color=C.muted)
    a1.text(3.0, 4.05, 'all units: step($z$) = 1 if $z \\geq 0$', ha='center', fontsize=10, color=C.muted)
    # right: input square
    a2.set_xlim(-0.35, 1.35)
    a2.set_ylim(-0.35, 1.35)
    a2.set_aspect('equal')
    t = np.linspace(-0.35, 1.35, 10)
    a2.fill_between(t, -0.35, t - 0.5, color=C.series[2], alpha=0.18, lw=0)
    a2.fill_between(t, t + 0.5, 1.35, color=C.series[3], alpha=0.18, lw=0)
    a2.plot(t, t - 0.5, color=C.series[2], lw=1.6)
    a2.plot(t, t + 0.5, color=C.series[3], lw=1.6)
    a2.text(1.12, 0.3, '$h_1 = 1$', color=C.series[2], fontsize=10, ha='center')
    a2.text(-0.12, 0.72, '$h_2 = 1$', color=C.series[3], fontsize=10, ha='center')
    for x1, x2, h1, h2, o in D['xor']:
        if o:
            a2.scatter([x1], [x2], s=90, marker='^', color=C.series[1], zorder=3)
        else:
            a2.scatter([x1], [x2], s=80, marker='o', facecolor='none', edgecolor=C.text, lw=1.5, zorder=3)
    a2.set_xticks([0, 1])
    a2.set_yticks([0, 1])
    a2.set_xlabel('$x_1$')
    a2.set_ylabel('$x_2$')
    a2.set_title('output 1 (triangles) inside either band', fontsize=10, color=C.muted)
    fig.tight_layout()
    out(fig, 'xor-network.svg')


neuron()
neuron_boundary()
network()
xor()
