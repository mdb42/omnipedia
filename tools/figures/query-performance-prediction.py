"""Figure for the library article query-performance-prediction.

clarity-against-ap.svg: for Cranfield's 225 queries, BM25's average precision against two clarity scores (bits):
left, the query model of Cronen-Townsend, Zhou and Croft (2002) weighted by P(q | d) over every abstract with a
query term; right, the same smoothed document models averaged with equal weight over BM25's top 10. Kendall's
tau-b is printed in each panel.

Reads tools/experiments/queries-and-conversations/data/query-performance-prediction.json, written by
tools/experiments/queries-and-conversations/query_performance_prediction.py. Run with the system Python.
"""
import json
from pathlib import Path

from scipy import stats

from wikifig import C, new, save

DATA = (Path(__file__).resolve().parents[1] / 'experiments' / 'queries-and-conversations' / 'data'
        / 'query-performance-prediction.json')
r = json.loads(DATA.read_text(encoding='utf-8'))
ap = r['ap']
fig, axes = new(7.0, 3.6, ncols=2, sharey=True)
for ax, key, title, col in ((axes[0], 'Clarity', 'weights P(q | d), all matching abstracts', C.series[0]),
                            (axes[1], 'ClarityU@10', 'equal weights, BM25 top 10', C.series[1])):
    x = r['pred'][key]
    ax.scatter(x, ap, s=10, color=col, alpha=0.75, linewidths=0)
    tau = stats.kendalltau(x, ap)[0]
    ax.set_title(title, fontsize=10, color=C.text)
    ax.text(0.97, 0.97, f'Kendall tau {tau:.3f}', transform=ax.transAxes, ha='right', va='top',
            fontsize=10, color=C.text)
    ax.set_xlabel('clarity score (bits)')
axes[0].set_ylabel('BM25 average precision')
axes[0].set_ylim(-0.02, 1.02)
save(fig, 'query-performance-prediction', 'clarity-against-ap.svg')
