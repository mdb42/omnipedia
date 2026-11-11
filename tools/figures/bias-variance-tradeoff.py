"""Figures for /library/bias-variance-tradeoff.

Reads tools/experiments/data-science/data/bias-variance-tradeoff.json
(run tools/experiments/data-science/bias-variance-tradeoff.py first).
Run:  python tools/figures/bias-variance-tradeoff.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'bias-variance-tradeoff'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
G = np.array(D['grid'])
F = np.array(D['f'])


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def fits():
    fig, axes = new(9, 3.2, ncols=3, sharey=True)
    for ax, d in zip(axes, ('1', '3', '12')):
        fd = D['fits'][d]
        for c in fd['curves']:
            ax.plot(G, c, color=C.series[0], linewidth=0.8, alpha=0.45)
        ax.plot(G, F, color=C.text, linewidth=1.6, linestyle='--')
        ax.plot(G, fd['mean'], color=C.series[1], linewidth=2)
        ax.set_title(f'degree {d}', fontsize=11)
        ax.set_xlabel('x')
        ax.set_ylim(-2.2, 2.2)
    axes[0].scatter(D['x'], D['y_example'], s=14, color=C.series[3], zorder=5, edgecolors=C.bg, linewidths=0.6)
    axes[0].text(0.03, -1.95, 'one training set', color=C.series[3], fontsize=11)
    axes[0].set_ylabel('y')
    axes[1].text(0.03, -1.6, 'true f (dashed)', color=C.text, fontsize=11)
    axes[1].text(0.03, -1.95, 'average fit', color=C.series[1], fontsize=11)
    axes[2].text(0.03, -1.95, '20 fits, 20 training sets', color=C.series[0], fontsize=11)
    fig.tight_layout()
    out(fig, 'polynomial-fits.svg')


def decomposition():
    rows = D['rows']
    d = [r['d'] for r in rows]
    fig, ax = new(7, 3.9)
    ax.plot(d, [r['bias2'] for r in rows], color=C.series[0], marker='o', markersize=4)
    ax.plot(d, [r['var'] for r in rows], color=C.series[1], marker='o', markersize=4)
    ax.axhline(0.09, color=C.muted, linestyle=':', linewidth=1.5)
    ax.plot(d, [r['total'] for r in rows], color=C.series[2], marker='o', markersize=4, linewidth=2.4)
    ax.plot(d, [r['train'] for r in rows], color=C.series[3], linestyle='--', marker='s', markersize=4)
    ax.annotate('squared bias', xy=(1.5, 0.11), xytext=(3.0, 0.36), color=C.series[0], fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.series[0], linewidth=0.8))
    ax.text(9.6, 0.42, 'variance', color=C.series[1], fontsize=11)
    ax.text(5.0, 0.165, 'expected test error', color=C.series[2], fontsize=11)
    ax.text(12.35, 0.09, 'noise\n0.09', color=C.muted, fontsize=11, va='center')
    ax.set_xlim(-0.5, 13.4)
    ax.annotate('training MSE', xy=(3, 0.075), xytext=(3.0, 0.27), color=C.series[3], fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.series[3], linewidth=0.8))
    ax.set_xlabel('polynomial degree')
    ax.set_ylabel('mean squared error')
    ax.set_xticks(d)
    ax.set_ylim(0, 0.75)
    out(fig, 'decomposition.svg')


def sample_size():
    r20, r80 = D['rows'], D['rows80']
    d = [r['d'] for r in r20]
    fig, ax = new(7, 3.3)
    ax.plot(d, [r['total'] for r in r20], color=C.series[2], marker='o', markersize=4)
    ax.plot(d, [r['total'] for r in r80], color=C.series[4], marker='s', markersize=4)
    for rows, col in ((r20, C.series[2]), (r80, C.series[4])):
        b = min(rows, key=lambda r: r['total'])
        ax.scatter([b['d']], [b['total']], s=110, facecolors='none', edgecolors=col, linewidths=1.6, zorder=5)
    ax.axhline(0.09, color=C.muted, linestyle=':', linewidth=1.5)
    ax.text(10.1, 0.36, 'n = 20', color=C.series[2], fontsize=11)
    ax.text(10.1, 0.15, 'n = 80', color=C.series[4], fontsize=11)
    ax.set_xlabel('polynomial degree')
    ax.set_ylabel('expected test error')
    ax.set_xticks(d)
    ax.set_ylim(0, 0.75)
    out(fig, 'sample-size.svg')


def knn():
    k = np.array(D['ks'])
    tr, te = np.array(D['knn_train']), np.array(D['knn_test'])
    fig, ax = new(7, 3.9)
    ax.plot(k, te, color=C.series[1])
    ax.plot(k, tr, color=C.series[0], linestyle='--')
    ax.axhline(D['knn_lin'], color=C.series[2], linestyle=':', linewidth=1.6)
    ax.axhline(D['knn_mean'], color=C.muted, linestyle=':', linewidth=1.2)
    jb = int(np.argmin(te))
    ax.scatter([k[jb]], [te[jb]], s=60, color=C.series[1], zorder=5, edgecolors=C.bg)
    ax.set_xscale('log')
    ax.invert_xaxis()
    ax.set_xticks([150, 100, 50, 20, 10, 5, 2, 1])
    ax.set_xticklabels(['150', '100', '50', '20', '10', '5', '2', '1'])
    ax.text(60, 3950, 'test MSE', color=C.series[1], fontsize=11)
    ax.text(4.5, 1800, 'training MSE', color=C.series[0], fontsize=11)
    ax.text(140, 2650, 'least-squares plane, test', color=C.series[2], fontsize=11)
    ax.text(140, 5700, 'training mean, test', color=C.muted, fontsize=11)
    ax.text(k[jb], te[jb] + 250, f'k = {k[jb]}', color=C.text, fontsize=11, ha='center')
    ax.set_xlabel('number of neighbors k (more flexible to the right)')
    ax.set_ylabel('mean squared error')
    ax.set_ylim(0, 6300)
    out(fig, 'knn-diabetes.svg')


fits()
decomposition()
sample_size()
knn()
