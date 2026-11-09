"""Figures for /wiki/search-in-professional-domains.

Run with the system python:  python tools/figures/search-in-professional-domains.py [png_dir]
The records and strategies are in tools/experiments/foundations/review_strategy.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'foundations'))
from wikifig import plt, C, new, save  # noqa: E402
from review_strategy import STRATEGIES, evaluate  # noqa: E402

SLUG = 'search-in-professional-domains'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


fig, ax = new(7, 4.2)
pts = {}
for key, label, f in STRATEGIES:
    got, rel, rc, pr, nnr = evaluate(f)
    pts[key] = (pr, rc, label, len(got))
offsets = {'A': (10, 0), 'B': (10, 0), 'C': (10, 0), 'D': (0, -17), 'E': (-10, 0), 'F': (-10, 0),
           'G': (-10, 0)}
for k, (pr, rc, label, n) in pts.items():
    ax.plot([pr], [rc], marker='o', ms=9, color=C.series[0], zorder=3, ls='none')
    dx, dy = offsets[k]
    ha = 'center' if dx == 0 else 'left' if dx > 0 else 'right'
    ax.annotate(f'{k}  {label}', (pr, rc), textcoords='offset points', xytext=(dx, dy),
                color=C.text, fontsize=11, va='center', ha=ha)
ax.set_xlim(0.3, 1.04)
ax.set_ylim(0.3, 1.06)
ax.set_xlabel('precision')
ax.set_ylabel('recall')
finish(fig, 'review-strategies.svg')
