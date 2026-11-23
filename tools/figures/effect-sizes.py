"""Figure for the library article effect-sizes.

The distributions of systolic blood pressure of the 2,512 men and 2,664 women of the Linear Models unit's
NHANES population (lmdata.nhanes_lm), as histograms of share per 4 mm Hg, with the four thresholds of the
section on yes-or-no outcomes and the standardized difference that the logit conversion gives at each
(read from tools/experiments/statistics/data/effect-sizes.json). System Python (matplotlib, pandas).
"""
import json
import sys
from pathlib import Path

import numpy as np

from wikifig import C, new, save

EXP = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'
sys.path.insert(0, str(EXP))
import lmdata  # noqa: E402

d = json.loads((EXP / 'data' / 'effect-sizes.json').read_text())
pop = lmdata.nhanes_lm()
men = pop[pop.female == 0].sbp.to_numpy()
women = pop[pop.female == 1].sbp.to_numpy()

bins = np.arange(80, 224, 4)
fig, ax = new(8.0, 3.8)
for x, col, lab, ls in ((men, C.series[0], 'men', '-'), (women, C.series[1], 'women', '--')):
    h, e = np.histogram(x, bins=bins)
    ax.step(e[:-1], 100 * h / len(x), where='post', color=col, linestyle=ls, linewidth=1.6)
ax.set_xlim(80, 200)
ax.set_xlabel('systolic blood pressure (mm Hg)')
ax.set_ylabel('share of the group per 4 mm Hg (%)')
top = ax.get_ylim()[1]
ax.set_ylim(0, top * 1.12)
for thr in (120, 130, 140, 160):
    b = d['binary'][str(thr)]
    ax.axvline(thr, color=C.muted, linestyle=':', linewidth=1.1)
    ax.text(thr + 0.8, top * 1.10, f"{b['d_logit']:+.2f}", color=C.muted, fontsize=11, va='top')
ax.text(86, top * 0.55, 'men (solid)', color=C.series[0], fontsize=11)
ax.text(86, top * 0.45, 'women (dashed)', color=C.series[1], fontsize=11)
ax.text(162, top * 0.75, 'dotted lines: thresholds,', color=C.muted, fontsize=11)
ax.text(162, top * 0.67, 'with ln(OR)/1.814 above', color=C.muted, fontsize=11)
ax.text(162, top * 0.55, f"actual d = {d['nhanes']['d']:.2f}", color=C.muted, fontsize=11)
save(fig, 'effect-sizes', 'thresholds.svg')
