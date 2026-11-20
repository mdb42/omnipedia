"""Figure for the library article arma-models: Iowa's weekly all-cause deaths in 2018 and 2019 with the 2019
forecast made at the end of 2018 by the regression on a trend and three annual harmonics with ARMA(3, 1)
errors (tools/experiments/statistics/tstools.RegArma), its 80% and 95% intervals, and the seasonal naive
forecast.

Run with the system Python: python tools/figures/arma-models.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'experiments', 'statistics'))
from wikifig import plt, C, save  # noqa: E402
import tstools as ts  # noqa: E402

d = ts.iowa()
y = d['allc']
t = np.arange(313)
X = ts.harmonic_design(t)
ntr = 261
m = ts.RegArma(y[:ntr], X[:ntr], 3, 1).fit()
mean, sd, _ = m.forecast(X[ntr:])
tt = t[ntr:]
fig, ax = plt.subplots(figsize=(7.4, 4.2))
ax.fill_between(tt, mean - 1.959964 * sd, mean + 1.959964 * sd, color=C.series[1], alpha=0.18, linewidth=0)
ax.fill_between(tt, mean - 1.281552 * sd, mean + 1.281552 * sd, color=C.series[1], alpha=0.28, linewidth=0)
ax.plot(t[ntr - 52:], y[ntr - 52:], color=C.muted, linewidth=1.4)
ax.plot(tt, mean, color=C.series[1], linewidth=2.2)
ax.plot(tt, y[ntr - 52:ntr], color=C.series[0], linewidth=1.4, linestyle='--')
ax.axvline(ntr - 0.5, color=C.text, linewidth=0.8)
ax.text(ntr - 1.5, 446, '2018', ha='right', va='bottom', color=C.text)
ax.text(ntr + 0.5, 446, '2019', ha='left', va='bottom', color=C.text)
ax.text(ntr - 50, 738, 'orange: ARMA(3, 1) errors, forecast with 80% and 95% intervals', color=C.series[1], ha='left', va='top', fontsize=11)
ax.text(ntr - 50, 722, 'blue dashed: seasonal naive (2018 repeated)', color=C.series[0], ha='left', va='top', fontsize=11)
ax.text(ntr - 40, 446, 'gray: observed', color=C.muted, ha='left', va='bottom', fontsize=11)
ax.set_xticks([ntr - 52, ntr - 26, ntr, ntr + 26, 312])
ax.set_xticklabels(['Jan 2018', 'Jul 2018', 'Jan 2019', 'Jul 2019', 'Dec 2019'])
ax.set_ylabel('deaths per week')
ax.set_ylim(440, 750)
fig.tight_layout()
save(fig, 'arma-models', 'iowa-forecast.svg')
print('saved')
