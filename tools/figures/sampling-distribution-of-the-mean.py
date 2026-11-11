"""Figures for /wiki/sampling-distribution-of-the-mean.

Reads tools/experiments/applied-statistics/data/sampling-distribution-of-the-mean.json
(run tools/experiments/applied-statistics/sampling-distribution-of-the-mean.py first).
Run:  python tools/figures/sampling-distribution-of-the-mean.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'sampling-distribution-of-the-mean'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def three():
    fig, (a1, a2, a3) = new(7, 6.2, nrows=3, sharex=True)
    mu = D['mu']
    e = np.array(D['pop_edges']); cnt = np.array(D['pop_counts'])
    a1.bar(e[:-1], cnt, width=np.diff(e), align='edge', color=C.series[0], edgecolor=C.bg, linewidth=0.6)
    a1.set_ylabel('adults')
    a1.text(160, cnt.max() * 0.55, 'population: 5,247 adults\nmean 126.4, SD 20.1', color=C.text, fontsize=11)
    one = np.array(D['one'])
    a2.hist(one, bins=e, color=C.series[2], edgecolor=C.bg, linewidth=0.6)
    a2.axvline(one.mean(), color=C.series[3], linewidth=1.5, linestyle='--')
    a2.text(160, 3.2, f'one sample of 25\nits mean {one.mean():.1f} (dashed)', color=C.text, fontsize=11)
    a2.set_ylabel('adults')
    e2 = np.array(D['means_edges']); c2 = np.array(D['means_counts'])
    a3.bar(e2[:-1], c2, width=np.diff(e2), align='edge', color=C.series[1], edgecolor=C.bg, linewidth=0.6)
    a3.text(160, c2.max() * 0.55, 'means of 10,000 samples of 25\nmean 126.3, SD 4.0', color=C.text, fontsize=11)
    a3.set_ylabel('samples')
    a3.set_xlabel('systolic blood pressure (mm Hg)')
    for a in (a1, a2, a3):
        a.axvline(mu, color=C.muted, linewidth=1.2)
    a3.set_xlim(70, 242)
    out(fig, 'three-distributions.svg')


def sizes():
    fig, ax = new(7, 3.8)
    e = np.array(D['n_edges'])
    mid = (e[:-1] + e[1:]) / 2
    for i, n in enumerate(('4', '16', '64')):
        c = np.array(D['n_hist'][n])
        ax.step(mid, c, where='mid', color=C.series[i], linewidth=1.8)
        sd_ = D['sigma'] / np.sqrt(int(n))
        x, y = [(98, 470), (136, 760), (131, 1420)][i]
        ax.text(x, y, f'n = {n}\nSE {sd_:.1f}', color=C.series[i], fontsize=11)
    ax.axvline(D['mu'], color=C.muted, linewidth=1.2)
    ax.set_xlim(95, 160)
    ax.set_xlabel('sample mean (mm Hg)')
    ax.set_ylabel('samples (of 10,000)')
    out(fig, 'sample-size.svg')


def fpc():
    fig, ax = new(7, 3.8)
    N, s = D['N'], D['sigma']
    n = np.arange(25, N + 1)
    ax.plot(n / N, s / np.sqrt(n), color=C.series[0], linewidth=1.8)
    ax.plot(n / N, s / np.sqrt(n) * np.sqrt((N - n) / (N - 1)), color=C.series[1], linewidth=1.8)
    rows = np.array(D['fpc_rows'])
    ax.plot(rows[:, 0] / N, rows[:, 1], 'o', color=C.text, markersize=5)
    ax.text(0.55, 0.40, r'$\sigma/\sqrt{n}$ (with replacement)', color=C.series[0], fontsize=11)
    ax.text(0.30, 0.13, r'$\frac{\sigma}{\sqrt{n}}\sqrt{\frac{N-n}{N-1}}$ (without)', color=C.series[1], fontsize=11)
    ax.text(0.22, 0.72, 'dots: SD of 2,000 simulated means\nwithout replacement', color=C.text, fontsize=11)
    ax.set_ylim(0, 1.0)
    ax.set_xlabel('sampling fraction n / N')
    ax.set_ylabel('standard error (mm Hg)')
    out(fig, 'finite-population.svg')


three()
sizes()
fpc()
