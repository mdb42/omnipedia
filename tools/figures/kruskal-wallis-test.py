"""Figures for /wiki/kruskal-wallis-test.

Reads tools/experiments/applied-statistics/data/kruskal-wallis-test.json
(run tools/experiments/applied-statistics/kruskal-wallis-test.py first).
Run:  python tools/figures/kruskal-wallis-test.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'kruskal-wallis-test'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())
NAMES = ['18–29', '30–44', '45–59', '60+']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def ranks_by_group():
    S = [np.array(x) for x in D['worked']]
    r = np.array(D['worked_ranks']).reshape(4, 10)
    fig, (ax1, ax2) = new(7, 3.6, ncols=2, sharex=True)
    jit = np.linspace(-0.16, 0.16, 10)
    for i in range(4):
        ax1.scatter(i + jit, S[i], color=C.series[0], s=20, zorder=3)
        ax1.hlines(S[i].mean(), i - 0.3, i + 0.3, color=C.series[1], linewidth=2.5, zorder=4)
        ax2.scatter(i + jit, r[i], color=C.series[0], s=20, zorder=3)
        ax2.hlines(r[i].mean(), i - 0.3, i + 0.3, color=C.series[1], linewidth=2.5, zorder=4)
        ax2.text(i, 42.5, f'{r[i].mean():.1f}', ha='center', color=C.text, fontsize=11)
    ax2.axhline(20.5, color=C.muted, linestyle='--', linewidth=1.2)
    ax2.text(3.45, 19.2, '20.5', color=C.muted, fontsize=11, ha='right', va='top')
    ax1.set_title('blood pressure (mm Hg), group means', fontsize=11)
    ax2.set_title('ranks 1 to 40, mean ranks', fontsize=11)
    ax2.set_ylim(0, 46)
    for ax in (ax1, ax2):
        ax.set_xticks(range(4), NAMES)
        ax.grid(axis='x', visible=False)
        ax.set_xlabel('age group')
    fig.tight_layout()
    out(fig, 'ranks-by-group.svg')


def h_null():
    counts = np.array(D['Hnull'], float)
    edges = np.arange(0, 20.25, 0.25)
    dens = counts / (counts.sum() * 0.25)
    fig, ax = new(7, 3.4)
    ax.bar(edges[:-1] + 0.125, dens, width=0.25, color=C.series[0], alpha=0.7)
    x = np.linspace(0.05, 16, 400)
    chi = x ** 0.5 * np.exp(-x / 2) / (2 ** 1.5 * math.gamma(1.5))
    ax.plot(x, chi, color=C.series[1], linewidth=2)
    ax.text(2.2, 0.235, 'chi-squared, 3 df', color=C.series[1], fontsize=11)
    ax.axvline(7.8147, color=C.muted, linestyle='--', linewidth=1.2)
    ax.text(9.7, 0.17, 'dashed: critical value 7.81;\n4.4% of H lies beyond it,\nnot 5%', color=C.text, fontsize=11)
    ax.axvline(D['H'], color=C.text, linewidth=1.5)
    ax.text(D['H'] + 0.15, 0.08, f'worked sample\nH = {D["H"]:.2f}', color=C.text, fontsize=11)
    ax.set_xlim(0, 16)
    ax.set_xlabel('H for four groups of 10 when the null hypothesis is true')
    ax.set_ylabel('density')
    ax.grid(axis='x', visible=False)
    out(fig, 'h-null-distribution.svg')


ranks_by_group()
h_null()
