"""Figure for the library article evaluating-embedding-models.

    python tools/figures/evaluating-embedding-models.py      (system Python: matplotlib)

Reads tools/experiments/dense/data/evaluating.json, written by
tools/experiments/dense/evaluating-embedding-models.py, and writes
app/static/wiki/evaluating-embedding-models/shorter-vectors.svg: Cranfield nDCG@10 (left) and the site's
known-item mean reciprocal rank (right) when each model's vectors are cut to their first m' coordinates
and renormalized, with a principal-component projection and Gaussian random projections (median and
quartiles over 30 seeds) of model A for comparison.
"""
import json
from pathlib import Path

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'dense' / 'data' / 'evaluating.json'
d = json.loads(DATA.read_text(encoding='utf-8'))
short = d['short']
dims = sorted({int(k.split('|')[1]) for k in short if k.startswith('A|')})
SERIES = [k for k in (('A', 'A, first coordinates', C.series[0], 'o', '-'),
                      ('B', 'B (card: Matryoshka), first coordinates', C.series[1], 's', '-'),
                      ('C', 'C, first coordinates', C.series[2], '^', '-'),
                      ('A-pca', 'A, principal components', C.series[3], 'D', '--')) if f'{k[0]}|{dims[0]}' in short]

fig, axes = new(width=9.0, height=4.0, ncols=2)
for ax, col_i, title in ((axes[0], 0, 'Cranfield, nDCG@10'), (axes[1], 1, 'This site, known-item MRR')):
    for key, name, col, mark, ls in SERIES:
        ys = [short[f'{key}|{m}'][col_i] for m in dims]
        ax.plot(dims, ys, color=col, marker=mark, linestyle=ls, label=name)
    rd = [m for m in dims if f'A-random|{m}' in short and short[f'A-random|{m}'][col_i]]
    if rd:
        med = [short[f'A-random|{m}'][col_i][0] for m in rd]
        lo = [short[f'A-random|{m}'][col_i][1] for m in rd]
        hi = [short[f'A-random|{m}'][col_i][2] for m in rd]
        ax.fill_between(rd, lo, hi, color=C.series[4], alpha=0.25)
        ax.plot(rd, med, color=C.series[4], marker='x', linestyle=':', label='A, random projection (30 seeds)')
    ax.set_xscale('log', base=2)
    ax.set_xticks(dims)
    ax.set_xticklabels([str(m) for m in dims])
    ax.set_xlabel("dimensions kept, m'")
    ax.set_title(title)
axes[0].legend(loc='lower right', fontsize=9)
fig.tight_layout()
save(fig, 'evaluating-embedding-models', 'shorter-vectors.svg')
