"""Figure for /library/false-discovery-rate.

sorted-p-values.svg: the 18,135 one-sided Fisher p-values of the Reuters training terms against the category grain,
sorted, on log-log axes, with the Benjamini-Hochberg line i * 0.05 / m and the Bonferroni threshold 0.05 / m, the
last crossings marked; and the sorted p-values after one random permutation of the grain labels (seed 500).

Run with the system python:  python tools/figures/false-discovery-rate.py
Reads tools/experiments/statistics/data/false-discovery-rate.json, written by
tools/experiments/statistics/false-discovery-rate.py (run that first).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'false-discovery-rate'
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))
r = d['reuters']
p = np.array(r['p_sorted'])
q = np.array(r['one_perm_sorted'])
m, kbh, kholm = r['m'], r['k_bh'], r['k_holm']
rank = np.arange(1, m + 1)
LOW = 1e-12

fig, ax = new(7, 4.4)
ax.plot(rank, np.maximum(q, LOW), color=C.muted, lw=1.4)
ax.plot(rank, np.maximum(p, LOW), color=C.series[0], lw=1.8)
ax.plot(rank, rank * 0.05 / m, color=C.series[1], lw=1.4, ls='--')
ax.axhline(0.05 / m, color=C.series[2], lw=1.4, ls=':')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_ylim(LOW, 2)
ax.set_xlim(1, m * 1.05)
ax.plot([kbh], [p[kbh - 1]], 'o', color=C.series[1], ms=6)
ax.plot([kholm], [p[kholm - 1]], 's', color=C.series[2], ms=6)
ax.annotate(f'BH: last crossing\nat rank {kbh}', (kbh, p[kbh - 1]), xytext=(25, -55), textcoords='offset points',
            color=C.series[1], fontsize=11, arrowprops=dict(arrowstyle='-', color=C.series[1], lw=0.8))
ax.annotate(f'Bonferroni and Holm:\nrank {kholm}', (kholm, p[kholm - 1]), xytext=(25, -60),
            textcoords='offset points', color=C.series[2], fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.series[2], lw=0.8))
ax.text(2.0, 0.05 * 2 / m * 3, 'line i × 0.05 / m', color=C.series[1], fontsize=11)
ax.text(2.0, 0.05 / m / 12, 'Bonferroni 0.05 / m', color=C.series[2], fontsize=11)
ax.text(12, 3e-2, 'permuted labels', color=C.muted, fontsize=11, ha='center')
ax.text(70, 3e-11, 'Reuters terms for grain', color=C.series[0], fontsize=11, ha='right')
ax.set_xlabel('rank i of the p-value (log scale)')
ax.set_ylabel('p-value (log scale)')
save(fig, SLUG, 'sorted-p-values.svg')
