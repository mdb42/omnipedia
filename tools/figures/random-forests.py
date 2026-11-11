"""Figures for /library/random-forests.

Reads tools/experiments/data-science/data/random-forests.json
(run tools/experiments/data-science/random-forests.py first).
Run:  python tools/figures/random-forests.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'random-forests'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def variance_theory():
    B = np.unique(np.round(np.logspace(0, 3, 200)).astype(int))
    fig, ax = new(6.8, 3.8)
    for k, rho in enumerate((0.0, 0.1, 0.3, 0.6)):
        v = rho + (1 - rho) / B
        ax.plot(B, v, color=C.series[k], ls=['-', '--', '-.', ':'][k])
        ax.text(1150, max(v[-1], 0.0012) * (1.0 if rho else 1.0), f'ρ = {rho}', color=C.series[k], va='center',
                fontsize=11)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(1, 3000)
    ax.set_ylim(0.0008, 1.3)
    ax.set_xlabel('number of trees averaged, B')
    ax.set_ylabel('variance of the average\n(as a fraction of σ²)')
    out(fig, 'variance-of-an-average.svg')


def measured():
    rows = D['corr']
    m = [r['m'] for r in rows]
    fig, axes = new(9.2, 3.6, ncols=2)
    ax = axes[0]
    ax.plot(m, [r['rho'] for r in rows], marker='o', color=C.series[0])
    ax.set_xlabel('inputs tried per split, m')
    ax.set_ylabel('correlation between two trees, ρ')
    ax.set_xticks(m)
    ax.set_ylim(0, 0.13)
    ax = axes[1]
    b2 = [r['bias2'] for r in rows]
    vf = [r['var_forest'] for r in rows]
    tot = [r['mse'] for r in rows]
    ax.plot(m, tot, marker='o', color=C.text)
    ax.plot(m, b2, marker='s', color=C.series[1], ls='--')
    ax.plot(m, vf, marker='^', color=C.series[2], ls='-.')
    ax.text(10.3, tot[-1], 'test MSE', color=C.text, va='center', fontsize=11)
    ax.text(10.3, b2[-1], 'bias²', color=C.series[1], va='center', fontsize=11)
    ax.text(10.3, vf[-1], 'variance', color=C.series[2], va='center', fontsize=11)
    ax.set_xlabel('inputs tried per split, m')
    ax.set_ylabel('squared error, forest of 100 trees')
    ax.set_xticks(m)
    ax.set_xlim(0.5, 12.6)
    ax.set_ylim(0, 11.5)
    fig.tight_layout()
    out(fig, 'correlation-and-error.svg')


def error_curves():
    c = D['curves']
    B = c['B']
    fig, ax = new(7.2, 3.9)
    ax.hlines(c['tree'], 0, 500, color=C.muted, ls=':', lw=1.4)
    ax.text(505, c['tree'], 'one tree', color=C.muted, va='center', fontsize=10)
    for lab, col in (('bagging', C.series[1]), ('forest', C.series[0])):
        ax.plot(B, c[lab]['test'], color=col, lw=1.8)
        ax.plot(B, c[lab]['oob'], color=col, lw=1.4, ls='--')
    ax.text(505, c['bagging']['test'][-1] + 0.002, 'bagging, test', color=C.series[1], va='center', fontsize=10)
    ax.text(505, c['forest']['test'][-1] + 0.002, 'forest, test', color=C.series[0], va='center', fontsize=10)
    ax.text(505, c['bagging']['oob'][-1] + 0.002, 'bagging, OOB', color=C.series[1], va='center', fontsize=10)
    ax.text(505, c['forest']['oob'][-1] - 0.002, 'forest, OOB', color=C.series[0], va='center', fontsize=10)
    ax.set_xlim(0, 640)
    ax.set_ylim(0.0, 0.14)
    ax.set_xlabel('number of trees, B')
    ax.set_ylabel('error rate')
    out(fig, 'error-vs-trees.svg')


def importance():
    im = D['imp']
    names = np.array(im['names'])
    g, p, sd = np.array(im['gini']), np.array(im['perm']), np.array(im['perm_sd'])
    top = np.argsort(p)[::-1][:10][::-1]
    fig, axes = new(9.4, 4.0, ncols=2, sharey=True)
    y = np.arange(len(top))
    axes[0].barh(y, g[top], color=C.series[0], height=0.6)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(names[top])
    axes[0].set_xlabel('mean decrease in Gini impurity')
    axes[1].barh(y, p[top], xerr=sd[top], color=C.series[1], height=0.6, ecolor=C.muted)
    axes[1].set_xlabel('permutation importance (drop in test accuracy)')
    for ax in axes:
        ax.grid(axis='y', visible=False)
    fig.tight_layout()
    out(fig, 'importance.svg')


variance_theory()
measured()
error_curves()
importance()
