"""Figures for /wiki/wilcoxon-rank-sum-test and /wiki/what-the-rank-sum-test-tests.

Reads tools/experiments/applied-statistics/data/wilcoxon-rank-sum-test.json
(run tools/experiments/applied-statistics/wilcoxon-rank-sum-test.py first).
Run:  python tools/figures/wilcoxon-rank-sum-test.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'wilcoxon-rank-sum-test'
# One of the figures belongs to /wiki/what-the-rank-sum-test-tests, which was split out of this
# article; it is drawn from the same data file and saved under that article's folder.
MOVED = {'what-it-tests.svg': 'what-the-rank-sum-test-tests'}
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, MOVED.get(name, SLUG), name)


def u_null():
    w = D['worked8']
    pu = np.array(w['pu'])
    u = np.arange(len(pu))
    U = w['U']
    lo = min(U, 64 - U)
    tail = (u <= lo) | (u >= 64 - lo)
    fig, ax = new(7, 3.4)
    ax.bar(u[~tail], pu[~tail], width=0.8, color=C.series[0], alpha=0.75)
    ax.bar(u[tail], pu[tail], width=0.8, color=C.series[1])
    xs = np.linspace(0, 64, 400)
    sg = math.sqrt(64 * 17 / 12)
    ax.plot(xs, np.exp(-(xs - 32) ** 2 / (2 * sg * sg)) / (sg * math.sqrt(2 * math.pi)), color=C.text,
            linestyle='--', linewidth=1.4)
    ax.annotate(f'observed U = {U:.0f}', xy=(U, pu[int(U)]), xytext=(48, 0.040), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.text(0, 0.047, f'orange: U ≤ {lo:.0f} or U ≥ {64 - lo:.0f},\ntwo-sided p = {2 * pu[:int(lo) + 1].sum():.3f}',
            color=C.text, fontsize=11)
    ax.set_ylim(0, 0.056)
    ax.set_xlim(-1, 65)
    ax.set_xlabel('U: (man, woman) pairs with the man higher, 8 of each')
    ax.set_ylabel('probability under H₀')
    ax.grid(axis='x', visible=False)
    out(fig, 'u-null-distribution.svg')


def what_it_tests():
    fig, (ax1, ax2) = new(7, 3.4, ncols=2)
    ln2 = math.log(2)
    x = np.linspace(-4, 5, 600)
    fe = np.where(x >= -ln2, np.exp(-(x + ln2)), 0.0)
    fn = np.exp(-x * x / 2) / math.sqrt(2 * math.pi)
    ax1.plot(x, fn, color=C.series[0], linewidth=2)
    ax1.plot(x, fe, color=C.series[1], linewidth=2, linestyle='--')
    ax1.axvline(0, color=C.muted, linewidth=1)
    ax1.text(0.5, 0.85, 'both medians 0\nP(X > Y) = 0.557', color=C.text, fontsize=11)
    ax1.text(1.4, 0.32, 'exponential\n(shifted)', color=C.series[1], fontsize=11)
    ax1.text(-3.6, 0.12, 'normal', color=C.series[0], fontsize=11)
    ax1.set_ylim(0, 1.05)
    ax1.set_title('equal medians, different shapes', fontsize=11)
    ax1.set_xlabel('value')
    ax1.set_ylabel('density')
    ue = D['unequal']
    keys = list(ue)
    labels = [k.replace(',', ' and ') for k in keys]
    xx = np.arange(len(keys))
    ax2.bar(xx - 0.2, [ue[k]['rs'] for k in keys], width=0.4, color=C.series[1], label='rank-sum')
    ax2.bar(xx + 0.2, [ue[k]['welch'] for k in keys], width=0.4, color=C.series[2], hatch='//',
            edgecolor=C.bg, label='Welch t')
    for i, k in enumerate(keys):
        ax2.text(i - 0.2, ue[k]['rs'] + 0.003, f"{ue[k]['rs']:.3f}", ha='center', fontsize=10, color=C.text)
    ax2.axhline(0.05, color=C.muted, linestyle='--', linewidth=1)
    ax2.set_xticks(xx, labels)
    ax2.set_xlabel('group sizes (SD 1, SD 3)')
    ax2.set_ylabel('rejection rate, both means 0')
    ax2.set_title('same center, different spreads', fontsize=11)
    ax2.legend(frameon=False, fontsize=10, loc='upper center')
    ax2.set_ylim(0, 0.16)
    ax2.grid(axis='x', visible=False)
    fig.tight_layout()
    out(fig, 'what-it-tests.svg')


def power():
    pw = D['power']
    names = list(pw)
    lab = {'normal': 'normal', 'logistic': 'logistic', 'Laplace': 'Laplace', 't3': 't, 3 df',
           'contaminated': 'contam.\nnormal', 'uniform': 'uniform', 'exponential': 'expon-\nential'}
    fig, ax = new(7, 3.6)
    x = np.arange(len(names))
    t = [pw[n][1][0] for n in names]
    w = [pw[n][1][1] for n in names]
    ax.bar(x - 0.2, t, width=0.4, color=C.series[0], label='pooled t')
    ax.bar(x + 0.2, w, width=0.4, color=C.series[1], hatch='//', edgecolor=C.bg, label='rank-sum')
    for xi, a, b in zip(x, t, w):
        ax.text(xi - 0.2, a + 0.015, f'{a:.2f}', ha='center', va='bottom', rotation=90, fontsize=9, color=C.text)
        ax.text(xi + 0.2, b + 0.015, f'{b:.2f}', ha='center', va='bottom', rotation=90, fontsize=9, color=C.text)
    ax.set_xticks(x, [lab[n] for n in names])
    ax.set_ylim(0, 1.25)
    ax.set_ylabel('power, 20 per group')
    ax.legend(frameon=False, ncols=2, loc='upper left', fontsize=10)
    ax.grid(axis='x', visible=False)
    out(fig, 'power-by-shape.svg')


u_null()
what_it_tests()
power()
