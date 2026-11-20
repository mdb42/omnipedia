"""Figures for the library article `kaplan-meier-estimator` (statistics / Survival Analysis).

System Python (NumPy, pandas, matplotlib). Run from the repository root:

    python tools/figures/kaplan-meier-estimator.py

km-curves.svg: left, the 6-MP trial (Freireich et al. 1963), Kaplan-Meier curves of both arms with the
pointwise 95% log-log band of the 6-MP arm (the placebo arm, uncensored, with its band too); right, the
unit's NHANES 1999-2000 cohort (survcovars.nhanes_1999_cohort()) by diagnosed diabetes, with bands.
Censored times of the 6-MP arm are marked with ticks.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'statistics'))
from wikifig import C, new, save  # noqa: E402
from survtools import km, km_ci, risk_table  # noqa: E402
import survcovars as sc  # noqa: E402

MP = [(6, 1), (6, 1), (6, 1), (6, 0), (7, 1), (9, 0), (10, 1), (10, 0), (11, 0), (13, 1), (16, 1), (17, 0),
      (19, 0), (20, 0), (22, 1), (23, 1), (25, 0), (32, 0), (32, 0), (34, 0), (35, 0)]
PLACEBO = [1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23]


def steps(y, e, tmax):
    tab = risk_table(y, e)
    S, gw = km(tab)
    lo, hi = km_ci(S, gw, 'loglog')
    t = np.concatenate([[0.0], tab['t'], [tmax]])
    s = np.concatenate([[1.0], S, [S[-1]]])
    lo = np.concatenate([[1.0], np.where(np.isnan(lo), S, lo), [lo[-1] if not np.isnan(lo[-1]) else S[-1]]])
    hi = np.concatenate([[1.0], np.where(np.isnan(hi), S, hi), [hi[-1] if not np.isnan(hi[-1]) else S[-1]]])
    return t, s, lo, hi, tab, S


fig, axes = new(width=7.4, height=3.6, ncols=2)
ax = axes[0]
y = np.array([t for t, _ in MP], float)
e = np.array([d for _, d in MP])
t, s, lo, hi, tab, S = steps(y, e, 35)
ax.fill_between(t, lo, hi, step='post', color=C.series[0], alpha=0.25, linewidth=0)
ax.step(t, s, where='post', color=C.series[0])
cens = y[e == 0]
idx = np.searchsorted(tab['t'], cens, side='right') - 1
ax.plot(cens, np.where(idx >= 0, S[np.maximum(idx, 0)], 1.0), '|', color=C.series[0], markersize=8, mew=1.5)
ax.text(26, 0.50, '6-MP', color=C.series[0])
yp = np.array(PLACEBO, float)
t, s, lo, hi, _, _ = steps(yp, np.ones(21, int), 23)
ax.fill_between(t, lo, hi, step='post', color=C.series[1], alpha=0.2, linewidth=0)
ax.step(t, s, where='post', color=C.series[1], linestyle='--')
ax.text(24, 0.05, 'placebo', color=C.series[1])
ax.set_xlabel('weeks in remission')
ax.set_ylabel('estimated probability still in remission')
ax.set_ylim(0, 1.02)
ax.set_title('6-MP trial, 21 + 21 children')

ax = axes[1]
c = sc.nhanes_1999_cohort()
for g, name, col, ls, xtext, ytext in ((0, 'no diabetes (3,698)', C.series[2], '-', 105, 0.93),
                                       (1, 'diagnosed diabetes\n(416)', C.series[3], '--', 10, 0.18)):
    m = (c.diabetes == g).to_numpy()
    t, s, lo, hi, _, _ = steps(c.months.to_numpy()[m].astype(float), c.death.to_numpy()[m], 249)
    ax.fill_between(t, lo, hi, step='post', color=col, alpha=0.25, linewidth=0)
    ax.step(t, s, where='post', color=col, linestyle=ls)
    ax.text(xtext, ytext, name, color=col)
ax.set_xlabel('months since examination')
ax.set_ylim(0, 1.02)
ax.set_xticks([0, 60, 120, 180, 240])
ax.set_title('NHANES 1999 to 2000, ages 20 to 84')
fig.tight_layout()
save(fig, 'kaplan-meier-estimator', 'km-curves.svg')
