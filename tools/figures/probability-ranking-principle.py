"""Figures for the probability-ranking-principle article (/library/probability-ranking-principle).

Run with the system python:  python tools/figures/probability-ranking-principle.py [png_dir]
Numbers match tools/experiments/cranfield/prp_examples.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'probability-ranking-principle'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. Net expected cost of retrieving a document, C0 (1 - p) - C1 p, for two cost ratios
p = np.linspace(0, 1, 201)
fig, ax = new(7, 3.8)
for i, (c1, ls, lab) in enumerate([(1, '-', '$C_1 = C_0$'), (9, '--', '$C_1 = 9\\,C_0$')]):
    cost = 1 * (1 - p) - c1 * p
    ax.plot(p, cost, color=C.series[i], ls=ls, lw=2)
    th = 1 / (1 + c1)
    ax.plot([th], [0], 'o', color=C.series[i], ms=8, mec=C.bg, zorder=3)
    ax.annotate(f'threshold {th:.1f}', (th, 0), (th + 0.04, 0.55) if c1 == 1 else (th + 0.2, -1.0), fontsize=11,
                color=C.text, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
    ax.text(1.01, cost[-1], lab, color=C.text, fontsize=11, va='center')
ax.axhline(0, color=C.muted, lw=0.8)
ax.fill_between(p, -9.5, 0, color=C.series[2], alpha=0.08, lw=0)
ax.text(0.62, -4.0, 'below zero: retrieving the\ndocument lowers expected cost', color=C.muted, fontsize=11)
ax.set_xlim(0, 1.17)
ax.set_ylim(-9.5, 1.5)
ax.set_xlabel('Probability of relevance $p_d$')
ax.set_ylabel('Net expected cost (units of $C_0$)')
finish(fig, 'cost-threshold.svg')

# 2. The ambiguous query: expected relevant documents versus at least one relevant document
k = np.arange(1, 5)
prp = dict(er=[0.6, 1.2, 1.8, 2.2], one=[0.6, 0.6, 0.6, 1.0])
div = dict(er=[0.6, 1.0, 1.6, 2.2], one=[0.6, 1.0, 1.0, 1.0])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7, 3.5))
for ax, key, title in ((a1, 'er', 'Expected relevant documents\nin the top k'),
                       (a2, 'one', 'Probability of at least one\nrelevant document in the top k')):
    ax.plot(k, prp[key], color=C.series[0], marker='o', lw=2, label='PRP order: A1 A2 A3 B')
    ax.plot(k, div[key], color=C.series[1], marker='s', lw=2, ls='--', label='diverse order: A1 B A2 A3')
    ax.set_xticks(k)
    ax.set_xlabel('k')
    ax.set_title(title, fontsize=11.5)
a1.set_ylim(0, 2.4)
a2.set_ylim(0, 1.1)
h, l = a1.get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=2, bbox_to_anchor=(0.5, -0.06), fontsize=10.5)
fig.tight_layout(rect=(0, 0.08, 1, 1))
finish(fig, 'ambiguous-query.svg')
