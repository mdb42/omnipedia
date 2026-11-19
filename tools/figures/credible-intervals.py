"""Figure for the library article credible-intervals.

coverage-by-p.svg: exact coverage of nominal 95% intervals for samples of 40, against the true p
(2,000 values), from tools/experiments/statistics/data/credible-intervals.json (written by
tools/experiments/statistics/credible-intervals.py). Left: Jeffreys and Wilson. Right: Jeffreys
equal-tailed and HPD.

Run with the system Python: python tools/figures/credible-intervals.py
"""
import json
from pathlib import Path

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
d = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'credible-intervals.json').read_text())
p = d['p']
fig, axes = new(8.0, 3.6, ncols=2, sharey=True)
panels = [(axes[0], [('Jeffreys', C.series[0], '-', 'Jeffreys'), ('Wilson', C.series[1], '--', 'Wilson')]),
          (axes[1], [('Jeffreys', C.series[0], '-', 'Jeffreys, equal-tailed'),
                     ('Jeffreys, HPD', C.series[2], ':', 'Jeffreys, HPD')])]
for ax, lines in panels:
    for key, col, ls, label in lines:
        ax.plot(p, d[key], color=col, ls=ls, lw=1.3, label=label)
    ax.axhline(0.95, color=C.muted, lw=1)
    ax.set_xlim(0, 1)
    ax.set_ylim(0.82, 1.0)
    ax.set_xlabel('true proportion p')
    ax.legend(loc='lower center', fontsize=10)
axes[0].set_ylabel('coverage, n = 40')
save(fig, 'credible-intervals', 'coverage-by-p.svg')
