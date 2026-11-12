"""Figures for /wiki/inverted-index: the dictionary and postings of the four-document example.

Run with the system python:  python tools/figures/inverted-index.py
The index is computed by tools/experiments/indexing/toy_index.py's rules (the four Arctic
sentences; lowercase, the stop list of /wiki/search-engine-architecture, original Porter stemmer). A PNG copy goes to $WIKIFIG_PNG if set.
"""
import os
import re
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'app'))
from wikifig import plt, C, new, save  # noqa: E402
from porter import stem  # noqa: E402

SLUG = 'inverted-index'
PNG = os.environ.get('WIKIFIG_PNG')
DOCS = {1: "Arctic sea ice is declining as the climate warms.",
        2: "A warming climate threatens Arctic seabirds and their food.",
        3: "Climate models predict warmer winters in Europe.",
        4: "Seabirds of the Arctic: a field guide."}
STOP = {"a", "and", "as", "in", "is", "of", "the", "their"}

index = {}
for d, text in DOCS.items():
    for tok in re.findall(r"[a-z]+", text.lower()):
        if tok not in STOP:
            index.setdefault(stem(tok), [])
            if d not in index[stem(tok)]:
                index[stem(tok)].append(d)
terms = sorted(index)


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


fig, ax = new(7, 7.6)
ax.set_axis_off()
ax.set_xlim(0, 10)
n = len(terms)
ax.set_ylim(-0.1, n + 1.1)
row_h, box_h = 1.0, 0.72
tx, tw, dw = 0.2, 1.7, 0.7          # term column x, term width, df width
px, pw, gap = 4.0, 0.8, 0.3          # postings start x, posting width, gap

ax.text(tx + (tw + dw) / 2, n + 0.5, 'dictionary', ha='center', va='bottom', color=C.text, fontsize=12)
ax.text(tx + tw / 2, n - 0.05, 'term', ha='center', va='bottom', color=C.muted, fontsize=11)
ax.text(tx + tw + dw / 2, n - 0.05, 'df', ha='center', va='bottom', color=C.muted, fontsize=11)
ax.text(px + 2 * (pw + gap), n + 0.5, 'postings lists (docIDs, sorted)', ha='center', va='bottom',
        color=C.text, fontsize=12)

for r, t in enumerate(terms):
    y = n - 1 - r
    yc = y + 0.5 - box_h / 2 + box_h / 2
    y0 = y + (row_h - box_h) / 2 - 0.5 + 0.5
    ax.add_patch(Rectangle((tx, y0), tw, box_h, facecolor=C.surface2, edgecolor=C.muted, lw=0.8))
    ax.add_patch(Rectangle((tx + tw, y0), dw, box_h, facecolor=C.surface2, edgecolor=C.muted, lw=0.8))
    ax.text(tx + 0.12, y0 + box_h / 2, t, ha='left', va='center', color=C.text, fontsize=11, family='DejaVu Sans Mono')
    ax.text(tx + tw + dw / 2, y0 + box_h / 2, str(len(index[t])), ha='center', va='center', color=C.text, fontsize=11)
    ax.add_patch(FancyArrowPatch((tx + tw + dw + 0.05, y0 + box_h / 2), (px - 0.08, y0 + box_h / 2),
                                 arrowstyle='-|>', mutation_scale=10, color=C.muted, lw=0.9))
    for j, d in enumerate(index[t]):
        x = px + j * (pw + gap)
        ax.add_patch(Rectangle((x, y0), pw, box_h, facecolor=C.surface, edgecolor=C.series[0], lw=1.1))
        ax.text(x + pw / 2, y0 + box_h / 2, str(d), ha='center', va='center', color=C.text, fontsize=11)
        if j + 1 < len(index[t]):
            ax.add_patch(FancyArrowPatch((x + pw, y0 + box_h / 2), (x + pw + gap, y0 + box_h / 2),
                                         arrowstyle='-|>', mutation_scale=8, color=C.series[0], lw=0.8))
ax.text(px + 3 * (pw + gap) + 0.15, n - 1 - terms.index('arctic') + 0.5, '3 of 4 documents', color=C.muted,
        fontsize=11, va='center')
ax.text(px + 1 * (pw + gap) + 0.15, n - 1 - terms.index('sea') + 0.5, '1 posting', color=C.muted,
        fontsize=11, va='center')
out(fig, 'dictionary-and-postings.svg')
