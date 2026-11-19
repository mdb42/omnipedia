"""Figure for the library article cross-validation-theory.

Reads tools/experiments/statistics/data/cross-validation-theory.json (written by the experiment script): for
the 400 training sets of seed 1 (cubic fits to 100 NHANES adults), the ten-fold estimate, its naive standard
error and the expected error Err. System Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
d = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'cross-validation-theory.json')
               .read_text(encoding='utf-8'))
cv, se, err = np.array(d['cv10']), np.array(d['se10']), d['Err']
miss_above = err > cv + 1.96 * se
miss_below = err < cv - 1.96 * se
ok = ~(miss_above | miss_below)

fig, ax = new(7.0, 4.2)
ax.scatter(cv[ok], se[ok], s=10, color=C.series[0], alpha=0.6, label='interval covers Err')
ax.scatter(cv[miss_above], se[miss_above], s=16, color=C.series[1], marker='^', label='Err above the interval')
ax.scatter(cv[miss_below], se[miss_below], s=16, color=C.series[4], marker='v', label='Err below the interval')
x = np.linspace(cv.min() * 0.95, cv.max() * 1.02, 200)
ax.plot(x, (err - x) / 1.96, color=C.muted, lw=1, ls='--')
ax.plot(x, (x - err) / 1.96, color=C.muted, lw=1, ls=':')
ax.axvline(err, color=C.muted, lw=0.8)
ax.set_ylim(0, se.max() * 1.08)
ax.set_xlabel('ten-fold estimate (mm Hg²)')
ax.set_ylabel('naive standard error')
ax.legend(frameon=False, fontsize=9, loc='upper left')
save(fig, 'cross-validation-theory', 'estimate-and-se.svg')
