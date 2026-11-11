"""Figures for /wiki/hypothesis-tests-for-a-mean.

Reads tools/experiments/applied-statistics/data/hypothesis-tests-for-a-mean.json
(run tools/experiments/applied-statistics/hypothesis-tests-for-a-mean.py first).
Run:  python tools/figures/hypothesis-tests-for-a-mean.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'hypothesis-tests-for-a-mean'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def t_pdf(x, df):
    return np.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2) - 0.5 * math.log(df * math.pi)
                  - (df + 1) / 2 * np.log1p(x * x / df))


def null_distribution():
    t_obs, c = D['t'], D['t975']
    x = np.linspace(-5.2, 5.2, 801)
    y = t_pdf(x, 9)
    fig, ax = new(7, 3.2)
    ax.plot(x, y, color=C.series[0])
    for side in (-1, 1):
        m = side * x >= c
        ax.fill_between(x[m], 0, y[m], color=C.series[1], alpha=0.55, linewidth=0)
        m2 = side * x >= t_obs
        ax.fill_between(x[m2], 0, y[m2], color=C.series[3], alpha=1.0, linewidth=0)
    ax.axvline(t_obs, color=C.series[3], linewidth=1.5, linestyle='--')
    ax.text(t_obs + 0.08, 0.30, f'observed t = {t_obs:.2f}', color=C.text, fontsize=11)
    ax.text(t_obs + 0.08, 0.26, 'p = 0.0028 (both tails\nbeyond ±4.06)', color=C.text, fontsize=11,
            va='top')
    ax.annotate(f'rejection region\n|t| > {c:.3f}, area 0.05', xy=(-2.6, 0.02), xytext=(-5.1, 0.22),
                color=C.text, fontsize=11, arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.text(0, 0.405, 't distribution, 9 df\n(what H₀ predicts)', color=C.text, fontsize=11,
            ha='center', va='bottom')
    ax.set_ylim(0, 0.5)
    ax.set_xlim(-5.2, 5.2)
    ax.set_xlabel('t statistic')
    ax.set_ylabel('density')
    out(fig, 'null-distribution.svg')


def p_value_function():
    g = np.array(D['grid'])
    p = np.array(D['pfun'])
    dbar, se, c = D['dbar'], D['se'], D['t975']
    lo, hi = dbar - c * se, dbar + c * se
    fig, ax = new(7, 3.4)
    ax.plot(g, p, color=C.series[0])
    ax.axhline(0.05, color=C.series[1], linewidth=1.2, linestyle='--')
    ax.text(3.65, 0.065, 'p = 0.05', color=C.text, fontsize=11, ha='right')
    ax.plot([lo, hi], [0.05, 0.05], color=C.series[1], linewidth=4, solid_capstyle='butt')
    ax.text(2.55, 0.15, f'95% interval\n[{lo:.2f}, {hi:.2f}]:\nμ₀ not rejected',
            color=C.text, fontsize=11, ha='left', va='bottom')
    ax.scatter([0], [p[np.argmin(np.abs(g))]], color=C.series[3], s=40, zorder=4)
    ax.annotate('μ₀ = 0: p = 0.0028', xy=(0, 0.004), xytext=(-0.45, 0.32), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.text(dbar + 0.12, 0.97, 'p = 1 at the sample mean, 1.58', color=C.text, fontsize=11, ha='left', va='top')
    ax.set_xlim(-0.5, 3.7)
    ax.set_ylim(0, 1.12)
    ax.set_xlabel('hypothesized mean μ₀ (hours of extra sleep)')
    ax.set_ylabel('two-sided p-value')
    out(fig, 'p-value-function.svg')


null_distribution()
p_value_function()
