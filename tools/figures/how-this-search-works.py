"""Figures for /library/how-this-search-works.

1. pipeline.svg: how a page becomes postings at startup, how a query becomes a ranked list,
   and the export that lets the browser rank without the server's code (app/search.py,
   app/query.py, app/porter.py, app/static/js/search-core.js, as of November 2026).
2. score-breakdown.svg: the score of the top five pages for the query "porter stemmer",
   split into each term's BM25F contribution and the title bonus, from
   tools/experiments/search/data/how-this-search-works.json (written by
   tools/experiments/search/how-this-search-works.py; run that first).

Run with the system python:  python tools/figures/how-this-search-works.py [png_dir]
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'how-this-search-works'
DATA = HERE.parent / 'experiments' / 'search' / 'data' / 'how-this-search-works.json'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# ---------------------------------------------------------------- 1. pipeline
BOXES = {}


def box(ax, key, x, y, title, sub, color, w=5.3, h=1.3):
    BOXES[key] = (x, y, w, h)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12',
                                facecolor=C.surface2, edgecolor=color, lw=2))
    ax.text(x, y + 0.3, title, ha='center', va='center', fontsize=11.5, color=C.text, fontweight='bold')
    ax.text(x, y - 0.2, sub, ha='center', va='center', fontsize=10, color=C.muted, linespacing=1.3)


def arrow(ax, a, b, label=None, dashed=False, side='right'):
    xa, ya, wa, ha = BOXES[a]
    xb, yb, wb, hb = BOXES[b]
    if abs(xa - xb) < 0.01:                       # vertical
        p1, p2 = (xa, ya - ha / 2 - 0.05), (xb, yb + hb / 2 + 0.05)
    else:                                         # horizontal
        sgn = 1 if xb > xa else -1
        p1, p2 = (xa + sgn * (wa / 2 + 0.05), ya), (xb - sgn * (wb / 2 + 0.05), yb)
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle='-|>', mutation_scale=14, color=C.muted, lw=1.4,
                                 ls='--' if dashed else '-', shrinkA=0, shrinkB=0))
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if abs(xa - xb) < 0.01:
            ax.text(mx + 0.15, my, label, ha='left', va='center', fontsize=10, color=C.muted)
        else:
            ax.text(mx, my + 0.22, label, ha='center', va='bottom', fontsize=10, color=C.muted)


fig, ax = plt.subplots(figsize=(7.2, 8.6))
ax.set_xlim(-0.2, 12.2)
ax.set_ylim(-0.4, 14.6)
ax.set_aspect('equal')
ax.axis('off')
L, R = 2.75, 9.25
ax.text(L, 14.2, 'At startup: every page', ha='center', fontsize=12, color=C.text)
ax.text(R, 14.2, 'Per query: "porter stemmer"', ha='center', fontsize=12, color=C.text)
ix, qc = C.series[0], C.series[1]
box(ax, 'page', L, 13.0, 'Markdown page', 'app/content/.../<slug>.md\nread by app/wiki.py', ix)
box(ax, 'fields', L, 10.9, 'Five fields', 'title 12, summary+tags 1,\nheadings 4, body 1, math 0.1', ix)
box(ax, 'tokens', L, 8.8, 'Tokens', 'fold accents and case, Greek\nletters to names, runs of a-z0-9', ix)
box(ax, 'stems', L, 6.7, 'Index terms', 'drop 33 stop words (positions\nstill counted), Porter stems', ix)
box(ax, 'post', L, 4.6, 'Positional postings', 'term → field → page → packed\npositions; field lengths', ix)
box(ax, 'query', R, 13.0, 'Query text', 'free text, or Boolean when it\nhas AND, OR, NOT or ( )', qc)
box(ax, 'tree', R, 10.9, 'Parse tree', 'app/query.py; words stay\nunanalyzed until evaluation', qc)
box(ax, 'match', R, 8.8, 'Matching pages', 'sets: OR, AND, NOT;\nphrases checked by position', qc)
box(ax, 'score', R, 6.7, 'BM25F + title bonus', 'k1 1.2, b 0.5 per field;\nexact titles ranked first', qc)
box(ax, 'res', R, 4.6, 'Results', 'snippet per page (/search);\npassages (/api/search)', qc)
box(ax, 'export', L, 1.6, 'Exported weights', '/search-index.json: one number\nper (term, page) pair', C.series[2])
box(ax, 'browser', R, 1.6, 'Instant results', 'search-core.js adds the\nweights of the typed terms', C.series[2])
for a, b in (('page', 'fields'), ('fields', 'tokens'), ('tokens', 'stems'), ('stems', 'post'),
             ('query', 'tree'), ('tree', 'match'), ('match', 'score'), ('score', 'res')):
    arrow(ax, a, b)
arrow(ax, 'post', 'export', 'precompute')
arrow(ax, 'export', 'browser')
# postings feed both matching and scoring
xa, ya, wa, ha = BOXES['post']
for key in ('match', 'score'):
    xb, yb, wb, hb = BOXES[key]
    ax.add_patch(FancyArrowPatch((xa + wa / 2 + 0.05, ya + 0.15), (xb - wb / 2 - 0.05, yb - 0.1),
                                 arrowstyle='-|>', mutation_scale=14, color=C.muted, lw=1.2, ls='--',
                                 shrinkA=0, shrinkB=0, connectionstyle='arc3,rad=0.0'))
finish(fig, 'pipeline.svg')

# ---------------------------------------------------------------- 2. score breakdown
d = json.loads(DATA.read_text(encoding='utf-8'))['worked']
ranked = d['ranked'][::-1]
terms = d['terms']
fig, ax = new(7.2, 3.6)
y = range(len(ranked))
left = [0.0] * len(ranked)
colors = [C.series[0], C.series[2], C.series[3]]
hatches = ['', '//', '..']
parts = [(f'"{t}"', [r['contrib'][t] for r in ranked]) for t in terms] + [('title bonus', [r['bonus'] for r in ranked])]
for (label, vals), col, hat in zip(parts, colors, hatches):
    ax.barh(list(y), vals, left=left, color=col, height=0.62, label=label, hatch=hat,
            edgecolor=C.bg, linewidth=0.8)
    left = [a + b for a, b in zip(left, vals)]
for i, r in enumerate(ranked):
    ax.text(left[i] + 0.08, i, f'{r["total"]:.2f}', va='center', ha='left', fontsize=10.5, color=C.text)
ceiling = sum(d['idf'].values())
ax.axvline(ceiling, color=C.muted, ls='--', lw=1.2, zorder=0)
ax.text(ceiling + 0.1, 0.5, f'sum of the IDFs = {ceiling:.2f}:\nthe most BM25F can give', fontsize=10,
        color=C.muted, va='center')
ax.set_yticks(list(y))
ax.set_yticklabels([r['title'] for r in ranked], fontsize=10.5)
ax.set_xlabel('score')
ax.set_xlim(0, max(left) + 1.0)
ax.grid(axis='y', visible=False)
ax.legend(loc='upper center', fontsize=10, ncol=3, bbox_to_anchor=(0.45, -0.18))
finish(fig, 'score-breakdown.svg')
