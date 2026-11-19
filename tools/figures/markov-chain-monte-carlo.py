"""Figure for the library article markov-chain-monte-carlo.

step-size.svg: random-walk Metropolis for the Bayesian logistic regression of diabetes on age and obesity
(5,107 NHANES adults), proposal normal with covariance c^2 times the Laplace covariance. Left: acceptance rate
against c; right: the smallest of the three coefficients' effective sample sizes out of 16,000 kept draws
(4 chains x 4,000). Median over 30 seeds with the interquartile range as a bar. Reads
tools/experiments/statistics/data/markov-chain-monte-carlo.json, written by the experiment script.

Run with the system Python (matplotlib): python tools/figures/markov-chain-monte-carlo.py
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

SLUG = 'markov-chain-monte-carlo'
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data' / 'markov-chain-monte-carlo.json'
R = json.loads(DATA.read_text())
steps = R['steps']
cs = sorted(steps, key=float)
c = np.array([float(k) for k in cs])


def stats(key, j=None):
    med, lo, hi = [], [], []
    for k in cs:
        v = np.array(steps[k][key] if j is None else steps[k][key][j], dtype=float)
        med.append(np.median(v))
        lo.append(np.percentile(v, 25))
        hi.append(np.percentile(v, 75))
    return np.array(med), np.array(lo), np.array(hi)


fig, (ax, bx) = new(width=7.6, height=3.6, ncols=2)
m, lo, hi = stats('acc')
ax.errorbar(c, m, yerr=[m - lo, hi - m], color=C.series[0], marker='o', capsize=3)
ax.axhline(0.234, color=C.muted, linestyle=':', linewidth=1.2)
ax.annotate('0.234', (0.105, 0.25), color=C.muted, fontsize=11)
ax.set_xscale('log')
ax.set_xlabel('proposal scale c')
ax.set_ylabel('acceptance rate')
ax.set_ylim(0, 1)
ax.set_title('Larger steps are accepted less often')

m, lo, hi = stats('min_ess')
bx.errorbar(c, m, yerr=[m - lo, hi - m], color=C.series[1], marker='o', capsize=3)
best = int(np.argmax(m))
bx.annotate(f'c = {c[best]:.2f}', (c[best], hi[best] * 1.04), ha='center', color=C.text, fontsize=11)
bx.set_xscale('log')
bx.set_xlabel('proposal scale c')
bx.set_ylabel('smallest effective sample size')
bx.set_ylim(0, max(hi) * 1.18)
bx.set_title('Efficiency peaks in between')
save(fig, SLUG, 'step-size.svg')
