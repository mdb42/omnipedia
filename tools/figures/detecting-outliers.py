"""Figures for /library/detecting-outliers.

Reads tools/experiments/data-science/data/detecting-outliers.json
(run tools/experiments/data-science/detecting-outliers.py first).
Run:  python tools/figures/detecting-outliers.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'detecting-outliers'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def masking():
    V = D['masking']
    bad = D['masking_idx']
    names = ['clean', 'one error', 'two errors']
    fig, (a1, a2) = new(9.6, 3.2, ncols=2, sharey=True)
    for r, name in enumerate(names):
        z, m = np.array(V[name]['z']), np.array(V[name]['m'])
        err = np.zeros(len(z), bool)
        if name == 'one error':
            err[bad[0]] = True
        elif name == 'two errors':
            err[bad] = True
        for ax, v in ((a1, z), (a2, np.abs(m))):
            ax.scatter(v[~err], np.full((~err).sum(), r), s=28, color=C.series[0], linewidths=0, alpha=0.8)
            ax.scatter(v[err], np.full(err.sum(), r), s=60, marker='X', color=C.series[1], linewidths=0)
    a1.axvline(3, color=C.text, ls='--', lw=1)
    a1.axvline(-3, color=C.text, ls='--', lw=1)
    a1.axvline(19 / np.sqrt(20), color=C.muted, ls=':', lw=1)
    a1.text(19 / np.sqrt(20) + 0.05, 2.35, 'largest\npossible', color=C.muted, fontsize=9)
    a1.set_xlim(-2.5, 5.2)
    a1.set_xlabel('z-score (mean and standard deviation)')
    a1.set_title('z-scores: two errors hide each other')
    a2.set_xscale('symlog', linthresh=10)
    a2.axvline(3.5, color=C.text, ls='--', lw=1)
    a2.set_xlim(0, 80)
    a2.set_xticks([0, 1, 3.5, 10, 50])
    a2.set_xticklabels(['0', '1', '3.5', '10', '50'])
    a2.set_xlabel('|modified z| (median and MAD)')
    a2.set_title('Modified z-scores: both errors stand out')
    a1.set_yticks(range(3))
    a1.set_yticklabels(names)
    a1.set_ylim(2.6, -0.6)
    for ax in (a1, a2):
        ax.grid(axis='y', visible=False)
    save(fig, SLUG, 'masking.svg')


def ellipse(ax, mu, S, c2, **kw):
    t = np.linspace(0, 2 * np.pi, 300)
    w, V = np.linalg.eigh(np.array(S))
    pts = (V @ np.diag(np.sqrt(w * c2)) @ np.vstack([np.cos(t), np.sin(t)])).T + np.array(mu)
    ax.plot(pts[:, 0], pts[:, 1], **kw)


def mahalanobis():
    M = D['maha']
    X, d2 = np.array(M['X']), np.array(M['d2'])
    fig, ax = new(7.4, 5.0)
    out = d2 > M['c999']
    ax.scatter(X[~out, 0], X[~out, 1], s=5, color=C.series[0], alpha=0.3, linewidths=0)
    ax.scatter(X[out, 0], X[out, 1], s=16, color=C.series[1], marker='D', linewidths=0)
    ellipse(ax, M['mu'], M['S'], M['c975'], color=C.text, lw=1.2, ls='--')
    ellipse(ax, M['mu'], M['S'], M['c999'], color=C.text, lw=1.6)
    ellipse(ax, M['mcd_mu'], M['mcd_S'], M['c999'], color=C.series[2], lw=1.6, ls='-.')
    q = M['quiet'][0]
    ax.annotate('BMI 43.7, waist 95.7:\nordinary on each axis', xy=X[q], xytext=(50, 75), fontsize=10,
                arrowprops=dict(arrowstyle='->', color=C.text))
    ax.text(14, 168, 'classical, 0.999 (solid) and 0.975 (dashed)', fontsize=9, color=C.text)
    ax.text(14, 160, 'robust MCD, 0.999', fontsize=9, color=C.series[2])
    ax.set_xlabel('BMI (kg/m²)')
    ax.set_ylabel('Waist circumference (cm)')
    ax.set_xlim(12, 90)
    ax.set_ylim(50, 175)
    save(fig, SLUG, 'mahalanobis.svg')


def methods():
    M, S = D['maha'], D['scores']
    X = np.array(M['X'])
    fig, axs = new(10.4, 3.6, ncols=3, sharey=True)
    for ax, (key, score, title) in zip(axs, (('maha', np.array(M['d2']), 'Mahalanobis distance'),
                                             ('iso', np.array(S['iso']), 'Isolation forest'),
                                             ('lof', np.array(S['lof']), 'Local outlier factor'))):
        r = np.argsort(np.argsort(score)) / (len(score) - 1)
        ax.scatter(X[:, 0], X[:, 1], s=4, c=r, cmap='viridis', linewidths=0, alpha=0.6)
        t = S['top'][key]
        ax.scatter(X[t, 0], X[t, 1], s=60, facecolors='none', edgecolors=C.series[1], linewidths=1.5)
        ax.set_title(title + ': top 10 circled', fontsize=10)
        ax.set_xlabel('BMI (kg/m²)')
        ax.set_xlim(12, 90)
    axs[0].set_ylabel('Waist (cm)')
    fig.tight_layout()
    save(fig, SLUG, 'methods.svg')


masking()
mahalanobis()
methods()
