"""Figure for the library article contrastive-training-for-retrieval.

toy-training.svg: nDCG@10 on Cranfield's 225 queries after the toy training run of
tools/experiments/dense/toytrain.py, one dot per seed (30 per condition), with the untrained network as a
horizontal line and each condition's median marked.

Reads tools/experiments/dense/data/toytrain.json. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'dense' / 'data' / 'toytrain.json'
d = json.loads(DATA.read_text(encoding='utf-8'))
conds = (('all', '15 negatives\ntemperature 0.05', C.series[0], 'o'),
         ('one', '1 negative\ntemperature 0.05', C.series[2], 's'),
         ('tau1', '15 negatives\ntemperature 1', C.series[1], '^'))

fig, ax = new(7.0, 3.8)
base = d['baseline']['ndcg10']
ax.axhline(base, color=C.muted, linewidth=1.2, linestyle='--')
ax.text(2.48, base + 0.003, f'before training {base:.3f}', color=C.text, fontsize=10, ha='right', va='bottom')
for x, (key, label, color, marker) in enumerate(conds):
    v = np.array([r['ndcg10'] for r in sorted(d['runs'][key], key=lambda r: r['seed'])])
    jitter = (np.arange(len(v)) % 10 - 4.5) * 0.03          # deterministic spread, by seed
    ax.scatter(x + jitter, v, color=color, marker=marker, s=22, alpha=0.9)
    med = float(np.median(v))
    ax.plot([x - 0.25, x + 0.25], [med, med], color=C.text, linewidth=1.5)
    ax.text(x + 0.28, med, f'median {med:.3f}', color=C.text, fontsize=10, va='center')
ax.set_xticks(range(len(conds)))
ax.set_xticklabels([c[1] for c in conds])
ax.set_xlim(-0.5, 2.9)
ax.set_ylim(0, None)
ax.set_ylabel('nDCG@10 after 20 steps')
ax.grid(axis='x', visible=False)
save(fig, 'contrastive-training-for-retrieval', 'toy-training.svg')
