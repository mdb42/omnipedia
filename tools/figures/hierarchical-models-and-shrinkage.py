"""Figures for /library/hierarchical-models-and-shrinkage.

state-shrinkage.svg: cancer death rates of the 51 areas from one four-week window (MMWR 2016 week 50 on):
  the raw rate, the empirical Bayes rate and the six-year rate outside the window, against the person-time of
  the window (log scale). Small areas move far toward the prior mean; large ones do not move.
js-risk.svg: exact risk of the James-Stein estimator toward 0 for N = 10 normal means with unit variance,
  against |theta|^2, with the maximum likelihood estimate's constant risk 10.

Run with the system python:  python tools/figures/hierarchical-models-and-shrinkage.py
Reads tools/experiments/statistics/data/hierarchical-models-and-shrinkage.json, written by
tools/experiments/statistics/hierarchical-models-and-shrinkage.py.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import C, new, save  # noqa: E402

SLUG = 'hierarchical-models-and-shrinkage'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))

# ---- state shrinkage
w = d['window']
t, raw, eb, tr = w['t'], w['raw'], w['eb'], w['truth']
fig, ax = new(7.2, 4.6)
for ti, r, e in zip(t, raw, eb):
    ax.annotate('', xy=(ti, e), xytext=(ti, r),
                arrowprops=dict(arrowstyle='->', color=C.series[0], lw=1.0, shrinkA=0, shrinkB=0))
ax.scatter(t, raw, s=18, color=C.series[1], marker='o', zorder=3, label='raw rate (4 weeks)')
ax.scatter(t, eb, s=18, color=C.series[0], marker='s', zorder=3, label='empirical Bayes')
ax.scatter(t, tr, s=22, color=C.text, marker='x', zorder=4, label='six-year rate (other weeks)')
ax.axhline(w['prior_mean'], color=C.series[3], ls='--', lw=1.2)
ax.text(t[0] if False else min(t) * 1.05, w['prior_mean'] + 4, f"prior mean {w['prior_mean']:.1f}",
        color=C.series[3], fontsize=11, va='bottom')
ax.set_xscale('log')
ax.set_xlabel('person-years in the window (log scale)')
ax.set_ylabel('cancer deaths per 100,000 per year')
ax.legend(loc='upper right', fontsize=10.5, frameon=False)
if PNG:
    fig.savefig(Path(PNG) / 'state-shrinkage.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'state-shrinkage.svg')

# ---- James-Stein risk
q = [p[0] for p in d['js_curve']]
r = [p[1] for p in d['js_curve']]
fig, ax = new(7.2, 4.0)
ax.plot(q, r, color=C.series[0], lw=2)
ax.axhline(10, color=C.series[1], ls='--', lw=1.4)
ax.text(58, 10.15, 'maximum likelihood: 10', color=C.series[1], fontsize=11, ha='right', va='bottom')
ax.text(8, 3.0, 'James-Stein toward 0', color=C.series[0], fontsize=11, ha='left')
ax.text(1, 2.0, f'{r[0]:.0f} at the origin', color=C.text, fontsize=11, ha='left', va='top')
ax.set_xlim(0, 60)
ax.set_ylim(0, 11)
ax.set_xlabel(r'squared length of the mean vector, $|\theta|^2$')
ax.set_ylabel('expected total squared error')
if PNG:
    fig.savefig(Path(PNG) / 'js-risk.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'js-risk.svg')
