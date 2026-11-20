"""Figure for the library article `log-rank-test` (statistics / Survival Analysis).

System Python (NumPy, matplotlib). Run from the repository root, after
tools/experiments/statistics/log-rank-test.py has written data/log-rank-test.json:

    python tools/figures/log-rank-test.py

scenarios.svg: the five simulated comparisons. True survival curves of group 0 (hazard 1) and group 1
(piecewise-constant hazard), and each test's median rejection rate over the 30 runs, read from the JSON.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import C, new, save  # noqa: E402

DATA = HERE.parent / 'experiments' / 'statistics' / 'data' / 'log-rank-test.json'
sc = json.loads(DATA.read_text(encoding='utf-8'))['scenarios']
ORDER = [('none', 'no difference'), ('proportional', 'proportional'), ('early', 'early'), ('late', 'late'),
         ('crossing', 'crossing')]
LABEL = [('logrank', 'log-rank'), ('gehan', 'Gehan'), ('peto', 'Peto–Peto'), ('fh01', 'FH(0, 1)')]


def surv(t, breaks, rates):
    edges = [0.0] + list(breaks) + [math.inf]
    H = np.zeros_like(t)
    for k, r in enumerate(rates):
        a, b = edges[k], edges[k + 1]
        H += r * np.clip(np.minimum(t, b) - a, 0, None)
    return np.exp(-H)


t = np.linspace(0, 3, 301)
fig, axes = new(width=7.4, height=5.2, nrows=2, ncols=3, sharey=True)
axes = axes.ravel()
for ax, (key, title) in zip(axes, ORDER):
    s = sc[key]
    ax.plot(t, np.exp(-t), color=C.series[0], linewidth=1.8)
    ax.plot(t, surv(t, s['breaks'], s['rates']), color=C.series[1], linestyle='--', linewidth=1.8)
    ax.set_title(title)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_ylim(0, 1.0)
    txt = '\n'.join(f'{lab} {s["reject"][k]:.2f}' for k, lab in LABEL)
    ax.text(2.95, 0.97, txt, ha='right', va='top', fontsize=10, color=C.text)
for ax in axes[3:5]:
    ax.set_xlabel('time')
axes[0].set_ylabel('survival')
axes[3].set_ylabel('survival')
leg = axes[5]
leg.axis('off')
leg.plot([0.05, 0.3], [0.8, 0.8], color=C.series[0], linewidth=1.8)
leg.text(0.35, 0.8, 'group 0 (hazard 1)', va='center')
leg.plot([0.05, 0.3], [0.62, 0.62], color=C.series[1], linestyle='--', linewidth=1.8)
leg.text(0.35, 0.62, 'group 1', va='center')
leg.text(0.05, 0.38, 'numbers: share of data sets\nrejected at the 5% level\n(median of 30 runs)', va='center',
         color=C.muted)
leg.set_xlim(0, 1)
leg.set_ylim(0, 1)
fig.tight_layout()
save(fig, 'log-rank-test', 'scenarios.svg')
