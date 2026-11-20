"""Figures for the library article cox-proportional-hazards-model: log-minus-log Kaplan-Meier curves by
smoking group, scaled Schoenfeld residuals for current smoking, and the marginal hazard ratio when an
independent covariate is omitted. Reads tools/experiments/statistics/data/cox-proportional-hazards-model.json,
written by tools/experiments/statistics/cox-proportional-hazards-model.py.

Run with the system Python: python tools/figures/cox-proportional-hazards-model.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wikifig import plt, C, save  # noqa: E402

SLUG = 'cox-proportional-hazards-model'
with open(os.path.join(HERE, '..', 'experiments', 'statistics', 'data', f'{SLUG}.json')) as fh:
    D = json.load(fh)

# 1. log-minus-log curves
fig, ax = plt.subplots(figsize=(7.0, 4.2))
labels = {'never': 'never smoked', 'former': 'former smokers', 'current': 'current smokers'}
styles = {'never': '-', 'former': '--', 'current': '-.'}
for k, g in enumerate(('never', 'former', 'current')):
    a = np.array(D['loglog'][g])
    x, s = np.log(a[:, 0]), np.log(-np.log(a[:, 1]))
    ax.step(x, s, where='post', color=C.series[k], linewidth=1.8, linestyle=styles[g])
    ax.text(x[-1] + 0.05, s[-1] + {'never': -0.1, 'former': 0.2, 'current': -0.2}[g], labels[g], color=C.series[k], va='center', ha='left', fontsize=11)
ticks = [3, 6, 12, 24, 60, 120, 240]
ax.set_xticks(np.log(ticks))
ax.set_xticklabels([str(t) for t in ticks])
ax.set_xlim(np.log(2.5), np.log(249) + 1.3)
ax.set_xlabel('months since the examination (log scale)')
ax.set_ylabel('ln(-ln S(t))')
fig.tight_layout()
save(fig, SLUG, 'log-minus-log.svg')

# 2. scaled Schoenfeld residuals, current smoking
fig, ax = plt.subplots(figsize=(7.0, 4.2))
t = np.array(D['schoenfeld']['t'])
r = np.array(D['schoenfeld']['current'])
b = D['schoenfeld']['beta_current']
ax.scatter(t, r, s=5, color=C.muted, alpha=0.5, linewidths=0, rasterized=False)
edges = np.arange(0, 270, 30)
mids, means = [], []
for lo, hi in zip(edges[:-1], edges[1:]):
    m = (t > lo) & (t <= hi)
    if m.sum() >= 10:
        mids.append((lo + hi) / 2)
        means.append(r[m].mean())
ax.plot(mids, means, color=C.series[1], marker='o', linewidth=2.0)
ax.axhline(b, color=C.series[0], linewidth=1.4)
ax.text(5, b - 0.5, f'fitted coefficient {b:.3f}', color=C.series[0], fontsize=11, va='top')
ax.text(120, 7.6, 'orange: mean in bins of 30 months', color=C.series[1], fontsize=11)
ax.set_ylim(-5, 8.5)
ax.set_xlabel('months since the examination (event time)')
ax.set_ylabel('scaled Schoenfeld residual')
fig.tight_layout()
save(fig, SLUG, 'schoenfeld.svg')

# 3. marginal hazard ratio
fig, ax = plt.subplots(figsize=(7.0, 3.8))
a = np.array(D['marginal_hr'])
ax.plot(a[:, 0], a[:, 1], color=C.series[1], linewidth=2.2)
ax.axhline(2.0, color=C.series[0], linewidth=1.4, linestyle='--')
ax.text(2.6, 1.98, 'conditional hazard ratio 2', color=C.series[0], fontsize=11, va='top')
i = int(np.argmin(a[:, 1]))
ax.annotate(f'minimum {a[i, 1]:.3f}', xy=(a[i, 0], a[i, 1]), xytext=(a[i, 0] + 0.5, a[i, 1] + 0.08),
            color=C.text, fontsize=11, arrowprops=dict(arrowstyle='-', color=C.muted))
ax.text(1.3, 1.62, 'marginal hazard ratio\n(covariate omitted)', color=C.series[1], fontsize=11)
ax.set_xlabel('time t (baseline hazard 1)')
ax.set_ylabel('hazard ratio')
ax.set_ylim(1.4, 2.1)
fig.tight_layout()
save(fig, SLUG, 'noncollapsible-hr.svg')
print('saved')
