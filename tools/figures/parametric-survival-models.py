"""Figures for the library article parametric-survival-models: Kaplan-Meier against the fitted exponential and
Weibull curves for the NHANES cohort; the U.S. life table of 2019 with its Gompertz fit and the NHANES
Gompertz baseline; Nelson-Aalen curves of Cox-Snell residuals. Reads
tools/experiments/statistics/data/parametric-survival-models.json, written by
tools/experiments/statistics/parametric-survival-models.py.

Run with the system Python: python tools/figures/parametric-survival-models.py
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wikifig import plt, C, save  # noqa: E402

SLUG = 'parametric-survival-models'
with open(os.path.join(HERE, '..', 'experiments', 'statistics', 'data', f'{SLUG}.json')) as fh:
    D = json.load(fh)

# 1. Kaplan-Meier, exponential, Weibull (time in years)
fig, ax = plt.subplots(figsize=(7.0, 4.2))
km = np.array(D['km'])
tx = np.concatenate([[0], km[:, 0]]) / 12
sx = np.concatenate([[1], km[:, 1]])
ax.step(tx, sx, where='post', color=C.text, linewidth=3.2, alpha=0.6)
tt = np.linspace(0, 21, 300)
lam = D['exp']['lam'] * 12
ax.plot(tt, np.exp(-lam * tt), color=C.series[1], linewidth=2.0, linestyle='--')
k, lw = D['weib']['k'], D['weib']['lam'] * 12
ax.plot(tt, np.exp(-(lw * tt) ** k), color=C.series[0], linewidth=1.3)
ax.text(1.0, 0.80, 'thick gray steps: Kaplan-Meier', color=C.text, fontsize=11)
ax.text(1.0, 0.77, 'dashed orange: exponential', color=C.series[1], fontsize=11, va='top')
ax.text(1.0, 0.73, 'thin blue: Weibull', color=C.series[0], fontsize=11, va='top')
ax.set_xlabel('years since the examination')
ax.set_ylabel('proportion surviving')
ax.set_xlim(0, 21)
ax.set_ylim(0.6, 1.0)
fig.tight_layout()
save(fig, SLUG, 'km-exp-weibull.svg')

# 2. Life table and Gompertz
fig, ax = plt.subplots(figsize=(7.0, 4.2))
lt = D['lifetable']
ages = np.array(lt['ages'])
ax.scatter(ages, np.array(lt['mx']) * 1000, s=14, color=C.text, zorder=3)
ax.plot(ages, np.array(lt['fit']) * 1000, color=C.series[1], linewidth=2.0)
g = D['nhanes_gompertz']
ax.plot(ages, g['a'] * np.exp(g['b'] * ages) * 1000, color=C.series[0], linewidth=2.0, linestyle='--')
ax.set_yscale('log')
ax.text(62, 1.3, 'points: U.S. life table 2019', color=C.text, fontsize=11)
ax.text(62, 0.8, 'orange: Gompertz fit to the table', color=C.series[1], fontsize=11)
ax.text(62, 0.5, 'dashed blue: NHANES Gompertz baseline', color=C.series[0], fontsize=11)
ax.set_xlabel('age (years)')
ax.set_ylabel('deaths per 1,000 per year (log scale)')
fig.tight_layout()
save(fig, SLUG, 'gompertz-life-table.svg')

# 3. Cox-Snell residuals
fig, ax = plt.subplots(figsize=(7.0, 4.2))
lab = {'cs_weibull_study': 'Weibull, time since examination', 'cs_gompertz_age': 'Gompertz, age',
       'cs_exponential_age': 'exponential, age'}
sty = {'cs_weibull_study': '-', 'cs_gompertz_age': '--', 'cs_exponential_age': '-.'}
for i, key in enumerate(('cs_weibull_study', 'cs_gompertz_age', 'cs_exponential_age')):
    a = np.array(D[key])
    a = a[a[:, 0] <= 2.0]
    ax.step(a[:, 0], a[:, 1], where='post', color=C.series[i], linewidth=1.8, linestyle=sty[key])
    ax.text(2.15, 0.75 - 0.25 * i, lab[key], color=C.series[i], fontsize=11, va='center')
ax.plot([0, 2], [0, 2], color=C.muted, linewidth=1.0)
ax.text(1.75, 1.45, 'slope 1', color=C.muted, fontsize=11)
ax.set_xlim(0, 3.4)
ax.set_xlabel('Cox-Snell residual')
ax.set_ylabel('Nelson-Aalen cumulative hazard')
fig.tight_layout()
save(fig, SLUG, 'cox-snell.svg')
print('saved')
