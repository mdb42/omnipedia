"""Figure for the parsing-boolean-queries article: the two parse trees of
`paper OR date AND book`, with conventional precedence and strictly left to right, each node
labelled with the set of documents it evaluates to (postings paper {1,2}, date {2,3}, book {3,4}).

Run: python tools/figures/parsing-boolean-queries.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

POST = {'paper': {1, 2}, 'date': {2, 3}, 'book': {3, 4}}


def ev(n):
    if n[0] == 'TERM':
        return POST[n[1]]
    a, b = ev(n[1]), ev(n[2])
    return a & b if n[0] == 'AND' else a | b


def fmt(s):
    return '{' + ', '.join(map(str, sorted(s))) + '}' if s else '{ }'


def draw(ax, node, x, y, dx, col):
    label = node[1] if node[0] == 'TERM' else node[0]
    ops = node[0] != 'TERM'
    if ops:
        for child, cx in ((node[1], x - dx), (node[2], x + dx)):
            ax.plot([x, cx], [y - 0.58, y - 1.2 + 0.2], color=C.muted, linewidth=1.3, zorder=1)
            draw(ax, child, cx, y - 1.2, dx * 0.5, col)
    ax.add_patch(FancyBboxPatch((x - 0.42, y - 0.2), 0.84, 0.4, boxstyle='round,pad=0.02',
                                facecolor=C.surface2, edgecolor=col if ops else C.grid, linewidth=1.5, zorder=2))
    ax.text(x, y, label, ha='center', va='center', fontsize=11, color=C.text,
            fontweight='bold' if ops else 'normal', zorder=3)
    ax.text(x, y - 0.36, fmt(ev(node)), ha='center', va='center', fontsize=11, color=col, zorder=3)


prec = ('OR', ('TERM', 'paper'), ('AND', ('TERM', 'date'), ('TERM', 'book')))
l2r = ('AND', ('OR', ('TERM', 'paper'), ('TERM', 'date')), ('TERM', 'book'))
fig, axes = new(7, 3.6, ncols=2)
for ax, tree, title, col in ((axes[0], prec, 'AND binds tighter', C.series[0]),
                             (axes[1], l2r, 'Left to right', C.series[1])):
    ax.axis('off')
    ax.set_xlim(-2.2, 2.2)
    ax.set_ylim(-3.0, 0.3)
    draw(ax, tree, 0, 0, 1.05, col)
    ax.set_title(title, color=col, fontsize=12)
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'parse-trees.png', dpi=110, facecolor=C.bg)
save(fig, 'parsing-boolean-queries', 'parse-trees.svg')
