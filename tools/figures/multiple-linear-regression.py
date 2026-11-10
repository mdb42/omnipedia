"""Figures for /library/multiple-linear-regression.

Reads tools/experiments/data-science/data/multiple-linear-regression.json
(run tools/experiments/data-science/multiple-linear-regression.py first).
Run:  python tools/figures/multiple-linear-regression.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'multiple-linear-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def holding_constant():
    """Progression against BMI: the simple line, and the two-variable model's lines at BP 80 and 110."""
    bmi, bp, y = np.array(D['bmi']), np.array(D['bp']), np.array(D['y'])
    b1, b2 = D['b1'], D['b2']
    fig, ax = new(7, 3.9)
    lo, hi = bp <= 85, bp >= 105
    ax.scatter(bmi[~(lo | hi)], y[~(lo | hi)], s=8, color=C.muted, alpha=0.35, linewidths=0)
    ax.scatter(bmi[lo], y[lo], s=14, color=C.series[2], alpha=0.8, linewidths=0)
    ax.scatter(bmi[hi], y[hi], s=14, marker='^', color=C.series[3], alpha=0.8, linewidths=0)
    g = np.array([18, 42])
    ax.plot(g, b1[0] + b1[1] * g, color=C.series[1], linewidth=2.2)
    for v, c in ((80, C.series[2]), (110, C.series[3])):
        ax.plot(g, b2[0] + b2[1] * g + b2[2] * v, color=c, linewidth=1.8, linestyle='--')
    ax.text(18.2, 335, f'solid: BMI alone, slope {b1[1]:.2f}', color=C.series[1], fontsize=11)
    ax.text(42.3, b2[0] + b2[1] * 42 + b2[2] * 110 - 6, f'BP 110\n(slope {b2[1]:.2f})', color=C.series[3], fontsize=11)
    ax.text(42.3, b2[0] + b2[1] * 42 + b2[2] * 80 - 30, 'BP 80', color=C.series[2], fontsize=11)
    ax.text(35.5, 45, 'dots: BP 85 or less\ntriangles: BP 105 or more', color=C.text, fontsize=11)
    ax.set_xlim(17.5, 46)
    ax.set_xlabel('body mass index')
    ax.set_ylabel('disease progression')
    out(fig, 'holding-bp-constant.svg')


def interaction():
    b = D['interaction']
    b2 = D['b2']
    g = np.linspace(18, 42, 50)
    fig, (a1, a2) = new(9, 3.4, ncols=2, sharey=True)
    for ax, title, f in ((a1, 'additive: parallel lines', lambda x, v: b2[0] + b2[1] * x + b2[2] * v),
                         (a2, 'with BMI x BP: slopes differ', lambda x, v: b[0] + b[1] * x + b[2] * v + b[3] * x * v)):
        for v, c, ls in ((80, C.series[2], '-'), (95, C.series[0], '--'), (110, C.series[3], ':')):
            ax.plot(g, f(g, v), color=c, linestyle=ls)
            ax.text(42.4, f(42, v), f'BP {v}', color=c, fontsize=11, va='center')
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('body mass index')
        ax.set_xlim(17, 47)
    a1.set_ylabel('predicted progression')
    fig.tight_layout()
    out(fig, 'interaction.svg')


def anscombe2():
    a = D['anscombe2']
    x, y = np.array(a['x']), np.array(a['y'])
    c2 = np.polyfit(x, y, 2)
    c1 = np.polyfit(x, y, 1)
    g = np.linspace(3.5, 14.5, 100)
    fig, ax = new(6, 3.3)
    ax.plot(g, np.polyval(c1, g), color=C.muted, linestyle='--', linewidth=1.5)
    ax.plot(g, np.polyval(c2, g), color=C.series[1])
    ax.scatter(x, y, s=34, color=C.series[0], zorder=3, edgecolors=C.bg, linewidths=1)
    ax.text(10.2, 6.6, 'straight line, R² 0.666', color=C.muted, fontsize=11)
    ax.text(4.0, 9.0, 'quadratic, R² 1.000', color=C.series[1], fontsize=11)
    ax.set_xlabel('x')
    ax.set_ylabel('y')
    out(fig, 'quadratic-fit.svg')


def overfitting():
    cv = D['cv']
    fig, axes = new(8, 3.4, ncols=2, sharey=True)
    for ax, lab, title in ((axes[0], 'three', 'BMI, BP, S5'), (axes[1], 'ten', 'all ten variables')):
        ks = [cv[f'{lab}-{d}']['features'] for d in (1, 2, 3)]
        tr = [cv[f'{lab}-{d}']['train'] for d in (1, 2, 3)]
        te = [cv[f'{lab}-{d}']['cv_mean'] for d in (1, 2, 3)]
        xs = [1, 2, 3]
        ax.plot(xs, tr, color=C.series[1], marker='s')
        ax.plot(xs, [max(v, 0) for v in te], color=C.series[0], marker='o', linestyle='--')
        for x, v in zip(xs, te):
            if v < 0:
                ax.annotate(f'{v:.1f}\n(off the scale)', xy=(x, 0), xytext=(x - 1.75, 0.08),
                            color=C.series[0], fontsize=11, arrowprops=dict(arrowstyle='->', color=C.series[0]))
        ax.set_xticks(xs)
        ax.set_xticklabels([f'{d}\n({k} features)' for d, k in zip(xs, ks)])
        ax.set_xlabel('polynomial degree')
        ax.set_title(title, fontsize=11)
        ax.set_xlim(0.6, 3.4)
    axes[0].set_ylim(0, 0.9)
    axes[0].set_ylabel('R²')
    axes[0].text(1.0, 0.62, 'training data', color=C.series[1], fontsize=11)
    axes[0].text(1.0, 0.36, '10-fold cross-validation', color=C.series[0], fontsize=11)
    fig.tight_layout()
    out(fig, 'polynomial-overfitting.svg')


holding_constant()
interaction()
anscombe2()
overfitting()
