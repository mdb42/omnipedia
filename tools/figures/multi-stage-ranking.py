"""Figure for the library article multi-stage-ranking.

ceilings.svg: on Cranfield's 225 queries, for BM25's candidate lists of depth 10 to 100, the oracle nDCG@10
(the best any re-ordering of the candidates can reach) against the nDCG@10 the pinned cross-encoder reaches
by re-ranking them, with BM25 alone for reference; the same two curves for the bi-encoder's candidates.

Reads tools/experiments/neural-ranking/data/multi-stage-ranking.json, written by
tools/experiments/neural-ranking/multi-stage-ranking.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'neural-ranking' / 'data' / 'multi-stage-ranking.json'
d = json.loads(DATA.read_text(encoding='utf-8'))['depth']
depths = [10, 20, 30, 50, 100]

fig, ax = new(7.0, 4.2)
rows = (('bm25', C.series[1], '--', 'BM25'), ('dense', C.series[0], '-', 'bi-encoder'))
for first, color, ls, label in rows:
    orc = [d[f'{first}_{n}']['oracle'] for n in depths]
    ce = [d[f'{first}_{n}']['ce'] for n in depths]
    ax.plot(depths, orc, color=color, linestyle=ls, marker='o', markersize=4)
    ax.plot(depths, ce, color=color, linestyle=ls, marker='s', markersize=4)
    ax.text(104, orc[-1] + (0.012 if first == 'dense' else -0.012), f'oracle, {label} {orc[-1]:.3f}', color=color, va='center', fontsize=10)
    ax.text(104, ce[-1] + (0.012 if first == 'dense' else -0.012), f're-ranked, {label} {ce[-1]:.3f}', color=color, va='center', fontsize=10)
base = d['bm25_50']['base']
ax.axhline(base, color=C.muted, linewidth=0.8)
ax.text(55, base - 0.03, f'BM25 alone, no re-ranking {base:.3f}', color=C.text, fontsize=10)
ax.set_xlim(8, 102)
ax.set_ylim(0.3, 0.9)
ax.set_xticks(depths)
ax.set_xlabel('depth n: candidates from BM25 or the bi-encoder')
ax.set_ylabel('mean nDCG@10')
fig.subplots_adjust(right=0.66)
save(fig, 'multi-stage-ranking', 'ceilings.svg')
