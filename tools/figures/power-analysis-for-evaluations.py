"""Figure for the library article power-analysis-for-evaluations.

Reads tools/experiments/statistics/data/power-analysis-for-evaluations.json (written by the
experiment script of the same name) and draws the minimum detectable difference against the number
of questions, paired and unpaired, for the Claude 3 Opus and GPT-4 (0613) comparison on MMLU.
System Python (matplotlib).
"""
import json
import math
from pathlib import Path

import numpy as np

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data' / 'power-analysis-for-evaluations.json'
d = json.loads(DATA.read_text())
pair = d['pair']
k = 1.959963984540054 + 0.8416212335729143          # z_{0.975} + z_{0.80}

n = np.logspace(np.log10(50), np.log10(40000), 300)
paired = 100 * k * np.sqrt(pair['var_d'] / n)
unpaired = 100 * k * np.sqrt(pair['var_unp'] / n)
delta = 100 * pair['Delta']

fig, ax = new(7.0, 4.0)
ax.plot(n, paired, color=C.series[0])
ax.plot(n, unpaired, color=C.series[1], linestyle='--')
ax.axhline(delta, color=C.muted, linestyle=':', linewidth=1.2)
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xlabel('questions in the evaluation (n)')
ax.set_ylabel('minimum detectable difference (points)')
ax.set_xlim(50, 40000)
ax.set_ylim(0.4, 30)
ax.set_yticks([0.5, 1, 2, 5, 10, 20]); ax.set_yticklabels(['0.5', '1', '2', '5', '10', '20'])
ax.set_xticks([100, 1000, 10000]); ax.set_xticklabels(['100', '1,000', '10,000'])
ax.text(120, 100 * k * math.sqrt(pair['var_d'] / 120) * 0.55, 'paired', color=C.series[0], fontsize=11)
ax.text(120, 100 * k * math.sqrt(pair['var_unp'] / 120) * 1.12, 'unpaired', color=C.series[1], fontsize=11)
ax.text(60, delta * 1.08, f'true difference {delta:.2f} points', color=C.muted, fontsize=11)
for v, col in ((pair['var_d'], C.series[0]), (pair['var_unp'], C.series[1])):
    nn = k ** 2 * v / pair['Delta'] ** 2
    ax.plot([nn], [delta], 'o', color=col, markersize=5)
    ax.annotate(f'{math.ceil(nn):,}', (nn, delta), textcoords='offset points', xytext=(-14, -16), color=col, fontsize=11)
save(fig, 'power-analysis-for-evaluations', 'mde-curve.svg')
