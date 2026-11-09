"""Figures for /wiki/designing-a-modular-search-engine.

Run with the system python:  python tools/figures/designing-a-modular-search-engine.py [png_dir]
1. modules-sketch.svg: the components of the article's Python sketch and what each uses.
2. modules-site.svg: the modules of this site's search engine (app/search.py, app/query.py,
   app/porter.py, app/wiki.py, app/routes.py, app/static/js/search-core.js and search-ui.js)
   and the checks in tools/search/ that hold them together, as of November 2026.
An arrow A -> B means A calls or imports B; dashed arrows are data, not calls.
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'designing-a-modular-search-engine'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


W, H = 3.0, 0.9
BOXES = {}


def box(ax, key, x, y, title, sub=None, color=C.series[0], w=W, h=H, dashed=False):
    BOXES[key] = (x, y, w, h)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12',
                                facecolor=C.surface2, edgecolor=color, lw=2, ls='--' if dashed else '-'))
    if sub:
        ax.text(x, y + 0.17, title, ha='center', va='center', fontsize=11, color=C.text, fontweight='bold')
        ax.text(x, y - 0.21, sub, ha='center', va='center', fontsize=10, color=C.muted)
    else:
        ax.text(x, y, title, ha='center', va='center', fontsize=11, color=C.text, fontweight='bold')


def edge(key, toward):
    """Point where the segment from the box centre toward `toward` leaves the box."""
    x, y, w, h = BOXES[key]
    dx, dy = toward[0] - x, toward[1] - y
    hw, hh = w / 2 + 0.08, h / 2 + 0.08
    t = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return x + dx * t, y + dy * t


def arrow(ax, a, b, label=None, dashed=False, loff=(0, 0), ha='center'):
    ca, cb = BOXES[a][:2], BOXES[b][:2]
    p1, p2 = edge(a, cb), edge(b, ca)
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle='-|>', mutation_scale=14, color=C.muted, lw=1.4,
                                 ls='--' if dashed else '-', shrinkA=0, shrinkB=0))
    if label:
        mx, my = (p1[0] + p2[0]) / 2 + loff[0], (p1[1] + p2[1]) / 2 + loff[1]
        ax.text(mx, my, label, ha=ha, va='center', fontsize=10, color=C.muted)


def canvas(w, h, xlim, ylim):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect('equal')
    ax.axis('off')
    return fig, ax


X = (1.7, 5.4, 9.1)

# ---- 1. the sketch ------------------------------------------------------
fig, ax = canvas(7.2, 4.9, (0.0, 10.8), (-0.6, 5.6))
box(ax, 'ev', X[0], 5.0, 'Evaluator', 'queries + judgments', C.series[3])
box(ax, 'pr', X[2], 5.0, 'Presenter', 'titles, snippets', C.series[3])
box(ax, 'se', X[1], 3.4, 'SearchEngine', 'search(query, k)', C.series[0])
box(ax, 'an', X[0], 1.8, 'Analyzer', 'analyze(text)', C.series[2])
box(ax, 'ix', X[1], 1.8, 'Index', 'interface', C.series[1], dashed=True)
box(ax, 'rk', X[2], 1.8, 'Ranker', 'interface', C.series[1], dashed=True)
box(ax, 'src', X[0], 0.0, 'Document source', '(id, text) pairs', C.series[3])
box(ax, 'mem', X[1], 0.0, 'InMemoryIndex', 'add(id, text)', C.series[2])
box(ax, 'rks', X[2], 0.0, 'BooleanAnd, TfIdf', 'score(terms, index)', C.series[2])
arrow(ax, 'ev', 'se')
arrow(ax, 'pr', 'se')
arrow(ax, 'se', 'an')
arrow(ax, 'se', 'ix')
arrow(ax, 'se', 'rk')
arrow(ax, 'rk', 'ix')
arrow(ax, 'mem', 'ix', 'implements', dashed=True, loff=(0.12, 0), ha='left')
arrow(ax, 'rks', 'rk', 'implements', dashed=True, loff=(0.12, 0), ha='left')
arrow(ax, 'mem', 'an')
arrow(ax, 'src', 'mem', dashed=True)
ax.text(10.8, -0.75, 'arrow: calls or uses    dashed: implements, or data', ha='right', va='center',
        fontsize=10, color=C.muted)
finish(fig, 'modules-sketch.svg')

# ---- 2. this site ---------------------------------------------------------
fig, ax = canvas(7.2, 6.0, (0.0, 10.8), (0.3, 7.3))
box(ax, 'ui', X[0], 6.6, 'search-ui.js', 'the search box', C.series[3])
box(ax, 'core', X[1], 6.6, 'search-core.js', 'instant results', C.series[3])
box(ax, 'par', X[2], 6.6, 'test_parity.py', 'browser = server', C.series[4])
box(ax, 'rt', X[0], 4.8, 'routes.py', '/search, index JSON', C.series[0])
box(ax, 'ix', X[1], 4.8, 'SearchIndex', 'search.py', C.series[0])
box(ax, 'ev', X[2], 4.8, 'evaluate.py', 'MRR, queries.tsv', C.series[4])
box(ax, 'wk', X[0], 3.0, 'wiki.py', 'loads articles', C.series[2])
box(ax, 'qp', X[1], 3.0, 'query.py', 'parse -> tree', C.series[2])
box(ax, 'po', X[2], 3.0, 'porter.py', 'stem(word)', C.series[2])
box(ax, 'md', X[0], 1.2, 'content/wiki/*.md', None, C.muted)
box(ax, 'cp', X[2], 1.2, 'check_porter.py', 'against NLTK', C.series[4])
arrow(ax, 'ui', 'core')
arrow(ax, 'core', 'rt', 'fetches export()', dashed=True, loff=(-0.25, 0.12), ha='right')
arrow(ax, 'rt', 'ix')
arrow(ax, 'rt', 'wk')
arrow(ax, 'ix', 'wk')
arrow(ax, 'ix', 'qp')
arrow(ax, 'ix', 'po')
arrow(ax, 'wk', 'md', 'reads', dashed=True, loff=(0.12, 0), ha='left')
arrow(ax, 'par', 'core')
arrow(ax, 'par', 'ix')
arrow(ax, 'ev', 'ix')
arrow(ax, 'cp', 'po')
ax.text(10.8, 0.45, 'arrow: calls or imports    dashed: data', ha='right', va='center', fontsize=10,
        color=C.muted)
finish(fig, 'modules-site.svg')
