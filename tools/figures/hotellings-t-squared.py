"""Figure for /library/hotellings-t-squared.

Reads tools/experiments/statistics/data/hotellings-t-squared.json
(run tools/experiments/statistics/hotellings-t-squared.py first).
Run:  python tools/figures/hotellings-t-squared.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'hotellings-t-squared'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def box(ax, b, **kw):
    (x0, x1), (y0, y1) = b
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], **kw)


def one_sample_region():
    """The 95% confidence ellipse for the mean (systolic, diastolic) of the 25 older adults, with the
    Bonferroni box, the T^2 simultaneous box, the sample mean and the all-adult means."""
    o = D['one']
    fig, ax = new(6.4, 4.6)
    ell = np.array(o['ellipse'])
    ax.plot(np.r_[ell[:, 0], ell[0, 0]], np.r_[ell[:, 1], ell[0, 1]], color=C.series[0], lw=2)
    box(ax, o['bbox'], color=C.series[1], lw=1.6, ls='--')
    box(ax, o['tbox'], color=C.muted, lw=1.2, ls=':')
    cx, cy = o['xbar']
    ax.plot([cx], [cy], 'o', color=C.text, ms=5)
    ax.annotate('sample mean', (cx, cy), xytext=(6, 6), textcoords='offset points', color=C.text, fontsize=11)
    mx, my = o['mu0']
    ax.plot([mx], [my], 's', color=C.series[2], ms=7)
    ax.annotate('all-adult means\n(126.36, 72.49)', (mx, my), xytext=(10, -26), textcoords='offset points',
                color=C.series[2], fontsize=11, va='top')
    (bx0, bx1), (by0, by1) = o['bbox']
    (tx0, tx1), (ty0, ty1) = o['tbox']
    ax.text(bx1 - 0.3, by1 - 0.25, 'Bonferroni\nintervals', color=C.series[1], fontsize=11, ha='right', va='top')
    ax.text(tx1, ty1 + 0.2, 'T² simultaneous intervals', color=C.muted, fontsize=11, ha='right', va='bottom')
    ax.text(cx + 3.2, cy - 1.0, '95% confidence\nellipse', color=C.series[0], fontsize=11, ha='left')
    ax.set_xlabel('mean systolic pressure (mm Hg)')
    ax.set_ylabel('mean diastolic pressure (mm Hg)')
    ax.set_xlim(tx0 - 2, tx1 + 2)
    ax.set_ylim(ty0 - 1, ty1 + 1.6)
    fig.tight_layout()
    out(fig, 'one-sample-region.svg')


if __name__ == '__main__':
    one_sample_region()
