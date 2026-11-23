"""Figure for the library article pass-at-k.

Reads tools/experiments/statistics/data/pass-at-k.json (written by the experiment script of the same name)
and the committed counts of monkeydata.py. Left: MATH, Llama-3-8B-Instruct, the share of problems not yet
solved against k, with the exponentiated power law and the beta model. Right: GSM8K, Llama-3-8B-Instruct,
coverage and majority-vote accuracy against k, with the limit of the vote. System Python (matplotlib).
"""
import json
import sys
from pathlib import Path

import numpy as np

from wikifig import C, new, save

EXP = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'
sys.path.insert(0, str(EXP))
import monkeydata  # noqa: E402

d = json.loads((EXP / 'data' / 'pass-at-k.json').read_text())
k = np.array(d['epl']['k'], dtype=float)
cov = np.array(d['epl']['cov'])
a, b = d['epl']['a'], d['epl']['b']
fail_beta = np.array(d['beta']['fail'])

fig, (ax1, ax2) = new(9.0, 4.0, ncols=2)
ax1.plot(k, 100 * (1 - cov), 'o', color=C.series[0], markersize=4)
kk = np.logspace(0, 4, 200)
ax1.plot(kk, 100 * (1 - np.exp(a * kk ** b)), color=C.series[1])
ax1.plot(k, 100 * fail_beta, color=C.series[2], linestyle='--')
ax1.set_xscale('log'); ax1.set_yscale('log')
ax1.set_xlabel('samples per problem (k)')
ax1.set_ylabel('problems not yet solved (%)')
ax1.set_title('MATH, 8B', fontsize=11)
ax1.set_xticks([1, 10, 100, 1000, 10000]); ax1.set_xticklabels(['1', '10', '100', '1,000', '10,000'])
ax1.set_yticks([1, 2, 5, 10, 20, 50, 100]); ax1.set_yticklabels(['1', '2', '5', '10', '20', '50', '100'])
ax1.text(1.3, 9, 'observed (points)', color=C.series[0], fontsize=11)
ax1.text(1.3, 6, r'$\exp(a\,k^{b})$ fit, ' + f'b = {b:.2f}', color=C.series[1], fontsize=11)
ax1.text(1.3, 4, f"beta model, alpha = {d['beta']['alpha']:.2f}", color=C.series[2], fontsize=11)

probs = monkeydata.load()['8B']
ks = np.unique(np.round(np.logspace(0, 3, 60)).astype(int))


def q(n, c, kk):
    if n - c < kk:
        return 0.0
    i = np.arange(n - c + 1, n + 1, dtype=float)
    return float(np.prod(1.0 - kk / i))


covg = [100 * np.mean([1 - q(p['n'], p['c'], int(x)) for p in probs]) for x in ks]
ax2.plot(ks, covg, color=C.series[0])
mk = sorted(int(x) for x in d['majority']['8B'])
mv = [100 * d['majority']['8B'][str(x)][0] for x in mk]
ax2.plot(mk, mv, 'o-', color=C.series[1], markersize=4)
lim = 100 * d['majority_limit']['8B']
ax2.axhline(lim, color=C.muted, linestyle=':', linewidth=1.2)
ax2.set_xscale('log')
ax2.set_ylim(74, 101)
ax2.set_xlabel('samples per problem (k)')
ax2.set_ylabel('problems solved (%)')
ax2.set_title('GSM8K, 8B', fontsize=11)
ax2.set_xticks([1, 10, 100, 1000]); ax2.set_xticklabels(['1', '10', '100', '1,000'])
ax2.text(12, 97.5, 'coverage (pass@k)', color=C.series[0], fontsize=11)
ax2.text(12, 83.0, 'majority vote', color=C.series[1], fontsize=11)
ax2.text(1.1, lim + 0.6, f'limit {lim:.1f}%', color=C.muted, fontsize=11)
save(fig, 'pass-at-k', 'coverage-and-vote.svg')
