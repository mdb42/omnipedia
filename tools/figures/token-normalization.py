"""Figure for /wiki/token-normalization: Reuters-21578 vocabulary under cumulative rules.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters> python tools/figures/token-normalization.py
The numbers come from tools/experiments/textproc/normalization.py. A PNG copy is written to
the directory in WIKIFIG_PNG if that is set.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'textproc'))
from wikifig import plt, C, new, save  # noqa: E402,F401
import normalization  # noqa: E402

SLUG = 'token-normalization'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


sizes = normalization.reuters_vocab()
labels = ['tokens\nas split\n(UAX #29)', 'NFKC', 'case\nfolding', 'diacritics\nremoved',
          'periods,\napostrophes\ndeleted', 'Porter\nstems']
vals = [n for _, n in sizes]
fig, ax = new(7, 3.9)
x = range(len(vals))
colors = [C.series[0]] * 5 + [C.muted]
bars = ax.bar(x, [v / 1000 for v in vals], color=colors, width=0.62)
bars[-1].set_hatch('///')
for i, v in enumerate(vals):
    d = '' if i == 0 else f'\n{100 * (v - vals[i - 1]) / vals[i - 1]:+.1f}%'
    ax.text(i, v / 1000 + 1, f'{v:,}{d}', ha='center', va='bottom', color=C.text, fontsize=11)
ax.set_xticks(list(x))
ax.set_xticklabels(labels, fontsize=11)
ax.set_ylabel('Distinct terms (thousands)')
ax.set_ylim(0, 75)
ax.grid(axis='x', visible=False)
out(fig, 'vocabulary-stages.svg')
