"""Figure for the library article randomized-experiments.

The weak-null science table of the article (stemmed AP minus tau_fp against unstemmed AP; 225 Cranfield
queries, read through tools/experiments/statistics/causaldata.py). For every number of treated queries n1
from 10 to 215, Theorem 3 gives the expected permutation variance of the difference in means relative to
its true variance, and from it the level a nominal 5% test with the difference in means is predicted to
have under a normal approximation. The simulated levels at 25 and 200 treated (medians and interquartile
ranges over 30 seeds) are read from tools/experiments/statistics/data/randomized-experiments.json, written
by the experiment script. System Python (matplotlib).
"""
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
STATS = ROOT / 'tools' / 'experiments' / 'statistics'
sys.path.insert(0, str(STATS))
import causaldata as cd  # noqa: E402

y1, y0 = cd.stemming()
n = len(y1)
y1w = y1 - cd.mean(y1 - y0)
S1, S0, St = cd.var1(y1w), cd.var1(y0), cd.var1(y1w - y0)
Z = NormalDist().inv_cdf(0.975)

m = np.arange(10, 216)
level = []
for m1 in m:
    m0 = n - m1
    V = S1 / m1 + S0 / m0 - St / n
    Ep = S1 / m0 + S0 / m1 - St / (n * (n - 1))          # Theorem 3 with tau_fp = 0
    level.append(2 * (1 - NormalDist().cdf(Z * math.sqrt(Ep / V))))
sims = json.loads((STATS / 'data' / 'randomized-experiments.json').read_text(encoding='utf-8'))['weak_null_levels']

fig, ax = new(7.0, 3.8)
ax.axhline(0.05, color=C.muted, lw=0.8, ls='--')
ax.text(150, 0.0505, 'nominal 0.05', color=C.muted, fontsize=9, ha='right', va='bottom')
ax.plot(m, level, color=C.series[0], lw=2)
ax.text(60, 0.0535, 'predicted by Theorem 3,\ndifference in means', color=C.series[0], fontsize=9)
for k, key, colour, marker, dx in (('dm', 'difference in means', C.series[1], 'o', -3),
                                   ('studentized', 'studentized', C.series[2], 's', 3)):
    for m1, d in sims.items():
        med, lo, hi = d[k]
        ax.errorbar(int(m1) + dx, med, yerr=[[med - lo], [hi - med]], fmt=marker, color=colour, ms=5,
                    capsize=3, lw=1.2, label=f'simulated, {key}' if m1 == '25' else None)
ax.set_xlabel('number of stemmed queries (of 225)')
ax.set_ylabel('rejection rate of a true weak null')
ax.set_xlim(0, 225)
ax.legend(frameon=False, fontsize=9, loc='upper right')
save(fig, 'randomized-experiments', 'weak-null-levels.svg')
