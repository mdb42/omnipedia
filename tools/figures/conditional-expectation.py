"""Figure for the library article "Conditional Expectation and the Laws of Total Expectation and Variance".

pressure-given-age.svg: the conditional mean of systolic pressure at each age among the 5,247 NHANES
adults (one dot per age, area proportional to the number of adults), the best straight line, and
the overall mean.

Reads tools/experiments/statistics/data/conditional-expectation.json, written by the experiment
script of the same name. Run with the system Python (matplotlib):
    python tools/figures/conditional-expectation.py
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

SLUG = 'conditional-expectation'
d = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json')
               .read_text(encoding='utf-8'))
ages, cnt, m = np.array(d['ages']), np.array(d['count']), np.array(d['m'])

fig, ax = new(width=7.0, height=4.0)
ax.axhline(d['mu'], color=C.muted, lw=1.2, ls=':')
ax.plot([18, 80], [d['a'] + d['b'] * 18, d['a'] + d['b'] * 80], color=C.series[1], lw=1.8, ls='--')
ax.scatter(ages, m, s=np.minimum(cnt, 120) * 0.45, color=C.series[0], zorder=3)
ax.annotate('overall mean 126.36', (19, d['mu']), xytext=(19, d['mu'] + 1.2), color=C.muted, fontsize=10)
ax.annotate('best straight line', (66, d['a'] + d['b'] * 66), xytext=(57, 121), color=C.series[1], fontsize=10,
            arrowprops={'arrowstyle': '-', 'color': C.series[1], 'lw': 0.8})
ax.annotate('conditional mean $E[Y \\mid X = x]$\n(one dot per age)', (33, m[list(ages).index(33)]),
            xytext=(22, 136), color=C.series[0], fontsize=10,
            arrowprops={'arrowstyle': '-', 'color': C.series[0], 'lw': 0.8})
ax.annotate('80 and over\n(350 adults)', (80, m[-1]), xytext=(66.5, 144.6), color=C.text, fontsize=9)
ax.set_xlabel('age $x$ (years)')
ax.set_ylabel('mean systolic pressure (mm Hg)')
ax.set_xlim(16, 82)
fig.tight_layout()
save(fig, SLUG, 'pressure-given-age.svg')
