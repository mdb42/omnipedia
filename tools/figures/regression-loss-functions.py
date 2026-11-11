"""Figures for /library/regression-loss-functions.

Reads tools/experiments/data-science/data/regression-loss-functions.json
(run tools/experiments/data-science/regression-loss-functions.py first).
Run:  python tools/figures/regression-loss-functions.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'regression-loss-functions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def shapes():
    r = np.linspace(-3, 3, 601)
    dlt = 1.0
    hub = np.where(np.abs(r) <= dlt, r ** 2 / 2, dlt * np.abs(r) - dlt ** 2 / 2)
    fig, axes = new(9, 3.4, ncols=2)
    ax = axes[0]
    ax.plot(r, r ** 2 / 2, color=C.series[0])
    ax.plot(r, np.abs(r), color=C.series[1], linestyle='--')
    ax.plot(r, hub, color=C.series[2], linestyle='-.')
    ax.text(1.55, 3.6, 'squared  e²/2', color=C.series[0], fontsize=11)
    ax.text(-2.95, 3.15, 'absolute  |e|', color=C.series[1], fontsize=11)
    ax.text(-2.95, 0.3, 'Huber, δ = 1', color=C.series[2], fontsize=11)
    ax.set_title('loss', fontsize=11)
    ax.set_xlabel('residual e')
    ax.set_ylim(0, 4.5)
    ax = axes[1]
    ax.plot(r, r, color=C.series[0])
    ax.plot(r, np.sign(r), color=C.series[1], linestyle='--')
    ax.plot(r, np.clip(r, -dlt, dlt), color=C.series[2], linestyle='-.')
    ax.text(-2.9, 2.0, 'squared: grows\nwith the residual', color=C.series[0], fontsize=11)
    ax.text(0.15, -1.9, 'absolute and Huber:\ncapped', color=C.text, fontsize=11)
    ax.set_title('pull of one residual on the fit (derivative)', fontsize=11)
    ax.set_xlabel('residual e')
    ax.set_ylim(-3, 3)
    fig.tight_layout()
    out(fig, 'loss-shapes.svg')


def best_constant():
    c = D['const']
    g = np.array(c['grid'])
    fig, axes = new(9, 3.2, ncols=2)
    for ax, key, col, mark, lab in ((axes[0], 'mse', C.series[0], c['mean'], 'mean 152.1'),
                                    (axes[1], 'mae', C.series[1], c['median'], 'median 140.5')):
        v = np.array(c[key])
        ax.plot(g, v, color=col)
        ax.axvline(mark, color=C.muted, linestyle=':', linewidth=1.2)
        ax.text(mark + 2, v.max() - 0.12 * (v.max() - v.min()), lab, color=C.text, fontsize=11)
        ax.set_xlabel('constant prediction c (progression units)')
    axes[0].set_title('mean squared error', fontsize=11)
    axes[1].set_title('mean absolute error', fontsize=11)
    fig.tight_layout()
    out(fig, 'best-constant.svg')


def bad_value():
    x, y = np.array(D['xtr']), np.array(D['ytr'])
    j = D['bad_index']
    f = D['fits']
    fig, ax = new(7, 4.0)
    keep = np.ones(len(x), bool); keep[j] = False
    ax.scatter(x[keep], y[keep], s=12, color=C.muted, alpha=0.7, edgecolors='none')
    ax.scatter([x[j]], [y[j]], s=40, facecolors='none', edgecolors=C.text, linewidths=1.2, zorder=5)
    ax.annotate(f'recorded as {D["bad_value"]:.0f}\n(off the scale)', xy=(x[j], 395), xytext=(35.0, 420),
                color=C.text, fontsize=11, ha='right',
                arrowprops=dict(arrowstyle='->', color=C.text, linewidth=1))
    ax.text(x[j] - 0.6, y[j], f'true value {y[j]:.0f}', color=C.text, fontsize=11, ha='right', va='center')
    g = np.array([17, 43])
    styles = [('least squares|clean', C.muted, ':', 'least squares, clean data'),
              ('least squares|bad', C.series[0], '-', 'least squares'),
              ('least absolute|bad', C.series[1], '--', 'least absolute deviations'),
              ('Huber|bad', C.series[2], '-.', 'Huber')]
    for key, col, ls, lab in styles:
        ax.plot(g, f[key]['b0'] + f[key]['b1'] * g, color=col, linestyle=ls, linewidth=2 if col != C.muted else 1.6)
    ax.text(17.5, 360, 'least squares', color=C.series[0], fontsize=11)
    ax.text(17.5, 335, 'least absolute deviations', color=C.series[1], fontsize=11)
    ax.text(17.5, 310, 'Huber', color=C.series[2], fontsize=11)
    ax.text(17.5, 285, 'least squares, clean data (dotted)', color=C.muted, fontsize=11)
    ax.set_xlim(17, 43); ax.set_ylim(0, 470)
    ax.set_xlabel('BMI')
    ax.set_ylabel('progression after one year')
    out(fig, 'bad-value.svg')


shapes()
best_constant()
bad_value()
