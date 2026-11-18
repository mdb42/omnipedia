"""Figure for /library/general-linear-hypothesis.

Reads tools/experiments/statistics/data/general-linear-hypothesis.json
(run tools/experiments/statistics/general-linear-hypothesis.py first).
Run:  python tools/figures/general-linear-hypothesis.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'general-linear-hypothesis'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def joint_region():
    """The 95% joint region for the female and BMI coefficients (ellipse) against the rectangle
    of the two separate 95% t intervals, with the origin (the hypothesis) and a corner point."""
    fig, ax = new(6.4, 4.2)
    ell = np.array(D['ellipse'])
    (x0, x1), (y0, y1) = D['t_box']
    ax.plot(np.r_[ell[:, 0], ell[0, 0]], np.r_[ell[:, 1], ell[0, 1]], color=C.series[0], lw=2)
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=C.series[1], lw=1.6, ls='--')
    cx, cy = D['center']
    ax.plot([cx], [cy], 'o', color=C.text, ms=5)
    ax.annotate('estimate', (cx, cy), xytext=(6, -12), textcoords='offset points', color=C.text, fontsize=11)
    ax.plot([0], [0], 's', color=C.series[2], ms=7)
    ax.annotate('hypothesis (0, 0)', (0, 0), xytext=(6, -14), textcoords='offset points',
                color=C.series[2], fontsize=11)
    ex, ey = D['example']
    ax.plot([ex], [ey], '^', color=C.series[3], ms=8)
    ax.annotate('(12, 1.2): inside both intervals,\noutside the joint region', (ex, ey),
                xytext=(-215, -34), textcoords='offset points', color=C.series[3], fontsize=11)
    ax.text(x1, y0 - 0.2, 'separate 95% t intervals', color=C.series[1], fontsize=11, ha='right', va='top')
    ax.text(cx, ell[:, 1].max() + 0.05, '95% joint region', color=C.series[0], fontsize=11, ha='center',
            va='bottom')
    ax.axhline(0, color=C.grid, lw=0.8, zorder=0)
    ax.axvline(0, color=C.grid, lw=0.8, zorder=0)
    ax.set_xlabel('coefficient of female (mm Hg)')
    ax.set_ylabel('coefficient of BMI (mm Hg per kg/m²)')
    ax.set_ylim(y0 - 0.42, ell[:, 1].max() + 0.3)
    fig.tight_layout()
    out(fig, 'joint-region.svg')


if __name__ == '__main__':
    joint_region()
