"""Figure for the library article dense-passage-retrieval.

recall-curves.svg: mean recall over Cranfield's 225 queries at every cutoff from 1 to 1,000, for BM25, the
dense retriever (the unit's pinned bi-encoder, exhaustive search) and their reciprocal rank fusion.

Reads tools/experiments/dense/data/dense-passage-retrieval.json, written by
tools/experiments/dense/dense-passage-retrieval.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'dense' / 'data' / 'dense-passage-retrieval.json'
curve = json.loads(DATA.read_text(encoding='utf-8'))['cranfield']['recall_curve']
k = np.arange(1, 1001)

fig, ax = new(7.0, 4.0)
styles = (('BM25', C.series[1], '--', 'BM25'), ('dense', C.series[0], '-', 'dense'), ('RRF', C.series[2], ':', 'fused (RRF)'))
for name, color, ls, label in styles:
    y = np.array(curve[name])
    ax.plot(k, y, color=color, linestyle=ls)
for name, color, ls, label in styles:
    y = np.array(curve[name])
    dy = {'BM25': -0.06, 'dense': -0.02, 'RRF': 0.045}[name]
    ax.text(1080, y[-1] + dy, f'{label} {y[-1]:.3f}', color=color, va='center', fontsize=10)
ax.axvline(10, color=C.muted, linewidth=0.8)
ax.axvline(100, color=C.muted, linewidth=0.8)
for kk in (10, 100):
    b, dn = curve['BM25'][kk - 1], curve['dense'][kk - 1]
    ax.text(kk * 1.06, 0.06 if kk == 10 else 0.2, f'at {kk}:\nBM25 {b:.3f}\ndense {dn:.3f}', color=C.text, fontsize=9, va='bottom')
ax.set_xscale('log')
ax.set_xlim(1, 1000)
ax.set_ylim(0, 1.0)
ax.set_xlabel('cutoff k (results kept), logarithmic scale')
ax.set_ylabel('mean recall@k')
fig.subplots_adjust(right=0.8)
save(fig, 'dense-passage-retrieval', 'recall-curves.svg')
