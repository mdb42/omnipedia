"""Figure for the library article "Random Variables and Distribution Functions".

distribution-and-quantile.svg: left, the distribution function of the systolic pressures of the
5,247 NHANES adults (a step function) with the normal distribution function of the same mean and
standard deviation, and the median read off at the level 0.5; right, the shares of adults in each
tenth of the normal model's probability integral transform.

Reads tools/experiments/statistics/data/random-variables-and-distribution-functions.json, written by
the experiment script of the same name. Run with the system Python (matplotlib):
    python tools/figures/random-variables-and-distribution-functions.py
"""
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np

from wikifig import C, new, save

SLUG = 'random-variables-and-distribution-functions'
d = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json')
               .read_text(encoding='utf-8'))
vals, F = np.array(d['values']), np.array(d['F'])
mu, sigma, N = d['mu'], d['sigma'], d['N']
med = d['quartiles'][1]

fig, (ax, bx) = new(width=7.6, height=3.7, ncols=2, gridspec_kw={'width_ratios': [1.25, 1]})
x = np.linspace(70, 200, 400)
nd = NormalDist(mu, sigma)
ax.plot(x, [nd.cdf(v) for v in x], color=C.series[1], lw=1.6, ls='--')
ax.step(np.concatenate([[70], vals]), np.concatenate([[0], F]), where='post', color=C.series[0], lw=1.8)
ax.plot([70, med], [0.5, 0.5], color=C.muted, lw=1, ls=':')
ax.plot([med, med], [0, 0.5], color=C.muted, lw=1, ls=':')
ax.annotate(f'median {med:.2f}', (med, 0.02), xytext=(med + 4, 0.06), color=C.text, fontsize=10)
ax.annotate('population $F$\n(237 steps)', (112, 0.2546), xytext=(74, 0.62), color=C.series[0], fontsize=10,
            arrowprops={'arrowstyle': '-', 'color': C.series[0], 'lw': 0.8})
ax.annotate('normal model', (150, nd.cdf(150)), xytext=(152, 0.62), color=C.series[1], fontsize=10,
            arrowprops={'arrowstyle': '-', 'color': C.series[1], 'lw': 0.8})
ax.set_xlim(70, 200)
ax.set_ylim(0, 1.02)
ax.set_xlabel('systolic pressure $x$ (mm Hg)')
ax.set_ylabel('$F(x) = P(X \\leq x)$')

shares = np.array(d['pit_normal_tenths']) / N
bx.bar(np.arange(1, 11), shares, width=0.8, color=C.series[0])
bx.axhline(0.1, color=C.series[1], lw=1.4, ls='--')
bx.annotate('uniform: 0.1', (10.4, 0.1), xytext=(6.2, 0.137), color=C.series[1], fontsize=10)
for j, s in enumerate(shares, start=1):
    bx.annotate(f'{s:.3f}'[1:], (j, s), xytext=(0, 2), textcoords='offset points', ha='center', fontsize=8,
                color=C.text)
bx.set_xticks(range(1, 11))
bx.set_ylim(0, 0.165)
bx.set_xlabel('tenth of $\\Phi((X - \\mu)/\\sigma)$')
bx.set_ylabel('share of adults')
bx.grid(axis='x', visible=False)
fig.tight_layout()
save(fig, SLUG, 'distribution-and-quantile.svg')
