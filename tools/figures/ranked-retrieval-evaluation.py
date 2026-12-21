"""Figures for /library/ranked-retrieval-evaluation.

Run with the system python:  python tools/figures/ranked-retrieval-evaluation.py
The worked ranking is the article's (relevant at ranks 1, 3, 6, 9; five relevant in all).
Cranfield curves read tools/experiments/eval_measures/cranfield_measures.json (run
cranfield_measures.py there first). A PNG copy goes to $WIKIFIG_PNG if set.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'eval_measures'))
from wikifig import plt, C, new, save  # noqa: E402
from measures import pr_points, interpolated  # noqa: E402

SLUG = 'ranked-retrieval-evaluation'
PNG = os.environ.get('WIKIFIG_PNG')
EXP = HERE.parent / 'experiments' / 'eval_measures'
Q1 = [1, 0, 1, 0, 0, 1, 0, 0, 1, 0]
R1 = 5
LEVELS = [i / 10 for i in range(11)]
BOX = dict(boxstyle='round,pad=0.15', fc=C.bg, ec='none', alpha=0.9)


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def at_k():
    pts = pr_points(Q1, R1)
    ks = [p[0] for p in pts]
    fig, ax = new(width=7, height=3.4)
    ax.plot(ks, [p[2] for p in pts], '-o', color=C.series[0], ms=6)
    ax.plot(ks, [p[3] for p in pts], '--s', color=C.series[1], ms=6)
    for k, r in zip(ks, Q1):
        if r:
            ax.axvspan(k - 0.4, k + 0.4, color=C.series[2], alpha=0.18, lw=0)
    ax.text(10.2, pts[-1][2] - 0.07, 'precision at k', color=C.series[0], fontsize=11)
    ax.text(10.2, pts[-1][3], 'recall at k', color=C.series[1], fontsize=11, va='center')
    ax.annotate('P@5 = R@5 = 0.4:\nthe break-even point', (5, 0.4), (5.6, 0.12), fontsize=10, color=C.text,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    ax.set_xticks(ks)
    ax.set_xticklabels([f'{k}\n{"R" if r else "N"}' for k, r in zip(ks, Q1)])
    ax.set_xlim(0.5, 12.6); ax.set_ylim(0, 1.05)
    ax.set_xlabel('rank k and judgment (shaded: relevant)')
    out(fig, 'precision-recall-at-k.svg')


def curve():
    pts = pr_points(Q1, R1)
    rec = [0.0] + [p[3] for p in pts]
    prec = [1.0] + [p[2] for p in pts]
    fig, ax = new(width=7, height=4.2)
    # raw points in rank order: the sawtooth
    ax.plot([p[3] for p in pts], [p[2] for p in pts], '-', color=C.series[0], lw=1.4, alpha=0.9)
    ax.plot([p[3] for p in pts], [p[2] for p in pts], 'o', color=C.series[0], ms=6)
    offs = {1: (-0.035, 0.03), 2: (-0.045, -0.02), 3: (0.012, 0.025), 4: (0.012, 0.0), 5: (0.012, -0.03),
            6: (0.012, 0.03), 7: (0.012, 0.0), 8: (0.012, -0.03), 9: (0.012, 0.025), 10: (0.012, -0.03)}
    for k, h, p, r in pts:
        dx, dy = offs[k]
        ax.text(r + dx, p + dy, str(k), fontsize=10, color=C.text, va='center')
    # interpolated precision as a step function of recall
    grid = np.linspace(0, 1, 1001)
    ip = interpolated(Q1, R1, list(grid))
    ax.plot(grid, ip, color=C.series[1], lw=2.2, ls='--')
    # 11 points
    ip11 = interpolated(Q1, R1, LEVELS)
    ax.plot(LEVELS, ip11, 's', color=C.series[1], ms=7, mfc=C.bg, mew=1.8)
    ax.text(0.62, 0.66, 'interpolated precision\n(squares: the 11 standard levels)', color=C.series[1], fontsize=10,
            bbox=BOX)
    ax.text(0.03, 0.13, 'raw points, labelled by rank,\njoined in rank order', color=C.series[0], fontsize=10,
            bbox=BOX)
    ax.set_xlim(-0.02, 1.04); ax.set_ylim(-0.03, 1.08)
    ax.set_xlabel('recall'); ax.set_ylabel('precision')
    ax.set_xticks(LEVELS)
    out(fig, 'pr-curve.svg')


def cranfield_curves():
    d = json.loads((EXP / 'cranfield_measures.json').read_text())
    fig, ax = new(width=7, height=4.0)
    styles = [('BM25', C.series[0], '-', 'o'), ('TF-IDF', C.series[1], '--', 's'), ('BIM', C.series[2], ':', '^')]
    for name, col, ls, mk in styles:
        ys = d[name]['pr11']
        ax.plot(LEVELS, ys, ls=ls, marker=mk, color=col, ms=6, label=f"{name} (mean {sum(ys)/11:.3f})")
    ax.legend(loc='upper right', fontsize=10, handlelength=3)
    ax.set_xlim(0, 1.02); ax.set_ylim(0, 0.65)
    ax.set_xticks(LEVELS)
    ax.set_xlabel('recall level'); ax.set_ylabel('mean interpolated precision')
    ax.set_title('Cranfield, 225 queries')
    out(fig, 'cranfield-11-point.svg')


def roc_vs_pr():
    d = json.loads((EXP / 'cranfield_measures.json').read_text())['sweep']
    rels = np.array(d['rels']); R = d['R']; N = d['N']
    tp = np.cumsum(rels); fp = np.cumsum(1 - rels)
    tpr = tp / R; fpr = fp / (N - R)
    ks = np.arange(1, N + 1); prec = tp / ks
    fig, (a1, a2) = new(width=7.4, height=3.7, ncols=2)
    a1.plot(np.r_[0, fpr], np.r_[0, tpr], color=C.series[0], lw=1.8)
    a1.plot([0, 1], [0, 1], ls=':', color=C.muted, lw=1)
    k100 = 100
    a1.axvspan(0, fpr[k100 - 1], color=C.series[1], alpha=0.35, lw=0)
    a1.annotate(f'first {k100} results:\nFPR 0 to {fpr[k100-1]:.3f}', (fpr[k100 - 1], 0.2), (0.25, 0.08),
                fontsize=10, color=C.text, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    a1.set_xlim(0, 1); a1.set_ylim(0, 1.02); a1.set_aspect('equal')
    a1.set_xlabel('false positive rate'); a1.set_ylabel('true positive rate (recall)')
    a1.set_title('ROC curve')
    a2.plot(tpr, prec, color=C.series[0], lw=1.6)
    a2.plot(tpr[:k100], prec[:k100], color=C.series[1], lw=2.6)
    a2.text(0.36, 0.6, f'first {k100} results', color=C.series[1], fontsize=10)
    a2.set_xlim(0, 1); a2.set_ylim(0, 1.02); a2.set_aspect('equal')
    a2.set_xlabel('recall'); a2.set_ylabel('precision')
    a2.set_title('precision-recall curve')
    fig.tight_layout(w_pad=2.5)
    out(fig, 'roc-vs-pr.svg')


if __name__ == '__main__':
    at_k()
    curve()
    cranfield_curves()
    roc_vs_pr()
