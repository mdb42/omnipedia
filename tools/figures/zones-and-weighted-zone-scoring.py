"""Figures for Zones and Weighted Zone Scoring (/library/zones-and-weighted-zone-scoring).

Run with the system python:  python tools/figures/zones-and-weighted-zone-scoring.py [png_dir]
Writes SVGs to app/static/wiki/zones-and-weighted-zone-scoring/. With png_dir, also PNG previews.
Numbers from tools/experiments/vsm/zones.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'vsm'))
from wikifig import plt, C, new, save  # noqa: E402
import zones as z  # noqa: E402

SLUG = 'zones-and-weighted-zone-scoring'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def error_curve():
    g = np.linspace(0, 1, 201)
    gstar = float(z.closed_form()[0])
    fig, ax = new(7, 3.6)
    ax.plot(g, 5 * (1 - g) ** 2, ls='--', color=C.series[1], lw=1.4)
    ax.plot(g, 2 * g ** 2, ls=':', color=C.series[2], lw=1.6)
    ax.plot(g, [z.error(x) for x in g], color=C.series[0])
    pts = [0, 0.25, 0.5, 0.75, 1]
    ax.plot(pts, [z.error(x) for x in pts], 'o', color=C.series[0], ms=5)
    ax.plot([gstar], [z.error(gstar)], 'D', color=C.series[3], ms=7, zorder=4)
    ax.annotate(f'minimum at $g = 5/7 \\approx {gstar:.3f}$,\n$\\varepsilon = {z.error(gstar):.3f}$',
                xy=(gstar, z.error(gstar)), xytext=(0.5, 3.2), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
    ax.text(0.1, 4.7, 'the 5 examples the title gets right: $5(1-g)^2$', color=C.series[1], fontsize=11)
    ax.text(0.04, 0.45, 'the 2 the body gets right: $2g^2$', color=C.series[2], fontsize=11)
    ax.text(0.16, 1.7, r'total $\varepsilon(g)$', color=C.series[0], fontsize=11)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 5.2)
    ax.set_xlabel('title weight $g$ (body weight $1-g$)')
    ax.set_ylabel(r'squared error $\varepsilon(g)$')
    finish(fig, 'error-curve.svg')


if __name__ == '__main__':
    error_curve()
