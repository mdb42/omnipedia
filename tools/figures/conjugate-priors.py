"""Figure for the library article conjugate-priors.

hypertension-update.svg: the Beta(3, 17) prior, the likelihood of 10 hypertensive among 40
(scaled to a density, which is the Beta(11, 31) density), and the Beta(13, 47) posterior.
The numbers (10 of 40) are those of tools/experiments/statistics/conjugate-priors.py.

Run with the system Python: python tools/figures/conjugate-priors.py
"""
import numpy as np
from scipy import stats

from wikifig import C, new, save

p = np.linspace(0.0005, 0.7, 1400)
curves = [('prior\nBeta(3, 17)', stats.beta.pdf(p, 3, 17), C.series[1], '--', (0.005, 5.9)),
          ('likelihood, 10 of 40 (scaled)', stats.beta.pdf(p, 11, 31), C.series[2], ':', (0.33, 4.4)),
          ('posterior Beta(13, 47)', stats.beta.pdf(p, 13, 47), C.series[0], '-', (0.26, 7.3))]
fig, ax = new(7.0, 3.6)
for label, y, col, ls, (tx, ty) in curves:
    ax.plot(p, y, color=col, ls=ls, lw=2.2)
    ax.text(tx, ty, label, color=col, fontsize=11)
ax.axvline(389 / 1696, color='#8b949e', lw=1)
ax.text(389 / 1696 + 0.005, 0.3, 'population 0.229', color='#8b949e', fontsize=11)
ax.set_xlabel('proportion with hypertension, p')
ax.set_ylabel('density')
ax.set_xlim(0, 0.7)
ax.set_ylim(0, 8.6)
save(fig, 'conjugate-priors', 'hypertension-update.svg')
