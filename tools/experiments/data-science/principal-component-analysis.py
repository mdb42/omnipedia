"""Numbers for the Library article principal-component-analysis.

Data: the wine data (Aeberhard and Forina; scikit-learn's load_wine), 178 wines, 13 measurements.
Standardization here divides by the sample standard deviation (n - 1), so the covariance matrix of
the standardized data is exactly the correlation matrix R.

1. Two inputs by hand: total phenols and flavanoids, standardized. Their correlation r, the 2 x 2
   correlation matrix, its eigenvalues 1 +- r and eigenvectors, the variance of the projection onto
   a direction at angle theta (for the figure), and the scores of one wine.
2. All 13 inputs: eigenvalues of R, proportion of variance explained (PVE), cumulative PVE, how
   many components the Kaiser rule and the 70/80/90 percent rules keep, the first two eigenvectors
   and the correlations between each input and the first two components.
3. The same through the SVD of the standardized data matrix: singular values, d^2 / (n - 1)
   against the eigenvalues, and the largest difference between the two sets of scores.
4. The reconstruction identity: residual sum of squares of the rank-M approximation over the total
   sum of squares equals 1 - cumulative PVE.
5. Without scaling: PVE of the first component and its weight on proline.
6. scikit-learn's PCA after StandardScaler (which divides by n): explained_variance_ is
   n / (n - 1) times the eigenvalues of R; the ratios are the same.
7. Cultivar means of the first two scores (the labels are used only to describe the picture).
Writes data/principal-component-analysis.json for tools/figures/principal-component-analysis.py.

Run: python tools/experiments/data-science/principal-component-analysis.py
"""
import os
import sys

import numpy as np
from sklearn.datasets import load_wine
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402

out = {}
w = load_wine()
X, y = w.data, w.target
names = [n.replace('od280/od315_of_diluted_wines', 'OD280/OD315').replace('_', ' ') for n in w.feature_names]
n, p = X.shape
mu, sd = X.mean(0), X.std(0, ddof=1)
Z = (X - mu) / sd


# ---------------------------------------------------------------- 1. two inputs
print('== 1. Total phenols and flavanoids')
i_tp, i_fl = names.index('total phenols'), names.index('flavanoids')
Z2 = Z[:, [i_tp, i_fl]]
r = np.corrcoef(Z2.T)[0, 1]
S2 = Z2.T @ Z2 / (n - 1)
ev2, V2 = np.linalg.eigh(S2)
ev2, V2 = ev2[::-1], V2[:, ::-1]
V2 = V2 * np.sign(V2[1, :])          # flavanoid entry positive in both columns
print(f'  means {mu[i_tp]:.4f}, {mu[i_fl]:.4f}; SDs {sd[i_tp]:.4f}, {sd[i_fl]:.4f}')
print(f'  r = {r:.4f}; S = {np.round(S2, 4).tolist()}')
print(f'  eigenvalues {ev2.round(4)} (1 + r = {1 + r:.4f}, 1 - r = {1 - r:.4f}); PVE {np.round(ev2 / 2, 4)}')
print(f'  eigenvectors (columns) {np.round(V2, 4).tolist()}')
theta = np.linspace(0, np.pi, 181)
varproj = [float(np.var(Z2 @ np.array([np.cos(t), np.sin(t)]), ddof=1)) for t in theta]
k = 0
xw = X[k, [i_tp, i_fl]]
zw = Z2[k]
sc = zw @ V2
print(f'  wine 1: total phenols {xw[0]}, flavanoids {xw[1]}; standardized {zw.round(4)}; scores {sc.round(4)}')
scores2 = Z2 @ V2
print(f'  score variances {scores2.var(0, ddof=1).round(4)}, score correlation {np.corrcoef(scores2.T)[0, 1]:.2e}')
out['two'] = {'r': r, 'ev': ev2, 'V': V2, 'Z': Z2, 'y': y, 'theta': theta, 'varproj': varproj,
              'wine': {'x': xw, 'z': zw, 'scores': sc}}

# ---------------------------------------------------------------- 2. all thirteen
print('\n== 2. All 13 inputs, correlation matrix PCA')
R = np.corrcoef(X.T)
ev, V = np.linalg.eigh(R)
ev, V = ev[::-1], V[:, ::-1]
# sign convention of the article: flavanoids positive on PC1, colour intensity positive on PC2
V[:, 0] *= np.sign(V[names.index('flavanoids'), 0])
V[:, 1] *= np.sign(V[names.index('color intensity'), 1])
pve = ev / p
cum = np.cumsum(pve)
print('  trace', R.trace())
jf = names.index('flavanoids')
print('  inputs with |r| > 0.65 to flavanoids:',
      {names[j]: round(float(R[jf, j]), 3) for j in range(p) if j != jf and abs(R[jf, j]) > 0.65})
print('  pairs of inputs:', p * (p - 1) // 2)
for j in range(p):
    print(f'  PC{j + 1}: eigenvalue {ev[j]:.3f}, PVE {pve[j]:.4f}, cumulative {cum[j]:.4f}')
print('  Kaiser (eigenvalue > 1) keeps', int((ev > 1).sum()))
for t in (0.7, 0.8, 0.9):
    print(f'  {int(t * 100)}% rule keeps', int(np.argmax(cum >= t) + 1))
corr = V[:, :3] * np.sqrt(ev[:3])
print('  input: v1, v2, corr with PC1, corr with PC2')
for j, nm in enumerate(names):
    print(f'    {nm:22s} {V[j, 0]:7.3f} {V[j, 1]:7.3f}   {corr[j, 0]:7.3f} {corr[j, 1]:7.3f}')
T = Z @ V
cc = np.array([np.corrcoef(Z[:, j], T[:, 0])[0, 1] for j in range(p)])
print('  check corr(z_j, score1) = v_j1 sqrt(l1): max diff', float(np.abs(cc - corr[:, 0]).max()))
print('  sum of squared correlations over inputs, PC1:', round(float((corr[:, 0] ** 2).sum()), 4))
print('  score variances first 3', T[:, :3].var(0, ddof=1).round(4))
out['all'] = {'names': names, 'ev': ev, 'pve': pve, 'cum': cum, 'V': V[:, :2], 'corr': corr[:, :2],
              'scores': T[:, :2], 'y': y}

# ---------------------------------------------------------------- 3. SVD
print('\n== 3. Through the SVD')
U, d, Vt = np.linalg.svd(Z, full_matrices=False)
print('  singular values', d.round(3))
print('  d^2/(n-1)', (d ** 2 / (n - 1)).round(3), 'max diff from eigenvalues', float(np.abs(d ** 2 / (n - 1) - ev).max()))
Tsvd = U * d
sgn = np.sign((Tsvd * T).sum(0))
print('  max |UD - ZV| after sign match', float(np.abs(Tsvd * sgn - T).max()))

# ---------------------------------------------------------------- 4. reconstruction
print('\n== 4. Reconstruction')
tss = (Z ** 2).sum()
for M in (1, 2, 3, 5):
    Zm = T[:, :M] @ V[:, :M].T
    rss = ((Z - Zm) ** 2).sum()
    print(f'  M = {M}: RSS/TSS {rss / tss:.4f}, 1 - cumPVE {1 - cum[M - 1]:.4f}')

# ---------------------------------------------------------------- 5. unscaled
print('\n== 5. Without scaling')
pu = PCA().fit(X)
print('  variances of inputs: proline', round(float(sd[-1] ** 2), 1), 'magnesium', round(float(sd[4] ** 2), 1),
      'next largest', round(float(np.sort(sd ** 2)[-3]), 3))
print('  share of total variance held by proline', round(float(sd[-1] ** 2 / (sd ** 2).sum()), 4))
print('  PVE', pu.explained_variance_ratio_[:3].round(5))
print('  PC1 weights: proline', round(float(abs(pu.components_[0, -1])), 4),
      'magnesium', round(float(abs(pu.components_[0, 4])), 4))
Tu = pu.transform(X)[:, :2]
out['unscaled'] = {'pve': pu.explained_variance_ratio_[:2], 'scores': Tu,
                   'w1': np.abs(pu.components_[0])}

# ---------------------------------------------------------------- 6. scikit-learn
print('\n== 6. scikit-learn PCA after StandardScaler')
ps = PCA().fit(StandardScaler().fit_transform(X))
print('  explained_variance_[:3]', ps.explained_variance_[:3].round(4), 'ratio to eigenvalues',
      (ps.explained_variance_[:3] / ev[:3]).round(5), 'n/(n-1)', round(n / (n - 1), 5))
print('  sum explained_variance_', round(float(ps.explained_variance_.sum()), 4))
print('  explained_variance_ratio_[:3]', ps.explained_variance_ratio_[:3].round(4))
print('  sklearn component signs vs article (PC1, PC2):',
      [int(np.sign(ps.components_[k] @ V[:, k])) for k in (0, 1)])

# ---------------------------------------------------------------- 7. cultivars on the map
print('\n== 7. Cultivar means of the first two scores')
for c in range(3):
    m = T[y == c, :2].mean(0)
    print(f'  cultivar {c + 1}: n {int((y == c).sum())}, mean scores {m.round(3)}')

save('principal-component-analysis', jsonable(out))
