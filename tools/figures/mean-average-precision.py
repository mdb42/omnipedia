"""Figures for /library/mean-average-precision.

Run with the system python:  python tools/figures/mean-average-precision.py
The worked ranking is the article's (relevant at ranks 1, 3, 6, 9; five relevant in all).
The Cranfield figure reads tools/experiments/eval_measures/cranfield_measures.json (run
cranfield_measures.py there first). A PNG copy goes to $WIKIFIG_PNG if set.
"""
import json
import os
import statistics
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'eval_measures'))
from wikifig import plt, C, new, save  # noqa: E402
from measures import pr_points, ap_list  # noqa: E402

SLUG = 'mean-average-precision'
PNG = os.environ.get('WIKIFIG_PNG')
EXP = HERE.parent / 'experiments' / 'eval_measures'
Q1 = [1, 0, 1, 0, 0, 1, 0, 0, 1, 0]
R1 = 5


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def area():
    pts = pr_points(Q1, R1)
    fig, ax = new(width=7, height=4.0)
    rel_pts = [(k, p, r) for (k, h, p, r), x in zip(pts, Q1) if x]
    for j, (k, p, r) in enumerate(rel_pts):
        ax.add_patch(Rectangle((r - 1 / R1, 0), 1 / R1, p, fc=C.series[0], alpha=0.35, ec=C.series[0], lw=1.2))
        ax.text(r - 0.5 / R1, p / 2, f'rank {k}\n{p:.3f} × 0.2\n= {p / R1:.3f}', ha='center', va='center',
                fontsize=10, color=C.text)
    # the missing fifth relevant document: a strip of zero height
    ax.add_patch(Rectangle((0.8, 0), 0.2, 0.004, fc=C.series[1], ec=C.series[1], lw=1.2))
    ax.text(0.9, 0.08, 'not\nretrieved\n0', ha='center', va='bottom', fontsize=10, color=C.series[1])
    # the raw points for orientation
    ax.plot([p[3] for p in pts], [p[2] for p in pts], 'o', color=C.text, ms=4, mfc='none')
    ax.text(0.98, 0.93, f'area = AP = {ap_list(Q1, R1):.3f}', ha='right', fontsize=11, color=C.text)
    ax.set_xlim(0, 1.0); ax.set_ylim(0, 1.05)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel('recall'); ax.set_ylabel('precision')
    out(fig, 'ap-as-area.svg')


def cranfield():
    d = json.loads((EXP / 'cranfield_measures.json').read_text())
    ap = d['BM25']['ap']
    vals = sorted(ap.values(), reverse=True)
    n = len(vals)
    fig, ax = new(width=7, height=3.8)
    ax.bar(np.arange(1, n + 1), vals, width=1.0, color=C.series[0], lw=0)
    m = statistics.mean(vals); med = statistics.median(vals)
    ax.axhline(m, color=C.series[1], ls='--', lw=1.5)
    ax.axhline(med, color=C.series[2], ls=':', lw=1.8)
    ax.text(n + 1, m + 0.015, f'MAP {m:.3f}', color=C.series[1], fontsize=11, ha='right', va='bottom')
    ax.text(n + 1, med - 0.015, f'median {med:.3f}', color=C.series[2], fontsize=11, ha='right', va='top')
    ax.text(n + 1, 0.95, f'GMAP {d["BM25"]["gmap"]:.3f}', color=C.text, fontsize=11, ha='right')
    ax.set_xlim(0, n + 2); ax.set_ylim(0, 1.03)
    ax.set_xlabel('queries, sorted by average precision')
    ax.set_ylabel('average precision')
    ax.set_title('BM25 on Cranfield: AP of each of the 225 queries')
    out(fig, 'cranfield-ap-by-query.svg')


if __name__ == '__main__':
    area()
    cranfield()
