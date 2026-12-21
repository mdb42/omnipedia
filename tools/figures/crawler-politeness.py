"""Timeline for the library page crawler-politeness: the fetches of the frontier trace in
tools/experiments/crawling/frontier_sim.py, one row per host, with the enforced wait after each
fetch (10 x the fetch time).

Run:  python tools/figures/crawler-politeness.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'crawling'))
from wikifig import plt, C, new, save  # noqa: E402
import frontier_sim as fs  # noqa: E402

SLUG = 'crawler-politeness'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def timeline():
    _, _, log = fs.run()
    hosts = list(fs.FETCH)
    row = {h: len(hosts) - i for i, h in enumerate(hosts)}
    fig, ax = new(7, 3.4)
    for r in log:
        y = row[r['host']]
        ax.add_patch(Rectangle((r['start'], y - 0.3), r['end'] - r['start'], 0.6, facecolor=C.series[0], edgecolor='none'))
        ax.add_patch(Rectangle((r['end'], y - 0.12), r['next'] - r['end'], 0.24, facecolor='none',
                               edgecolor=C.series[1], hatch='///', linewidth=0.8))
        ax.text(r['start'] + (r['end'] - r['start']) / 2, y + 0.42, r['url'].split('/')[1], ha='center', fontsize=11, color=C.text)
    # the single thread: busy or idle
    y0 = 0
    for r in log:
        ax.add_patch(Rectangle((r['start'], y0 - 0.2), r['end'] - r['start'], 0.4, facecolor=C.series[2], edgecolor='none'))
    ax.set_yticks([row[h] for h in hosts] + [y0])
    ax.set_yticklabels([f'{h}\n({fs.FETCH[h]} s)' for h in hosts] + ['thread busy'])
    ax.set_xlim(0, 12)
    ax.set_ylim(-0.6, len(hosts) + 1.3)
    ax.set_xlabel('seconds')
    ax.grid(axis='y', visible=False)
    ax.text(6.0, 4.85, 'hatched: wait of 10 × the fetch time', color=C.series[1], fontsize=11)
    return fig


if __name__ == '__main__':
    out(timeline(), 'politeness-timeline.svg')
