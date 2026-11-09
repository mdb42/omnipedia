"""Diagram for /wiki/relevance: the "Click > Skip Above" rule of Joachims et al. (2005, section 5.3)
on their own example, a ranking l1..l7 with clicks on l1, l3 and l5. The preferences drawn are the
ones tools/experiments/foundations/worked_examples.py derives from the rule.

Run:  python tools/figures/relevance.py [png_dir]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, save  # noqa: E402
from fdiag import blank, box, arrow, label  # noqa: E402

SLUG = 'relevance'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'foundations' / 'data' / 'worked_examples.json'


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def clicks():
    prefs = [tuple(p) for p in json.loads(DATA.read_text())['relevance']['prefs']]
    clicked = {1, 3, 5}
    fig, ax = blank(7, 4.2, (0, 30), (0, 18))
    x, w, h, dy = 9.0, 9.0, 1.5, 2.15
    ys = {i: 16.0 - (i - 1) * dy for i in range(1, 8)}
    for i, y in ys.items():
        c = i in clicked
        box(ax, x, y, w, h, f'result l{i}', edge=C.series[2] if c else C.muted,
            face=C.surface2 if c else C.surface, color=C.text if c else C.muted, lw=1.8 if c else 1.0)
        if c:
            label(ax, x - w / 2 - 0.8, y, 'clicked', color=C.series[2], ha='right')
        elif i < max(clicked):
            label(ax, x - w / 2 - 0.8, y, 'skipped', ha='right')
        else:
            label(ax, x - w / 2 - 0.8, y, 'below last click', ha='right')
    for k, (i, j) in enumerate(prefs):
        rad = 0.45 + 0.08 * (i - j)
        arrow(ax, (x + w / 2 + 0.1, ys[i]), (x + w / 2 + 0.1, ys[j]), color=C.series[1], rad=rad)
    texts = '\n'.join(f'l{i} preferred to l{j}' for i, j in prefs)
    label(ax, x + w / 2 + 5.4, ys[3], 'Click > Skip Above:\n' + texts, color=C.series[1], ha='left')
    label(ax, x + w / 2 + 5.4, ys[6] - 0.4, 'No preference involves l1\n(nothing was skipped above it)\n'
          'or l6 and l7 (perhaps never read).', ha='left')
    return fig


if __name__ == '__main__':
    out(clicks(), 'click-preferences.svg')
