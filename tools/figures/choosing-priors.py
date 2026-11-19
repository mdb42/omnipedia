"""Figure for the library article choosing-priors.

mu-choice.svg: the strength mu of the collection-centered Dirichlet prior on Cranfield against the
leave-one-out and marginal log-likelihoods per token, from
tools/experiments/statistics/data/choosing-priors.json (written by
tools/experiments/statistics/choosing-priors.py).

Run with the system Python: python tools/figures/choosing-priors.py
"""
import json
from pathlib import Path

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
d = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'choosing-priors.json').read_text())
fig, ax = new(7.0, 3.6)
ax.plot(d['mu'], d['loo'], color=C.series[0], lw=2, label='leave-one-out')
ax.plot(d['mu'], d['evidence'], color=C.series[1], lw=2, ls='--', label='marginal likelihood')
ax.set_xscale('log')
for x, lab in ((d['mu_ev'], f"mu = {d['mu_ev']:.0f}"), (2000, 'mu = 2,000')):
    ax.axvline(x, color=C.muted, lw=1, ls=':')
    ax.text(x * 1.06, -6.95, lab, color=C.text, fontsize=11)
ax.set_xlabel('strength of the prior, mu (pseudo-tokens, log scale)')
ax.set_ylabel('log-likelihood per token (nats)')
ax.set_ylim(-7.05, -5.95)
ax.legend(loc='lower left', fontsize=10)
save(fig, 'choosing-priors', 'mu-choice.svg')
