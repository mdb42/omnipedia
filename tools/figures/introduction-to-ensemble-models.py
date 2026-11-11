"""Figures for /library/introduction-to-ensemble-models.

Reads tools/experiments/data-science/data/introduction-to-ensemble-models.json
(run tools/experiments/data-science/introduction-to-ensemble-models.py first).
Run:  python tools/figures/introduction-to-ensemble-models.py [png_dir]
"""
import json
import sys
from math import comb
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'introduction-to-ensemble-models'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def majority_vote():
    v, c = D['vote'], D['corr']
    B = np.array(v['curveB'])
    fig, axes = new(9.4, 3.8, ncols=2, sharey=True)
    ax = axes[0]
    styles = ['-', '--', '-.', ':']
    for k, p in enumerate(['0.7', '0.6', '0.55', '0.45']):
        y = v['curves'][p]
        ax.plot(B, y, color=C.series[k], ls=styles[k], label=f'p = {p}')
    ax.legend(loc='center right', fontsize=10, handlelength=2.6)
    ax.set_xlim(0, 201)
    ax.set_xlabel('number of voters, B')
    ax.set_ylabel('accuracy of the majority vote')
    ax.set_title('independent voters', fontsize=11)
    ax = axes[1]
    for k, rho in enumerate(['0.0', '0.1', '0.3', '0.6']):
        y = c['curves'][rho]
        ax.plot(B, y, color=C.series[k], ls=styles[k], label=f'ρ = {float(rho):g}')
    ax.legend(loc='lower right', fontsize=10, handlelength=2.6)
    ax.set_xlim(0, 201)
    ax.set_xlabel('number of voters, B')
    ax.set_title('correlated voters, p = 0.7', fontsize=11)
    axes[0].set_ylim(0, 1.03)
    fig.tight_layout()
    out(fig, 'majority-vote.svg')


def stump_votes():
    s = D['stumps']
    counts = np.array(s['counts'])
    n = counts.sum()
    pbar = float(np.mean(s['acc']))
    indep = np.array([n * comb(5, k) * pbar ** k * (1 - pbar) ** (5 - k) for k in range(6)])
    fig, ax = new(6.8, 3.6)
    k = np.arange(6)
    ax.bar(k - 0.2, counts, width=0.4, color=C.series[0], label='observed')
    ax.bar(k + 0.2, indep, width=0.4, color=C.series[1], hatch='//', edgecolor=C.bg, label='independent voters')
    for i in range(6):
        ax.text(i - 0.2, counts[i] + 1.5, str(counts[i]), ha='center', fontsize=10, color=C.text)
    ax.axvspan(-0.5, 2.5, color=C.surface2, zorder=0)
    ax.text(1.0, 76, 'vote wrong', ha='center', color=C.muted, fontsize=10)
    ax.text(4.0, 76, 'vote right', ha='center', color=C.muted, fontsize=10)
    ax.set_xticks(k)
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(0, 82)
    ax.set_xlabel('stumps correct (of 5)')
    ax.set_ylabel('test tumors')
    ax.legend(loc='upper left', bbox_to_anchor=(0.0, 0.92), fontsize=10)
    ax.grid(axis='x', visible=False)
    out(fig, 'stump-votes.svg')


majority_vote()
stump_votes()
