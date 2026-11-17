"""Figure for the library article word-embeddings.

fit-by-count.svg: the dot products w.c against the theorem's value PMI - ln 5 over the observed
cells of the 2,000-word Brown collection, in three groups by expected count, for the trained
model of seed 1 (top row) and for the truncated SVD of the shifted positive PMI matrix (bottom
row). Density is drawn in hexagonal bins on a logarithmic scale; the dashed line is y = x.

Data: tools/experiments/dense/brown_sgns.py (the seed-1 vectors come from its cache in the
system temporary directory and are trained if absent, about a minute). The SVD is the one in
tools/experiments/dense/word-embeddings.py. Run with the system Python (matplotlib, NumPy, SciPy):
    python tools/figures/word-embeddings.py
"""
import math
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import ListedColormap
from scipy.sparse.linalg import svds

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'dense'))
import brown_sgns as bs  # noqa: E402
from wikifig import C, plt, save  # noqa: E402

N_SUB, M_SUB, K = 2000, 50, 5

cts = bs.Corpus().counts.sub(N_SUB)
A = np.asarray(cts.A.todense())
obs = A > 0
target = np.zeros_like(A)
target[obs] = np.log(A[obs] * cts.D / np.outer(cts.nw, cts.nc)[obs]) - math.log(K)

W, Cv = bs.sgns_cached(cts, 1, m=M_SUB, k=K)
X_sgns = W.astype(np.float64) @ Cv.T.astype(np.float64)
S = cts.sppmi(K)
U, s, Vt = svds(S, k=M_SUB, v0=np.ones(N_SUB) / math.sqrt(N_SUB), tol=0)
X_svd = (U * s) @ Vt

groups = ((r'$a \geq 10$', A >= 10), (r'$1 \leq a < 10$', (A >= 1) & (A < 10)), (r'$a < 1$', obs & (A < 1)))
rows = (('trained, seed 1', X_sgns), ('SVD of SPPMI', X_svd))
cmap = ListedColormap(C.seq)
lo, hi = -8.0, 8.0

fig, axes = plt.subplots(2, 3, figsize=(7.6, 5.2), sharex=True, sharey=True)
for r, (rname, X) in enumerate(rows):
    for c, (gname, mask) in enumerate(groups):
        ax = axes[r, c]
        x, y = target[mask], X[mask]
        ax.hexbin(x, y, gridsize=38, extent=(lo, hi, lo, hi), bins='log', mincnt=1, cmap=cmap, linewidths=0)
        ax.plot([lo, hi], [lo, hi], color=C.text, linewidth=1, linestyle=(0, (4, 3)))
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_aspect('equal')
        corr = float(np.corrcoef(x, y)[0, 1])
        ax.text(0.04, 0.95, f'{int(mask.sum()):,} cells\ncorrelation {corr:.2f}', transform=ax.transAxes, va='top', fontsize=9, color=C.text)
        if r == 0:
            ax.set_title(f'expected count {gname}', fontsize=11)
        if r == 1:
            ax.set_xlabel(r'$\mathrm{PMI} - \ln 5$')
        if c == 0:
            ax.set_ylabel(f'{rname}\n' + r'$\vec{w} \cdot \vec{c}$')
axes[0, 0].text(7.6, 5.4, 'y = x', fontsize=9, color=C.text, ha='right', va='top')
fig.tight_layout()
save(fig, 'word-embeddings', 'fit-by-count.svg')
