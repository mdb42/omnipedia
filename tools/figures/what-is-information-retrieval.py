"""Diagrams for /wiki/what-is-information-retrieval: the retrieval problem from need to judgment,
and how polysemy and synonymy produce false matches and misses.

Run:  python tools/figures/what-is-information-retrieval.py [png_dir]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, save  # noqa: E402
from fdiag import blank, box, arrow, label, row, fit  # noqa: E402

SLUG = 'what-is-information-retrieval'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def problem():
    fig, ax = blank(7, 3.6, (0, 37.0), (0, 17.5))
    y = 11.0
    r = row(ax, y, [
        ('Searcher with an\ninformation need\n(not observable)', dict(edge=C.series[3], face=C.surface, ls='--')),
        ('Query\narctic climate', {}),
        ('Retrieval\nsystem', {}),
        ('Ranked list\n1. d17\n2. d4\n3. d92', {}),
    ], gap=4.0, x0=0.0)
    for (a, b), t in zip(zip(r, r[1:]), ('states', 'sent', 'returns')):
        arrow(ax, (a[2] + 0.1, y), (b[0] - 0.1, y), color=C.text)
        label(ax, (a[2] + b[0]) / 2, y + 0.8, t)
    arrow(ax, (r[3][1], y + r[3][3] / 2 + 0.1), (r[0][1], y + r[0][3] / 2 + 0.1), color=C.series[1], rad=0.18)
    label(ax, (r[0][1] + r[3][1]) / 2, y + r[3][3] / 2 + 3.6, 'reads, judges relevance, and perhaps reformulates',
          color=C.series[1])
    sx = r[2][1]
    iw, ih = fit(ax, 'Index')
    cw, ch = fit(ax, 'Collection\n(documents)')
    iy = y - r[2][3] / 2 - 1.8 - ih / 2
    cy = iy - ih / 2 - 1.8 - ch / 2
    box(ax, sx, iy, 0, 0, 'Index')
    box(ax, sx, cy, 0, 0, 'Collection\n(documents)', edge=C.muted, face=C.surface, color=C.muted)
    arrow(ax, (sx, cy + ch / 2), (sx, iy - ih / 2), color=C.muted)
    arrow(ax, (sx, iy + ih / 2), (sx, y - r[2][3] / 2), color=C.text)
    label(ax, sx + 0.6, (cy + ch / 2 + iy - ih / 2) / 2, 'built in advance', ha='left')
    top = y - r[0][3] / 2 - 1.8
    label(ax, r[0][1], top, 'Success is decided here,\nby a person,\nnot by the query', color=C.series[3], va='top')
    arrow(ax, (r[0][1], top + 0.1), (r[0][1], y - r[0][3] / 2), color=C.series[3], ls='--')
    return fig


def senses():
    fig, ax = blank(7, 3.2, (0, 40), (0, 18.3))
    yq = 11.0
    lq = row(ax, yq, [('query\npython (code)', dict(edge=C.series[0])),
                      ('document\npython (snake)', dict(edge=C.series[1]))], gap=1.2, x0=0.0)
    rq = row(ax, yq, [('query\ncar', dict(edge=C.series[0])),
                      ('document\nautomobile', dict(edge=C.series[2]))], gap=7.0, x0=lq[1][2] + 3.5)
    qh = lq[0][3]
    tw, th = fit(ax, 'python', size=12)
    yt = yq - qh / 2 - 2.4 - th / 2
    ycap = yt - th / 2 - 0.8
    # left: polysemy
    cx = (lq[0][0] + lq[1][2]) / 2
    label(ax, cx, yq + qh / 2 + 0.8, 'Polysemy\none word, two meanings', size=12, color=C.text, va='bottom')
    box(ax, cx, yt, 0, 0, 'python', edge=C.muted, face=C.surface, size=12)
    arrow(ax, (lq[0][1], yq - qh / 2), (cx - tw / 4, yt + th / 2), color=C.series[0], style='-')
    arrow(ax, (lq[1][1], yq - qh / 2), (cx + tw / 4, yt + th / 2), color=C.series[1], style='-', ls='--')
    label(ax, cx, ycap, 'same index term:\nfalse match', color=C.series[1], va='top')
    # right: synonymy
    cx2 = (rq[0][0] + rq[1][2]) / 2
    label(ax, cx2, yq + qh / 2 + 0.8, 'Synonymy\ntwo words, one meaning', size=12, color=C.text, va='bottom')
    for (l, c, rr, h), word, col, ls in ((rq[0], 'car', C.series[0], '-'), (rq[1], 'automobil', C.series[2], '--')):
        box(ax, c, yt, 0, 0, word, edge=C.muted, face=C.surface, size=12)
        arrow(ax, (c, yq - h / 2), (c, yt + th / 2), color=col, style='-', ls=ls)
    label(ax, (rq[0][1] + rq[1][1]) / 2 - 1.0, yt, 'no shared\nterm')
    label(ax, cx2, ycap, 'same meaning:\nmiss', color=C.series[2], va='top')
    label(ax, (lq[0][0] + rq[1][2]) / 2, ycap - 3.6, 'Grey boxes are index terms, the only thing the matcher compares.',
          va='top')
    return fig


if __name__ == '__main__':
    out(problem(), 'ir-problem.svg')
    out(senses(), 'polysemy-synonymy.svg')
