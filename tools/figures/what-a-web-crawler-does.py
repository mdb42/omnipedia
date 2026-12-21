"""The toy web of tools/experiments/crawling/crawl_trace.py, drawn by breadth-first depth,
with each page's fetch number from the crawl with a limit of 4 URLs per host.

Run:  python tools/figures/what-a-web-crawler-does.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'crawling'))
from wikifig import plt, C, new, save  # noqa: E402
import crawl_trace as ct  # noqa: E402

SLUG = 'what-a-web-crawler-does'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def graph():
    rows = ct.crawl()
    order = {r['url']: (i + 1, r['depth']) for i, r in enumerate(rows)}
    refused = [u for r in rows for u in r['refused']]
    hostcol = {'uni.edu': C.series[0], 'lib.org': C.series[2], 'cal.org': C.series[1]}
    # layout: one row per depth, top to bottom; x positions chosen by hand
    pos = {'uni.edu/': (5.35, 0), 'uni.edu/courses': (2.6, 1), 'uni.edu/news': (5.35, 1), 'lib.org/': (8.1, 1),
           'uni.edu/seminar': (2.6, 2), 'cal.org/?m=1': (5.35, 2), 'lib.org/catalog': (8.1, 2),
           'cal.org/?m=2': (5.35, 3), 'cal.org/?m=3': (5.35, 4), 'cal.org/?m=4': (5.35, 5)}
    for u in refused:
        pos[u] = (8.1, 5)
    Y = lambda d: 5.6 - d * 1.0
    fig, ax = new(7, 4.9)
    ax.set_axis_off()
    ax.set_aspect('equal')
    W, H = 2.5, 0.6
    pages = list(pos)
    # draw only discovery links: the link through which each page first entered the frontier
    for r in rows:
        for v in r['added']:
            (x1, d1), (x2, d2) = pos[r['url']], pos[v]
            ax.add_patch(FancyArrowPatch((x1, Y(d1) - H / 2), (x2, Y(d2) + H / 2), arrowstyle='-|>', mutation_scale=11,
                                         color=C.text, linewidth=1.3, shrinkA=1, shrinkB=1))
    for u in pages:
        x, d = pos[u]
        host = u.split('/')[0]
        dashed = u in refused
        ax.add_patch(FancyBboxPatch((x - W / 2, Y(d) - H / 2), W, H, boxstyle='round,pad=0.02,rounding_size=0.1',
                                    facecolor=C.surface2 if not dashed else 'none', edgecolor=hostcol[host],
                                    linewidth=1.4, linestyle='--' if dashed else '-'))
        num = f'{order[u][0]}. ' if u in order else ''
        ax.text(x, Y(d), num + u, ha='center', va='center', fontsize=11, color=C.text if not dashed else C.muted)
    for d in range(6):
        ax.text(0.0, Y(d), f'depth {d}', ha='left', va='center', fontsize=11, color=C.muted)
    ax.add_patch(FancyArrowPatch((5.35 + W / 2, Y(5)), (8.1 - W / 2, Y(5)), arrowstyle='-|>', mutation_scale=11,
                                 color=C.muted, linewidth=1.3, linestyle=':', shrinkA=1, shrinkB=1))
    ax.text(8.1, Y(5) - 0.5, 'refused: host limit', ha='center', va='center', fontsize=11, color=C.muted)
    ax.set_xlim(-0.1, 9.45)
    ax.set_ylim(-0.2, 6.0)
    return fig


if __name__ == '__main__':
    out(graph(), 'toy-crawl.svg')
