"""Figures for /library/likelihood-function.

Reads tools/experiments/statistics/data/likelihood-function.json
(run tools/experiments/statistics/likelihood-function.py first).
Run:  python tools/figures/likelihood-function.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'likelihood-function'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def relative():
    fig, ax = new(7.2, 3.9)
    g = np.array(D['grid'])
    ax.plot(g, D['rel40'], color=C.series[0])
    ax.plot(g, D['rel400'], color=C.series[1], linestyle='-.')
    ax.axhline(1 / 8, color=C.muted, linestyle='--', linewidth=1.2)
    ax.text(0.665, 1 / 8 + 0.02, 'cutoff 1/8', color=C.text, fontsize=10, ha='right')
    a, b = D['int40'][:2]
    c, d = D['int400'][:2]
    ax.plot([a, b], [0.07, 0.07], color=C.series[0], linewidth=3, solid_capstyle='butt')
    ax.plot([c, d], [0.03, 0.03], color=C.series[1], linewidth=3, solid_capstyle='butt')
    ax.text(b + 0.008, 0.07, f'({a:.3f}, {b:.3f})', color=C.text, fontsize=10, va='center')
    ax.text(d + 0.012, 0.025, f'({c:.3f}, {d:.3f})', color=C.text, fontsize=10, va='center')
    ax.annotate('10 of 40', xy=(0.36, 0.33), xytext=(0.43, 0.55), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.muted, linewidth=0.8))
    ax.annotate('100 of 400', xy=(0.273, 0.56), xytext=(0.33, 0.85), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.muted, linewidth=0.8))
    ax.axvline(0.25, color=C.muted, linewidth=0.8, linestyle=':')
    ax.set_xlim(0, 0.7)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel('proportion p')
    ax.set_ylabel('relative likelihood')
    out(fig, 'relative-likelihood.svg')


def surface():
    fig, ax = new(7.2, 4.4)
    mus, sds = np.array(D['mus']), np.array(D['sds'])
    z = np.array(D['surface'])
    levels = [-6, -4, -3, -2, -1, -0.5]
    cs = ax.contour(mus, sds, z, levels=levels)
    segs = [(lev, s) for lev, group in zip(cs.levels, cs.allsegs) for s in group]
    cs.remove()
    for lev, s in segs:
        ax.plot(s[:, 0], s[:, 1], color=C.series[0], linewidth=1.3)
        i = int(np.argmax(s[:, 1]))                       # label each contour at its top
        ax.text(s[i, 0], s[i, 1] + 0.03, f'{lev:g}'.replace('-', '−'), color=C.text, fontsize=10,
                ha='center', va='bottom')
    ax.plot(mus, D['ridge'], color=C.series[1], linestyle='--', linewidth=1.6)
    ax.text(3.25, 1.95, 'best standard\ndeviation for\neach mean', color=C.text, fontsize=10, ha='center')
    ax.plot([D['mle'][0]], [D['mle'][1]], 'o', color=C.text, markersize=6)
    ax.text(D['mle'][0] + 0.08, D['mle'][1] - 0.13, 'maximum', color=C.text, fontsize=10)
    ax.set_xlim(mus[0], mus[-1])
    ax.set_ylim(sds[0], sds[-1])
    ax.set_xlabel('mean μ (hours)')
    ax.set_ylabel('standard deviation σ (hours)')
    out(fig, 'normal-likelihood-surface.svg')


relative()
surface()
