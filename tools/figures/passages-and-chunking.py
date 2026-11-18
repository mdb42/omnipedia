"""Figure for the library article passages-and-chunking.

size-and-prefix.svg: topical nDCG@10 (left) and known-item MRR (right) of page rankings by best chunk, against
the window size in words (disjoint windows), for BM25 and the dense encoder, each with and without the
title prefix; the site's own passages (median 198 words) marked separately.

Reads tools/experiments/rag/data/passages-and-chunking.json, written by
tools/experiments/rag/passages-and-chunking.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'rag' / 'data' / 'passages-and-chunking.json'
r = json.loads(DATA.read_text(encoding='utf-8'))
rows = {(x['kind'], x['name']): x for x in r['rows']}
fig, axes = new(8.0, 3.8, ncols=2)
series = [('bm25', '', 'BM25', C.series[0], '-'), ('bm25', '-bare', 'BM25, no title', C.series[0], ':'),
          ('dense', '', 'dense', C.series[1], '-'), ('dense', '-bare', 'dense, no title', C.series[1], ':')]
for ax, metric, label in ((axes[0], 'ndcg10', 'topical nDCG@10'), (axes[1], 'mrr', 'known-item MRR')):
    for kind, suffix, name, color, ls in series:
        pts = [(w, rows[(kind, f'win-{w}-{w}{suffix}')][metric]) for w in (25, 50, 100, 200, 400)
               if (kind, f'win-{w}-{w}{suffix}') in rows]
        if len(pts) < 2:
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], marker='o', color=color, linestyle='none',
                        markerfacecolor='none')
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker='o', markersize=4, color=color, linestyle=ls,
                linewidth=1.6, label=name)
    for kind, color in (('bm25', C.series[0]), ('dense', C.series[1])):
        w = rows[(kind, 'warehouse')]
        ax.plot([w['median_words']], [w[metric]], marker='*', markersize=11, color=color, linestyle='none')
    ax.set_xscale('log')
    ax.set_xticks([25, 50, 100, 200, 400])
    ax.set_xticklabels(['25', '50', '100', '200', '400'])
    ax.set_xlabel('window size (words)')
    ax.set_title(label)
axes[0].legend(fontsize=9, loc='lower right')
axes[1].text(198, rows[('bm25', 'warehouse')]['mrr'] + 0.02, "site's passages", color=C.text, fontsize=9, ha='center')
save(fig, 'passages-and-chunking', 'size-and-prefix.svg')
