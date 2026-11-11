"""Figures for /library/machine-learning-overview.

Reads tools/experiments/data-science/data/machine-learning-overview.json
(run tools/experiments/data-science/machine-learning-overview.py first).
Run:  python tools/figures/machine-learning-overview.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'machine-learning-overview'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


x = np.arange(100) * 10 + 5
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8))
labels = {'0.0': 'ε = 0 (greedy)', '0.01': 'ε = 0.01', '0.1': 'ε = 0.1'}
for k, e in enumerate(['0.0', '0.01', '0.1']):
    cv = D['curves'][e]
    col = C.series[k]
    a1.fill_between(x, cv['reward_q1'], cv['reward_q3'], color=col, alpha=0.18, lw=0)
    a1.plot(x, cv['reward_median'], color=col, lw=2, label=labels[e])
    a2.fill_between(x, 100 * np.array(cv['opt_q1']), 100 * np.array(cv['opt_q3']), color=col, alpha=0.18, lw=0)
    a2.plot(x, 100 * np.array(cv['opt_median']), color=col, lw=2, label=labels[e])
    a1.text(1010, cv['reward_median'][-1], labels[e], color=C.text, fontsize=9, va='center')
    a2.text(1010, 100 * cv['opt_median'][-1], labels[e], color=C.text, fontsize=9, va='center')
a1.axhline(D['best_in_sample'], color=C.muted, lw=1, ls='--')
a1.text(20, D['best_in_sample'] + 0.03, 'best possible (mean of the best arm)', color=C.muted, fontsize=9)
a1.set_xlabel('Step')
a1.set_ylabel('Average reward')
a1.set_xlim(0, 1000)
a2.set_xlabel('Step')
a2.set_ylabel('Optimal action chosen (%)')
a2.set_xlim(0, 1000)
a2.set_ylim(0, 100)
a1.legend(loc='lower right', fontsize=9)
fig.tight_layout(w_pad=6)
out(fig, 'bandit.svg')
