"""Figures for /library/simple-linear-regression.

Reads tools/experiments/data-science/data/simple-linear-regression.json
(run tools/experiments/data-science/simple-linear-regression.py first).
Run:  python tools/figures/simple-linear-regression.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'simple-linear-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def hand():
    H = D['hand']
    x, y, f = np.array(H['x']), np.array(H['y']), np.array(H['fit'])
    fig, ax = new(6, 3.6)
    xs = np.array([20, 34])
    ax.plot(xs, H['b0'] + H['b1'] * xs, color=C.series[1])
    for xi, yi, fi in zip(x, y, f):
        ax.plot([xi, xi], [fi, yi], color=C.series[2], linewidth=1.4)
    ax.scatter(x, y, s=40, color=C.series[0], zorder=4, edgecolors=C.bg, linewidths=1)
    ax.scatter([x.mean()], [y.mean()], s=60, marker='X', color=C.series[3], zorder=5)
    ax.text(x.mean() + 0.3, y.mean() - 16, 'means (26.5, 141.6)', color=C.series[3], fontsize=11)
    ax.text(27.3, 172, f'y = {H["b0"]:.2f} + {H["b1"]:.3f} x', color=C.series[1], fontsize=11)
    ax.set_xlabel('body mass index')
    ax.set_ylabel('disease progression')
    ax.set_xlim(20, 34)
    out(fig, 'five-patients.svg')


def fit_bands():
    x, y = np.array(D['x']), np.array(D['y'])
    b0, b1, rse, n, sxx, xb, tq = D['b0'], D['b1'], D['rse'], D['n'], D['sxx'], D['xbar'], D['tq']
    g = np.linspace(x.min(), x.max(), 200)
    f = b0 + b1 * g
    sm = rse * np.sqrt(1 / n + (g - xb) ** 2 / sxx)
    sp = rse * np.sqrt(1 + 1 / n + (g - xb) ** 2 / sxx)
    fig, ax = new(7, 3.9)
    ax.fill_between(g, f - tq * sp, f + tq * sp, color=C.series[0], alpha=0.13, linewidth=0)
    ax.fill_between(g, f - tq * sm, f + tq * sm, color=C.series[1], alpha=0.35, linewidth=0)
    ax.scatter(x, y, s=9, color=C.muted, alpha=0.6, linewidths=0)
    ax.plot(g, f, color=C.series[1])
    ax.text(18.3, 300, '95% prediction interval\n(a new patient)', color=C.series[0], fontsize=11)
    ax.text(31.0, 15, '95% interval for the mean:\nthe narrow band around the line', color=C.series[1], fontsize=11)
    ax.set_xlabel('body mass index')
    ax.set_ylabel('disease progression')
    out(fig, 'fit-and-intervals.svg')


def rss_curve():
    s, r = np.array(D['grid_b1']), np.array(D['grid_rss']) / 1e6
    fig, ax = new(6, 3.2)
    ax.plot(s, r, color=C.series[0])
    ax.axhline(D['tss'] / 1e6, color=C.muted, linestyle='--', linewidth=1.2)
    ax.text(4.2, D['tss'] / 1e6 - 0.07, 'slope 0: the mean only (TSS)', color=C.muted, fontsize=11)
    i = int(np.argmin(r))
    ax.scatter([s[i]], [r[i]], s=40, color=C.series[1], zorder=4)
    ax.text(s[i], r[i] - 0.09, f'minimum at slope {D["b1"]:.2f}', color=C.series[1], fontsize=11, ha='center')
    ax.set_xlabel('slope of a line through the two means')
    ax.set_ylabel('RSS (millions)')
    ax.set_ylim(1.55, 2.75)
    out(fig, 'rss-by-slope.svg')


def two_lines():
    x, y = np.array(D['x']), np.array(D['y'])
    fig, ax = new(6.4, 3.8)
    ax.scatter(x, y, s=9, color=C.muted, alpha=0.5, linewidths=0)
    g = np.array([17, 43])
    ax.plot(g, D['b0'] + D['b1'] * g, color=C.series[1])
    # x on y: x = c0 + c1 y  ->  y = (x - c0) / c1
    ax.plot(g, (g - D['c0']) / D['c1'], color=C.series[0], linestyle='--')
    sd = np.std(y, ddof=1) / np.std(x, ddof=1)
    ax.plot(g, D['ybar'] + sd * (g - D['xbar']), color=C.series[3], linestyle=':')
    ax.text(38.5, D['b0'] + D['b1'] * 38.5 - 45, 'progression on BMI', color=C.series[1], fontsize=11)
    ax.text(17.8, 330, 'BMI on progression', color=C.series[0], fontsize=11)
    ax.text(39.0, 335, 'SD line', color=C.series[3], fontsize=11)
    ax.set_ylim(0, 380)
    ax.set_xlim(17, 43)
    ax.set_xlabel('body mass index')
    ax.set_ylabel('disease progression')
    out(fig, 'two-regression-lines.svg')


hand()
fit_bands()
rss_curve()
two_lines()
