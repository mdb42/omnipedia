"""Figure for /wiki/index-compression: bits per posting by document-frequency band on Reuters-21578,
for variable byte and gamma codes on d-gaps.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters> python tools/figures/index-compression.py
Numbers match tools/experiments/indexing/reuters_compression.py.
"""
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'indexing'))
from wikifig import plt, C, new, save  # noqa: E402
from codes import gamma_bits, gaps, vb_bytes  # noqa: E402
from reuters_data import build_index, documents  # noqa: E402

SLUG = 'index-compression'
PNG = os.environ.get('WIKIFIG_PNG')
docs = documents()
N = len(docs)
index = build_index(docs)
P = sum(len(v) for v in index.values())

bands = [(1, 1, '1'), (2, 9, '2–9'), (10, 99, '10–99'), (100, 999, '100–999'), (1000, N, '1,000+')]
vbr, gar, share, nterms = [], [], [], []
for lo, hi, _ in bands:
    sel = [p for p in index.values() if lo <= len(p) <= hi]
    pp = sum(len(p) for p in sel)
    vbr.append(8 * sum(vb_bytes(g) for p in sel for g in gaps(p)) / pp)
    gar.append(sum(gamma_bits(g) for p in sel for g in gaps(p)) / pp)
    share.append(pp / P)
    nterms.append(len(sel))

fig, ax = new(7, 4.0)
x = np.arange(len(bands))
w = 0.38
b1 = ax.bar(x - w / 2, vbr, w, color=C.series[0], label='variable byte')
b2 = ax.bar(x + w / 2, gar, w, color=C.series[1], hatch='//', edgecolor=C.bg, linewidth=0, label='gamma')
for xs, vals in ((x - w / 2, vbr), (x + w / 2, gar)):
    for xi, v in zip(xs, vals):
        ax.text(xi, v + 0.4, f'{v:.1f}', ha='center', va='bottom', fontsize=11, color=C.text)
ax.axhline(32, color=C.muted, lw=1, ls=':')
ax.text(4.55, 32.6, '32-bit integers', color=C.muted, fontsize=11, ha='right', va='bottom')
ax.set_xticks(x)
ax.set_xticklabels([f'{lab}\n({s:.0%})' for (_, _, lab), s in zip(bands, share)])
ax.set_ylabel('bits per posting')
ax.set_xlabel('document frequency band (share of all postings)')
ax.set_ylim(0, 37)
ax.legend(loc='upper right', bbox_to_anchor=(1.0, 0.86), fontsize=11)
ax.grid(axis='x', visible=False)
if PNG:
    fig.savefig(Path(PNG) / 'bits-per-posting.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'bits-per-posting.svg')
print([f'{v:.2f}' for v in vbr], [f'{v:.2f}' for v in gar], [f'{s:.3f}' for s in share], nterms)
