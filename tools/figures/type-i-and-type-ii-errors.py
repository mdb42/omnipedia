"""Figures for /wiki/type-i-and-type-ii-errors.

Reads tools/experiments/applied-statistics/data/type-i-and-type-ii-errors.json
(run tools/experiments/applied-statistics/type-i-and-type-ii-errors.py first).
Run:  python tools/figures/type-i-and-type-ii-errors.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'type-i-and-type-ii-errors'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def npdf(x, m=0.0):
    return np.exp(-(x - m) ** 2 / 2) / math.sqrt(2 * math.pi)


def error_regions():
    lam = D['delta'] / D['sd_old'] * math.sqrt(10)
    c = 1.959964
    x = np.linspace(-3.8, 5.6, 900)
    y0, y1 = npdf(x), npdf(x, lam)
    fig, ax = new(7, 3.3)
    ax.plot(x, y0, color=C.series[0])
    ax.plot(x, y1, color=C.series[2], linestyle='--')
    m = np.abs(x) >= c
    for side in (x <= -c, x >= c):
        ax.fill_between(x[side], 0, y0[side], color=C.series[1], alpha=0.85, linewidth=0)
    acc = np.abs(x) < c
    ax.fill_between(x[acc], 0, y1[acc], color=C.series[2], alpha=0.25, linewidth=0, hatch='//',
                    edgecolor=C.series[2])
    for v in (-c, c):
        ax.axvline(v, color=C.muted, linewidth=1)
    ax.text(-0.2, 0.41, 'H₀ true:\nmean 126.4', color=C.text, fontsize=11, ha='center')
    ax.text(lam + 0.25, 0.43, 'Hₐ true:\nmean 136.8', color=C.text, fontsize=11, ha='left')
    ax.annotate('α = 0.05: Type I error\n(H₀ true, rejected)', xy=(2.2, 0.02), xytext=(3.3, 0.22),
                color=C.text, fontsize=11, arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.annotate('β = 0.65:\nType II error\n(Hₐ true, not\nrejected)', xy=(1.2, 0.12), xytext=(-3.55, 0.17),
                color=C.text, fontsize=10, arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.text(c + 0.08, 0.515, 'reject →', color=C.text, fontsize=11)
    ax.text(-c - 0.08, 0.515, '← reject', color=C.text, fontsize=11, ha='right')
    ax.set_ylim(0, 0.56)
    ax.set_xlim(-3.8, 5.6)
    ax.set_xlabel('z statistic, (x̄ − 126.4) / (σ/√n), n = 10')
    ax.set_ylabel('density')
    out(fig, 'error-regions.svg')


def p_histograms():
    e = np.array(D['edges'])
    w = e[1] - e[0]
    fig, axes = new(7.2, 2.9, ncols=3, sharey=True)
    titles = {'null': 'H₀ true, n = 10', 'alt10': 'aged 60+, n = 10', 'alt25': 'aged 60+, n = 25'}
    for ax, (k, col) in zip(axes, (('null', C.series[0]), ('alt10', C.series[2]), ('alt25', C.series[1]))):
        h = np.array(D['hist'][k])
        ax.bar(e[:-1] + w / 2, h, width=w * 0.88, color=col)
        ax.set_title(titles[k], fontsize=11)
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.5, 1])
        ax.set_xticklabels(['0', '0.5', '1'])
        ax.axvline(0.05, color=C.muted, linewidth=1, linestyle=':')
        ax.text(0.98, 0.66, f'p < 0.05:\n{h[0]:.0%}', color=C.text, fontsize=11, ha='right', va='top')
        ax.set_xlabel('p-value')
    axes[0].set_ylabel('share of samples')
    axes[0].set_ylim(0, 0.72)
    fig.tight_layout()
    out(fig, 'p-value-histograms.svg')


def optional_stopping():
    k = np.array(D['looks'])
    v = np.array(D['stop'])
    fig, ax = new(6.6, 3.2)
    ax.plot(k, v, color=C.series[1], marker='o')
    ax.axhline(0.05, color=C.series[0], linewidth=1.2, linestyle='--')
    ax.text(100, 0.058, 'nominal 0.05', color=C.text, fontsize=11, ha='right', va='bottom')
    ax.text(k[-1], v[-1] + 0.012, f'{v[-1]:.3f}', color=C.text, fontsize=11, ha='center')
    ax.text(k[1] - 1, v[1] + 0.008, f'{v[1]:.3f}', color=C.text, fontsize=11, ha='right')
    ax.set_xlabel('largest n allowed (a test after every 10 observations)')
    ax.set_ylabel('chance of a false rejection')
    ax.set_ylim(0, 0.23)
    ax.set_xticks(k)
    out(fig, 'optional-stopping.svg')


error_regions()
p_histograms()
optional_stopping()
