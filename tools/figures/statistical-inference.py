"""Figures for /library/statistical-inference.

Reads tools/experiments/data-science/data/statistical-inference.json
(run tools/experiments/data-science/statistical-inference.py first).
Run:  python tools/figures/statistical-inference.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'statistical-inference'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def pvalues():
    p0 = np.array(D['pvalues']['null'])
    p1 = np.array(D['pvalues']['alt'])
    fig, axes = new(7, 3.2, ncols=2, sharey=True)
    bins = np.linspace(0, 1, 21)
    for ax, p, col, title in ((axes[0], p0, C.series[0], 'no difference (same population)'),
                              (axes[1], p1, C.series[1], 'real difference (60+ vs 18-39)')):
        ax.hist(p, bins=bins, color=col, alpha=0.85)
        ax.axvline(0.05, color=C.text, linewidth=1)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('p-value')
        share = (p < 0.05).mean()
        ax.text(0.3, 1250 if p is p1 else 160, f'{100 * share:.1f}% below 0.05', color=col, fontsize=11)
    axes[0].set_ylabel('tests (of 2,000)')
    out(fig, 'pvalues.svg')


pvalues()
