"""Figure for /wiki/stemming-and-lemmatization: the under/over-merging trade-off of five
conflation methods on the Reuters-21578 vocabulary, measured against WordNet lemmas.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters, wordnet, omw-1.4> python tools/figures/stemming-and-lemmatization.py
The numbers come from tools/experiments/textproc/stemming.py. A PNG copy is written to the
directory in WIKIFIG_PNG if that is set.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'textproc'))
from wikifig import plt, C, new, save  # noqa: E402,F401
import stemming  # noqa: E402

SLUG = 'stemming-and-lemmatization'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


counts = stemming.vocabulary()
classes = stemming.conflation(counts)
res = stemming.wordnet_eval(counts, classes)

fig, ax = new(7, 4.2)
marks = {'none': 'o', 'S stemmer': 's', 'Porter (1980)': 'D', 'Snowball English': '^', 'Lancaster': 'v'}
offs = {'none': (8, -4), 'S stemmer': (10, -2), 'Porter (1980)': (10, 8), 'Snowball English': (10, -16),
        'Lancaster': (-10, 10)}
for i, (name, (under, total, beyond, _)) in enumerate(res.items()):
    y = 100 * under / total
    ax.plot([beyond], [y], marks[name], color=C.series[i], ms=9)
    ax.annotate(name, (beyond, y), xytext=offs[name], textcoords='offset points', color=C.series[i],
                fontsize=11, ha='right' if name == 'Lancaster' else 'left')
ax.set_xlabel('Word pairs merged although their WordNet lemmas differ')
ax.set_ylabel('Same-lemma pairs left apart (%)')
ax.set_xlim(-300, 7000)
ax.set_ylim(0, 105)
out(fig, 'stemmer-tradeoff.svg')
