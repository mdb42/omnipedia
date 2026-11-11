"""Figures for /wiki/likelihood-ratios-for-diagnostic-tests.

Reads tools/experiments/applied-statistics/data/likelihood-ratios-for-diagnostic-tests.json
(run tools/experiments/applied-statistics/likelihood-ratios-for-diagnostic-tests.py first).
Run:  python tools/figures/likelihood-ratios-for-diagnostic-tests.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'likelihood-ratios-for-diagnostic-tests'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def logit(p):
    return np.log(p / (1 - p))


def nomogram():
    """Three parallel scales: left at height -logit(pre), middle ln(LR)/2, right logit(post).
    A straight line through the left and middle points meets the right scale at the post-test
    probability, because the middle height is the average of the outer two."""
    fig, ax = plt.subplots(figsize=(6.4, 7.6))
    ax.axis('off')
    xl, xm, xr = 0.0, 1.0, 2.0
    probs = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999]
    lrs = [0.001, 0.01, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 1000]
    lim = logit(0.999)
    for x in (xl, xm, xr):
        ax.plot([x, x], [-lim, lim], color=C.muted, linewidth=1)
    for p in probs:
        lab = f'{p * 100:g}'
        ax.plot([xl - 0.03, xl], [-logit(p)] * 2, color=C.muted, linewidth=1)
        ax.text(xl - 0.06, -logit(p), lab, ha='right', va='center', fontsize=9.5, color=C.text)
        ax.plot([xr, xr + 0.03], [logit(p)] * 2, color=C.muted, linewidth=1)
        ax.text(xr + 0.06, logit(p), lab, ha='left', va='center', fontsize=9.5, color=C.text)
    for r in lrs:
        y = np.log(r) / 2
        ax.plot([xm - 0.03, xm + 0.03], [y, y], color=C.muted, linewidth=1)
        ax.text(xm + 0.06, y, f'{r:g}', ha='left', va='center', fontsize=9.5, color=C.text)
    ax.text(xl, lim + 0.8, 'pre-test\nprobability (%)', ha='center', fontsize=10.5, color=C.text)
    ax.text(xm, lim + 0.8, 'likelihood\nratio', ha='center', fontsize=10.5, color=C.text)
    ax.text(xr, lim + 0.8, 'post-test\nprobability (%)', ha='center', fontsize=10.5, color=C.text)
    pre = D['age'][2]['pre']
    for lr, post, col, ls, lab in [(D['lrp'], D['age'][2]['post_pos'], C.series[1], '-', 'positive'),
                                   (D['lrn'], D['age'][2]['post_neg'], C.series[0], '--', 'negative')]:
        y0, ym, y1 = -logit(pre), np.log(lr) / 2, logit(post)
        ax.plot([xl, xr], [y0, y1], color=col, linestyle=ls, linewidth=1.8)
        ax.plot([xl, xm, xr], [y0, ym, y1], 'o', color=col, markersize=5)
        ax.text(xr - 0.08, y1 + (0.35 if lab == 'positive' else -0.45),
                f'{lab}: {post:.0%}', ha='right', fontsize=10, color=col)
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(-lim - 0.3, lim + 2.0)
    out(fig, 'fagan-nomogram.svg')


def bands():
    b = D['bands']
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = np.arange(len(b))
    for i, r in enumerate(b):
        col = C.series[1] if r['lr'] > 1 else C.series[0]
        ax.plot([i, i], r['ci'], color=col, linewidth=2)
        ax.plot(i, r['lr'], 'o', color=col, markersize=8)
        ax.text(i + 0.12, r['lr'], f"{r['lr']:.2f}" if r['lr'] < 10 else f"{r['lr']:.0f}", va='center',
                fontsize=10, color=C.text)
    ax.axhline(1, color=C.muted, linewidth=1, linestyle=':')
    ax.set_yscale('log')
    ax.set_yticks([0.1, 0.3, 1, 3, 10, 30, 100, 300], ['0.1', '0.3', '1', '3', '10', '30', '100', '300'])
    ax.set_xticks(x, [r['label'] for r in b])
    ax.set_xlabel('HbA1c band (%)')
    ax.set_ylabel('likelihood ratio (log scale)')
    ax.grid(axis='x', visible=False)
    ax.set_xlim(-0.5, len(b) - 0.2)
    fig.tight_layout()
    out(fig, 'interval-likelihood-ratios.svg')


nomogram()
bands()
