"""Figure for the library article multivariate-normal-distribution.

pressures-ellipses.svg: left, systolic against diastolic pressure for the 5,232 NHANES adults with the
50%, 90% and 99% ellipses of the fitted normal distribution and the line of conditional means; right,
the standard deviation of diastolic pressure in ten-mm Hg bands of systolic pressure, for the data and
for 30 samples from the fitted normal (median and interquartile range).

Reads tools/experiments/statistics/data/multivariate-normal-distribution.json (written by the
experiment script) and the adults through mvdata.py. Run with the system Python:
    python tools/figures/multivariate-normal-distribution.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from wikifig import C, new, save

EXP = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'
sys.path.insert(0, str(EXP))
import mvdata as mv  # noqa: E402

d = json.loads((EXP / 'data' / 'multivariate-normal-distribution.json').read_text(encoding='utf-8'))
mu, Sig = np.array(d['mu']), np.array(d['Sigma'])
X = mv.bp_pairs()[['sbp', 'dbp']].to_numpy(dtype=float)

fig, (ax, bx) = new(8.6, 3.9, ncols=2, gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.32))
ax.scatter(X[:, 0], X[:, 1], s=3, color=C.series[0], alpha=0.35, linewidths=0)
ev, Q = np.linalg.eigh(Sig)
th = np.linspace(0, 2 * math.pi, 400)
circle = np.vstack([np.cos(th), np.sin(th)])
for q, ls in ((0.5, '-'), (0.9, '--'), (0.99, ':')):
    c = -2 * math.log(1 - q)
    E = mu[:, None] + Q @ np.diag(np.sqrt(c * ev)) @ circle
    ax.plot(E[0], E[1], color=C.series[1], lw=1.8, ls=ls)
    k = int(np.argmax(E[1]))
    ax.text(E[0, k] + 2, E[1, k] + 1, f'{int(q * 100)}%', color=C.series[1], fontsize=10)
xs = np.array([70, 230])
ax.plot(xs, d['intercept'] + d['slope'] * xs, color=C.text, lw=1.6)
ax.text(196, d['intercept'] + d['slope'] * 196 - 13, 'conditional\nmean line', color=C.text, fontsize=10)
ax.set_xlim(70, 230)
ax.set_ylim(30, 125)
ax.set_xlabel('systolic pressure (mm Hg)')
ax.set_ylabel('diastolic pressure (mm Hg)')
ax.set_title('adults and normal ellipses', fontsize=11, color=C.text)

bands = d['bands']
x = np.array([b['lo'] + 5 for b in bands])
bx.plot(x, [b['sd'] for b in bands], color=C.series[0], lw=2, marker='o', ms=6)
bx.text(x[-1] - 4, bands[-1]['sd'] + 0.8, 'adults', color=C.series[0], fontsize=10, ha='right')
med = np.array([b['sim_med'] for b in bands])
bx.errorbar(x, med, yerr=[med - [b['sim_q1'] for b in bands], [b['sim_q3'] for b in bands] - med],
            color=C.series[1], lw=2, marker='s', ms=5, capsize=3, ls='--')
bx.text(x[0], med[0] + 0.8, 'normal samples\n(median, IQR)', color=C.series[1], fontsize=10)
bx.set_xlabel('systolic band (mm Hg)')
bx.set_ylabel('SD of diastolic (mm Hg)')
bx.set_ylim(5, 18)
bx.set_title('spread around the line', fontsize=11, color=C.text)
save(fig, 'multivariate-normal-distribution', 'pressures-ellipses.svg')
