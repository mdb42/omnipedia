"""Figures for /library/confidence-intervals-for-a-mean.

Reads tools/experiments/applied-statistics/data/confidence-intervals-for-a-mean.json
(run tools/experiments/applied-statistics/confidence-intervals-for-a-mean.py first).
Run:  python tools/figures/confidence-intervals-for-a-mean.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'confidence-intervals-for-a-mean'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def densities():
    g = np.array(D['grid'])
    fig, ax = new(7, 3.6)
    ax.plot(g, D['pdf_normal'], color=C.text, linewidth=2, label='standard normal')
    styles = {'9': (C.series[2], 'solid'), '4': (C.series[0], (0, (6, 3))), '1': (C.series[1], (0, (2, 2)))}
    for df, (col, ls) in styles.items():
        ax.plot(g, D['pdf_t'][df], color=col, linestyle=ls, linewidth=1.8, label=f't, {df} df')
    ax.legend(loc='upper right', fontsize=11, handlelength=3)
    ax.set_xlim(-5, 5)
    ax.set_ylim(0, 0.43)
    ax.set_xlabel('value')
    ax.set_ylabel('density')
    out(fig, 't-densities.svg')


def coverage():
    NS = D['NS']
    names = [('normal', 'normal population'), ('sbp', 'NHANES blood pressure'), ('lognormal', 'lognormal population')]
    fig, axes = new(7.4, 3.3, ncols=3, sharey=True)
    for ax, (k, title) in zip(axes, names):
        cz = [D['coverage'][f'{k}_{n}']['z'][0] for n in NS]
        ct = [D['coverage'][f'{k}_{n}']['t'][0] for n in NS]
        ax.axhline(0.95, color=C.muted, linewidth=1, linestyle=':')
        ax.plot(NS, ct, color=C.series[0], marker='o', markersize=4)
        ax.plot(NS, cz, color=C.series[1], marker='s', markersize=4, linestyle='--')
        ax.set_xscale('log')
        ax.set_xticks([3, 10, 30, 100])
        ax.set_xticklabels(['3', '10', '30', '100'])
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('sample size n')
    axes[0].set_ylabel('coverage of 95% interval')
    axes[0].set_ylim(0.65, 1.0)
    axes[0].text(3.3, 0.965, 't interval', color=C.text, fontsize=10)
    axes[0].text(4.5, 0.83, '1.96 with s', color=C.text, fontsize=10)
    out(fig, 'coverage-by-sample-size.svg')


def sleep():
    d = np.array(D['d'])
    fig, ax = new(7, 2.4)
    ys = np.zeros_like(d)
    for v in np.unique(d):
        idx = np.flatnonzero(d == v)
        ys[idx] = np.arange(len(idx)) * 0.18
    ax.scatter(d, 1.0 + ys, s=46, color=C.series[0], zorder=3, edgecolors=C.bg, linewidths=1)
    lo, hi = D['dbar'] - D['t95'] * D['se'], D['dbar'] + D['t95'] * D['se']
    ax.plot([lo, hi], [0.45, 0.45], color=C.series[1], linewidth=3, solid_capstyle='butt')
    ax.plot([D['dbar']], [0.45], marker='D', color=C.series[1], markersize=7)
    ax.text(hi + 0.1, 0.45, f'95% t interval [{lo:.2f}, {hi:.2f}]', color=C.text, fontsize=11, va='center')
    ax.text(3.0, 1.05, 'ten patients', color=C.text, fontsize=11, va='center')
    ax.axvline(0, color=C.muted, linewidth=1)
    ax.set_yticks([])
    ax.set_ylim(0.1, 1.6)
    ax.set_xlim(-0.5, 5.0)
    ax.set_xlabel('extra hours of sleep, drug 2 minus drug 1')
    ax.grid(axis='y', visible=False)
    ax.spines['left'].set_visible(False)
    out(fig, 'sleep-interval.svg')


densities()
coverage()
sleep()
