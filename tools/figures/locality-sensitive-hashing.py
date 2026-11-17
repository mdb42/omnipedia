"""Figures for the library article locality-sensitive-hashing.

Reads tools/experiments/vectors/data/locality-sensitive-hashing.json (written by
tools/experiments/vectors/locality-sensitive-hashing.py) and draws

  s-curves.svg            the matching probability 1 - (1 - p^r)^b against the angle, p = 1 - theta/pi,
                          for three (r, b), with the observed shares among 200,000 GloVe pairs
  recall-candidates.svg   recall@10 against candidates per query for r = 8, 12, 16, 20 and b = 1..64
                          (median and interquartile range over 30 seeds), with the cost of a scan

Run with the system Python (matplotlib): python tools/figures/locality-sensitive-hashing.py
"""
import json
import math
from pathlib import Path

import numpy as np

from wikifig import C, new, save

SLUG = 'locality-sensitive-hashing'
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'vectors' / 'data' / f'{SLUG}.json'
R = json.loads(DATA.read_text(encoding='utf-8'))
N, NQ = 399000, 1000

# ---- s-curves ---------------------------------------------------------------------------------------
fig, ax = new(7.0, 3.9)
theta = np.linspace(0, 130, 521)
p = 1 - theta / 180
styles = {'8,8': ('-', 'o'), '8,32': ('--', 's'), '16,16': (':', '^')}
label_at = {'8,8': (47, 0.60), '8,32': (72, 0.80), '16,16': (2, 0.30)}
for i, (key, pts) in enumerate(R['bits']['curves'].items()):
    r, b = (int(v) for v in key.split(','))
    ls, mk = styles[key]
    ax.plot(theta, 1 - (1 - p ** r) ** b, color=C.series[i], linestyle=ls)
    ax.plot([a for a, _, _, _ in pts], [o for _, _, o, _ in pts], linestyle='none', marker=mk,
            markersize=4.5, markerfacecolor='none', markeredgecolor=C.series[i], markeredgewidth=1.2)
    x, y = label_at[key]
    ax.text(x, y, f'r = {r}, b = {b}', color=C.series[i], fontsize=11)
ax.axvspan(40, 55, color=C.surface2, zorder=0)
ax.text(47.5, 1.03, 'neighbors', color=C.muted, fontsize=10, ha='center')
ax.axvline(90, color=C.muted, linewidth=0.8, linestyle=(0, (2, 3)))
ax.text(91.5, 0.5, 'unrelated\n(90°)', color=C.muted, fontsize=10, va='center')
ax.set_xlabel('angle between the two vectors (degrees)')
ax.set_ylabel('probability of sharing a key')
ax.set_xlim(0, 130)
ax.set_ylim(-0.02, 1.1)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
save(fig, SLUG, 's-curves.svg')

# ---- recall against candidates ----------------------------------------------------------------------
fig, ax = new(7.0, 4.2)
markers = {8: 'o', 12: 's', 16: '^', 20: 'D'}
for i, r in enumerate((8, 12, 16, 20)):
    xs, ys, lo, hi = [], [], [], []
    for b in (1, 2, 4, 8, 16, 32, 64):
        rows = R['grid'][f'{r},{b}']
        cand = np.array([c for c, _, _, _ in rows]) / NQ
        rec = np.array([a for _, _, a, _ in rows]) / (10 * NQ)
        xs.append(np.median(cand))
        ys.append(np.median(rec))
        lo.append(np.percentile(rec, 25))
        hi.append(np.percentile(rec, 75))
    ys = np.array(ys)
    ax.errorbar(xs, ys, yerr=[ys - np.array(lo), np.array(hi) - ys], color=C.series[i],
                marker=markers[r], markersize=5, linewidth=1.5, capsize=2, elinewidth=1)
    ax.annotate(f'r = {r}', (xs[-1], ys[-1]), textcoords='offset points', xytext=(-8, 7),
                color=C.series[i], fontsize=11, ha='right')
ax.axvline(N, color=C.muted, linewidth=1, linestyle='--')
ax.text(N * 0.9, 0.5, 'full scan: N = 399,000', color=C.muted, fontsize=10, rotation=90, va='center',
        ha='right')
ax.set_xscale('log')
ax.set_xlabel('candidates per query (distance computations)')
ax.set_ylabel('recall@10')
ax.set_ylim(0, 1.02)
ax.set_xlim(0.5, 8e5)
save(fig, SLUG, 'recall-candidates.svg')
assert math.isfinite(sum(xs))
