"""Figures for the cluster-hypothesis article (/library/cluster-hypothesis).

Run with the system python:  python tools/figures/cluster-hypothesis.py [png_dir]
Data: tools/experiments/clustering/cluster_hypothesis_more.json, written by
cluster_hypothesis_more.py (Cranfield, length-normalized TF-IDF vectors).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'cluster-hypothesis'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
D = json.load(open(ROOT / 'tools' / 'experiments' / 'clustering' / 'cluster_hypothesis_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. relevant documents among the five nearest neighbours: observed and chance
obs = np.array(D['count5']['observed'])
ch = np.array(D['count5']['chance'])
x = np.arange(6)
fig, ax = new(7, 3.8)
ax.bar(x - 0.2, obs, 0.4, color=C.series[0], label='observed')
ax.bar(x + 0.2, ch, 0.4, color=C.series[1], hatch='//', edgecolor=C.bg, label='expected by chance')
for i in x:
    ax.text(i - 0.2, obs[i] + 25, f'{obs[i]:.0f}', ha='center', fontsize=10, color=C.text)
    ax.text(i + 0.2, ch[i] + 25, f'{ch[i]:.0f}' if ch[i] >= 0.5 else '0', ha='center', fontsize=10, color=C.text)
ax.set_xticks(x)
ax.set_xlabel('Relevant documents among the five nearest neighbours')
ax.set_ylabel('Relevant documents')
ax.set_ylim(0, 1700)
ax.legend(loc='upper right', fontsize=11)
ax.grid(axis='x', visible=False)
finish(fig, 'neighbour-counts.svg')

# 2. van Rijsbergen's test: R-R and R-N similarity distributions (relative frequency)
s = D['simdist']
bins = np.array(s['bins'])
mid = (bins[:-1] + bins[1:]) / 2
rr = np.array(s['rr']) / s['rr_n']
rn = np.array(s['rn']) / s['rn_n']
fig, ax = new(7, 3.8)
ax.step(mid, rn, where='mid', color=C.series[1], lw=2, ls='--')
ax.step(mid, rr, where='mid', color=C.series[0], lw=2)
ax.text(0.085, rn.max() * 0.97, 'relevant and nonrelevant\n(R-N), mean 0.045', color=C.series[1], fontsize=11, va='top')
ax.text(0.25, rr[int(np.searchsorted(mid, 0.25))] + 0.03, 'both relevant to the query\n(R-R), mean 0.120', color=C.series[0], fontsize=11)
ax.set_xlim(0, 0.7)
ax.set_ylim(0, None)
ax.set_xlabel('Cosine similarity between the two documents')
ax.set_ylabel('Fraction of pairs')
finish(fig, 'similarity-distributions.svg')

# 3. neighbourhood size: precision of the k nearest neighbours against chance
ks = [r['k'] for r in D['ksweep']]
prec = [r['precision'] for r in D['ksweep']]
chance = [r['chance'] / r['k'] for r in D['ksweep']]
anyrel = [r['any'] for r in D['ksweep']]
fig, ax = new(7, 3.6)
ax.plot(ks, prec, color=C.series[0], marker='o')
ax.plot(ks, anyrel, color=C.series[2], marker='s', ls='-.')
ax.plot(ks, chance, color=C.series[1], marker='^', ls='--')
ax.text(20.6, prec[-1], 'fraction of neighbours\nthat are relevant', color=C.series[0], fontsize=11, va='center')
ax.text(20.6, anyrel[-1], 'at least one relevant\nneighbour', color=C.series[2], fontsize=11, va='center')
ax.text(10.5, chance[2] + 0.03, 'fraction expected by chance (under 0.01)', color=C.series[1], fontsize=11,
        va='bottom', ha='center')
for k, p in zip(ks, prec):
    ax.text(k, p + 0.04, f'{p:.2f}', ha='center', fontsize=10, color=C.text)
ax.set_xticks(ks)
ax.set_xlim(0, 30)
ax.set_ylim(0, 1)
ax.set_xlabel('Number of nearest neighbours examined, k')
ax.set_ylabel('Fraction')
finish(fig, 'neighbourhood-size.svg')
