"""Figures for /library/introduction-to-supervised-learning.

Reads tools/experiments/data-science/data/introduction-to-supervised-learning.json
(run tools/experiments/data-science/introduction-to-supervised-learning.py first).
Run:  python tools/figures/introduction-to-supervised-learning.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'introduction-to-supervised-learning'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def boundaries():
    g = D['grid']
    x, y = np.array(g['x']), np.array(g['y'])
    X, Y = np.meshgrid(x, y)
    tr = np.array(D['train']['x'])
    lab = np.array(D['train']['y'])
    fig, ax = new(6.6, 5.6)
    from matplotlib.colors import ListedColormap
    ax.contourf(X, Y, np.array(g['bayes']), levels=[0, 0.5, 1], cmap=ListedColormap(['#16243a', '#3a2216']),
                zorder=0)
    ax.contour(X, Y, np.array(g['bayes']), levels=[0.5], colors=[C.text], linewidths=2, linestyles='--')
    ax.contour(X, Y, np.array(g['logistic']), levels=[0.5], colors=[C.series[2]], linewidths=2)
    ax.contour(X, Y, np.array(g['knn']), levels=[0.5], colors=[C.series[3]], linewidths=1.6)
    for k, (col, mk) in enumerate([(C.series[0], 'o'), (C.series[1], '^')]):
        m = lab == k
        ax.scatter(tr[m, 0], tr[m, 1], s=22, color=col, marker=mk, edgecolors=C.bg, linewidths=0.5, zorder=3,
                   label=f'class {k}')
    ax.text(-2.9, 4.2, 'Bayes boundary (dashed)', color=C.text, fontsize=11)
    ax.text(-2.9, 3.85, 'logistic regression', color=C.series[2], fontsize=11)
    ax.text(-2.9, 3.5, '15 nearest neighbors', color=C.series[3], fontsize=11)
    ax.legend(loc='lower right', fontsize=10, framealpha=0.9, facecolor=C.surface, markerscale=1.6)
    ax.set_xlabel('$x_1$')
    ax.set_ylabel('$x_2$')
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(y[0], y[-1])
    ax.grid(False)
    out(fig, 'bayes-boundary.svg')


def wine_nb():
    e = D['wine_example']
    mu, sd = np.array(e['mu']), np.array(e['sd'])
    x0 = e['x']
    fig, axes = new(7.2, 3.3, ncols=2)
    labels = ['alcohol (%)', 'flavanoids']
    ranges = [(11, 15), (0, 4.5)]
    styles = ['-', '--', '-.']
    for j, ax in enumerate(axes):
        t = np.linspace(*ranges[j], 400)
        for k in range(3):
            f = np.exp(-(t - mu[k, j]) ** 2 / (2 * sd[k, j] ** 2)) / (np.sqrt(2 * np.pi) * sd[k, j])
            ax.plot(t, f, color=C.series[k], ls=styles[k], label=f'cultivar {k + 1}')
        ax.axvline(x0[j], color=C.text, lw=1, ls=':')
        ax.set_xlabel(labels[j])
        ax.set_xlim(*ranges[j])
        ax.set_ylim(0, 1.5)
    axes[0].set_ylabel('density within cultivar')
    axes[0].text(x0[0] + 0.07, 1.62, f'test wine: {x0[0]}', fontsize=10, color=C.text)
    axes[1].text(x0[1] + 0.08, 1.62, f'test wine: {x0[1]}', fontsize=10, color=C.text)
    axes[0].legend(loc='upper left', bbox_to_anchor=(0.0, 0.93), fontsize=9, framealpha=0.85, facecolor=C.surface)
    axes[0].set_ylim(0, 1.75)
    axes[1].set_ylim(0, 1.75)
    fig.tight_layout()
    out(fig, 'wine-naive-bayes.svg')


boundaries()
wine_nb()
