"""Figures for /library/bagging.

Reads tools/experiments/data-science/data/bagging.json
(run tools/experiments/data-science/bagging.py first).
Run:  python tools/figures/bagging.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'bagging'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def one_dim():
    d = D['onedim']
    g = np.array(d['grid'])
    fig, axes = new(9.4, 3.7, ncols=2, sharey=True)
    for ax, title in zip(axes, ('one fully grown tree', 'average of 200 bagged trees')):
        ax.plot(g, d['f'], color=C.muted, ls='--', lw=1.4)
        ax.scatter(d['x'], d['y'], s=14, color=C.text, zorder=3)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('x')
    axes[0].step(g, d['tree'], where='mid', color=C.series[1], lw=1.6)
    for s in d['some']:
        axes[1].step(g, s, where='mid', color=C.series[1], lw=0.8, alpha=0.45)
    axes[1].plot(g, d['bag'], color=C.series[0], lw=2.2)
    axes[0].set_ylabel('y')
    axes[0].text(0.62, 1.25, 'truth (dashed)', color=C.muted, fontsize=10)
    axes[1].text(0.50, 1.25, 'five of the trees (thin)', color=C.series[1], fontsize=10)
    axes[1].text(0.50, 1.05, 'their average (thick)', color=C.series[0], fontsize=10)
    axes[0].set_ylim(-1.8, 1.6)
    fig.tight_layout()
    out(fig, 'one-input.svg')


def friedman():
    f = D['friedman']
    methods = f['methods']
    fig, ax = new(8.4, 3.9)
    xs = np.arange(len(methods))
    w = 0.36
    for k, kind in enumerate(('single', 'bagged')):
        b2 = np.array([f['res'][m][kind]['bias2'] for m in methods])
        v = np.array([f['res'][m][kind]['var'] for m in methods])
        x = xs + (k - 0.5) * w
        ax.bar(x, b2, width=w * 0.92, color=C.series[0], hatch='' if k == 0 else '//', edgecolor=C.bg)
        ax.bar(x, v, width=w * 0.92, bottom=b2, color=C.series[1], hatch='' if k == 0 else '//', edgecolor=C.bg)
        for xi, tot in zip(x, b2 + v):
            ax.text(xi, tot + 0.25, 'alone' if k == 0 else 'bagged', ha='center', fontsize=9.5, color=C.text)
    ax.set_xticks(xs)
    ax.set_xticklabels(methods)
    ax.set_ylabel('squared error (noise excluded)')
    ax.set_ylim(0, 16.5)
    ax.grid(axis='x', visible=False)
    ax.bar([0], [0], color=C.series[0], label='squared bias')
    ax.bar([0], [0], color=C.series[1], label='variance')
    ax.legend(loc='upper left', fontsize=10)
    out(fig, 'which-methods.svg')


one_dim()
friedman()
