"""Figures for /library/ai-risks-and-ethics.

Reads tools/experiments/data-science/data/ai-risks-and-ethics.json
(run tools/experiments/data-science/ai-risks-and-ethics.py first).
Run:  python tools/figures/ai-risks-and-ethics.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'ai-risks-and-ethics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


M = D['aware']
rows = [('base', 'Base rate (income >50K)'), ('selection', 'Selection rate (predicted >50K)'),
        ('tpr', 'True positive rate'), ('fpr', 'False positive rate'), ('ppv', 'Positive predictive value')]
fig, ax = new(7.0, 3.6)
for k, (key, label) in enumerate(rows):
    y = len(rows) - 1 - k
    w, m = M['women'][key]['median'], M['men'][key]['median']
    ax.plot([w, m], [y, y], color=C.grid, lw=3, zorder=1)
    ax.plot(w, y, 'o', color=C.series[1], ms=9, zorder=3, markeredgecolor=C.bg, markeredgewidth=1.5)
    ax.plot(m, y, 's', color=C.series[0], ms=9, zorder=3, markeredgecolor=C.bg, markeredgewidth=1.5)
    ax.text(-0.02, y, label, ha='right', va='center', fontsize=10, color=C.text)
    lo, hi = sorted([(w, 'women'), (m, 'men')])
    ax.text(lo[0] - 0.02, y + 0.28, f'{lo[1]} {lo[0]:.2f}', ha='right', fontsize=8.5, color=C.muted)
    ax.text(hi[0] + 0.02, y + 0.28, f'{hi[1]} {hi[0]:.2f}', ha='left', fontsize=8.5, color=C.muted)
ax.plot([], [], 'o', color=C.series[1], label='women')
ax.plot([], [], 's', color=C.series[0], label='men')
ax.legend(loc='center right', fontsize=9)
ax.set_xlim(0, 1)
ax.set_ylim(-0.6, len(rows) - 0.3)
ax.set_yticks([])
ax.spines['left'].set_visible(False)
ax.set_xlabel('Median over 30 test halves (logistic regression, threshold 0.5)')
out(fig, 'group-rates.svg')
