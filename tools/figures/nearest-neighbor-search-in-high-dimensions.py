"""Figure for the library article nearest-neighbor-search-in-high-dimensions.

Reads tools/experiments/vectors/data/nearest-neighbor-search-in-high-dimensions.json (written by
tools/experiments/vectors/nearest-neighbor-search-in-high-dimensions.py) and draws

  contrast.svg   farthest distance / nearest distance against the dimension for 10,000 uniform points
                 in the unit cube (median and interquartile range over 30 seeds), with the three real
                 embedding sets and their uniform counterparts of the same N and m as markers

Run with the system Python (matplotlib): python tools/figures/nearest-neighbor-search-in-high-dimensions.py
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

SLUG = 'nearest-neighbor-search-in-high-dimensions'
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'vectors' / 'data' / f'{SLUG}.json'
R = json.loads(DATA.read_text(encoding='utf-8'))

fig, ax = new(7.0, 4.0)
ms = [m for m in sorted(int(k) for k in R['contrast_uniform']) if m >= 2]
med, lo, hi = [], [], []
for m in ms:
    v = np.array([row[0] for row in R['contrast_uniform'][str(m)]])
    med.append(np.median(v))
    lo.append(np.percentile(v, 25))
    hi.append(np.percentile(v, 75))
ax.fill_between(ms, lo, hi, color=C.series[0], alpha=0.25, linewidth=0)
ax.plot(ms, med, color=C.series[0], marker='o', markersize=4)
ax.text(2.3, med[0] * 0.45, 'uniform in the unit cube,\nN = 10,000', color=C.series[0], fontsize=10.5)

names = {'glove': 'GloVe words\n(N = 399,000)', 'site': 'site passages\n(N = 11,264)',
         'cranfield': 'Cranfield\n(N = 1,400)'}
offs = {'glove': (-62, 12), 'site': (-34, 30), 'cranfield': (46, 2)}
shift = {'glove': 1.0, 'site': 0.93, 'cranfield': 1.07}   # the two 384-dimensional sets side by side
for name in ('glove', 'site', 'cranfield'):
    o = R['contrast_real'][name]
    m = o['m'] * shift[name]
    real = o['real'][0]
    cube = float(np.median([a for a, _ in o['synth']['cube']]))
    ax.plot([m], [real], linestyle='none', marker='D', markersize=7, color=C.series[1])
    ax.plot([m], [cube], linestyle='none', marker='s', markersize=6, markerfacecolor='none',
            markeredgecolor=C.series[2], markeredgewidth=1.5)
    ax.annotate(names[name], (m, real), textcoords='offset points', xytext=offs[name], color=C.series[1],
                fontsize=10, ha='center')
ax.plot([], [], linestyle='none', marker='D', markersize=7, color=C.series[1], label='real embeddings')
ax.plot([], [], linestyle='none', marker='s', markersize=6, markerfacecolor='none',
        markeredgecolor=C.series[2], markeredgewidth=1.5, label='uniform data, same N and m')
ax.axhline(1, color=C.muted, linewidth=0.8, linestyle='--')
ax.set_xscale('log', base=2)
ax.set_yscale('log')
ax.set_xticks([2, 8, 32, 128, 512])
ax.set_xticklabels(['2', '8', '32', '128', '512'])
ax.set_yticks([1, 2, 5, 10, 100])
ax.set_yticklabels(['1', '2', '5', '10', '100'])
ax.set_xlabel('dimension m')
ax.set_ylabel('farthest distance ÷ nearest distance')
ax.legend(loc='upper right', fontsize=10)
save(fig, SLUG, 'contrast.svg')
