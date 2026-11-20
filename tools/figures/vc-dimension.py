"""Figures for the library article `vc-dimension` (statistics / Statistical Learning Theory).

System Python (NumPy, matplotlib). Run from the repository root, after
tools/experiments/statistics/vc-dimension.py has written data/vc-dimension.json:

    python tools/figures/vc-dimension.py

growth.svg: number of labelings of m sampled HbA1c values: 2^m, Sauer's bound for d = 1 and d = 2, and the
counts realized by thresholds and intervals (median of 30 samples).
bounds.svg: thresholds (d = 1) and intervals (d = 2) on the diagnosed labels: Mohri et al.'s VC bound, the
finite-grid bound and the observed largest one-sided deviation (median and interquartile range of 30).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import C, new, save  # noqa: E402

DATA = HERE.parent / 'experiments' / 'statistics' / 'data' / 'vc-dimension.json'
R = json.loads(DATA.read_text(encoding='utf-8'))

# growth
g = R['growth']
m = [r['m'] for r in g]
fig, ax = new(width=7.0, height=4.0)
ax.plot(m[:7], [2 ** k for k in m[:7]], color=C.muted, linewidth=1.6, linestyle='--', label='all labelings, $2^m$')
ax.plot(m, [r['s2'] for r in g], color=C.series[1], linewidth=1.6, label="Sauer's bound, d = 2")
ax.plot(m, [r['itv'][0] for r in g], color=C.series[1], linewidth=1.6, linestyle=':', marker='o', markersize=4,
        label='intervals on HbA1c samples')
ax.plot(m, [r['s1'] for r in g], color=C.series[0], linewidth=1.6, label="Sauer's bound, d = 1")
ax.plot(m, [r['thr'][0] for r in g], color=C.series[0], linewidth=1.6, linestyle=':', marker='s', markersize=4,
        label='thresholds on HbA1c samples')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xlabel('number of sampled adults m')
ax.set_ylabel('number of labelings')
ax.legend(loc='upper left', frameon=False, fontsize=10)
ax.set_ylim(1, 1e10)
fig.tight_layout()
save(fig, 'vc-dimension', 'growth.svg')

# bounds against observed
rows = R['rows']
m = [r['m'] for r in rows]
fig, axes = new(width=7.4, height=3.9, ncols=2, sharey=True)
for ax, key, title in ((axes[0], 'T', 'thresholds, d = 1'), (axes[1], 'I', 'intervals, d = 2')):
    ax.plot(m, [r[key]['vc'] for r in rows], color=C.series[0], linewidth=1.8)
    ax.plot(m, [r[key]['grid'] for r in rows], color=C.series[2], linewidth=1.6, linestyle='--')
    ax.fill_between(m, [r[key]['sup'][1] for r in rows], [r[key]['sup'][2] for r in rows], color=C.series[1],
                    alpha=0.3, linewidth=0)
    ax.plot(m, [r[key]['sup'][0] for r in rows], color=C.series[1], linewidth=1.8, marker='o', markersize=3)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_title(title)
    ax.set_xlabel('training sample size m')
axes[0].set_ylabel('largest L_D(h) − L_S(h) over the class')
axes[0].text(150, 0.45, 'VC bound', color=C.series[0], fontsize=10)
axes[0].text(60, 0.12, 'finite grid', color=C.series[2], fontsize=10)
axes[0].text(60, 0.025, 'observed', color=C.series[1], fontsize=10)
fig.tight_layout()
save(fig, 'vc-dimension', 'bounds.svg')
