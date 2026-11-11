"""Figures for /library/training-validation-and-test-sets.

Reads tools/experiments/data-science/data/training-validation-and-test-sets.json
(run tools/experiments/data-science/training-validation-and-test-sets.py first).
Run:  python tools/figures/training-validation-and-test-sets.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'training-validation-and-test-sets'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def spread():
    s44, s221 = D['spread']['0.100'], D['spread']['0.500']
    fig, ax = new(7, 3.4)
    bins = np.linspace(1200, 5400, 43)
    ax.hist(s44['vals'], bins=bins, color=C.series[0], alpha=0.55, label='44 test patients')
    ax.hist(s221['vals'], bins=bins, color=C.series[1], alpha=0.55, label='221 test patients')
    ax.text(4300, 120, '44 test patients\n(398 for training)', color=C.series[0], fontsize=11)
    ax.text(3350, 205, '221 test patients\n(221 for training)', color=C.series[1], fontsize=11)
    ax.set_xlabel('test MSE of a linear regression on all ten inputs')
    ax.set_ylabel('number of splits (of 2,000)')
    out(fig, 'holdout-spread.svg')


def choosing():
    a, b = np.array(D['choose_test']['sel_test_all']), np.array(D['choose_test']['sel_fresh_all'])
    fig, ax = new(5.6, 4.6)
    ax.scatter(a, b, s=7, color=C.series[0], alpha=0.5, edgecolors='none')
    lo, hi = 1500, 5200
    ax.plot([lo, hi], [lo, hi], color=C.muted, linestyle='--', linewidth=1.2)
    ax.text(4200, 3900, 'equal', color=C.muted, fontsize=11, rotation=40)
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect('equal')
    ax.set_xlabel('MSE on the test set used to choose')
    ax.set_ylabel('MSE on untouched data')
    ax.text(1650, 4900, f'mean {D["choose_test"]["sel_test"]:,.0f} chosen-on\nvs {D["choose_test"]["sel_fresh"]:,.0f} untouched',
            color=C.text, fontsize=11, va='top')
    out(fig, 'choosing-by-test.svg')


def leakage():
    w, r = np.array(D['leak']['wrong']), np.array(D['leak']['right'])
    fig, ax = new(7, 3.2)
    bins = np.linspace(0, 0.8, 41)
    ax.hist(w, bins=bins, color=C.series[1], alpha=0.75)
    ax.hist(r, bins=bins, color=C.series[2], alpha=0.75)
    ax.axvline(0.5, color=C.muted, linestyle=':', linewidth=1.5)
    ax.text(0.05, 40, 'inputs chosen\nbefore the folds', color=C.series[1], fontsize=11)
    ax.text(0.62, 12, 'inputs chosen\ninside each fold', color=C.series[2], fontsize=11)
    ax.text(0.505, 46, 'true error 0.5', color=C.muted, fontsize=11)
    ax.set_xlabel('5-fold cross-validated error rate')
    ax.set_ylabel('data sets (of 100)')
    out(fig, 'leakage.svg')


spread()
choosing()
leakage()
