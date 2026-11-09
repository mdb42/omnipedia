"""Figures for the vector-space-classification article (/wiki/vector-space-classification).

Run with the system python:  python tools/figures/vector-space-classification.py [png_dir]
Uses tools/experiments/reuters/toy2d.py (the toy points and classifiers) and reads
tools/experiments/reuters/data/reuters_knn.json (made by reuters_knn.py).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments/reuters'))
from wikifig import plt, C, new, save  # noqa: E402
import toy2d  # noqa: E402

SLUG = 'vector-space-classification'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
KNN = json.load(open(HERE.parent / 'experiments/reuters/data/reuters_knn.json'))
RM = json.load(open(HERE.parent / 'experiments/reuters/data/reuters_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


XA, XB = np.array(toy2d.A), np.array(toy2d.B)
gx, gy = np.meshgrid(np.linspace(0, 10, 401), np.linspace(2, 9, 281))
G = np.c_[gx.ravel(), gy.ravel()]


def draw_points(ax):
    ax.scatter(XA[:, 0], XA[:, 1], s=46, marker='o', color=C.series[0], edgecolor=C.bg, lw=1.2, zorder=3)
    ax.scatter(XB[:, 0], XB[:, 1], s=46, marker='s', color=C.series[1], edgecolor=C.bg, lw=1.2, zorder=3)
    t = toy2d.TEST_POINT
    ax.scatter([t[0]], [t[1]], s=90, marker='*', color=C.text, zorder=4)


def shade(ax, predA):
    Z = predA.reshape(gx.shape).astype(float)
    ax.contourf(gx, gy, Z, levels=[-0.5, 0.5, 1.5], colors=[C.series[1], C.series[0]], alpha=0.13)
    ax.contour(gx, gy, Z, levels=[0.5], colors=[C.text], linewidths=1.3)


def style(ax, title, xl=(0.4, 9.6), yl=(2.8, 8.2)):
    ax.set_xlim(*xl); ax.set_ylim(*yl)
    ax.set_aspect('equal')
    ax.set_title(title)
    ax.grid(False)
    ax.set_xticks([]); ax.set_yticks([])


# 1. The toy training set under Rocchio, 1NN and 5NN
fig, axs = new(7, 4.6, nrows=2, ncols=2)
axs = axs.ravel()
fit = toy2d.rocchio_fit(XA, XB)
shade(axs[0], toy2d.rocchio_predict(fit, G))
draw_points(axs[0])
mA, mB = fit[0], fit[1]
axs[0].plot(*mA, marker='+', color=C.series[0], ms=16, mew=3, zorder=5)
axs[0].plot(*mB, marker='x', color=C.series[1], ms=12, mew=3, zorder=5)
axs[0].plot(*mA, marker='+', color=C.text, ms=16, mew=1, zorder=6)
axs[0].plot(*mB, marker='x', color=C.text, ms=12, mew=1, zorder=6)
style(axs[0], 'Rocchio')
for ax, k in zip(axs[1:], (1, 5, 7)):
    shade(ax, toy2d.knn_predict(XA, XB, G, k))
    draw_points(ax)
    style(ax, f'kNN, k = {k}')
finish(fig, 'toy-boundaries.svg')

# 2. Variance: boundaries learned from five different training sets drawn from the same distribution
fig, axs = new(7.2, 3.6, ncols=2)
ls = ['-', '--', '-.', ':', (0, (5, 1, 1, 1))]
for run in range(5):
    rng = np.random.default_rng(run)
    a = rng.normal([5.0, 6.0], 0.8, size=(20, 2)); b = rng.normal([5.0, 4.2], 0.8, size=(20, 2))
    for ax, pred in ((axs[0], toy2d.rocchio_predict(toy2d.rocchio_fit(a, b), G)), (axs[1], toy2d.knn_predict(a, b, G, 1))):
        ax.contour(gx, gy, pred.reshape(gx.shape).astype(float), levels=[0.5], colors=[C.series[run]], linewidths=1.5,
                   linestyles=[ls[run]])
for ax, t in zip(axs, ('Rocchio: five boundaries', '1NN: five boundaries')):
    ax.axhline(5.1, color=C.muted, lw=1, ls=(0, (2, 3)))
    style(ax, t, (2.0, 8.0), (3.0, 7.4))
axs[0].text(2.1, 3.15, 'dotted grey: best possible boundary', fontsize=9, color=C.muted)
finish(fig, 'variance.svg')

# 3. kNN on Reuters as k grows
sw = np.array(KNN['sweep'])
fig, axs = new(7, 3.4, ncols=2, sharey=True)
for ax, j, title in zip(axs, (1, 2), ('micro-averaged F1', 'macro-averaged F1')):
    ax.plot(sw[:, 0], sw[:, j], 'o-', color=C.series[0], ms=5)
    ax.axhline(RM['mult_all'][j - 1], color=C.series[1], lw=1.2, ls=(0, (4, 2)))
    ax.axhline(KNN['rocchio'][j - 1], color=C.series[2], lw=1.2, ls=(0, (1, 2)))
    ax.set_xscale('log')
    ax.set_title(title)
    ax.set_xlabel('k (log scale)')
axs[0].set_ylim(0.55, 0.9)
axs[0].text(1, RM['mult_all'][0] + 0.008, 'Naive Bayes', color=C.text, fontsize=10)
axs[0].text(1, KNN['rocchio'][0] + 0.008, 'Rocchio', color=C.text, fontsize=10)
axs[0].text(2.2, 0.79, 'kNN', color=C.text, fontsize=10)
finish(fig, 'knn-k.svg')
