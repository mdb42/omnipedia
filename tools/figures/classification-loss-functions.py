"""Figures for /library/classification-loss-functions.

Reads tools/experiments/data-science/data/classification-loss-functions.json
(run tools/experiments/data-science/classification-loss-functions.py first); the loss curves
themselves are formulas.
Run:  python tools/figures/classification-loss-functions.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'classification-loss-functions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def per_case():
    p = np.linspace(0.002, 1, 500)
    fig, ax = new(7, 3.6)
    ax.plot(p, 1 - p, color=C.series[0])
    ax.plot(p, (1 - p) ** 2, color=C.series[1], linestyle='--')
    ax.plot(p, -np.log(p), color=C.series[2], linestyle='-.')
    ax.text(0.03, 1.07, 'absolute  1 - p', color=C.series[0], fontsize=11)
    ax.text(0.40, 0.10, 'squared  (1 - p)²', color=C.series[1], fontsize=11)
    ax.text(0.14, 2.6, 'log  -ln p', color=C.series[2], fontsize=11)
    ax.set_xlabel('predicted probability p of the class that occurred')
    ax.set_ylabel('loss for one case')
    ax.set_ylim(0, 3.2); ax.set_xlim(0, 1)
    out(fig, 'loss-per-case.svg')


def expected():
    r = np.array(D['r'])
    fig, axes = new(9, 3.2, ncols=3)
    for ax, key, col, title in ((axes[0], 'absolute', C.series[0], 'absolute loss'),
                                (axes[1], 'squared', C.series[1], 'squared loss (Brier)'),
                                (axes[2], 'log', C.series[2], 'log loss')):
        v = np.array(D['E'][key])
        ax.plot(r, v, color=col)
        i = int(np.argmin(v))
        ax.scatter([r[i]], [v[i]], s=50, color=col, zorder=5, edgecolors=C.bg)
        ax.axvline(0.7, color=C.muted, linestyle=':', linewidth=1.2)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('reported probability r')
        if key == 'absolute':
            ax.text(0.62, v[i], 'min at 1', color=C.text, fontsize=11, ha='right', va='center')
        else:
            ax.text(r[i] - 0.05, v[i] + 0.05 * (min(v.max(), 2.2) - v.min()), f'min at {r[i]:.2f}',
                    color=C.text, fontsize=11, ha='right')
    axes[0].set_ylabel('expected loss, true p = 0.7')
    axes[2].set_ylim(0, 2.2)
    fig.tight_layout()
    out(fig, 'expected-loss.svg')


def margin():
    m = np.linspace(-2.5, 2.5, 501)
    fig, ax = new(7, 3.9)
    ax.plot(m, (m < 0).astype(float), color=C.text, linewidth=1.6, drawstyle='steps-mid')
    ax.plot(m, np.maximum(0, 1 - m), color=C.series[0])
    ax.plot(m, np.logaddexp(0, -m) / np.log(2), color=C.series[1], linestyle='--')
    ax.plot(m, np.exp(-m), color=C.series[2], linestyle='-.')
    ax.plot(m, (1 - m) ** 2, color=C.series[3], linestyle=':')
    ax.text(-2.4, 0.78, 'misclassification', color=C.text, fontsize=11)
    ax.text(-1.6, 1.95, 'hinge', color=C.series[0], fontsize=11)
    ax.text(-2.5, 4.0, 'logistic', color=C.series[1], fontsize=11)
    ax.annotate('exponential', xy=(-1.25, np.exp(1.25)), xytext=(-0.45, 3.7), color=C.series[2], fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.series[2], linewidth=0.8))
    ax.text(1.75, 1.0, 'squared', color=C.series[3], fontsize=11)
    ax.set_xlabel('margin m = y f(x)  (negative: misclassified)')
    ax.set_ylabel('loss')
    ax.set_ylim(0, 4.5)
    out(fig, 'margin-losses.svg')


per_case()
expected()
margin()
