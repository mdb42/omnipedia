"""Figures for /wiki/index-construction: merge cost of auxiliary-index and logarithmic merging,
simulated on Reuters-21578 with an in-memory index of n = 10,000 postings.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters> python tools/figures/index-construction.py
The simulation is imported from tools/experiments/indexing/reuters_construction.py.
"""
import contextlib
import io
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'indexing'))
from wikifig import plt, C, new, save  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import reuters_construction as rc  # noqa: E402

SLUG = 'index-construction'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


n = 10_000
aux, lg, cnt, _ = rc.simulate(n)
indexed = np.cumsum([len(t) for t in rc.doc_terms])

fig, (a1, a2) = new(7, 5.0, nrows=2, sharex=True, gridspec_kw={'height_ratios': [2.2, 1]})
fig.subplots_adjust(hspace=0.12)
a1.plot(indexed / 1e3, np.array(aux) / 1e6, color=C.series[0], lw=2)
a1.plot(indexed / 1e3, np.array(lg) / 1e6, color=C.series[1], lw=2, ls='--')
a1.text(560, 22, f'auxiliary index\n{aux[-1] / 1e6:.1f} million', color=C.series[0], fontsize=11,
        ha='right', va='top')
a1.text(725, lg[-1] / 1e6 + 1.0, f'logarithmic merging, {lg[-1] / 1e6:.1f} million', color=C.series[1],
        fontsize=11, ha='right', va='bottom')
a1.set_ylabel('postings written\nby merges (millions)')
a2.step(indexed / 1e3, cnt, where='post', color=C.series[1], lw=1.4)
a2.set_ylabel('on-disk indexes\n(logarithmic)')
a2.set_yticks([0, 2, 4, 6])
a2.set_xlabel('postings indexed so far (thousands)')
a2.set_xlim(0, 740)
out(fig, 'merge-cost.svg')
print(aux[-1], lg[-1], max(cnt))
