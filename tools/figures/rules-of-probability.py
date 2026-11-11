"""Figures for /wiki/rules-of-probability.

Reads tools/experiments/applied-statistics/data/rules-of-probability.json
(run tools/experiments/applied-statistics/rules-of-probability.py first).
Run:  python tools/figures/rules-of-probability.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'rules-of-probability'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def venn():
    e = D['events']
    hod = e['HOD']
    ho, hd, od = e['HO'] - hod, e['HD'] - hod, e['OD'] - hod
    h = e['H'] - ho - hd - hod
    o = e['O'] - ho - od - hod
    d = e['D'] - hd - od - hod
    none = e['none']
    assert h + o + d + ho + hd + od + hod + none == D['N']
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    ax.set_aspect('equal')
    ax.axis('off')
    r = 1.25
    centres = {'H': (-0.7, 0.45), 'O': (0.7, 0.45), 'D': (0.0, -0.75)}
    cols = {'H': C.series[0], 'O': C.series[1], 'D': C.series[2]}
    for k, (x, y) in centres.items():
        ax.add_patch(Circle((x, y), r, facecolor=cols[k], alpha=0.13, edgecolor=cols[k], linewidth=2))
    labels = {'H': ('H: hypertension', (-2.05, 1.85), 'left'), 'O': ('O: obese', (2.05, 1.85), 'right'),
              'D': ('D: diabetes', (-2.45, -1.75), 'left')}
    for k, (txt, (x, y), ha) in labels.items():
        ax.text(x, y, f"{txt}\n{e[k]:,}", color=C.text, ha=ha, va='center', fontsize=11)
    pos = [(h, (-1.25, 0.75)), (o, (1.25, 0.75)), (d, (0.0, -1.35)), (ho, (0.0, 1.05)),
           (hd, (-0.85, -0.45)), (od, (0.85, -0.45)), (hod, (0.0, 0.05))]
    for v, (x, y) in pos:
        ax.text(x, y, f'{v:,}', color=C.text, ha='center', va='center', fontsize=12)
    ax.text(2.5, -2.3, f'none of the three\n{none:,}', color=C.muted, ha='right', va='center', fontsize=11)
    ax.add_patch(plt.Rectangle((-2.6, -2.6), 5.2, 4.95, fill=False, edgecolor=C.muted, linewidth=1))
    ax.text(-2.5, -2.5, f"S: {D['N']:,} adults", color=C.muted, ha='left', va='bottom', fontsize=11)
    ax.set_xlim(-2.65, 2.65)
    ax.set_ylim(-2.65, 2.4)
    out(fig, 'venn-counts.svg')


def frequency():
    fig, ax = new(7, 3.6)
    n = np.unique(np.round(np.logspace(0, 4, 400)).astype(int))
    for i, path in enumerate(D['paths']):
        y = np.array(path)[n - 1]
        ax.plot(n, y, color=C.series[i], linewidth=1.3, alpha=0.9)
    ax.axhline(D['pH'], color=C.text, linewidth=1, linestyle='--')
    ax.text(12000, D['pH'], f"P(H) = {D['pH']:.4f}", color=C.text, va='center', fontsize=11)
    ax.set_xscale('log')
    ax.set_xlim(1, 10000)
    ax.set_ylim(0, 1)
    ax.set_xlabel('number of adults drawn (with replacement)')
    ax.set_ylabel('share with hypertension')
    out(fig, 'relative-frequency.svg')


venn()
frequency()
