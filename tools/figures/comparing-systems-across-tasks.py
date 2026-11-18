"""Figures for the library article `comparing-systems-across-tasks`.

Reads tools/experiments/statistics/data/comparing-systems-across-tasks.json (written by the experiment
script of the same name) and draws:

- cd-diagram.svg: Demsar's critical difference diagram for the seven HELM models across the 57 MMLU
  subjects (mean ranks, the Nemenyi critical difference at 0.05, bars joining models whose mean ranks
  differ by less than it);
- pool-dependence.svg: the mean-rank z statistic for Mixtral 8x7B against text-bison when 1, 2, 3 or 5
  other models of the 28 are added to the comparison, against the Nemenyi threshold for that pool size.

System Python (matplotlib).
"""
import json
import math
from pathlib import Path

import numpy as np

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data'
                / 'comparing-systems-across-tasks.json').read_text())

# ---------------------------------------------------------------- critical difference diagram
S = D['seven']
names, R, cd = S['names'], np.array(S['R']), S['cd05']
k = len(names)
order = np.argsort(R)
fig, ax = new(8.0, 3.6)
ax.set_xlim(k + 0.3, 0.7)            # best (rank 1) on the right, as in Demsar's figures
ax.set_ylim(-4.6, 1.4)
ax.axis('off')
ax.plot([1, k], [0, 0], color=C.muted, linewidth=1)
for t in range(1, k + 1):
    ax.plot([t, t], [0, 0.12], color=C.muted, linewidth=1)
    ax.text(t, 0.3, str(t), ha='center', va='bottom', color=C.text, fontsize=11)
for t in np.arange(1.5, k, 1.0):
    ax.plot([t, t], [0, 0.06], color=C.muted, linewidth=0.8)
# CD bar
x0 = k
ax.plot([x0, x0 - cd], [1.05, 1.05], color=C.text, linewidth=1.5)
for x in (x0, x0 - cd):
    ax.plot([x, x], [0.95, 1.15], color=C.text, linewidth=1.5)
ax.text(x0 - cd / 2, 1.2, f'CD = {cd:.2f}', ha='center', va='bottom', color=C.text, fontsize=10)
# labels: worse half on the left, better half on the right
half = (k + 1) // 2
best = list(order[:k - half])          # right side
worst = list(order[k - half:])[::-1]   # left side, worst first
for row, i in enumerate(best):
    y = -0.6 - 0.55 * row
    ax.plot([R[i], R[i]], [0, y], color=C.muted, linewidth=0.8)
    ax.plot([R[i], 0.75], [y, y], color=C.muted, linewidth=0.8)
    ax.text(0.72, y, f'{names[i]} ({R[i]:.2f})', ha='left', va='center', color=C.text, fontsize=10)
for row, i in enumerate(worst):
    y = -0.6 - 0.55 * row
    ax.plot([R[i], R[i]], [0, y], color=C.muted, linewidth=0.8)
    ax.plot([R[i], k + 0.25], [y, y], color=C.muted, linewidth=0.8)
    ax.text(k + 0.28, y, f'({R[i]:.2f}) {names[i]}', ha='right', va='center', color=C.text, fontsize=10)
# cliques: maximal runs of consecutive models (in rank order) whose range is below cd
Rs = R[order]
cliques = []
for a in range(k):
    b = a
    while b + 1 < k and Rs[b + 1] - Rs[a] < cd:
        b += 1
    if b > a and not any(a >= c0 and b <= c1 for c0, c1 in cliques):
        cliques.append((a, b))
for row, (a, b) in enumerate(cliques):
    y = -0.25 - 0.14 * row
    ax.plot([Rs[a] - 0.03, Rs[b] + 0.03], [y, y], color=C.series[0], linewidth=4, solid_capstyle='butt')
save(fig, 'comparing-systems-across-tasks', 'cd-diagram.svg')

# ---------------------------------------------------------------- pool dependence
P = D['pool_detail']
fig, ax = new(7.0, 3.6)
sizes = sorted(int(s) for s in P)
for j, s in enumerate(sizes):
    zs = np.array(P[str(s)]['z'])
    thr = P[str(s)]['threshold']
    rng = np.random.default_rng(1)
    x = j + rng.uniform(-0.28, 0.28, len(zs))
    sig = np.abs(zs) >= thr
    ax.scatter(x[~sig], zs[~sig], s=10, color=C.series[0], alpha=0.7, linewidths=0)
    ax.scatter(x[sig], zs[sig], s=10, color=C.series[1], alpha=0.9, linewidths=0)
    ax.plot([j - 0.4, j + 0.4], [thr, thr], color=C.text, linewidth=1.5)
ax.set_xticks(range(len(sizes)))
ax.set_xticklabels([f'{s} models' for s in sizes])
ax.set_ylabel('mean-rank z, Mixtral 8x7B vs text-bison')
ax.text(len(sizes) - 0.55, P[str(sizes[-1])]['threshold'] + 0.12, 'Nemenyi threshold', color=C.text,
        fontsize=10, ha='right', va='bottom')
save(fig, 'comparing-systems-across-tasks', 'pool-dependence.svg')
