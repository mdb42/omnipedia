"""Figure for the library article bayesian-information-criterion.

Reads tools/experiments/statistics/data/bayesian-information-criterion.json (written by the experiment script):
the exact probability, by the noncentral F distribution, that AIC and BIC choose the straight line over the
quadratic when the population quadratic of the 5,176 NHANES adults is the truth. System Python (matplotlib).
"""
import json
from pathlib import Path

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
d = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'bayesian-information-criterion.json')
               .read_text(encoding='utf-8'))

fig, ax = new(7.0, 3.8)
ax.plot(d['n'], d['bic'], color=C.series[0], lw=2)
ax.plot(d['n'], d['aic'], color=C.series[1], lw=2, ls='--')
ax.set_xscale('log')
ax.set_ylim(0, 1.02)
ax.set_xlabel('number of adults n (log scale)')
ax.set_ylabel('P(criterion chooses the line)')
ax.axvline(d['N'], color=C.muted, lw=1, ls=':')
ax.text(d['N'] * 1.08, 0.95, 'survey size\n5,176', color=C.muted, fontsize=10, va='top')
i = len(d['n']) // 3
ax.text(d['n'][i], d['bic'][i] + 0.03, 'BIC', color=C.series[0], fontsize=11)
j = len(d['n']) // 6
ax.text(d['n'][j], d['aic'][j] - 0.12, 'AIC', color=C.series[1], fontsize=11)
save(fig, 'bayesian-information-criterion', 'underfitting.svg')
