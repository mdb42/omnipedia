"""Figure for the library article hard-negatives-and-distillation.

    python tools/figures/hard-negatives-and-distillation.py      (system Python: matplotlib)

Reads tools/experiments/dense/data/hard-negatives.json, written by
tools/experiments/dense/hard-negatives-and-distillation.py, and writes
app/static/wiki/hard-negatives-and-distillation/query-185-scores.svg: the pinned encoder's cosine for
all 1,400 Cranfield abstracts against query 185, sorted, with the relevant abstracts and the two sets of
seven negatives of the article's first table marked. The inset magnifies the top 40 ranks, where the
relevant abstracts and the mined negatives are too close to tell apart at full scale.
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'dense' / 'data' / 'hard-negatives.json'
q = json.loads(DATA.read_text(encoding='utf-8'))['q185']
s = np.array(q['sorted'])
rank = np.arange(1, len(s) + 1)
GROUPS = [('relevant', q['rel_ranks'], C.series[2], 'o'), ('mined negatives', q['mined_ranks'], C.series[1], 'v'),
          ('random negatives', q['rand_ranks'], C.series[3], 's')]

fig, ax = new(width=7.6, height=4.0)
ax.plot(rank, s, color=C.muted, linewidth=1.4)
for name, ranks, col, mark in GROUPS:
    ax.scatter(ranks, s[np.array(ranks) - 1], color=col, marker=mark, s=34, zorder=3, label=name)
ax.set_xlabel('rank of the abstract by cosine with query 185')
ax.set_ylabel('cosine')
ax.set_xlim(-20, 1420)
ax.legend(loc='lower left', bbox_to_anchor=(0.02, 0.02))

ins = ax.inset_axes([0.33, 0.56, 0.42, 0.40])
top = 40
ins.plot(rank[:top], s[:top], color=C.muted, linewidth=1.2)
for name, ranks, col, mark in GROUPS:
    rr = np.array([r for r in ranks if r <= top], dtype=int)
    if len(rr):
        ins.scatter(rr, s[rr - 1], color=col, marker=mark, s=26, zorder=3)
ins.set_title('ranks 1 to 40', fontsize=10)
ins.tick_params(labelsize=9)
ins.set_xlim(0, top + 1)
fig.tight_layout()
save(fig, 'hard-negatives-and-distillation', 'query-185-scores.svg')
