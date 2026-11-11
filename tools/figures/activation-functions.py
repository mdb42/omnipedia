"""Figures for /library/activation-functions.

Reads tools/experiments/data-science/data/activation-functions.json
(run tools/experiments/data-science/activation-functions.py first).
Run:  python tools/figures/activation-functions.py [png_dir]
"""
import json
import sys
from math import erf, sqrt, pi
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'activation-functions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


erfv = np.vectorize(erf)


def curves():
    z = np.linspace(-4, 4, 801)
    sig = 1 / (1 + np.exp(-z))
    Phi = 0.5 * (1 + erfv(z / sqrt(2)))
    phi = np.exp(-z ** 2 / 2) / sqrt(2 * pi)
    fns = [
        ('sigmoid', sig, sig * (1 - sig), C.series[0], '-'),
        ('tanh', np.tanh(z), 1 - np.tanh(z) ** 2, C.series[1], '-'),
        ('ReLU', np.maximum(z, 0), (z > 0).astype(float), C.series[2], '-'),
        ('GELU', z * Phi, Phi + z * phi, C.series[4], '--'),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 3.9))
    for name, f, d, col, ls in fns:
        a1.plot(z, f, color=col, ls=ls, lw=1.8)
        if name == 'ReLU':
            a2.plot(z[z < 0], d[z < 0], color=col, ls=ls, lw=1.8)
            a2.plot(z[z > 0], d[z > 0], color=col, ls=ls, lw=1.8)
        else:
            a2.plot(z, d, color=col, ls=ls, lw=1.8)
    a1.plot(z[z < 0], np.zeros((z < 0).sum()), color=C.muted, lw=1, ls=':')
    a1.plot(z[z >= 0], np.ones((z >= 0).sum()), color=C.muted, lw=1, ls=':')
    a1.text(-3.9, 0.08, 'step', color=C.muted, fontsize=9)
    a1.text(2.3, 0.62, 'sigmoid', color=C.series[0], fontsize=10)
    a1.text(-3.9, -0.80, 'tanh', color=C.series[1], fontsize=10)
    a1.text(2.25, 2.55, 'ReLU', color=C.series[2], fontsize=10)
    a1.text(1.1, 2.0, 'GELU', color=C.series[4], fontsize=10)
    a1.set_ylim(-1.2, 3.2)
    a1.set_xlabel('$z$')
    a1.set_title('activation $g(z)$', fontsize=11)
    a2.text(0.15, 0.27, 'sigmoid (max 0.25)', color=C.series[0], fontsize=9)
    a2.text(-1.3, 0.93, 'tanh', color=C.series[1], fontsize=10)
    a2.text(2.4, 0.9, 'ReLU', color=C.series[2], fontsize=10)
    a2.text(1.6, 1.16, 'GELU', color=C.series[4], fontsize=10)
    a2.set_ylim(-0.2, 1.3)
    a2.set_xlabel('$z$')
    a2.set_title("derivative $g'(z)$", fontsize=11)
    fig.tight_layout()
    out(fig, 'curves.svg')


def gradient_norms():
    G = D['grads']
    fig, ax = new(7.4, 4.0)
    layers = np.arange(1, 12)
    spec = [('sigmoid/uniform', C.series[0], ':', 'sigmoid, uniform'),
            ('sigmoid/glorot', C.series[0], '-', 'sigmoid, Glorot'),
            ('tanh/uniform', C.series[1], ':', 'tanh, uniform'),
            ('tanh/glorot', C.series[1], '-', 'tanh, Glorot'),
            ('relu/uniform', C.series[2], ':', 'ReLU, uniform'),
            ('relu/he', C.series[2], '-', 'ReLU, He')]
    for key, col, ls, lab in spec:
        n = G[key]['norm']
        ax.plot(layers, n, color=col, ls=ls, marker='o', ms=3.5, lw=1.6, label=lab)
    ax.set_yscale('log')
    ax.set_xticks(layers)
    ax.set_xticklabels([str(i) for i in range(1, 11)] + ['out'])
    ax.set_xlim(0.7, 11.4)
    ax.legend(loc='lower right', fontsize=9, ncol=1)
    ax.set_xlabel('layer (1 = nearest the inputs)')
    ax.set_ylabel('gradient norm for the layer\'s weights')
    out(fig, 'gradient-norms.svg')


def deep_training():
    T = D['train']
    fig, ax = new(7.0, 3.6)
    ep = np.arange(1, 51)
    for (key, col, lab) in [('sigmoid/glorot', C.series[0], 'sigmoid'), ('tanh/glorot', C.series[1], 'tanh'),
                            ('relu/he', C.series[2], 'ReLU')]:
        m = np.array(T[key]['median_curve'])
        ax.fill_between(ep, T[key]['q1_curve'], T[key]['q3_curve'], color=col, alpha=0.2, lw=0)
        ax.plot(ep, m, color=col, lw=1.8)
        ax.text(50.8, m[-1], lab, color=col, fontsize=10, va='center')
    ax.axhline(D['base_loss'], color=C.muted, ls='--', lw=1)
    ax.text(25, D['base_loss'] / 1.55, 'predict the overall rate for everyone', color=C.muted, fontsize=9, ha='center')
    ax.set_yscale('log')
    ax.set_xlim(0, 56)
    ax.set_xlabel('epoch')
    ax.set_ylabel('training cross-entropy')
    out(fig, 'deep-training.svg')


curves()
gradient_norms()
deep_training()
