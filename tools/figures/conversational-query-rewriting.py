"""Figure for the library article conversational-query-rewriting.

Reads tools/experiments/queries-and-conversations/data/conversational-query-rewriting.json (written by
conversational-query-rewriting.py) and plots, for each rewrite of the conversational Cranfield queries, its
BLEU against the gold rewrite (x) and its retrieval effectiveness (y, nDCG@10), BM25 and dense side by side.
Points are medians over seeds; bars span the interquartile range. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / 'tools' / 'experiments' / 'queries-and-conversations' / 'data' /
                   'conversational-query-rewriting.json').read_text(encoding='utf-8'))

LABEL = {'gold': 'gold rewrite', 'raw': 'follow-up alone', 'prev': '+ previous turn', 'first': '+ first turn',
         'all': '+ all history', 'all2': '+ all, follow-up x2', 'rule': 'rule terms', 'oracle': 'label terms',
         'referent': 'model referent', 'rewrite': 'model rewrite'}
MARK = {'gold': 'o', 'raw': 's', 'prev': 'v', 'first': '^', 'all': 'D', 'all2': 'd', 'rule': 'P',
        'oracle': 'X', 'referent': '*', 'rewrite': 'h'}
# label offsets in points, chosen so that labels do not overlap (per panel)
OFF = {'bm25': {'gold': (-8, -14), 'raw': (6, -4), 'prev': (6, -4), 'first': (6, -4), 'all': (6, -4),
                'all2': (-10, -16), 'rule': (-6, 6), 'oracle': (-74, 0), 'referent': (6, -10), 'rewrite': (6, 2)},
       'dense': {'gold': (-8, -14), 'raw': (6, -4), 'prev': (6, -4), 'first': (6, -4), 'all': (6, -4),
                 'all2': (6, 2), 'rule': (-6, 6), 'oracle': (-74, 0), 'referent': (6, -10), 'rewrite': (6, 2)}}

fig, axes = new(width=8.0, height=4.2, ncols=2, sharey=True)
for ax, retr, title in zip(axes, ('bm25', 'dense'), ('BM25', 'dense retriever (MiniLM)')):
    for i, (m, row) in enumerate(DATA.items()):
        x = row['bleu'][0]
        y, lo, hi = row[f'{retr}_ndcg']
        col = C.series[i % len(C.series)]
        ax.errorbar([x], [y], yerr=[[y - lo], [hi - y]], fmt=MARK[m], color=col, ms=7, capsize=2, lw=1)
        ax.annotate(LABEL[m], (x, y), textcoords='offset points', xytext=OFF[retr].get(m, (6, -4)),
                    fontsize=9, color=C.text)
    ax.set_title(title)
    ax.set_xlabel('BLEU against the gold rewrite')
    ax.set_xlim(0.15, 1.08)
    ax.grid(True, color=C.grid, lw=0.6)
axes[0].set_ylabel('nDCG@10 (mean of 225 queries)')
fig.tight_layout()
save(fig, 'conversational-query-rewriting', 'bleu-against-retrieval.svg')
