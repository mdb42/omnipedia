"""Figures for /library/overdispersion-and-quasi-likelihood.

Reads tools/experiments/statistics/data/overdispersion-and-quasi-likelihood.json
(run tools/experiments/statistics/overdispersion-and-quasi-likelihood.py first).
Run:  python tools/figures/overdispersion-and-quasi-likelihood.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

SLUG = 'overdispersion-and-quasi-likelihood'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def iowa():
    y = np.array(D['iowa_y'], float)
    mu = np.array(D['iowa_mu'])
    phi = D['iowa_phi']
    t = np.arange(len(y))
    fig, ax = new(7.2, 3.8)
    sd = 2 * np.sqrt(phi * mu)
    ax.fill_between(t, mu - sd, mu + sd, color=C.series[0], alpha=0.18, linewidth=0)
    ax.plot(t, y, color=C.muted, linewidth=1.0)
    ax.plot(t, mu, color=C.series[1], linewidth=2.0)
    ax.text(4, 735, 'weekly deaths (gray)', color=C.text, fontsize=10)
    ax.text(4, 715, 'band: fitted mean plus or minus two quasi-Poisson SDs', color=C.text, fontsize=10)
    ax.text(70, 455, 'fitted mean: trend and three harmonics', color=C.series[1], fontsize=10)
    years = D['iowa_year']
    starts = [i for i in range(len(years)) if i == 0 or years[i] != years[i - 1]]
    ax.set_xticks(starts)
    ax.set_xticklabels([str(years[i]) for i in starts])
    ax.set_xlim(0, len(y) - 1)
    ax.set_ylim(430, 770)
    ax.set_ylabel('deaths per week, Iowa')
    out(fig, 'iowa-seasonal-fit.svg')


def areas():
    A = D['areas']
    m = np.array([a['mean'] for a in A])
    ph = np.array([a['phi'] for a in A])
    k = D['k_common']
    fig, ax = new(7.2, 4.2)
    ax.plot(m, ph, 'o', color=C.series[0], markersize=6, zorder=3)
    grid = np.logspace(np.log10(60), np.log10(7000), 200)
    ax.plot(grid, 1 + grid / k, color=C.series[1], linewidth=1.8)
    ax.text(1150, 1.08, 'negative binomial:\n' + f'1 + mean / {k:,.0f}', color=C.series[1], fontsize=10)
    med = float(np.median(ph))
    ax.axhline(med, color=C.series[3], linestyle='--', linewidth=1.4)
    ax.text(62, med * 1.06, f'one dispersion for all: {med:.2f} (median)', color=C.series[3], fontsize=10)
    for a in A:
        if a['state'] in ('Iowa', 'California', 'Alaska', 'Texas', 'Florida', 'Puerto Rico'):
            ax.annotate(a['state'], (a['mean'], a['phi']), xytext=(6, -12), textcoords='offset points',
                        color=C.text, fontsize=10)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(60, 7000)
    ax.set_ylim(0.9, 9)
    ax.set_xticks([100, 300, 1000, 3000])
    ax.set_xticklabels(['100', '300', '1,000', '3,000'])
    ax.set_yticks([1, 1.5, 2, 3, 5, 8])
    ax.set_yticklabels(['1', '1.5', '2', '3', '5', '8'])
    ax.minorticks_off()
    ax.set_xlabel('mean deaths per week, 2014 to 2019 (logarithmic scale)')
    ax.set_ylabel('dispersion after seasonal model')
    out(fig, 'dispersion-against-size.svg')


iowa()
areas()
