"""Figure for the library article `rating-models-from-pairwise-comparisons`.

Reads tools/experiments/statistics/data/rating-models-from-pairwise-comparisons.json (written by the
experiment script of the same name) and draws elo-orders.svg: Elo ratings of GPT-4, Claude-v1 and
LLaMA-13B through one random order of the 2,575 decisive MT-bench votes (seed 7,430,001), for
K = 4, 16 and 32, against the maximum likelihood ratings on the Elo scale. System Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data'
                / 'rating-models-from-pairwise-comparisons.json').read_text())

models = D['models']
show = [models.index(m) for m in ['GPT-4', 'Claude-v1', 'LLaMA-13B']]
colors = [C.series[0], C.series[1], C.series[2]]
mle = np.array(D['mle_elo'])

fig, axes = new(10.5, 3.9, ncols=3, sharey=True)
for ax, K in zip(axes, ['4', '16', '32']):
    tr = np.array(D['elo_traj'][K]) - 1000.0          # the mean rating stays at 1,000
    games = np.arange(1, len(tr) + 1) * 10
    for i, col in zip(show, colors):
        ax.plot(games, tr[:, i], color=col, linewidth=1.4)
        ax.axhline(mle[i], color=col, linestyle='--', linewidth=1.0)
    ax.set_title(f'K = {K}')
    ax.set_xlabel('decisive votes processed')
    ax.set_xlim(0, games[-1])
axes[0].set_ylabel('Elo rating minus 1,000')
# direct labels on the last panel
for i, col in zip(show, colors):
    axes[2].annotate(models[i], xy=(games[-1], mle[i]), xytext=(4, 0), textcoords='offset points',
                     color=col, va='center', fontsize=10, annotation_clip=False)
fig.subplots_adjust(right=0.88, wspace=0.08)
save(fig, 'rating-models-from-pairwise-comparisons', 'elo-orders.svg')
