"""Figures for /wiki/tables-and-graphs-for-data.

Reads tools/experiments/applied-statistics/data/tables-and-graphs-for-data.json
(run tools/experiments/applied-statistics/tables-and-graphs-for-data.py first).
Run:  python tools/figures/tables-and-graphs-for-data.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'tables-and-graphs-for-data'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())
GROUPS = ['18 to 39', '40 to 59', '60 and over']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def bars():
    fig, (a1, a2) = new(7.4, 3.6, ncols=2, gridspec_kw={'width_ratios': [1.25, 1]})
    race = sorted(D['race'].items(), key=lambda kv: kv[1])
    n = sum(D['race'].values())
    names = [k.replace('Non-Hispanic', 'NH') for k, _ in race]
    vals = [v / n for _, v in race]
    a1.barh(range(len(race)), vals, color=C.series[0], height=0.65)
    a1.set_yticks(range(len(race)), names, fontsize=10)
    for i, v in enumerate(vals):
        a1.text(v + 0.005, i, f'{v:.1%}', va='center', fontsize=10, color=C.text)
    a1.set_xlim(0, 0.43)
    a1.set_xlabel('share of adults')
    a1.set_title('nominal: sorted by size', fontsize=11)
    a1.grid(axis='y', visible=False)
    h = np.array(D['health'])
    a2.bar(range(5), h / h.sum(), color=C.series[1], width=0.7)
    a2.set_xticks(range(5), ['Excel-\nlent', 'Very\ngood', 'Good', 'Fair', 'Poor'], fontsize=10)
    a2.set_title('ordinal: kept in order', fontsize=11)
    a2.set_ylabel('share of adults')
    a2.grid(axis='x', visible=False)
    fig.tight_layout()
    out(fig, 'bar-charts.svg')


def bins():
    fig, axs = new(7.2, 5.0, nrows=2, ncols=2, sharex=True)
    titles = {'5': '5 bins', 'sturges': "14 bins (Sturges)", 'fd': '59 bins (Freedman-Diaconis)',
              '200': '200 bins'}
    for ax, key in zip(axs.flat, ['5', 'sturges', 'fd', '200']):
        e = np.array(D['hists'][key]['edges'])
        c = np.array(D['hists'][key]['counts'])
        lw = 0.6 if len(c) < 100 else 0
        ax.bar(e[:-1], c, width=np.diff(e), align='edge', color=C.series[0], edgecolor=C.bg, linewidth=lw)
        ax.set_title(titles[key], fontsize=11)
        ax.set_xlim(70, 240)
    axs[1, 0].set_xlabel('systolic (mm Hg)')
    axs[1, 1].set_xlabel('systolic (mm Hg)')
    axs[0, 0].set_ylabel('adults')
    axs[1, 0].set_ylabel('adults')
    fig.tight_layout()
    out(fig, 'bin-widths.svg')


def unequal():
    e = np.array(D['unequal']['edges'])
    c = np.array(D['unequal']['counts'])
    n = c.sum()
    w = np.diff(e)
    fig, (a1, a2) = new(7.2, 3.4, ncols=2, sharex=True)
    a1.bar(e[:-1], c / n, width=w, align='edge', color=C.series[1], edgecolor=C.bg, linewidth=0.8)
    a1.set_title('height = share of adults (misleading)', fontsize=11)
    a1.set_ylabel('share in class')
    a2.bar(e[:-1], c / n / w * 10, width=w, align='edge', color=C.series[0], edgecolor=C.bg, linewidth=0.8)
    a2.set_title('height = share per 10 mm Hg (area = share)', fontsize=11)
    a2.set_ylabel('share per 10 mm Hg')
    for a in (a1, a2):
        a.set_xlabel('systolic (mm Hg)')
        a.set_xlim(70, 240)
        a.set_ylim(0, 0.235)
    fig.tight_layout()
    out(fig, 'unequal-classes.svg')


def polygons():
    e = np.array(D['freq']['edges'])
    mid = e[:-1] + 5
    fig, ax = new(7, 3.8)
    styles = [('-', 'o'), ('--', 's'), (':', '^')]
    for i, g in enumerate(GROUPS):
        rel = np.array(D['groups'][g]['rel'])
        xs = np.concatenate([[mid[0] - 10], mid, [mid[-1] + 10]])
        ys = np.concatenate([[0], rel, [0]])
        ax.plot(xs, ys, color=C.series[i], linestyle=styles[i][0], marker=styles[i][1], markersize=4)
        k = int(np.argmax(rel))
        ax.text(mid[k] + 6, rel[k] + 0.004, f'{g} (n = {D["groups"][g]["n"]:,})', color=C.text, fontsize=10)
    ax.set_xlabel('systolic (mm Hg), class midpoints')
    ax.set_ylabel('share of the age group')
    ax.set_xlim(60, 250)
    ax.set_ylim(0, 0.36)
    out(fig, 'frequency-polygons.svg')


def ecdf():
    x = np.array(D['ecdf_x'])
    y = np.array(D['ecdf_y'])
    q1, med, q3 = D['all_q']
    fig, ax = new(7, 3.8)
    ax.step(x, y, where='post', color=C.series[0], linewidth=1.8)
    for q, p, lab in ((q1, 0.25, 'Q1'), (med, 0.5, 'median'), (q3, 0.75, 'Q3')):
        ax.plot([60, q], [p, p], color=C.muted, linewidth=1, linestyle='--')
        ax.plot([q, q], [0, p], color=C.muted, linewidth=1, linestyle='--')
        ax.text(q + (-2 if lab == 'Q1' else 2), 0.03 + (0.07 if lab == 'median' else 0), f'{lab} {q:.1f}', color=C.text,
                fontsize=10, ha='right' if lab == 'Q1' else 'left')
    ax.set_xlim(60, 245)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('systolic (mm Hg)')
    ax.set_ylabel('share of adults at or below')
    out(fig, 'ecdf.svg')


def boxes():
    fig, ax = new(7, 3.9)
    for i, g in enumerate(GROUPS):
        s = D['groups'][g]
        y = i
        ax.add_patch(plt.Rectangle((s['q1'], y - 0.25), s['q3'] - s['q1'], 0.5, facecolor=C.surface2,
                                   edgecolor=C.series[i], linewidth=1.6))
        ax.plot([s['med'], s['med']], [y - 0.25, y + 0.25], color=C.series[i], linewidth=2.6)
        ax.plot([s['lo_w'], s['q1']], [y, y], color=C.series[i], linewidth=1.4)
        ax.plot([s['q3'], s['hi_w']], [y, y], color=C.series[i], linewidth=1.4)
        for wv in (s['lo_w'], s['hi_w']):
            ax.plot([wv, wv], [y - 0.12, y + 0.12], color=C.series[i], linewidth=1.4)
        o = np.array(s['outliers'])
        ax.plot(o, np.full(len(o), y), linestyle='none', marker='o', markersize=4, markerfacecolor='none',
                markeredgecolor=C.series[i], markeredgewidth=1)
        ax.plot([s['mean']], [y], marker='D', markersize=5, color=C.text, linestyle='none')
    ax.set_yticks(range(3), GROUPS)
    ax.set_ylim(-0.6, 2.6)
    ax.set_xlim(65, 245)
    ax.set_xlabel('systolic (mm Hg)')
    ax.set_ylabel('age')
    ax.grid(axis='y', visible=False)
    ax.text(150, -0.45, 'diamond = mean; circles = beyond the fences', color=C.muted, fontsize=10)
    out(fig, 'box-plots.svg')


def scatter():
    age = np.array(D['scatter']['age'], float)
    sbp = np.array(D['scatter']['sbp'])
    jit = np.random.default_rng(0).uniform(-0.35, 0.35, len(age))   # spread whole years for visibility
    fig, ax = new(7, 4.0)
    ax.scatter(age + jit, sbp, s=4, color=C.series[0], alpha=0.35, linewidths=0)
    ba = np.array(D['byage']['age'])
    bm = np.array(D['byage']['mean'])
    ax.plot(ba[ba < 80], bm[ba < 80], color=C.series[3], linewidth=2)
    ax.plot([80], [bm[ba == 80][0]], marker='o', color=C.series[3], markersize=7)
    ax.text(57, 205, 'line: mean pressure at each age', color=C.text, fontsize=10)
    ax.text(70, 75, 'ages 80 and over\nall recorded as 80', color=C.text, fontsize=10)
    ax.set_xlabel('age (years)')
    ax.set_ylabel('systolic (mm Hg)')
    ax.set_ylim(65, 245)
    out(fig, 'scatter-age.svg')


def truncated():
    pm, pw = D['htn']['men'], D['htn']['women']
    fig, (a1, a2) = new(7, 3.4, ncols=2)
    for ax, lo, title in ((a1, 0.50, 'axis starts at 0.50'), (a2, 0.0, 'axis starts at 0')):
        ax.bar([0, 1], [pm - lo, pw - lo], bottom=lo, color=[C.series[0], C.series[1]], width=0.6)
        ax.set_ylim(lo, 0.6 if lo else 0.65)
        ax.set_xticks([0, 1], ['men', 'women'])
        for i, v in enumerate((pm, pw)):
            ax.text(i, v + (0.002 if lo else 0.01), f'{v:.3f}', ha='center', color=C.text, fontsize=10)
        ax.set_title(title, fontsize=11)
        ax.grid(axis='x', visible=False)
    a1.set_ylabel('share with hypertension')
    fig.tight_layout()
    out(fig, 'truncated-axis.svg')


bars()
bins()
unequal()
polygons()
ecdf()
boxes()
scatter()
truncated()
