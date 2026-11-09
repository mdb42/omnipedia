"""Diagram for /wiki/search-engine-architecture: the indexing process and the query process of
Croft, Metzler and Strohman (2010, ch. 2) sharing one index, with the function of this site's own
engine (app/wiki.py, app/search.py, app/query.py) that performs each stage written underneath.

Run:  python tools/figures/search-engine-architecture.py [png_dir]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, save  # noqa: E402
from fdiag import blank, box, arrow, label, row, fit  # noqa: E402

SLUG = 'search-engine-architecture'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def processes():
    fig, ax = blank(7, 5.0, (0, 40), (0, 28.6))
    yt, yb = 21.0, 5.0
    H = 3.0
    kw = dict(w=8.0, h=H)
    top = row(ax, yt, [('Text\nacquisition', kw), ('Text\ntransformation', kw), ('Index\ncreation', kw)],
              gap=3.6, x0=0.0)
    bot = row(ax, yb, [('Evaluation', dict(kw, edge=C.muted)), ('User\ninteraction', kw), ('Ranking', kw)],
              gap=3.6, x0=0.0)
    for a, b in zip(top, top[1:]):
        arrow(ax, (a[2] + 0.1, yt), (b[0] - 0.1, yt), color=C.text)
    ix = top[2][1]
    iw, ih = fit(ax, 'Index', w=6.0, h=3.0)
    iy = (yt + yb) / 2
    box(ax, ix, iy, iw, ih, 'Index', face=C.surface, edge=C.series[2], style='square,pad=0.02', lw=1.8)
    arrow(ax, (ix, yt - H / 2 - 2.6), (ix, iy + ih / 2), color=C.text)
    arrow(ax, (ix, iy - ih / 2), (ix, yb + H / 2), color=C.text)
    mid = (bot[1][2] + bot[2][0]) / 2
    arrow(ax, (bot[1][2] + 0.1, yb + 0.5), (bot[2][0] - 0.1, yb + 0.5), color=C.text)
    arrow(ax, (bot[2][0] - 0.1, yb - 0.5), (bot[1][2] + 0.1, yb - 0.5), color=C.text)
    label(ax, mid, yb + 1.9, 'query')
    label(ax, mid, yb - 2.0, 'results')
    arrow(ax, (bot[1][0] - 0.1, yb), (bot[0][2] + 0.1, yb), color=C.muted, ls='--')
    label(ax, (bot[0][2] + bot[1][0]) / 2, yb + 1.0, 'logs')
    c1 = top[1][1]
    arrow(ax, (c1, yt - H / 2 - 2.6), (c1, yb + H / 2), color=C.series[3], ls='--')
    label(ax, c1 - 0.6, iy, 'the same analysis\nis applied to queries', color=C.series[3], ha='right')
    label(ax, top[0][0], yt + H / 2 + 1.6, 'Indexing process (offline, before any query)', ha='left',
          color=C.text, size=12)
    label(ax, bot[0][0], yb - H / 2 - 5.4, 'Query process (online, once per query)', ha='left',
          color=C.text, size=12)

    def code(x, y, t):
        ax.text(x, y, t, ha='center', va='top', fontsize=10, color=C.muted, family='monospace', clip_on=False)
    for b, t in zip(top, ['wiki.py loads\nthe .md files', 'plain_text(),\nanalyze()', 'SearchIndex()\nat startup']):
        code(b[1], yt - H / 2 - 0.4, t)
    for b, t in zip(bot, ['tools/search/\nevaluate.py', 'parse_query(),\nanalyze()', '_bm25f(),\nsearch()']):
        code(b[1], yb - H / 2 - 0.4, t)
    ax.text(ix + iw / 2 + 0.6, iy, 'postings, df,\nfield lengths', ha='left', va='center', fontsize=10,
            color=C.muted, family='monospace', clip_on=False)
    return fig


if __name__ == '__main__':
    out(processes(), 'two-processes.svg')
