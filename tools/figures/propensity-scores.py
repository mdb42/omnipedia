"""Figures for the library article propensity-scores.

System Python (matplotlib). Reads tools/experiments/statistics/data/propensity-scores-nhanes.npz and
propensity-scores-sim.npz, written by the article's experiment script.

    python tools/figures/propensity-scores.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, plt, save  # noqa: E402

SLUG = 'propensity-scores'
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'

# ---------------------------------------------------------------- 1. NHANES overlap and balance
z = np.load(DATA / 'propensity-scores-nhanes.npz')
e, W = z['e'], z['W']
names = [str(n) for n in z['names']]
before, after = z['smd_before'], z['smd_after']
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 4.4), gridspec_kw={'width_ratios': [1, 1.15]})
bins = np.linspace(0, 0.8, 33)
a1.hist(e[W == 0], bins=bins, color=C.series[0], alpha=0.75, density=True, label='never smokers')
a1.hist(e[W == 1], bins=bins, color=C.series[1], alpha=0.6, density=True, label='former smokers')
a1.set_xlabel('estimated propensity score')
a1.set_ylabel('density')
a1.legend(fontsize=10, loc='upper right')
a1.set_xlim(0, 0.8)
order = np.argsort(np.abs(before))
ys = np.arange(len(names))
a2.axvspan(-0.1, 0.1, color=C.surface2, zorder=0)
a2.axvline(0, color=C.muted, lw=0.8)
a2.plot(before[order], ys, 'o', color=C.series[1], ms=6, label='before weighting')
a2.plot(after[order], ys, 's', color=C.series[2], ms=5, label='after weighting')
a2.set_yticks(ys)
a2.set_yticklabels([names[i] for i in order], fontsize=9)
a2.set_xlabel('standardized difference')
a2.set_xlim(-0.45, 0.7)
a2.legend(fontsize=9, loc='lower right')
a2.grid(axis='y', visible=False)
fig.tight_layout()
save(fig, SLUG, 'nhanes-overlap.svg')

# ---------------------------------------------------------------- 2. simulation
s = np.load(DATA / 'propensity-scores-sim.npz')
scen = [str(x) for x in s['scenarios']]
est = [str(x) for x in s['estimators']]
vals = s['values']                      # scenario x estimator x seed
label = {'crude': 'Crude', 'regression': 'Regression', 'ipw_true': 'Weighting, true score (HT)',
         'ipw_ht_est': 'Weighting, estimated (HT)', 'ipw': 'Weighting, estimated (Hájek)',
         'aipw': 'Doubly robust', 'subclass': 'Quintile subclasses', 'match': 'Matching'}
fig, axes = plt.subplots(1, 4, figsize=(8.2, 4.2), sharey=True)
ys = np.arange(len(est))[::-1]
for j, (ax, sc) in enumerate(zip(axes, scen)):
    ax.axvline(1.0, color=C.text, lw=1.0)
    for k, y in zip(range(len(est)), ys):
        q1, m, q3 = np.percentile(vals[j, k], [25, 50, 75])
        col = C.series[1] if est[k] == 'aipw' else C.series[0]
        ax.plot([q1, q3], [y, y], color=col, lw=2)
        ax.plot([m], [y], 'o', color=col, ms=5)
    ax.set_title(sc, fontsize=11)
    ax.set_xlim(0.8, 2.25)
    ax.set_xticks([1.0, 1.5, 2.0])
    ax.grid(axis='y', visible=False)
axes[0].set_yticks(ys)
axes[0].set_yticklabels([label[k] for k in est], fontsize=9)
fig.supxlabel('estimate of the average effect (true value 1)', fontsize=11, color=C.text)
fig.tight_layout()
save(fig, SLUG, 'simulation.svg')
