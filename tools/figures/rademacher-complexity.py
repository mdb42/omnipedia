"""Figure for the library article `rademacher-complexity`.

Reads tools/experiments/statistics/data/rademacher-complexity.json (written by the experiment script) and
draws the Rademacher complexity of the thresholds on HbA1c, its two Massart bounds and the observed uniform
gap against the sample size (median of 30 samples, bars from the first to the third quartile).
Run with the system Python: python tools/figures/rademacher-complexity.py
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, plt, save

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'rademacher-complexity.json')
                  .read_text(encoding='utf-8'))
S = DATA['samples']
MS = sorted(int(m) for m in S)

fig, ax = new(7.0, 4.2)
series = [
    ('sauer_thr', 'Massart with Sauer (m + 1 labelings)', C.series[3], 's', '--', 5),
    ('mass_thr', "Massart, the sample's k + 1 labelings", C.series[1], 'D', '--', -5),
    ('R_thr', 'Rademacher complexity', C.series[0], 'o', '-', 0),
    ('gap_thr', 'uniform gap sup (L_D - L_S)', C.series[2], '^', '-', 0),
]
for key, label, color, marker, ls, dy in series:
    q = np.array([np.percentile(S[str(m)][key], [25, 50, 75]) for m in MS])
    ax.errorbar(MS, q[:, 1], yerr=[q[:, 1] - q[:, 0], q[:, 2] - q[:, 1]], color=color, marker=marker,
                linestyle=ls, capsize=3, linewidth=1.8)
    ax.annotate(label, (MS[-1], q[-1, 1]), xytext=(8, dy), textcoords='offset points', color=color,
                va='center', fontsize=10)
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xticks(MS)
ax.set_xticklabels([f'{m:,}' for m in MS])
ax.set_xlim(40, 9000)
ax.set_xlabel('sample size m (adults drawn with replacement)')
ax.set_ylabel('value (log scale)')
ax.set_title('Thresholds on HbA1c: complexity, bounds and the observed gap')
ax.minorticks_off()
fig.tight_layout()
save(fig, 'rademacher-complexity', 'complexity-and-gap.svg')
