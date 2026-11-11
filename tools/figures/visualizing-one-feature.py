"""Figures for /library/visualizing-one-feature.

Reads tools/experiments/data-science/data/visualizing-one-feature.json
(run tools/experiments/data-science/visualizing-one-feature.py first).
Run:  python tools/figures/visualizing-one-feature.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'visualizing-one-feature'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def kde_bandwidth():
    H = D['height']
    g = np.array(H['grid'])
    fig, (a1, a2) = new(9.0, 3.6, ncols=2)
    e, c = np.array(H['edges']), np.array(H['counts'])
    dens = c / (c.sum() * np.diff(e))
    for ax in (a1, a2):
        ax.bar(e[:-1], dens, width=np.diff(e), align='edge', color=C.surface2, edgecolor=C.grid, lw=0.4)
    sty = [('quarter', C.muted, ':', 0.25), ('half', C.series[1], '--', 0.5), ('scott', C.series[0], '-', 1),
           ('double', C.series[2], '-.', 2)]
    for k, col, ls, m in sty:
        a1.plot(g, H['curves'][k], color=col, ls=ls, lw=1.6 if k != 'quarter' else 1.0,
                label=f'{m:g} × Scott (h = {H["scott"] * m:.2f} cm)')
    a1.legend(fontsize=9, loc='lower center')
    a1.set_xlim(150, 185)
    a1.set_ylim(0.015, 0.040)
    a1.set_xlabel('Height (cm)')
    a1.set_ylabel('Density')
    a1.set_title('Four bandwidths (zoomed to 150-185 cm)')
    men, wom = np.array(H['men']), np.array(H['women'])
    a2.fill_between(g, wom, color=C.series[4], alpha=0.35, lw=0)
    a2.fill_between(g, men, color=C.series[0], alpha=0.35, lw=0)
    a2.plot(g, men + wom, color=C.text, lw=1.8)
    a2.text(H['mean_w'] - 9, 0.012, 'women', color=C.series[4], ha='center')
    a2.text(H['mean_m'] + 9, 0.012, 'men', color=C.series[0], ha='center')
    a2.text(187, 0.028, 'sum', color=C.text)
    a2.set_xlim(135, 200)
    a2.set_xlabel('Height (cm)')
    a2.set_title('Each sex, weighted by its share')
    save(fig, SLUG, 'kde-bandwidth.svg')


def crp_log():
    R = D['crp']
    fig, (a1, a2) = new(9.0, 3.5, ncols=2)
    e, c = np.array(R['lin_edges']), np.array(R['lin_counts'])
    a1.bar(e[:-1], c / (c.sum() * np.diff(e)), width=np.diff(e), align='edge', color=C.series[0], alpha=0.8)
    a1.plot(R['kgrid'], R['kde'], color=C.series[1], lw=1.6, ls='--')
    a1.axvline(0, color=C.muted, lw=0.8)
    a1.annotate(f'KDE puts {100 * R["mass_neg"]:.1f}% of its\narea below zero', xy=(-2, 0.06), xytext=(14, 0.09),
                color=C.series[1], fontsize=10, arrowprops=dict(arrowstyle='->', color=C.series[1]))
    a1.set_xlim(-15, 60)
    a1.set_xlabel('CRP (mg/L), linear axis')
    a1.set_ylabel('Density')
    a1.set_title('Linear scale (axis cut at 60)')
    e, c = np.array(R['log_edges']), np.array(R['log_counts'])
    a2.bar(e[:-1], c, width=np.diff(e), align='edge', color=C.series[0], alpha=0.8)
    a2.set_xscale('log')
    a2.set_xticks([0.1, 0.3, 1, 3, 10, 30, 100])
    a2.set_xticklabels(['0.1', '0.3', '1', '3', '10', '30', '100'])
    a2.axvline(R['median'], color=C.text, lw=1, ls=':')
    a2.text(R['median'] * 1.1, max(c) * 0.95, f'median {R["median"]:.2f}', fontsize=10)
    a2.set_xlabel('CRP (mg/L), log axis')
    a2.set_ylabel('Adults per bin')
    a2.set_title('Logarithmic scale, equal-ratio bins')
    save(fig, SLUG, 'crp-log.svg')


def faithful_views():
    F = D['faithful']
    e = np.array(F['e'])
    fig, axs = new(9.0, 5.2, nrows=2, ncols=2, sharex=True)
    a1, a2, a3, a4 = axs.ravel()
    a1.hist(e, bins=np.arange(1.5, 5.31, 0.2), color=C.series[0], alpha=0.85)
    a1.set_title('Histogram (0.2-minute bins)')
    a1.set_ylabel('Eruptions')
    mn, q1, med, q3, mx = F['q']
    a2.add_patch(plt.Rectangle((q1, -0.25), q3 - q1, 0.5, fill=False, ec=C.series[0], lw=1.6))
    a2.plot([med, med], [-0.25, 0.25], color=C.series[0], lw=3)
    a2.plot([mn, q1], [0, 0], color=C.series[0], lw=1.4)
    a2.plot([q3, mx], [0, 0], color=C.series[0], lw=1.4)
    a2.set_ylim(-0.8, 0.8)
    a2.set_yticks([])
    a2.set_title('Box plot')
    a2.annotate('median 4.00', xy=(med, 0.25), xytext=(med - 1.2, 0.6), fontsize=10,
                arrowprops=dict(arrowstyle='->', color=C.muted))
    g, k = np.array(F['grid']), np.array(F['kde'])
    k = k / k.max() * 0.45
    a3.fill_between(g, -k, k, color=C.series[2], alpha=0.5, lw=0)
    inside = (g >= mn) & (g <= mx)
    a3.plot(g[~inside & (g < mn)], k[~inside & (g < mn)], color=C.series[1], lw=1.2, ls='--')
    a3.plot(g[~inside & (g > mx)], k[~inside & (g > mx)], color=C.series[1], lw=1.2, ls='--')
    a3.plot([q1, q3], [0, 0], color=C.text, lw=4)
    a3.plot(med, 0, 'o', color=C.bg, mec=C.text, ms=6)
    a3.axvline(mn, color=C.muted, lw=0.7, ls=':')
    a3.axvline(mx, color=C.muted, lw=0.7, ls=':')
    a3.set_ylim(-0.6, 0.6)
    a3.set_yticks([])
    a3.set_title('Violin (KDE drawn past the data, dashed)')
    a3.set_xlabel('Eruption time (minutes)')
    a4.scatter(e, F['jitter'], s=10, color=C.series[0], alpha=0.7, linewidths=0)
    a4.set_ylim(-0.6, 0.6)
    a4.set_yticks([])
    a4.set_title('Strip plot (jittered), all 272 eruptions')
    a4.set_xlabel('Eruption time (minutes)')
    for ax in axs.ravel():
        ax.set_xlim(0.4, 6.3)
    save(fig, SLUG, 'faithful-views.svg')


def drugs():
    R = D['drugs']
    top = R['top']
    fig, (a1, a2) = new(9.4, 5.0, ncols=2, gridspec_kw=dict(width_ratios=[1.25, 1]))
    names = [t[0].title() for t in top][::-1]
    vals = [t[1] for t in top][::-1]
    a1.barh(range(len(vals)), vals, color=C.series[0], height=0.7)
    a1.set_yticks(range(len(vals)))
    a1.set_yticklabels(names, fontsize=9)
    a1.set_xlabel('Reports')
    a1.grid(axis='y', visible=False)
    a1.set_title(f'The 20 most reported of {R["n_names"]} names')
    cum = 100 * np.array(R['cum'])
    r = np.arange(1, len(cum) + 1)
    a2.semilogx(r, cum, color=C.series[1], lw=1.8)
    for k in (10, R['half'], 100):
        a2.plot(k, cum[k - 1], 'o', color=C.series[1], ms=5)
        a2.annotate(f'top {k}: {cum[k - 1]:.0f}%', xy=(k, cum[k - 1]), xytext=(k * 1.4, cum[k - 1] - 9),
                    fontsize=10)
    a2.set_ylim(0, 100)
    a2.set_xticks([1, 10, 100, 600])
    a2.set_xticklabels(['1', '10', '100', '600'])
    a2.set_xlabel('Number of names, most reported first')
    a2.set_ylabel('Share of all reports (%)')
    a2.set_title('Cumulative share')
    save(fig, SLUG, 'drugs.svg')


kde_bandwidth()
crp_log()
faithful_views()
drugs()
