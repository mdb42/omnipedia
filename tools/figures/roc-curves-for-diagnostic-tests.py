"""Figures for /wiki/roc-curves-for-diagnostic-tests.

Reads tools/experiments/applied-statistics/data/roc-curves-for-diagnostic-tests.json
(run tools/experiments/applied-statistics/roc-curves-for-diagnostic-tests.py first).
Run:  python tools/figures/roc-curves-for-diagnostic-tests.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'roc-curves-for-diagnostic-tests'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def three():
    fig, ax = plt.subplots(figsize=(6.0, 5.6))
    ax.plot([0, 1], [0, 1], color=C.muted, linestyle=':', linewidth=1)
    styles = {'HbA1c': (C.series[1], '-'), 'BMI': (C.series[0], '--'), 'age': (C.series[2], '-.')}
    labpos = {'HbA1c': (0.50, 0.40), 'age': (0.50, 0.33), 'BMI': (0.50, 0.26)}
    for nm, c in D['curves'].items():
        col, ls = styles[nm]
        ax.plot(c['fpr'], c['tpr'], color=col, linestyle=ls, linewidth=1.8)
        x, y = labpos[nm]
        ax.text(x, y, f"{nm}, AUC {c['auc']:.3f}", color=col, fontsize=10.5)
    # mark the two cut-offs on the plotted HbA1c curve (the adults with all three scores)
    h = D['curves']['HbA1c']
    yt = D['youden']['thr']
    for cut, lab, dx, dy in [(6.5, 'HbA1c 6.5%', 0.04, -0.06), (yt, f'HbA1c {yt:.1f}%, Youden', 0.01, -0.09)]:
        i = min(range(1, len(h['thr'])), key=lambda k: abs(h['thr'][k] - cut))
        ax.plot(h['fpr'][i], h['tpr'][i], 'o', color=C.text, markersize=6)
        ax.text(h['fpr'][i] + dx, h['tpr'][i] + dy, lab, fontsize=10, color=C.text)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.01)
    ax.set_aspect('equal')
    ax.set_xlabel('false positive rate, 1 - specificity')
    ax.set_ylabel('true positive rate, sensitivity')
    fig.tight_layout()
    out(fig, 'roc-three-scores.svg')


def isocost():
    h = D['hba1c']
    fpr, tpr, thr = np.array(h['fpr']), np.array(h['tpr']), np.array(h['thr'])
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(fpr, tpr, color=C.series[1], linewidth=1.8)
    ax.plot(fpr, tpr, '.', color=C.series[1], markersize=4)
    cols = {1: C.series[0], 10: C.series[2], 50: C.series[4]}
    for c in D['cost']:
        if c['ratio'] not in cols:
            continue
        col = cols[c['ratio']]
        xs = np.array([0, 0.62])
        ys = c['tpr'] + c['slope'] * (xs - c['fpr'])
        ax.plot(xs, ys, color=col, linestyle='--', linewidth=1.2)
        ax.plot(c['fpr'], c['tpr'], 'o', color=col, markersize=7)
        ax.text(c['fpr'] + 0.015 - (0.16 if c['ratio'] == 50 else 0), c['tpr'] - (0.2 if c['ratio'] == 50 else 0.07),
                f"miss costs {c['ratio']}x: cut {c['thr']:.1f}%", fontsize=10, color=col)
    ax.set_xlim(0, 0.62)
    ax.set_ylim(0, 1.01)
    ax.set_xlabel('false positive rate')
    ax.set_ylabel('true positive rate')
    fig.tight_layout()
    out(fig, 'iso-cost-lines.svg')


three()
isocost()
