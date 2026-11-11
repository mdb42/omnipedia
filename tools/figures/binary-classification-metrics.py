"""Figures for /library/binary-classification-metrics.

Reads tools/experiments/data-science/data/binary-classification-metrics.json
(run tools/experiments/data-science/binary-classification-metrics.py first).
Run:  python tools/figures/binary-classification-metrics.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'binary-classification-metrics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
P, Y = np.array(D['p_test']), np.array(D['y_test'])


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def rates(t):
    yhat = P >= t
    tp = (yhat & (Y == 1)).sum(); fp = (yhat & (Y == 0)).sum()
    fn = (~yhat & (Y == 1)).sum(); tn = (~yhat & (Y == 0)).sum()
    return tp / (tp + fn), tn / (tn + fp), tp / (tp + fp) if tp + fp else np.nan


def cutoffs():
    t = np.linspace(0.005, 0.995, 397)
    r = np.array([rates(x) for x in t])
    fig, ax = new(7, 3.8)
    ax.plot(t, r[:, 0], color=C.series[0])
    ax.plot(t, r[:, 1], color=C.series[1], linestyle='--')
    ax.plot(t, r[:, 2], color=C.series[2], linestyle='-.')
    ax.axvline(0.5, color=C.muted, linestyle=':', linewidth=1.2)
    ax.text(0.50, 0.66, 'sensitivity (recall)', color=C.series[0], fontsize=11)
    ax.text(0.70, 0.90, 'specificity', color=C.series[1], fontsize=11)
    ax.text(0.20, 0.755, 'precision', color=C.series[2], fontsize=11)
    ax.text(0.51, 0.50, 'cutoff 0.5', color=C.muted, fontsize=11)
    ax.set_xlabel('cutoff on the predicted probability of malignancy')
    ax.set_ylabel('rate on the 190 test masses')
    ax.set_ylim(0.45, 1.02)
    ax.set_xlim(0, 1)
    out(fig, 'cutoffs.svg')


def roc():
    fig, axes = new(9, 4.0, ncols=2)
    ax = axes[0]
    ch = D['challenger_roc']
    ax.plot(ch['fpr'], ch['tpr'], color=C.series[0], marker='o', markersize=4, drawstyle='default')
    ax.fill_between(ch['fpr'], ch['tpr'], color=C.series[0], alpha=0.12, linewidth=0)
    ax.plot([0, 1], [0, 1], color=C.muted, linestyle=':', linewidth=1.2)
    for t, lab, dx, dy in ((63, '63 F', 0.03, -0.08), (70, '70 F', 0.03, -0.09), (75, '75 F', 0.02, -0.09)):
        i = ch['t'].index(t)
        ax.text(ch['fpr'][i] + dx, ch['tpr'][i] + dy, lab, color=C.text, fontsize=11)
    ax.text(0.45, 0.25, 'AUC 0.781', color=C.text, fontsize=11)
    ax.set_title('Challenger, 23 flights', fontsize=11)
    ax.set_xlabel('false positive rate')
    ax.set_ylabel('true positive rate')
    ax = axes[1]
    r = D['roc']
    ax.plot(r['fpr'], r['tpr'], color=C.series[1], drawstyle='steps-post')
    ax.plot([0, 1], [0, 1], color=C.muted, linestyle=':', linewidth=1.2)
    for t, lab, dx, dy in ((0.5, '0.5', 0.04, -0.08), (0.3128, '0.31', -0.10, 0.04), (0.1, '0.1', 0.04, -0.09)):
        se, sp, _ = rates(t)
        ax.scatter([1 - sp], [se], s=40, color=C.text, zorder=5, edgecolors=C.bg)
        ax.text(1 - sp + dx, se + dy, lab, color=C.text, fontsize=11)
    ax.text(0.45, 0.25, f'AUC {r["auc"]:.3f}', color=C.text, fontsize=11)
    ax.text(0.55, 0.47, 'chance', color=C.muted, fontsize=11, rotation=0)
    ax.set_title('breast masses, 190 test cases', fontsize=11)
    ax.set_xlabel('false positive rate')
    for a in axes:
        a.set_xlim(-0.02, 1.02); a.set_ylim(-0.02, 1.02); a.set_aspect('equal')
    fig.tight_layout()
    out(fig, 'roc.svg')


def prevalence():
    fig, ax = new(7, 3.9)
    labs = ['37% malignant (test set)', '10% malignant', '1% malignant']
    for k, (row, lab) in enumerate(zip(D['prev'], labs)):
        ax.plot(row['recall'], row['precision'], color=C.series[k], drawstyle='steps-post',
                linestyle=['-', '--', '-.'][k])
        ax.axhline(row['pi'], color=C.series[k], linestyle=':', linewidth=1)
    ax.text(0.02, 0.92, labs[0], color=C.series[0], fontsize=11)
    ax.text(0.30, 0.66, labs[1], color=C.series[1], fontsize=11)
    ax.text(0.30, 0.33, labs[2], color=C.series[2], fontsize=11)
    ax.text(0.05, 0.50, 'dotted lines: precision of\nflagging every mass', color=C.muted, fontsize=11)
    ax.set_xlabel('recall (sensitivity)')
    ax.set_ylabel('precision')
    ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.04)
    out(fig, 'precision-recall-prevalence.svg')


def calibration():
    fig, axes = new(9, 4.0, ncols=2)
    for ax, key, title, col in ((axes[0], 'logistic', 'logistic regression, 3 features', C.series[0]),
                                (axes[1], 'naive Bayes', 'naive Bayes, 30 features', C.series[1])):
        rows = D['cal'][key]
        ax.plot([0, 1], [0, 1], color=C.muted, linestyle=':', linewidth=1.2)
        xs = [r['mean_p'] for r in rows]; ys = [r['obs'] for r in rows]
        ax.scatter(xs, ys, s=[18 + 3.0 * r['n'] for r in rows], color=col, zorder=5, edgecolors=C.bg, linewidths=1)
        for r in rows:
            dx = 0.04 if r['mean_p'] < 0.8 else -0.06
            ax.text(r['mean_p'] + dx, r['obs'] - 0.065 if r['obs'] > 0.1 else r['obs'] + 0.04,
                    str(r['n']), color=C.text, fontsize=11, ha='left' if dx > 0 else 'right')
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('mean predicted probability in bin')
        ax.set_xlim(-0.03, 1.03); ax.set_ylim(-0.03, 1.08); ax.set_aspect('equal')
    axes[0].set_ylabel('observed share malignant')
    axes[0].text(0.5, 0.15, 'perfect calibration\non the diagonal', color=C.muted, fontsize=11)
    fig.tight_layout()
    out(fig, 'calibration.svg')


cutoffs()
roc()
prevalence()
calibration()
