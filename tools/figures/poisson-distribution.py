"""Figures for /wiki/poisson-distribution and /wiki/overdispersion-in-count-data.

Reads tools/experiments/applied-statistics/data/poisson-distribution.json
(run tools/experiments/applied-statistics/poisson-distribution.py first).
Run:  python tools/figures/poisson-distribution.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'poisson-distribution'
# Two of the figures belong to /wiki/overdispersion-in-count-data, which was split out of this
# article; they are drawn from the same data file and saved under that article's folder.
MOVED = {'iowa-weekly-deaths.svg': 'overdispersion-in-count-data',
         'dispersion-by-state.svg': 'overdispersion-in-count-data'}
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, MOVED.get(name, SLUG), name)


def limit():
    fig, ax = new(7, 3.4)
    L = D['limit']
    x = np.arange(5)
    w = 0.26
    for i, b in enumerate([L['binom'][0], L['binom'][1]]):
        ax.bar(x + (i - 1) * w, b['pmf'][:5], width=w, color=C.series[i],
               label=f"binomial, n = {b['n']}, p = {0.7 / b['n']:.3f}")
    ax.bar(x + w, L['poisson'][:5], width=w, color=C.series[2], label='Poisson, mean 0.7')
    ax.set_xticks(x)
    ax.set_xlabel('number of events k')
    ax.set_ylabel('P(X = k)')
    ax.legend(fontsize=10)
    out(fig, 'binomial-to-poisson.svg')


def horse():
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.4), sharey=True)
    for ax, key, title in [(axes[0], '10 corps', '10 corps, 200 corps-years'),
                           (axes[1], '14 corps', 'all 14 corps, 280 corps-years')]:
        h = D['horse'][key]
        obs = h['counts'] + [0]
        exp = h['expected']
        x = np.arange(len(exp))
        ax.bar(x - 0.2, obs, width=0.4, color=C.series[0], label='observed')
        ax.bar(x + 0.2, exp, width=0.4, color=C.series[1], label=f"Poisson, mean {h['mean']:.2f}")
        ax.set_xticks(x)
        ax.set_xticklabels([str(i) for i in x[:-1]] + [f'{x[-1]}+'])
        ax.set_xlabel('deaths in a corps-year')
        ax.set_title(title, fontsize=11)
        ax.legend(fontsize=10)
    axes[0].set_ylabel('corps-years')
    fig.tight_layout()
    out(fig, 'horse-kicks.svg')


def weekly():
    I = D['iowa']
    t = np.array(I['year']) + (np.array(I['week']) - 0.5) / 52.18
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 5.0), sharex=True)
    for ax, col, title, ci in [(axes[0], 'allcause', 'All causes', 0), (axes[1], 'cancer', 'Cancer', 2)]:
        x = np.array(I[col])
        m = x.mean()
        ax.fill_between([t.min(), t.max()], m - 2 * np.sqrt(m), m + 2 * np.sqrt(m), color=C.muted, alpha=0.25,
                        linewidth=0)
        ax.plot(t, x, color=C.series[ci], linewidth=1.2)
        ax.axhline(m, color=C.text, linewidth=0.8, linestyle='--')
        ax.set_title(f'{title}: mean {m:.1f}, variance {x.var(ddof=1):.0f}', fontsize=11)
        ax.set_ylabel('deaths per week')
    axes[1].set_xlabel('year')
    fig.tight_layout()
    out(fig, 'iowa-weekly-deaths.svg')


def states():
    fig, ax = new(6.4, 4.4)
    S = D['states']
    for col, ci, lab, mk in [('cancer', 2, 'cancer', 'o'), ('allcause', 0, 'all causes', 's')]:
        m = np.array([r[col][0] for r in S])
        v = np.array([r[col][1] for r in S])
        ax.scatter(m, v, s=22, color=C.series[ci], marker=mk, label=lab, zorder=3)
    g = np.logspace(1, 4, 50)
    ax.plot(g, g, color=C.text, linewidth=1, linestyle='--')
    ax.text(12000, 9000, 'variance = mean', color=C.text, fontsize=10, ha='right', va='top')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('mean weekly deaths')
    ax.set_ylabel('variance of weekly deaths')
    ax.legend(fontsize=10, loc='upper left')
    out(fig, 'dispersion-by-state.svg')


limit()
horse()
weekly()
states()
