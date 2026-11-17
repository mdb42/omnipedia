"""Figure for /library/block-max-indexes: the BM25 contributions of the Reuters postings list of "oil",
its upper bound, and the maxima of its blocks of 64 postings.

Run with the system python:  python tools/figures/block-max-indexes.py
Reads tools/experiments/query-processing/data/block_max_oil.json, which
tools/experiments/query-processing/block-max-indexes.py writes.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'block-max-indexes'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'query-processing' / 'data' / 'block_max_oil.json')
               .read_text(encoding='utf-8'))
S = 10 ** 4
docs, imps = d['docs'], [x / S for x in d['imps']]
U = d['U'] / S
last, bmax = d['last'], [x / S for x in d['bmax']]

fig, ax = new(7.4, 4.2)
ax.scatter(docs, imps, s=7, color=C.series[0], alpha=0.75, linewidths=0, label='contribution of one posting')
# block maxima as a step: block j covers (last[j-1], last[j]]
xs, ys = [], []
start = docs[0]
for e, m in zip(last, bmax):
    xs += [start, e]
    ys += [m, m]
    start = e
ax.plot(xs, ys, color=C.series[1], lw=2.2, label='block maximum (blocks of 64 postings)')
ax.axhline(U, color=C.text, lw=1.4, ls='--')
ax.text(docs[-1], U + 0.12, f'list upper bound {U:.2f}', ha='right', va='bottom', fontsize=11, color=C.text)
ax.set_xlabel('docID (stories in filing order)')
ax.set_ylabel('BM25 contribution of "oil"')
ax.set_ylim(0, U + 2.0)
ax.set_xlim(0, docs[-1] + 150)
ax.legend(loc='upper left', fontsize=11, ncol=1, markerscale=2.5)
if PNG:
    fig.savefig(Path(PNG) / 'block-maxima-oil.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'block-maxima-oil.svg')
