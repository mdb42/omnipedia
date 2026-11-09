"""Figure for /wiki/porter-stemmer: how often each step changes a word of the
Reuters-21578 vocabulary.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters> python tools/figures/porter-stemmer.py
The numbers match tools/experiments/textproc/porter_stats.py. A PNG copy is written to the
directory in WIKIFIG_PNG if that is set.
"""
import collections
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'textproc'))
from wikifig import plt, C, new, save  # noqa: E402,F401
import porter_trace as pt  # noqa: E402
from stemming import vocabulary  # noqa: E402

SLUG = 'porter-stemmer'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


vocab = sorted(vocabulary())
changed = collections.Counter()
for w in vocab:
    for r in pt.trace(w)[1]:
        if r['fired'] and r['out'] != r['in']:
            changed[r['step']] += 1
steps = ['1a', '1b', '1c', '2', '3', '4', '5a', '5b']
what = ['plurals', '-ed, -ing', 'y to i', 'double\nsuffixes', 'more\nsuffixes', 'long\nstems',
        'final e', 'final ll']
vals = [100 * changed[s] / len(vocab) for s in steps]
fig, ax = new(7, 3.7)
ax.bar(range(len(steps)), vals, color=C.series[0], width=0.62)
for i, v in enumerate(vals):
    ax.text(i, v + 0.3, f'{v:.1f}%', ha='center', va='bottom', color=C.text, fontsize=11)
ax.set_xticks(range(len(steps)))
ax.set_xticklabels([f'{s}\n{w}' for s, w in zip(steps, what)], fontsize=11)
ax.set_ylabel('Words changed by the step (%)')
ax.set_ylim(0, 20)
ax.grid(axis='x', visible=False)
out(fig, 'step-changes.svg')
