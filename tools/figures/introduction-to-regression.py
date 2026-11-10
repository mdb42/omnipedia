"""Figures for /library/introduction-to-regression.

Reads tools/experiments/data-science/data/introduction-to-regression.json
(run tools/experiments/data-science/introduction-to-regression.py first).
Run:  python tools/figures/introduction-to-regression.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'introduction-to-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def relationships():
    y = np.array(D['y'])
    fig, axes = new(9, 3.3, ncols=3, sharey=True)
    panels = [('bmi', 'body mass index', 'positive, moderate'),
              ('hdl', 'HDL cholesterol (s3)', 'negative, weaker'),
              ('sex', None, None)]
    # third panel: age is more informative than the two-valued sex code
    panels[2] = ('age', 'age (years)', 'barely any trend')
    from sklearn.datasets import load_diabetes
    age = load_diabetes(scaled=False).data[:, 0]
    data = {'bmi': np.array(D['bmi']), 'hdl': np.array(D['hdl']), 'age': age}
    rkey = {'bmi': 'bmi', 'hdl': 's3', 'age': 'age'}
    for ax, (key, label, desc) in zip(axes, panels):
        x = data[key]
        ax.scatter(x, y, s=9, color=C.series[0], alpha=0.55, linewidths=0)
        b = np.polyfit(x, y, 1)
        xs = np.array([x.min(), x.max()])
        ax.plot(xs, b[1] + b[0] * xs, color=C.series[1], linewidth=2)
        ax.set_xlabel(label)
        ax.set_title(f'r = {D["r"][rkey[key]]:+.3f}: {desc}', fontsize=11)
    axes[0].set_ylabel('disease progression after one year')
    fig.tight_layout()
    out(fig, 'relationships.svg')


def quartet():
    fig, axes = new(7, 5.2, nrows=2, ncols=2, sharex=True, sharey=True)
    notes = ['a line fits', 'a curve, not a line', 'one point pulls the line', 'one point makes the line']
    xs = np.array([3, 20])
    for k, (ax, q) in enumerate(zip(axes.flat, D['quartet'])):
        ax.scatter(q['x'], q['y'], s=30, color=C.series[0], zorder=3, edgecolors=C.bg, linewidths=1)
        ax.plot(xs, q['b'][0] + q['b'][1] * xs, color=C.series[1], linewidth=1.6)
        ax.set_title(f'set {k + 1}: {notes[k]}', fontsize=11)
        ax.set_xlim(2, 21)
        ax.set_ylim(2, 14)
    for ax in axes[1]:
        ax.set_xlabel('x')
    for ax in axes[:, 0]:
        ax.set_ylabel('y')
    fig.tight_layout()
    out(fig, 'anscombe-quartet.svg')


def residuals():
    x = np.array(D['bmi'])
    y = np.array(D['y'])
    b0, b1 = D['b_bmi']
    fig, ax = new(7, 3.8)
    ax.scatter(x, y, s=9, color=C.muted, alpha=0.45, linewidths=0)
    # residual segments for a few patients spread across the range
    rng = np.random.default_rng(3)
    idx = rng.choice(len(x), 14, replace=False)
    for i in idx:
        f = b0 + b1 * x[i]
        ax.plot([x[i], x[i]], [f, y[i]], color=C.series[2], linewidth=1.3)
        ax.scatter([x[i]], [y[i]], s=22, color=C.series[2], zorder=4)
    xs = np.array([10, 50])
    ax.plot(xs, b0 + b1 * xs, color=C.series[1], linewidth=1.4, linestyle='--')
    xin = np.array([x.min(), x.max()])
    ax.plot(xin, b0 + b1 * xin, color=C.series[1], linewidth=2.2)
    ax.axhline(y.mean(), color=C.series[0], linewidth=1.3, linestyle=':')
    ax.axvspan(10, x.min(), color=C.surface2, zorder=0)
    ax.axvspan(x.max(), 50, color=C.surface2, zorder=0)
    ax.axhline(0, color=C.muted, linewidth=0.8)
    ax.text(11, 300, 'no data:\nextrapolation', color=C.muted, fontsize=11)
    ax.text(43, 40, 'no data:\nextrapolation', color=C.muted, fontsize=11)
    ax.text(18.3, y.mean() + 8, f'mean {y.mean():.0f}', color=C.series[0], fontsize=11)
    ax.text(33.5, b0 + b1 * 33.5 - 40, 'least-squares line', color=C.series[1], fontsize=11)
    ax.text(18.6, 372, 'green segments: residuals of 14 patients', color=C.series[2], fontsize=11)
    ax.set_xlim(10, 50)
    ax.set_ylim(-30, 400)
    ax.set_xlabel('body mass index')
    ax.set_ylabel('disease progression')
    out(fig, 'residuals-and-extrapolation.svg')


relationships()
quartet()
residuals()
