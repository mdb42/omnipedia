"""Figures for the library article `uniform-convergence`.

Reads tools/experiments/statistics/data/uniform-convergence.json (written by the experiment script).
- exact-double-descent.svg: the exact risk of the minimum-norm least squares fit in the Gaussian weak-features
  model (D = 100, n = 40, ||beta||^2 = 1, noise variance 1/25) against the number of features p, with the
  simulated risk (median of 30 seed means, bars from the first to the third quartile).
- random-features.svg: test squared loss and test error of minimum-norm least squares on random Fourier
  features of the digits (n = 300), against the number of features N (median of 30 seeds, quartile band).
Run with the system Python: python tools/figures/uniform-convergence.py
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, plt, save

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'uniform-convergence.json')
                  .read_text(encoding='utf-8'))

# ---- exact double descent -------------------------------------------------------------------------------
G = DATA['gauss']
n = G['n']
ps = [int(p) for p in G['exact'] if G['exact'][p] is not None]
under = [p for p in ps if p <= n - 2]
over = [p for p in ps if p >= n + 2]
fig, ax = new(7.0, 4.0)
for seg in (under, over):
    ax.plot(seg, [G['exact'][str(p)] for p in seg], color=C.series[0], linewidth=2)
sp = sorted(int(p) for p in G['sim'])
q = np.array([np.percentile(G['sim'][str(p)], [25, 50, 75]) for p in sp])
ax.errorbar(sp, q[:, 1], yerr=[q[:, 1] - q[:, 0], q[:, 2] - q[:, 1]], fmt='o', color=C.series[1],
            markersize=4, capsize=2, linewidth=1)
ax.axvline(n, color=C.muted, linestyle=':', linewidth=1)
ax.axhline(G['exact']['0'], color=C.muted, linestyle='--', linewidth=1)
ax.set_yscale('log')
ax.set_ylim(0.5, 60)
ax.set_xlim(0, 101)
ax.set_xlabel('number of features p used by the fit')
ax.set_ylabel('prediction risk (log scale)')
ax.set_title('Minimum-norm least squares, n = 40: exact risk and simulation')
ax.text(n + 1, 40, 'p = n = 40\n(risk infinite for 39 to 41)', color=C.muted, fontsize=9.5, va='top')
ax.text(3, G['exact']['0'] * 0.88, 'risk of predicting 0', color=C.muted, fontsize=9.5, va='top')
ax.text(22, 1.5, 'exact formula', color=C.series[0], fontsize=10)
ax.text(70, 1.5, 'simulation (30 seeds)', color=C.series[1], fontsize=10)
fig.tight_layout()
save(fig, 'uniform-convergence', 'exact-double-descent.svg')

# ---- random features on the digits ------------------------------------------------------------------------
R = DATA['rff']
grid = R['grid']
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.8))
for ax, key, lab, color in ((axes[0], 'mse', 'test squared loss (log scale)', C.series[0]),
                            (axes[1], 'err', 'test error rate', C.series[2])):
    q = np.array([np.percentile(R[key][str(N)], [25, 50, 75]) for N in grid])
    ax.fill_between(grid, q[:, 0], q[:, 2], color=color, alpha=0.25, linewidth=0)
    ax.plot(grid, q[:, 1], color=color, marker='o', markersize=3)
    ax.axvline(R['n'], color=C.muted, linestyle=':', linewidth=1)
    ax.set_xscale('log')
    ax.set_xlabel('number of random features N')
    ax.set_ylabel(lab)
    ax.minorticks_off()
    ax.set_xticks([10, 100, 300, 1000, 4000])
    ax.set_xticklabels(['10', '100', '300', '1,000', '4,000'])
axes[0].set_yscale('log')
axes[0].set_title('squared loss')
axes[1].set_title('classification error')
axes[1].text(330, 0.7, 'N = n = 300', color=C.muted, fontsize=9.5)
fig.tight_layout()
save(fig, 'uniform-convergence', 'random-features.svg')
