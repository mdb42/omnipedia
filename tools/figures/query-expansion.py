"""Figures for the query-expansion article, from tools/experiments/cranfield/data/qe.json
(written by qe_example.py).

global-vs-local.svg: change in average precision for each of the 225 Cranfield queries, sorted,
    for global expansion from the association thesaurus (against BM25, left) and for RM3
    (against Dirichlet query likelihood, right).

Run: python tools/figures/query-expansion.py [png_dir]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'qe.json').read_text(encoding='utf-8'))
pq = g['per_query']
panels = [
    ('Global: thesaurus terms added to BM25', [a - b for a, b in zip(pq['global'], pq['bm25'])],
     sum(pq['bm25']) / len(pq['bm25']), sum(pq['global']) / len(pq['global'])),
    ('Local: RM3 on query likelihood', [a - b for a, b in zip(pq['rm3'], pq['ql'])],
     sum(pq['ql']) / len(pq['ql']), sum(pq['rm3']) / len(pq['rm3'])),
]
fig, axes = new(7, 3.6, ncols=2, sharey=True)
for ax, (title, delta, m0, m1) in zip(axes, panels):
    d = sorted(delta)
    ax.bar(range(len(d)), d, width=1.0, color=[C.series[0] if v > 1e-9 else C.series[1] for v in d])
    ax.axhline(0, color=C.muted, linewidth=0.8)
    ax.set_xlim(-1, len(d))
    ax.grid(axis='x', visible=False)
    ax.set_xticks([])
    ax.set_xlabel('queries, sorted by change')
    ax.set_title(title, fontsize=11)
    harmed = sum(1 for v in d if v < -1e-9)
    improved = sum(1 for v in d if v > 1e-9)
    ax.text(3, 0.33, f'{harmed} harmed', fontsize=10, color=C.series[1])
    ax.text(len(d) * 0.5, -0.33, f'{improved} improved', fontsize=10, color=C.series[0])
    ax.text(3, -0.45, f'MAP {m0:.3f} to {m1:.3f}', fontsize=10, color=C.text)
axes[0].set_ylabel('change in average precision')
axes[0].set_ylim(-0.5, 0.5)
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'qe-global-vs-local.png', dpi=110, facecolor=C.bg)
save(fig, 'query-expansion', 'global-vs-local.svg')
