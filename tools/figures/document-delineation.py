"""Figures for /wiki/document-delineation.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/udhr> python tools/figures/document-delineation.py
The numbers come from tools/experiments/textproc/delineation.py (Cavnar-Trenkle language
identification on the Universal Declaration of Human Rights, 30 seeded runs per length).
A PNG copy of each figure is written to the directory in WIKIFIG_PNG if that is set.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'textproc'))
from wikifig import plt, C, new, save  # noqa: E402,F401
import delineation  # noqa: E402

SLUG = 'document-delineation'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


res = delineation.langid()
L = sorted(res)
med = [100 * res[x][0] for x in L]
lo = [100 * res[x][1] for x in L]
hi = [100 * res[x][2] for x in L]

fig, ax = new(7, 3.9)
ax.fill_between(L, lo, hi, color=C.series[0], alpha=0.25, linewidth=0)
ax.plot(L, med, 'o-', color=C.series[0], ms=5)
ax.set_xscale('log')
ax.set_xticks(L)
ax.set_xticklabels([str(x) for x in L])
ax.minorticks_off()
ax.set_ylim(0, 100)
ax.axhline(100 / 9, color=C.muted, lw=1, ls=':')
ax.text(5, 100 / 9 + 2, 'chance, 9 languages', color=C.muted, fontsize=11)
for x, m in zip(L, med):
    if x in (5, 20, 100, 400):
        ax.annotate(f'{m:.0f}%', (x, m), xytext=(0, -18), textcoords='offset points', ha='center',
                    color=C.text, fontsize=11)
ax.annotate('a short query', xy=(15, 30), color=C.muted, fontsize=11, ha='center')
ax.annotate('a paragraph', xy=(420, 30), color=C.muted, fontsize=11, ha='right')
ax.set_xlabel('Length of the text to identify (characters, logarithmic scale)')
ax.set_ylabel('Identified correctly (%)')
out(fig, 'langid-length.svg')
