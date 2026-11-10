"""Figures for /library/confidence-intervals-and-coverage.

Reads tools/experiments/applied-statistics/data/confidence-intervals-and-coverage.json
(run tools/experiments/applied-statistics/confidence-intervals-and-coverage.py first).
Run:  python tools/figures/confidence-intervals-and-coverage.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'confidence-intervals-and-coverage'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def sampling():
    fig, (a1, a2) = new(7, 4.6, nrows=2, sharex=True)
    e = np.array(D['hist_edges'])
    cnt = np.array(D['hist_counts'])
    a1.bar(e[:-1], cnt, width=np.diff(e), align='edge', color=C.series[0], edgecolor=C.bg, linewidth=0.6)
    a1.axvline(D['mu'], color=C.series[3], linewidth=1.5)
    a1.text(D['mu'] + 2, cnt.max() * 0.9, f'population mean {D["mu"]:.1f}', color=C.text, fontsize=11)
    a1.text(175, cnt.max() * 0.45, '5,247 adults\nSD 20.1 mm Hg', color=C.text, fontsize=11)
    a1.set_ylabel('adults')
    e2 = np.array(D['means_edges'])
    c2 = np.array(D['means_hist'])
    a2.bar(e2[:-1], c2, width=np.diff(e2), align='edge', color=C.series[1], edgecolor=C.bg, linewidth=0.6)
    a2.axvline(D['mu'], color=C.series[3], linewidth=1.5)
    a2.text(145, c2.max() * 0.6, 'means of 10,000 samples of 25\nSD 4.0 mm Hg', color=C.text, fontsize=11)
    a2.set_ylabel('samples')
    a2.set_xlabel('systolic blood pressure (mm Hg)')
    a2.set_xlim(70, 242)
    out(fig, 'sampling-distribution.svg')


def hundred():
    lo, hi, xb = np.array(D['lo100']), np.array(D['hi100']), np.array(D['xbar100'])
    miss = set(D['miss100'])
    fig, ax = new(7, 4.2)
    for i in range(100):
        col = C.series[1] if i in miss else C.series[0]
        lw = 2.2 if i in miss else 1.3
        ax.plot([i + 1, i + 1], [lo[i], hi[i]], color=col, linewidth=lw, solid_capstyle='round')
        ax.plot([i + 1], [xb[i]], marker='o', markersize=2.6, color=col)
    ax.plot([0, 100.8], [D['mu'], D['mu']], color=C.series[3], linewidth=1.5, zorder=0)
    ax.text(101.5, D['mu'], 'true mean\n126.4', color=C.text, fontsize=11, va='center')
    ax.text(2, 150, f'{len(miss)} of 100 intervals miss (orange, thicker)', color=C.text, fontsize=11)
    ax.set_xlim(0, 112)
    ax.set_ylim(104, 153)
    ax.set_xlabel('sample number')
    ax.set_ylabel('95% interval (mm Hg)')
    ax.grid(axis='x', visible=False)
    out(fig, 'hundred-intervals.svg')


sampling()
hundred()
