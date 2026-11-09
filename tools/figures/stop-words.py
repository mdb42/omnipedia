"""Figures for /wiki/stop-words.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters, corpora/stopwords> python tools/figures/stop-words.py
The numbers come from tools/experiments/textproc/stopwords.py (Reuters-21578, lowercase runs
of letters as in /wiki/term-statistics). A PNG copy of each figure is written to the
directory in WIKIFIG_PNG if that is set.
"""
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'textproc'))
from wikifig import plt, C, new, save  # noqa: E402,F401
import stopwords  # noqa: E402

SLUG = 'stop-words'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


N, cf, df, ranked, NLTK = stopwords.main()
LUCENE = stopwords.LUCENE
T = sum(cf.values())
P = sum(df.values())

# ---------- the 30 most frequent terms, by which list holds them ----------
top = ranked[:30]
fig, ax = new(7, 6.4)
y = np.arange(len(top))[::-1]
kinds = []
for t in top:
    if t in LUCENE:
        kinds.append(0)
    elif t in NLTK:
        kinds.append(1)
    else:
        kinds.append(2)
styles = [dict(color=C.series[0]), dict(color=C.series[1], hatch='///'), dict(color=C.series[2], hatch='...')]
labels = ["on Lucene's list (and NLTK's)", 'on the NLTK list only', 'on neither list']
for k in range(3):
    idx = [i for i, kk in enumerate(kinds) if kk == k]
    ax.barh(y[idx], [100 * cf[top[i]] / T for i in idx], height=0.72, label=labels[k],
            edgecolor=C.bg, linewidth=0, **styles[k])
ax.set_yticks(y)
ax.set_yticklabels(top, fontsize=11)
ax.set_xlabel('Share of all tokens (%)')
ax.grid(axis='y', visible=False)
ax.legend(loc='lower right', fontsize=11)
ax.set_ylim(-0.7, len(top) - 0.3)
for i, t in enumerate(top):
    if t in ('lt', 's', 'u', 'mln', 'said'):
        ax.text(100 * cf[t] / T + 0.08, y[i], {'lt': 'from "&lt;"', 's': "from 's and U.S.",
                                              'u': 'from U.S.', 'mln': 'million', 'said': ''}[t],
                va='center', color=C.muted, fontsize=11)
out(fig, 'top-terms.svg')

# ---------- removing the top k terms: share of tokens vs share of document postings ----------
ks = np.arange(1, 1001)
cum_t = np.cumsum([cf[t] for t in ranked[:1000]]) / T * 100
cum_p = np.cumsum([df[t] for t in ranked[:1000]]) / P * 100
fig, ax = new(7, 4.0)
ax.plot(ks, cum_t, color=C.series[0], label='_')
ax.plot(ks, cum_p, color=C.series[1], ls='--', label='_')
ax.set_xscale('log')
ax.text(1.15, 19, 'tokens (positional postings)', color=C.series[0], fontsize=11, ha='left')
ax.text(45, 10, 'document postings', color=C.series[1], fontsize=11, ha='left')
for name, L, mk in (('Lucene, 33 words', LUCENE, 'o'), ('NLTK, 198 words', NLTK, 's')):
    st = 100 * sum(cf[w] for w in L) / T
    sp = 100 * sum(df[w] for w in L) / P
    x = len(L)
    ax.plot([x], [st], mk, color=C.text, ms=7, mfc='none', mew=1.6)
    ax.plot([x], [sp], mk, color=C.text, ms=7, mfc='none', mew=1.6)
    ax.annotate(f'{name}\n{st:.0f}% / {sp:.0f}%', (x, st), xytext=(-12, 22), textcoords='offset points',
                ha='right', color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.set_xlabel('Stop list: the k most frequent terms (logarithmic scale)')
ax.set_ylabel('Removed (%)')
ax.set_ylim(0, 80)
ax.set_xlim(1, 1000)
out(fig, 'stoplist-savings.svg')
