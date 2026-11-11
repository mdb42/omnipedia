"""Figures for /wiki/measures-of-center-and-spread.

Reads tools/experiments/applied-statistics/data/measures-of-center-and-spread.json
(run tools/experiments/applied-statistics/measures-of-center-and-spread.py first).
Run:  python tools/figures/measures-of-center-and-spread.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'measures-of-center-and-spread'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def criteria():
    s = D['ssd']
    c = np.array(s['c'])
    x = np.array(D['sample'])
    fig, (a1, a2) = new(7.2, 3.6, ncols=2, sharex=True)
    a1.plot(c, np.array(s['sq']) / 1000, color=C.series[0])
    a1.axvline(s['mean'], color=C.series[3], linewidth=1.3, linestyle='--')
    a1.text(s['mean'] + 2, 25, f'mean\n{s["mean"]:.1f}', color=C.text, fontsize=10)
    a1.set_title('sum of squared deviations (thousands)', fontsize=11)
    a2.plot(c, s['ab'], color=C.series[1])
    a2.axvline(s['median'], color=C.series[3], linewidth=1.3, linestyle='--')
    a2.text(s['median'] + 2, 420, f'median\n{s["median"]:.1f}', color=C.text, fontsize=10)
    a2.set_title('sum of absolute deviations', fontsize=11)
    for a in (a1, a2):
        lo, hi = a.get_ylim()
        a.plot(x, np.full(len(x), lo + 0.02 * (hi - lo)), linestyle='none', marker='|', markersize=10,
               color=C.muted)
        a.set_xlabel('candidate center c (mm Hg)')
    fig.tight_layout()
    out(fig, 'least-squares-and-least-absolute.svg')


def shapes():
    fig, (a1, a2) = new(7.2, 4.6, nrows=2)
    for ax, key, bw, unit, col in ((a1, 'men height', 2.0, 'height of men (cm)', C.series[2]),
                                   (a2, 'sbp', 4.0, 'systolic pressure of adults (mm Hg)', C.series[0])):
        s = D['summ'][key]
        v = np.array(s['values'])
        e = np.arange(np.floor(v.min() / bw) * bw, v.max() + bw, bw)
        cnt, _ = np.histogram(v, e)
        ax.bar(e[:-1], cnt / len(v) / bw, width=bw, align='edge', color=col, edgecolor=C.bg, linewidth=0.5)
        m, sdv, med = s['mean'], s['sd'], s['median']
        top = (cnt / len(v) / bw).max()
        for k in (-2, -1, 1, 2):
            ax.axvline(m + k * sdv, color=C.muted, linewidth=0.9, linestyle=':')
            ax.text(m + k * sdv, top * 1.04, f'{k:+d} SD', color=C.muted, fontsize=10, ha='center')
        ax.axvline(m, color=C.series[3], linewidth=1.6)
        ax.axvline(med, color=C.text, linewidth=1.2, linestyle='--')
        ax.set_ylim(0, top * 1.15)
        ax.set_xlabel(unit)
        ax.set_ylabel('density')
        w = s['within']
        ax.text(0.99, 0.62, f'mean {m:.1f}, median {med:.1f}\nwithin 1 SD: {w[0]:.1%}\nwithin 2 SD: {w[1]:.1%}',
                transform=ax.transAxes, ha='right', color=C.text, fontsize=10)
    a2.set_xlim(70, 240)
    a1.text(0.01, 0.62, 'solid: mean\ndashed: median', transform=a1.transAxes, color=C.text, fontsize=10)
    fig.tight_layout()
    out(fig, 'symmetric-and-skewed.svg')


criteria()
shapes()
