"""Figure for the library article late-interaction-and-colbert.

maxsim-query-185.svg: cosines between the 32 query vectors of Cranfield query 185 and the 159 vectors of
abstract 856 under ColBERTv2, with each row's maximum (the term MaxSim adds) marked.

Reads tools/experiments/neural-ranking/data/late-interaction-and-colbert.json, written by
tools/experiments/neural-ranking/late-interaction-and-colbert.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'neural-ranking' / 'data' / 'late-interaction-and-colbert.json'
r = json.loads(DATA.read_text(encoding='utf-8'))
S = np.array(r['q185_856_sim'])
qt = ['[Q]' if t == '[unused0]' else t for t in r['q185_tokens']]
fig, ax = new(7.4, 4.6)
cmap = LinearSegmentedColormap.from_list('ramp', ['#0f0f13'] + C.seq)
im = ax.imshow(S, aspect='auto', cmap=cmap, vmin=0, vmax=1, interpolation='nearest')
best = S.argmax(axis=1)
ax.scatter(best, np.arange(len(best)), s=14, facecolors='none', edgecolors=C.series[1], linewidths=1.0)
ax.grid(False)
ax.set_yticks(range(len(qt)))
ax.set_yticklabels([('full stop' if t == '.' else t) if i < 9 else ('[MASK] x 23' if i == 9 else '') for i, t in enumerate(qt)],
                   fontsize=9)
fig.subplots_adjust(left=0.2)
ax.set_xlabel('the 159 vectors of abstract 856, in text order')
ax.set_ylabel('the 32 query vectors')
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
cb.set_label('cosine')
ax.text(158, -1.2, 'circles: each row\'s best match; MaxSim adds them up', color=C.series[1], fontsize=9, ha='right')
save(fig, 'late-interaction-and-colbert', 'maxsim-query-185.svg')
