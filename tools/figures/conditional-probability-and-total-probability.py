"""Figures for /wiki/conditional-probability-and-total-probability.

Reads tools/experiments/applied-statistics/data/conditional-probability-and-total-probability.json
(run tools/experiments/applied-statistics/conditional-probability-and-total-probability.py first).
Run:  python tools/figures/conditional-probability-and-total-probability.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'conditional-probability-and-total-probability'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def tree():
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    root = (0.4, 5.0)
    ys = [8.6, 5.0, 1.4]
    ax.plot(*root, 'o', color=C.text, markersize=5)
    for g, y in zip(D['age'], ys):
        ax.plot([root[0], 3.2], [root[1], y], color=C.muted, linewidth=1.2)
        ax.text(1.75, (root[1] + y) / 2 + (0.35 if y > 5 else -0.35 if y < 5 else 0.3),
                f"{g['pa']:.4f}", color=C.text, ha='center', va='center', fontsize=11)
        ax.text(3.3, y, f"age {g['label']}", color=C.text, ha='left', va='center', fontsize=11)
        for dy, lab, p, col in [(0.85, 'D', g['pda'], C.series[2]), (-0.85, 'not D', 1 - g['pda'], C.muted)]:
            y2 = y + dy
            ax.plot([5.6, 7.0], [y, y2], color=col, linewidth=1.2)
            ax.text(6.3, y2 + (0.3 if dy > 0 else -0.3), f'{p:.4f}', color=C.text, ha='center',
                    va='center', fontsize=11)
            ax.text(7.1, y2, lab, color=col if lab == 'D' else C.text, ha='left', va='center', fontsize=11)
            if lab == 'D':
                ax.text(8.2, y2, f"{g['pa'] * g['pda']:.4f}", color=C.series[2], ha='left', va='center',
                        fontsize=11)
    ax.text(8.2, 9.9, 'P(age and D)', color=C.text, ha='left', va='center', fontsize=11)
    ax.text(8.2, 0.05, f"sum = P(D) = {D['pD']:.4f}", color=C.series[2], ha='left', va='center', fontsize=11)
    out(fig, 'age-tree.svg')


def smoking():
    s = D['smoke']
    labs = ['18-39', '40-59', '60+']
    x = np.arange(3)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.6))
    w = 0.36
    for off, key, col, name in [(-w / 2, 'never', C.series[0], 'never smoked'),
                                (w / 2, 'former', C.series[1], 'former smokers')]:
        a1.bar(x + off, s[key]['dist'], w, color=col, label=name)
        a2.bar(x + off, s[key]['spec'], w, color=col, label=name)
    for ax in (a1, a2):
        ax.set_xticks(x, labs)
        ax.set_xlabel('age group')
        ax.grid(axis='x', visible=False)
    a1.set_ylabel('share of the group')
    a1.set_title('age distribution', fontsize=11)
    a2.set_ylabel('P(diabetes | age group)')
    a2.set_title('diabetes within each age group', fontsize=11)
    a1.legend(frameon=False, fontsize=10, loc='upper left')
    a1.set_ylim(0, 0.7)
    a2.set_ylim(0, 0.4)
    fig.tight_layout()
    out(fig, 'smoking-age.svg')


tree()
smoking()
