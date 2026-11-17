"""Figure for /library/federated-search.

Reads data/federated-search.json written by tools/experiments/query-processing/federated-search.py
(run that first). Run with the system Python (matplotlib):  python federated-search.py
Set WIKIFIG_PNG=<dir> to also write a PNG preview.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'federated-search'
DATA = HERE.parent / 'experiments' / 'query-processing' / 'data' / 'federated-search.json'
PNG = os.environ.get('WIKIFIG_PNG')

d = json.loads(DATA.read_text(encoding='utf-8'))
eff = d['topical']['eff']
methods = [('global', 'shared statistics'), ('ssl', 'regression on the sample'), ('cori-normalized', 'normalized scores'),
           ('cori-weighted', 'weights from selection'), ('raw', 'raw scores'), ('round-robin', 'round robin')]
fig, ax = new(7, 4.2)
h = 0.36
for i, (key, label) in enumerate(methods):
    three = eff[f'cori|3|{key}']
    ten = eff[f'all|10|{key}']
    y = len(methods) - 1 - i
    ax.barh(y + h / 2, three[0], height=h, color=C.series[0])
    ax.barh(y - h / 2, ten[0], height=h, color=C.series[1], hatch='//', edgecolor=C.bg, linewidth=0)
    ax.text(three[0] + 0.004, y + h / 2, f'{three[0]:.3f}', va='center', fontsize=10, color=C.text)
    ax.text(ten[0] + 0.004, y - h / 2, f'{ten[0]:.3f}', va='center', fontsize=10, color=C.text)
ax.axvline(d['ref_ndcg'], color=C.muted, lw=1.2, ls='--')
ax.text(d['ref_ndcg'] + 0.045, 2.5, 'single index, 0.368', color=C.muted, fontsize=10, va='center', rotation=90)
ax.set_yticks(range(len(methods)))
ax.set_yticklabels([m[1] for m in reversed(methods)])
ax.set_xlim(0, 0.47)
ax.set_xlabel('nDCG@10 (median of 30 topical splits)')
ax.grid(axis='y', visible=False)
ax.barh([-5], [0], color=C.series[0], label='three engines chosen by CORI')
ax.barh([-5], [0], color=C.series[1], hatch='//', label='all ten engines')
ax.set_ylim(-0.6, len(methods) + 0.5)
ax.legend(loc='upper left', fontsize=10, ncol=2)
if PNG:
    fig.savefig(Path(PNG) / 'federated-merging.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'federated-merging.svg')
