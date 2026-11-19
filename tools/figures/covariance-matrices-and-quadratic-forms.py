"""Figure for the library article covariance-matrices-and-quadratic-forms.

mahalanobis-qq.svg: sorted squared Mahalanobis distances of the 5,161 NHANES adults (four measures,
raw and with logarithms of systolic pressure and weight) against chi-squared(4) quantiles, with the
2.5% to 97.5% band of 30 normal samples of the same size at every fifth rank.

Reads tools/experiments/statistics/data/covariance-matrices-and-quadratic-forms.json, written by the
experiment script. Run with the system Python: python tools/figures/covariance-matrices-and-quadratic-forms.py
"""
import json
from pathlib import Path

import numpy as np
from scipy import stats

from wikifig import C, new, save

EXP = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'
d = json.loads((EXP / 'data' / 'covariance-matrices-and-quadratic-forms.json').read_text(encoding='utf-8'))
n, p = d['n'], d['p']
q = stats.chi2.ppf((np.arange(1, n + 1) - 0.5) / n, p)
qs = q[::5]

fig, ax = new(7.0, 4.2)
ax.fill_between(qs, d['sim_lo'], d['sim_hi'], color=C.muted, alpha=0.35, linewidth=0)
ax.plot([0, 26], [0, 26], color=C.muted, lw=1, ls='--')
ax.plot(q, d['d2'], color=C.series[1], lw=2)
ax.plot(q, d['logd2'], color=C.series[0], lw=2)
ax.text(19.6, 47, 'raw measurements', color=C.series[1], fontsize=11, ha='right')
ax.text(21.6, 33, 'logs of systolic\nand weight', color=C.series[0], fontsize=11)
ax.text(17.5, 13.0, 'middle 95% of\nnormal samples', color=C.text, fontsize=10)
ax.axvline(d['cuts']['999'], color=C.grid, lw=1)
ax.text(d['cuts']['999'] + 0.3, 2, '0.999 quantile', color=C.muted, fontsize=10)
ax.set_xlabel('quantile of chi-squared, 4 degrees of freedom')
ax.set_ylabel('sorted squared distance')
ax.set_xlim(0, 26)
ax.set_ylim(0, 52)
save(fig, 'covariance-matrices-and-quadratic-forms', 'mahalanobis-qq.svg')
