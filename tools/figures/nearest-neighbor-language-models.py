"""Figure for the library article nearest-neighbor-language-models.

perplexity-against-lambda.svg: validation perplexity of the kNN-LM (2,028 evaluation positions, k = 1,024, T = 1)
against the weight lambda, for datastores of the first 10%, 30% and all of the training text: medians over the
30 seeds with interquartile bands; the language model alone is the value at lambda = 0.

Reads tools/experiments/rag/data/nearest-neighbor-language-models.json, written by
tools/experiments/rag/nearest-neighbor-language-models.py. Run with the system Python (matplotlib).
"""
import json
import math
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'rag' / 'data' / 'nearest-neighbor-language-models.json'
r = json.loads(DATA.read_text(encoding='utf-8'))
seeds = sorted(r['seeds'], key=int)
lams = np.arange(20) / 20
fig, ax = new(7.0, 4.0)
labels = {'0.1': '10% of the training text', '0.3': '30%', '1.0': 'all of it'}
ypos = {}
for i, f in enumerate(('0.1', '0.3', '1.0')):
    ppl = np.exp(np.array([r['seeds'][s]['curves'][f'{f}|1024|1'] for s in seeds]))
    q1, med, q3 = np.percentile(ppl, [25, 50, 75], axis=0)
    ax.fill_between(lams, q1, q3, color=C.series[i], alpha=0.25, linewidth=0)
    ax.plot(lams, med, color=C.series[i], linewidth=1.8, marker='o', markersize=3)
    j = int(np.argmin(med))
    ax.plot([lams[j]], [med[j]], marker='o', markersize=7, markerfacecolor='none', color=C.text)
    ypos[f] = (lams[j], med[j])
    if f == '0.1':
        ax.text(lams[j] + 0.02, med[j] + 0.03, labels[f], color=C.series[i], fontsize=10, va='bottom', ha='left')
    else:
        ax.text(lams[j], med[j] - 0.07, labels[f], color=C.series[i], fontsize=10, va='top', ha='center')
lm = np.median(np.exp([r['seeds'][s]['nll_lm'] for s in seeds]))
ax.axhline(lm, color=C.muted, linewidth=1.0, linestyle=':')
ax.text(0.95, lm + 0.04, f'model alone {lm:.2f}', color=C.muted, fontsize=10, ha='right')
ax.set_xlim(0, 0.97)
ax.set_ylim(6.1, 8.0)   # the curves rise past 8 near lambda = 1 and are cut there
ax.set_xlabel(r'weight $\lambda$ on the neighbor distribution')
ax.set_ylabel('perplexity per character')
save(fig, 'nearest-neighbor-language-models', 'perplexity-against-lambda.svg')
