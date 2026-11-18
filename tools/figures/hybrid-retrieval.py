"""Figure for the library article hybrid-retrieval.

ndcg-against-alpha.svg: mean nDCG@10 over Cranfield's 225 queries as a function of the weight alpha on the dense
score in the convex combination alpha * dense + (1 - alpha) * BM25, for min-max and z-score normalization (exact
step functions evaluated at alpha = 0.001, 0.002, ..., 0.999), with RRF (k = 60) as a horizontal line.

Reads tools/experiments/neural-ranking/data/hybrid-retrieval.json, written by
tools/experiments/neural-ranking/hybrid-retrieval.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'neural-ranking' / 'data' / 'hybrid-retrieval.json'
r = json.loads(DATA.read_text(encoding='utf-8'))
a = np.array(r['fine']['alpha'])
fig, ax = new(7.0, 4.0)
ax.plot(a, r['fine']['minmax'], color=C.series[0], linewidth=1.2, drawstyle='steps-mid')
ax.plot(a, r['fine']['z'], color=C.series[1], linewidth=1.0, linestyle='--', drawstyle='steps-mid')
rrf = r['cran_fixed']['RRF']['ndcg10']
bm, dn = r['cran_fixed']['BM25']['ndcg10'], r['cran_fixed']['dense']['ndcg10']
ax.axhline(rrf, color=C.series[2], linewidth=1.0, linestyle=':')
ax.text(0.02, rrf + 0.003, f'RRF {rrf:.3f}', color=C.series[2], fontsize=10)
ax.text(0.27, 0.381, 'min-max', color=C.series[0], fontsize=10)
ax.text(0.47, 0.403, 'z-score', color=C.series[1], fontsize=10)
ax.plot([0], [bm], marker='o', color=C.text, markersize=4)
ax.plot([1], [dn], marker='o', color=C.text, markersize=4)
ax.text(0.015, bm - 0.006, f'BM25 alone {bm:.3f}', color=C.text, fontsize=9, va='top')
ax.text(0.985, dn - 0.006, f'dense alone {dn:.3f}', color=C.text, fontsize=9, va='top', ha='right')
ax.set_xlim(0, 1)
ax.set_ylim(0.355, 0.43)
ax.set_xlabel(r'weight $\alpha$ on the dense score')
ax.set_ylabel('mean nDCG@10 (225 queries)')
save(fig, 'hybrid-retrieval', 'ndcg-against-alpha.svg')
