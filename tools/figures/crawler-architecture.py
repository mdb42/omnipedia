"""Diagrams for the library page crawler-architecture: the crawler's modules, and the Mercator frontier
in the initial state of the trace in tools/experiments/crawling/frontier_sim.py.

Run:  python tools/figures/crawler-architecture.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'crawling'))
from wikifig import plt, C, new, save  # noqa: E402
import frontier_sim as fs  # noqa: E402

SLUG = 'crawler-architecture'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def box(ax, x, y, w, h, text, edge=C.accent, face=C.surface2, size=11, style='round,pad=0.02,rounding_size=0.08', color=C.text):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, facecolor=face, edgecolor=edge, linewidth=1.3))
    ax.text(x, y, text, ha='center', va='center', fontsize=size, color=color)


def arrow(ax, p, q, color=C.muted, style='-|>', ls='-', rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=13, color=color, linewidth=1.4,
                                 linestyle=ls, connectionstyle=f'arc3,rad={rad}', shrinkA=0, shrinkB=0))


def blank(w, h):
    fig, ax = new(w, h)
    ax.set_axis_off()
    ax.set_aspect('equal')
    return fig, ax


def pipeline():
    fig, ax = blank(7, 4.9)
    W, H = 2.4, 0.9
    xs = [1.3, 4.1, 6.9, 9.7]
    top = list(zip(xs, ['URL\nfrontier', 'DNS\nresolution', 'Fetch', 'Parse']))
    bot = list(zip(xs[::-1][:3], ['Content\nseen?', 'URL\nfilter', 'Duplicate URL\nelimination']))
    yt, yb, ys = 4.3, 2.3, 0.55
    for x, t in top:
        box(ax, x, yt, W, H, t)
    for x, t in bot:
        box(ax, x, yb, W, H, t)
    for (x1, _), (x2, _) in zip(top, top[1:]):
        arrow(ax, (x1 + W / 2, yt), (x2 - W / 2, yt), color=C.text)
    arrow(ax, (9.7, yt - H / 2), (9.7, yb + H / 2), color=C.text)
    for (x1, _), (x2, _) in zip(bot, bot[1:]):
        arrow(ax, (x1 - W / 2, yb), (x2 + W / 2, yb), color=C.text)
    arrow(ax, (4.1 - W / 2, yb), (1.3, yb), color=C.text, style='-')
    arrow(ax, (1.3, yb), (1.3, yt - H / 2), color=C.text)
    ax.text(1.45, 3.3, 'new\nURLs', fontsize=11, color=C.text, va='center')
    stores = [(9.7, 'document\nfingerprints'), (6.9, 'robots.txt\ncache'), (4.1, 'URLs seen')]
    for x, t in stores:
        box(ax, x, ys, W, 0.85, t, edge=C.muted, face=C.surface, style='square,pad=0.02', color=C.muted)
        arrow(ax, (x, ys + 0.43), (x, yb - H / 2), color=C.muted, style='<|-|>', ls='--')
    box(ax, 6.9, 6.0, 2.0, 0.7, 'the web', edge=C.muted, face=C.surface, style='round,pad=0.02,rounding_size=0.25', color=C.muted)
    arrow(ax, (6.9, 6.0 - 0.35), (6.9, yt + H / 2), color=C.muted, style='<|-|>', ls='--')
    box(ax, 9.7, 6.0, 2.4, 0.7, 'text to indexer', edge=C.muted, face=C.surface, style='square,pad=0.02', color=C.muted)
    arrow(ax, (9.7, yt + H / 2), (9.7, 6.0 - 0.35), color=C.muted)
    ax.set_xlim(0, 11.0)
    ax.set_ylim(0, 6.5)
    return fig


def frontier():
    init, rest, _ = fs.run()
    fig, ax = blank(7, 5.2)
    # front queues
    fx, fw = 2.25, 4.3
    fy = {1: 4.6, 2: 2.6}
    ax.text(0.2, 6.6, 'new URLs, each with\na priority of 1 or 2', fontsize=11, color=C.muted, va='center')
    for k in (1, 2):
        ax.add_patch(FancyBboxPatch((fx - fw / 2, fy[k] - 0.35), fw, 0.7, boxstyle='square,pad=0', facecolor=C.surface2,
                                    edgecolor=C.series[0], linewidth=1.3))
        ax.text(fx, fy[k], '  '.join(rest[k]), ha='center', va='center', fontsize=11, color=C.text)
        ax.text(fx - fw / 2, fy[k] + 0.6, f'front queue {k} ({"high" if k == 1 else "low"})', fontsize=11,
                color=C.series[0], va='center')
    ax.text(fx, 1.6, 'selector takes\n1, 1, 2, 1, 1, 2, ...', ha='center', va='center', fontsize=11, color=C.series[0])
    # router
    rx = 5.65
    box(ax, rx, 3.6, 1.4, 0.8, 'router')
    ax.text(rx, 2.8, 'host\ntable', ha='center', va='center', fontsize=11, color=C.muted)
    for k in (1, 2):
        arrow(ax, (fx + fw / 2, fy[k]), (rx - 0.7, 3.6), color=C.muted)
    # back queues
    bx, bw = 8.05, 1.8
    bys = [5.2, 3.6, 2.0]
    for (q, host, urls), y in zip(init, bys):
        ax.add_patch(FancyBboxPatch((bx - bw / 2, y - 0.35), bw, 0.7, boxstyle='square,pad=0', facecolor=C.surface2,
                                    edgecolor=C.series[1], linewidth=1.3))
        ax.text(bx, y, '  '.join(urls), ha='center', va='center', fontsize=11, color=C.text)
        ax.text(bx - bw / 2, y + 0.6, f'back queue {q + 1}', fontsize=11, color=C.series[1], va='center')
        arrow(ax, (rx + 0.7, 3.6), (bx - bw / 2, y), color=C.muted)
    ax.text(bx, 1.0, 'one host each', ha='center', va='center', fontsize=11, color=C.series[1])
    # heap and thread
    hx = 10.6
    box(ax, hx, 3.6, 1.7, 2.0, 'heap\nq1: 0.0 s\nq2: 0.0 s\nq3: 0.0 s', edge=C.series[2])
    for y in bys:
        arrow(ax, (bx + bw / 2, y), (hx - 0.85, 3.6), color=C.muted)
    box(ax, hx, 1.2, 1.7, 0.9, 'crawler\nthread', edge=C.series[2])
    arrow(ax, (hx, 3.6 - 1.0), (hx, 1.2 + 0.45), color=C.text)
    ax.text(5.9, 6.6, 'politeness: when\neach host is fetched', fontsize=11, color=C.series[1], va='center')
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0.5, 7.1)
    return fig


if __name__ == '__main__':
    out(pipeline(), 'crawler-modules.svg')
    out(frontier(), 'mercator-frontier.svg')
