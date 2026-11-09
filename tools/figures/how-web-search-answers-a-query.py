"""Diagram for /wiki/how-web-search-answers-a-query: the query-serving architecture Google described
in 2003 (Barroso, Dean and Hoelzle, IEEE Micro 23(2), pp. 22-23 and Figure 1): DNS chooses a
cluster, a load balancer chooses a web server, the web server sends the query to index servers
(one per shard, phase 1: docids) and then to document servers (phase 2: titles, URLs, snippets),
and in parallel to a spell checker and an ad server.

Run:  python tools/figures/how-web-search-answers-a-query.py [png_dir]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, save  # noqa: E402
from fdiag import blank, box, arrow, label, row, fit  # noqa: E402

SLUG = 'how-web-search-answers-a-query'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def shards(ax, x0, y, title, n=3, color=C.series[0]):
    """A row of n shard columns, each two replicas deep. Returns (left, right, top, bottom)."""
    w, h, g = 4.6, 2.0, 0.7
    for i in range(n):
        x = x0 + i * (w + g) + w / 2
        name = f'shard {i + 1}' if i < n - 1 else 'shard N'
        for k in range(2):
            ax.add_patch(__import__('matplotlib.patches', fromlist=['Rectangle']).Rectangle(
                (x - w / 2 + 0.35 * k, y - h / 2 - 0.35 * k), w, h, facecolor=C.surface2 if k == 0 else C.surface,
                edgecolor=color, lw=1.2, zorder=2 + (1 - k), clip_on=False))
        ax.text(x, y, name, ha='center', va='center', fontsize=10, color=C.text, zorder=5, clip_on=False)
    right = x0 + n * (w + g) - g + 0.35
    label(ax, (x0 + right) / 2, y + h / 2 + 0.8, title, color=C.text, va='bottom', size=10.5)
    return x0, right, y + h / 2, y - h / 2 - 0.35


def serving():
    fig, ax = blank(7, 5.6, (0, 40), (0, 32))
    yt = 28.0
    r = row(ax, yt, [('Browser', {}), ('DNS:\nnearest cluster\nwith capacity', {}), ('Load\nbalancer', {}),
                     ('Web server\n(coordinates\nthe query)', dict(edge=C.series[3], lw=1.8))], gap=2.4, x0=0.0)
    for a, b in zip(r, r[1:]):
        arrow(ax, (a[2] + 0.1, yt), (b[0] - 0.1, yt), color=C.text)
    ws = r[3]
    wsb = yt - ws[3] / 2
    # side services
    sx = ws[2] + 3.0
    sw, sh = fit(ax, 'Spell\nchecker')
    box(ax, sx + sw / 2, yt + 1.8, 0, 0, 'Spell\nchecker', edge=C.muted, color=C.muted)
    box(ax, sx + sw / 2, yt - 2.2, sw, 0, 'Ad\nserver', edge=C.muted, color=C.muted)
    arrow(ax, (ws[2] + 0.1, yt + 0.6), (sx - 0.1, yt + 1.8), color=C.muted, style='<|-|>')
    arrow(ax, (ws[2] + 0.1, yt - 0.6), (sx - 0.1, yt - 2.2), color=C.muted, style='<|-|>')
    # phase 1 and phase 2 server pools
    yi = 14.0
    il, ir, itop, ibot = shards(ax, 0.0, yi, 'Index servers: one pool per shard', color=C.series[0])
    dl, dr, dtop, dbot = shards(ax, ir + 6.0, yi, 'Document servers: one pool per shard', color=C.series[2])
    ia, da = (il + ir) / 2, (dl + dr) / 2
    hy = itop + 2.6
    arrow(ax, (ws[1] - 2.4, wsb), (ia + 1.0, hy), color=C.series[0], rad=0.0)
    arrow(ax, (ia - 1.0, hy), (ws[1] - 3.6, wsb), color=C.series[0], rad=0.0, ls='--')
    arrow(ax, (ws[1] + 0.6, wsb), (da + 1.0, hy), color=C.series[2], rad=0.0)
    arrow(ax, (da - 1.0, hy), (ws[1] - 0.6, wsb), color=C.series[2], rad=0.0, ls='--')
    label(ax, ia, ibot - 1.2,
          'Phase 1. Each shard intersects\nthe postings of the query words\nfor its own documents, scores\n'
          'them, and returns its best docids;\nthe web server merges the lists.',
          color=C.series[0], va='top', size=10)
    label(ax, da, dbot - 1.2,
          'Phase 2. For the top docids,\ndocument servers fetch each\npage and build its title, URL\n'
          'and query-specific snippet.',
          color=C.series[2], va='top', size=10)
    my = (wsb + hy) / 2
    label(ax, (ws[1] - 2.4 + ia + 1.0) / 2 + 0.4, my - 1.9, 'query', color=C.series[0], ha='left')
    label(ax, (ws[1] - 3.6 + ia - 1.0) / 2 - 1.2, my - 0.5, 'ranked docids', color=C.series[0], ha='right')
    label(ax, (ws[1] + 0.6 + da + 1.0) / 2 + 0.6, my, 'top docids', color=C.series[2], ha='left')
    label(ax, (ws[1] - 0.6 + da - 1.0) / 2 - 0.5, my, 'snippets', color=C.series[2], ha='right')
    label(ax, r[0][1], yt - r[0][3] / 2 - 1.3, 'results page\nreturned here', va='top')
    return fig


if __name__ == '__main__':
    out(serving(), 'query-serving.svg')
