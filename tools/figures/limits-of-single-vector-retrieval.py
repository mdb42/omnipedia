"""Figure for the library article limits-of-single-vector-retrieval.

    python tools/figures/limits-of-single-vector-retrieval.py      (system Python: matplotlib, SciPy)

Reads tools/experiments/dense/data/limits.json, written by
tools/experiments/dense/limits-of-single-vector-retrieval.py, and writes
app/static/wiki/limits-of-single-vector-retrieval/projection-error.svg.

Left: the exact pairwise error of a Gaussian projection, P(T_m <= -eps sqrt(m / (1 - eps^2))), and the
bound of Luan et al. (2021, Lemma 1), 4 exp(-(m/2)(eps^2/2 - eps^3/3)), for the three normalized margins
of Cranfield query 185. Right: the share of Cranfield's 225 queries whose first BM25 abstract is still
first, and still in the top 10, after a Gaussian projection of the BM25 vectors (median and quartiles
over 30 seeds).
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'dense' / 'data' / 'limits.json'
d = json.loads(DATA.read_text(encoding='utf-8'))

fig, (ax, bx) = new(width=9.0, height=3.9, ncols=2)
ms = np.unique(np.round(np.logspace(1, math.log10(70000), 400)).astype(int))
for (eps, label), col in zip(d['margins185'], C.series):
    exact = stats.t.cdf(-eps * np.sqrt(ms / (1 - eps ** 2)), df=ms)
    bound = np.minimum(1.0, 4 * np.exp(-(ms / 2) * (eps ** 2 / 2 - eps ** 3 / 3)))
    ax.plot(ms, exact, color=col)
    ax.plot(ms, bound, color=col, linestyle='--', linewidth=1.4)
for k, ((eps, label), col) in enumerate(zip(d['margins185'], C.series)):
    ax.text(0.04, 0.30 - 0.09 * k, label, transform=ax.transAxes, color=col, fontsize=10)
ax.axhline(0.05, color=C.muted, linewidth=0.8, linestyle=':')
ax.text(12, 0.057, 'error 0.05', color=C.muted, fontsize=9, va='bottom')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_ylim(1e-4, 1.3)
ax.set_xlabel('dimension m')
ax.set_ylabel('probability of reversing the pair')
ax.set_title('One pair: exact (solid) and bound (dashed)')

pm = sorted(int(k) for k in d['projection'])
for key, name, col, mark in (('at10', 'still in the top 10', C.series[2], 's'), ('at1', 'still first', C.series[0], 'o')):
    med = [d['projection'][str(m)][key][0] for m in pm]
    lo = [d['projection'][str(m)][key][1] for m in pm]
    hi = [d['projection'][str(m)][key][2] for m in pm]
    bx.fill_between(pm, lo, hi, color=col, alpha=0.25)
    bx.plot(pm, med, color=col, marker=mark)
    bx.annotate(name, (pm[4], med[4]), textcoords='offset points', xytext=(12, -16), color=col, fontsize=10)
bx.axvline(d['vocabulary'], color=C.muted, linewidth=0.8, linestyle=':')
bx.text(d['vocabulary'], 0.03, f"vocabulary {d['vocabulary']:,} ", color=C.muted, fontsize=9, ha='right')
bx.axvline(384, color=C.muted, linewidth=0.8, linestyle=':')
bx.text(384, 0.97, ' m = 384', color=C.muted, fontsize=9, va='top')
bx.set_xscale('log')
bx.set_ylim(0, 1.02)
bx.set_xlabel('dimension m')
bx.set_ylabel('share of the 225 queries')
bx.set_title("BM25's first abstract after projection")
fig.tight_layout()
save(fig, 'limits-of-single-vector-retrieval', 'projection-error.svg')
