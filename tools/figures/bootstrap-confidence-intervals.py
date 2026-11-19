"""Figure for /library/bootstrap-confidence-intervals.

excess-misses.svg: for each of the five intervals, the share of samples in which the whole interval lay below the CRP
mean (median over 30 runs of 2,000 samples), minus the nominal 0.025, against the sample size n = 10 to 400, on
log-log axes, with reference lines of slope -1/2 and -1 starting at 0.6 times the n = 100 values of the t and studentized intervals.

Run with the system python:  python tools/figures/bootstrap-confidence-intervals.py
Reads tools/experiments/statistics/data/bootstrap-confidence-intervals.json, written by
tools/experiments/statistics/bootstrap-confidence-intervals.py (run that first).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'bootstrap-confidence-intervals'
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))
cov = d['coverage']
sizes = sorted(int(k) for k in cov)
R = 2000
METHODS = [('t', '$t$', 0), ('percentile', 'percentile', 1), ('basic', 'basic', 2),
           ('studentized', 'studentized', 4), ('BCa', 'BCa', 3)]
MARK = {'t': 'o', 'percentile': 's', 'basic': 'v', 'studentized': 'D', 'BCa': '^'}

fig, ax = new(7, 4.4)
excess = {}
for key, label, ci in METHODS:
    ex = [float(np.median([r[key]['high'] for r in cov[str(n)]])) / R - 0.025 for n in sizes]
    excess[key] = ex
    ax.plot(sizes, ex, color=C.series[ci], marker=MARK[key], ms=5, lw=1.6)
    ax.annotate(label, (sizes[-1], ex[-1]), xytext=(6, 0), textcoords='offset points', va='center',
                color=C.series[ci], fontsize=11)
i100 = sizes.index(100)
xs = np.array([100, 400])
for key, slope, txt in (('t', -0.5, 'slope −1/2'), ('studentized', -1.0, 'slope −1')):
    y0 = 0.6 * excess[key][i100]          # drawn below its series so that both lines stay visible
    ax.plot(xs, y0 * (xs / 100.0) ** slope, color=C.muted, lw=1, ls='--')
    ax.annotate(txt, (200, y0 * 2.0 ** slope), xytext=(-4, -12), textcoords='offset points', color=C.muted,
                fontsize=11, ha='right')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xticks(sizes)
ax.set_xticklabels([str(n) for n in sizes])
ax.minorticks_off()
yt = [0.01, 0.02, 0.05, 0.1, 0.2, 0.3]
ax.set_yticks(yt)
ax.set_yticklabels([f'{v:g}' for v in yt])
ax.set_ylim(0.009, 0.35)
ax.set_xlim(8, 560)
ax.set_xlabel('sample size n')
ax.set_ylabel('upper misses minus 0.025\n(share with the mean above the interval)')
save(fig, SLUG, 'excess-misses.svg')
print({k: [round(v, 4) for v in vals] for k, vals in excess.items()})
