"""Figure for the library article autocorrelation-and-stationarity: sample autocorrelations of Iowa's
weekly deaths, 2014-2019 (NCHS), lags 1 to 104.

Run with the system Python: python tools/figures/autocorrelation-and-stationarity.py
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'experiments', 'statistics'))
from wikifig import plt, C, save  # noqa: E402
import tstools as ts  # noqa: E402

d = ts.iowa()
t = np.arange(313)
X = ts.harmonic_design(t)
y = d['allc']
b, *_ = np.linalg.lstsq(X, y, rcond=None)
panels = [
    (ts.acf(y, 104), 'All causes, raw'),
    (ts.acf(y - X @ b, 104), 'All causes, trend and annual cycle removed'),
    (ts.acf(d['cancer'], 104), 'Cancer, raw'),
]
band = 1.959963984540054 / math.sqrt(313)
fig, axes = plt.subplots(3, 1, figsize=(7.2, 7.4), sharex=True)
for ax, (r, title) in zip(axes, panels):
    h = np.arange(1, 105)
    ax.vlines(h, 0, r[1:], color=C.series[0], linewidth=1.6)
    ax.axhline(0, color=C.muted, linewidth=0.8)
    ax.axhline(band, color=C.series[1], linewidth=1, linestyle='--')
    ax.axhline(-band, color=C.series[1], linewidth=1, linestyle='--')
    ax.set_ylim(-0.75, 0.8)
    ax.set_title(title, loc='left')
    ax.set_ylabel('autocorrelation')
    for L in (26, 52, 78, 104):
        ax.axvline(L, color=C.grid, linewidth=0.8, zorder=0)
axes[0].text(39, band + 0.04, r'$\pm 1.96/\sqrt{313}$', color=C.series[1], ha='center', va='bottom', fontsize=11)
axes[-1].set_xlabel('lag h (weeks)')
axes[-1].set_xticks([1, 13, 26, 39, 52, 65, 78, 91, 104])
fig.tight_layout()
save(fig, 'autocorrelation-and-stationarity', 'iowa-acf.svg')
print('saved')
