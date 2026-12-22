"""Figure for the library article sentence-and-passage-encoders.

cosine-separation.svg: densities of the cosine between a Cranfield query and an abstract, for abstracts
judged relevant to the query and for all others, under mean pooling, for the pair-trained pinned model and for the
MiniLM checkpoint it started from (not pair-trained).

Reads tools/experiments/dense/data/sentence-and-passage-encoders.json, written by
tools/experiments/dense/sentence-and-passage-encoders.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'dense' / 'data' / 'sentence-and-passage-encoders.json'
d = json.loads(DATA.read_text(encoding='utf-8'))
bins = np.array(d['hist']['bins'])
mid = (bins[:-1] + bins[1:]) / 2
geo = d['geometry']

fig, axes = new(7.0, 5.0, nrows=2, sharex=True)
panels = (('tuned', 'Pair-trained MiniLM (the pinned model)', 'tuned/mean'),
          ('untuned', 'MiniLM checkpoint (not pair-trained)', 'untuned/mean'))
for ax, (key, title, g) in zip(axes, panels):
    rel, non = np.array(d['hist'][key]['rel']), np.array(d['hist'][key]['nonrel'])
    ax.plot(mid, non, color=C.series[1], linestyle='--', label='other abstracts')
    ax.plot(mid, rel, color=C.series[0], label='relevant abstracts')
    ax.set_title(title, loc='left')
    ax.set_ylabel('density')
    ax.set_ylim(0, None)
    m_rel, m_non = geo[g]['rel'], geo[g]['nonrel']
    top = max(rel.max(), non.max())
    ax.annotate(f'other: mean {m_non:.3f}', (m_non, non.max()), xytext=(-8, 4), textcoords='offset points',
                ha='right', color=C.series[1], fontsize=10)
    ax.annotate(f'relevant: mean {m_rel:.3f}', (m_rel, rel.max()), xytext=(8, 4), textcoords='offset points',
                ha='left', color=C.series[0], fontsize=10)
    ax.set_ylim(0, top * 1.25)
axes[1].set_xlabel('cosine between query and abstract')
axes[1].set_xlim(-0.2, 1.0)
fig.tight_layout()
save(fig, 'sentence-and-passage-encoders', 'cosine-separation.svg')
