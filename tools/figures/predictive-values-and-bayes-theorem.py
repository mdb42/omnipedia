"""Figures for /wiki/predictive-values-and-bayes-theorem.

Reads tools/experiments/applied-statistics/data/predictive-values-and-bayes-theorem.json
(run tools/experiments/applied-statistics/predictive-values-and-bayes-theorem.py first).
Run:  python tools/figures/predictive-values-and-bayes-theorem.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'predictive-values-and-bayes-theorem'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def curves():
    g = np.array(D['grid'])
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.plot(g, D['ppv_curve'], color=C.series[1])
    ax.plot(g, D['npv_curve'], color=C.series[0], linestyle='--')
    ax.set_xscale('log')
    ax.set_xlim(0.001, 0.999)
    ax.set_ylim(0, 1.02)
    ax.text(0.0015, 0.12, 'PPV, P(diabetes | positive)', color=C.series[1], fontsize=10)
    ax.text(0.0015, 0.93, 'NPV, P(no diabetes | negative)', color=C.series[0], fontsize=10)
    for a, mk in zip(D['age'], ['o', 's', '^']):
        lo, hi = a['ppv_ci']
        ax.plot([a['prev']] * 2, [lo, hi], color=C.text, linewidth=1.2)
        ax.plot(a['prev'], a['ppv'], mk, color=C.text, markersize=6)
        ax.text(a['prev'] * 1.12, a['ppv'] - 0.07, f"age {a['label']}", fontsize=9.5, color=C.text)
    ax.axvline(D['prev'], color=C.muted, linewidth=0.8, linestyle=':')
    ax.text(D['prev'] * 1.08, 0.03, f"all ages, {D['prev']:.1%}", fontsize=9.5, color=C.muted)
    ax.set_xticks([0.001, 0.01, 0.1, 0.5, 0.999], ['0.1%', '1%', '10%', '50%', '99.9%'])
    ax.set_xlabel('prevalence of FPG 126 mg/dL or more (log scale)')
    ax.set_ylabel('predictive value')
    fig.tight_layout()
    out(fig, 'ppv-npv-prevalence.svg')


def tree():
    se, sp, p = D['se'], D['sp'], D['prev']
    n = 10000
    dz = n * p
    hz = n - dz
    vals = dict(tp=dz * se, fn=dz * (1 - se), fp=hz * (1 - sp), tn=hz * sp)
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)

    def box(x, y, text, col=C.text):
        ax.text(x, y, text, ha='center', va='center', fontsize=10.5, color=col,
                bbox=dict(boxstyle='round,pad=0.35', fc=C.surface, ec=C.grid))
    box(0.9, 5, f'{n:,}\nadults')
    box(4.2, 7.6, f'{dz:.0f} with\ndiabetes', C.series[1])
    box(4.2, 2.4, f'{hz:,.0f} without', C.series[0])
    for x0, y0, y1 in [(1.6, 5, 7.6), (1.6, 5, 2.4)]:
        ax.plot([x0, 3.1], [y0, y1], color=C.muted, linewidth=1)
    leaves = [(7.3, 9.2, f"{vals['tp']:.0f} test positive", C.series[1], 7.6),
              (7.3, 6.0, f"{vals['fn']:.0f} test negative", C.text, 7.6),
              (7.3, 4.0, f"{vals['fp']:.0f} test positive", C.series[1], 2.4),
              (7.3, 0.8, f"{vals['tn']:,.0f} test negative", C.text, 2.4)]
    for x, y, t, col, yfrom in leaves:
        ax.plot([5.3, 6.1], [yfrom, y], color=C.muted, linewidth=1)
        box(x, y, t, col)
    ax.text(5.55, 9.3, f'sens {se:.3f}', fontsize=9.5, color=C.muted, ha='right')
    ax.text(5.55, 0.6, f'spec {sp:.3f}', fontsize=9.5, color=C.muted, ha='right')
    ax.text(1.95, 6.75, f'{p:.3f}', fontsize=9.5, color=C.muted, ha='right')
    tp, fp = round(vals['tp']), round(vals['fp'])
    ax.text(-0.3, 0.9, f"of {tp + fp} positives,\n{tp} have diabetes:\nPPV {tp / (tp + fp):.2f}",
            fontsize=10, color=C.series[1], ha='left', va='center')
    out(fig, 'frequency-tree.svg')


curves()
tree()
