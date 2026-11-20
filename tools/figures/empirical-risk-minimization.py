"""Figures for the library article empirical-risk-minimization. Reads
tools/experiments/statistics/data/empirical-risk-minimization.json (written by
tools/experiments/statistics/empirical-risk-minimization.py). Run with the system Python (matplotlib)."""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, plt, save

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'empirical-risk-minimization.json').read_text())
SLUG = 'empirical-risk-minimization'

# ---------------------------------------------------------------- figure 1: eta and the risk curves
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.9))
xv = np.array(D['eta_vals']); eta = np.array(D['eta']); nv = np.array(D['eta_n'])
keep = (xv >= 5.0 - 1e-9) & (xv <= 9.0 + 1e-9)
ax1.scatter(xv[keep], eta[keep], s=4 + 0.6 * nv[keep], color=C.series[0], alpha=0.85, zorder=3)
ax1.axhline(0.5, color=C.muted, lw=0.9, ls='--')
for v, pos in ((6.5, (5.6, 0.72)), (6.6, (6.95, 0.25)), (6.7, (7.1, 0.5))):
    k = int(np.argmin(np.abs(xv - v)))
    ax1.annotate(f'{v:.1f}%', xy=(xv[k], eta[k]), xytext=pos,
                 color=C.text, fontsize=10, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.7))
ax1.text(8.15, 0.42, 'one half', color=C.muted, fontsize=10)
ax1.set_xlabel('HbA1c (%)')
ax1.set_ylabel('share diagnosed, $\\eta(x)$')
ax1.set_title('Share diagnosed at each HbA1c value')
ax1.set_xlim(4.9, 9.1)
ax1.set_ylim(-0.03, 1.05)

ts = np.array(D['ts']); risk = np.array(D['risk_t']); emp = np.array(D['open']['emp'])
win = (ts >= 5.0 - 1e-9) & (ts <= 9.0 + 1e-9)
ax2.plot(ts[win], risk[win], color=C.series[0], lw=2, label='population (5,210 adults)')
ax2.step(ts[win], emp[win], where='post', color=C.series[1], lw=1.4, label='training sample (100 draws)')
ax2.axhline(D['bayes'], color=C.series[2], lw=1, ls=':')
ax2.text(5.05, D['bayes'] - 0.012, 'Bayes risk 0.0820', color=C.series[2], fontsize=10)
t_star = D['t_star']; t_open = D['open']['t']
ax2.plot([t_star], [risk[np.argmin(np.abs(ts - t_star))]], 'o', color=C.series[0], ms=6)
ax2.plot([t_open], [emp[np.argmin(np.abs(ts - t_open))]], 'o', color=C.series[1], ms=6)
ax2.annotate('best for the\npopulation, 6.7%', xy=(t_star, risk[np.argmin(np.abs(ts - t_star))]), xytext=(5.2, 0.17),
             color=C.series[0], fontsize=10, arrowprops=dict(arrowstyle='-', color=C.series[0], lw=0.7))
ax2.annotate('best for the\nsample, 7.5%', xy=(t_open, emp[np.argmin(np.abs(ts - t_open))]), xytext=(7.7, 0.02),
             color=C.series[1], fontsize=10, arrowprops=dict(arrowstyle='-', color=C.series[1], lw=0.7))
ax2.set_xlabel('threshold $\\theta$ (%)')
ax2.set_ylabel('error rate of $h_\\theta$')
ax2.set_title('Risk and training error of each threshold')
ax2.set_xlim(4.9, 9.1)
ax2.set_ylim(0, 0.36)
ax2.legend(loc='upper right', fontsize=9)
fig.tight_layout()
save(fig, SLUG, 'threshold-risks.svg')

# ---------------------------------------------------------------- figure 2: learning curves
fig, ax = new(7.0, 3.9)
ms = sorted(int(m) for m in D['rows'])
LS = np.array([D['rows'][str(m)]['LS'][0] for m in ms])
LD = np.array([D['rows'][str(m)]['LD'][0] for m in ms])
ax.plot(ms, LD, 'o-', color=C.series[1], lw=2, label='risk $L_\\mathcal{D}(h_S)$')
ax.plot(ms, LS, 's-', color=C.series[0], lw=2, label='training error $L_S(h_S)$')
best = risk.min()
ax.axhline(best, color=C.muted, lw=1, ls='--')
ax.axhline(D['bayes'], color=C.series[2], lw=1, ls=':')
ax.text(21, best + 0.0013, 'best threshold 0.0839', color=C.muted, fontsize=10)
ax.text(21, D['bayes'] - 0.0035, 'Bayes risk 0.0820', color=C.series[2], fontsize=10)
ax.text(ms[1] * 1.1, LD[1] + 0.003, 'risk of the chosen threshold', color=C.series[1], fontsize=10)
ax.text(ms[1] * 1.1, LS[1] - 0.006, 'its training error', color=C.series[0], fontsize=10)
ax.set_xscale('log')
ax.set_xticks(ms)
ax.set_xticklabels([f'{m:,}' for m in ms])
ax.set_xlabel('training sample size $m$')
ax.set_ylabel('error rate')
ax.set_title('Empirical risk minimization over thresholds')
ax.set_ylim(0.045, 0.12)
fig.tight_layout()
save(fig, SLUG, 'erm-learning-curves.svg')
