"""Figures for /library/stacking.

Reads tools/experiments/data-science/data/stacking.json
(run tools/experiments/data-science/stacking.py first).
Run:  python tools/figures/stacking.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'stacking'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def oof_diagram():
    fig, ax = new(9.0, 4.2)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.4)
    ax.axis('off')
    K = 5
    h = 0.8
    top = 4.6
    # training data split into folds, shown for the round where fold 3 is held out
    ax.text(1.0, 5.15, 'training data', ha='center', color=C.text, fontsize=11)
    for k in range(K):
        y0 = top - (k + 1) * h
        held = (k == 2)
        ax.add_patch(Rectangle((0.2, y0), 1.6, h * 0.92, facecolor=C.series[1] if held else C.surface2,
                               edgecolor=C.muted, lw=0.8))
        ax.text(1.0, y0 + h * 0.46, f'fold {k + 1}', ha='center', va='center',
                color=C.bg if held else C.text, fontsize=10)
    # base models fitted on the other folds
    ax.text(3.75, 5.15, 'fit each base model\non the other four folds', ha='center', va='top', color=C.text, fontsize=10)
    names = ['model 1', 'model 2', 'model 3']
    for i, nm in enumerate(names):
        y0 = 3.2 - i * 0.95
        ax.add_patch(Rectangle((3.0, y0), 1.5, 0.7, facecolor=C.surface, edgecolor=C.series[0], lw=1.2))
        ax.text(3.75, y0 + 0.35, nm, ha='center', va='center', color=C.text, fontsize=10)
    ax.add_patch(FancyArrowPatch((1.85, 2.6), (2.95, 2.6), arrowstyle='-|>', mutation_scale=14, color=C.muted))
    # level-one data
    ax.text(6.55, 5.15, 'level-one data:\nout-of-fold predictions', ha='center', va='top', color=C.text, fontsize=10)
    for k in range(K):
        y0 = top - (k + 1) * h
        for i in range(3):
            filled = (k == 2)
            ax.add_patch(Rectangle((5.7 + i * 0.58, y0), 0.55, h * 0.92,
                                   facecolor=C.series[1] if filled else C.surface2, edgecolor=C.muted, lw=0.8))
    ax.add_patch(FancyArrowPatch((4.55, 2.6), (5.65, 2.6), arrowstyle='-|>', mutation_scale=14, color=C.muted))
    ax.text(6.55, 0.2, 'filled one fold at a time,\nfive rounds in all', ha='center', color=C.muted, fontsize=9.5)
    # meta model
    ax.add_patch(Rectangle((8.2, 2.25), 1.6, 0.8, facecolor=C.surface, edgecolor=C.series[2], lw=1.4))
    ax.text(9.0, 2.65, 'meta model', ha='center', va='center', color=C.text, fontsize=10)
    ax.add_patch(FancyArrowPatch((7.5, 2.6), (8.15, 2.6), arrowstyle='-|>', mutation_scale=14, color=C.muted))
    ax.text(9.0, 1.85, 'fitted to the\nlevel-one data\nand the outcomes', ha='center', va='top', color=C.muted,
            fontsize=9.5)
    out(fig, 'out-of-fold.svg')


def weights():
    r, f = D['reg'], D['friedman']
    fig, axes = new(9.4, 3.7, ncols=2)
    for ax, names, w_in, w_oof, title in (
            (axes[0], r['models'], r['weights']['in-sample: non-negative']['coef'],
             r['weights']['out-of-fold: non-negative']['coef'], 'diabetes, all 442 patients'),
            (axes[1], f['models'], f['w_in'], f['w_oof'], "Friedman's problem, median of 30 sets")):
        y = np.arange(len(names))[::-1]
        ax.barh(y + 0.19, w_in, height=0.36, color=C.series[1], label='in-sample predictions')
        ax.barh(y - 0.19, w_oof, height=0.36, color=C.series[0], hatch='//', edgecolor=C.bg,
                label='out-of-fold predictions')
        ax.set_yticks(y)
        ax.set_yticklabels(names)
        ax.set_xlabel('meta-model weight')
        ax.set_title(title, fontsize=11)
        ax.set_xlim(0, 1.3)
        ax.grid(axis='y', visible=False)
    axes[0].legend(loc='lower right', fontsize=9.5)
    fig.tight_layout()
    out(fig, 'weights.svg')


oof_diagram()
weights()
