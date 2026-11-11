"""Figures for /wiki/binomial-distribution.

Reads tools/experiments/applied-statistics/data/binomial-distribution.json
(run tools/experiments/applied-statistics/binomial-distribution.py first).
Run:  python tools/figures/binomial-distribution.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'binomial-distribution'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def shapes():
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.0))
    for ax, s in zip(axes.flat, D['shapes']):
        n, p, f = s['n'], s['p'], np.array(s['pmf'])
        x = np.arange(n + 1)
        ax.bar(x, f, width=0.75, color=C.series[0], alpha=0.85)
        ax.axvline(n * p, color=C.series[1], linestyle='--', linewidth=1.2)
        ax.text(0.98, 0.95, f'n = {n}, p = {p:.2f}\nmean np = {n * p:.2f}', transform=ax.transAxes,
                ha='right', va='top', fontsize=10, color=C.text)
        ax.set_xlim(-0.8, n + 0.8)
        ax.set_ylim(0, max(f) * 1.35)
        ax.set_xlabel('x (successes)')
        ax.set_ylabel('P(X = x)')
    fig.tight_layout()
    out(fig, 'binomial-shapes.svg')


def failures():
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.6))
    ax = axes[0]
    k = D['K']
    x = np.arange(4)
    ax.bar(x - 0.2, k['counts'], width=0.4, color=C.series[0], label='observed')
    ax.bar(x + 0.2, k['expected'], width=0.4, color=C.series[1], label=f"binomial, p = {k['p']:.3f}")
    ax.set_xticks(x)
    ax.set_xlabel('readings of 130 or more (of 3)')
    ax.set_ylabel('adults')
    ax.set_title(f"Three readings, {k['n']:,} adults", fontsize=11)
    ax.legend(fontsize=10, loc='upper center')
    ax = axes[1]
    c = D['cluster']
    x = np.arange(11)
    ax.bar(x - 0.2, c['binom'], width=0.4, color=C.series[1], label='10 from all adults')
    ax.bar(x + 0.2, c['mix'], width=0.4, color=C.series[2], label='10 from one location')
    ax.set_xticks(range(0, 11, 2))
    ax.set_xlabel('obese adults among 10')
    ax.set_ylabel('probability')
    ax.set_title('Clustering by survey location', fontsize=11)
    ax.set_ylim(0, 0.34)
    ax.legend(fontsize=10, loc='upper right')
    fig.tight_layout()
    out(fig, 'when-trials-are-not-independent.svg')


shapes()
failures()
