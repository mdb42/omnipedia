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

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402

from scipy.linalg import subspace_angles  # noqa: E402


def rh(v, d):
    """Round half up at d decimals."""
    return float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# scikit-learn's default solver on these data (version-dependent; 'covariance_eigh' was added in 1.5)
import sklearn  # noqa: E402

solver = PCA().fit(StandardScaler().fit_transform(X))._fit_svd_solver
print(f'  scikit-learn {sklearn.__version__}: svd_solver="auto" chose {solver!r} for a {n} x {p} matrix')
assert solver == 'covariance_eigh'
# the reconstruction identity behind the "variance kept + error" decomposition, per instance
assert np.allclose((Z ** 2).sum(1), (T ** 2).sum(1))

# Worked problem 1: Pearson's line against the two regression lines (two standardized inputs)
print('  WP1: closest line versus regression lines, total phenols (x) and flavanoids (y), standardized')
zx, zy = Z2[:, 0], Z2[:, 1]


def perp_var(theta):
    """Variance of the perpendicular distances from the points to the line through 0 at angle theta."""
    return float(np.var(-np.sin(theta) * zx + np.cos(theta) * zy, ddof=1))


def vert_var(slope):
    return float(np.var(zy - slope * zx, ddof=1))


lines = {'PC1': 1.0, 'y on x': r, 'x on y': 1 / r}
wp1 = {}
for nm, b in lines.items():
    th = np.arctan(b)
    wp1[nm] = (perp_var(th), vert_var(b))
    print(f'    {nm}: slope {b:.4f}, angle {np.degrees(th):.2f} deg, mean squared perpendicular distance {wp1[nm][0]:.4f}, '
          f'vertical {wp1[nm][1]:.4f}')
assert rh(wp1['PC1'][0], 4) == 0.1354 and abs(wp1['PC1'][0] - (1 - r)) < 1e-12
assert abs(wp1['y on x'][0] - (1 - r ** 2) / (1 + r ** 2)) < 1e-12 and rh(wp1['y on x'][0], 4) == 0.1445
assert abs(wp1['y on x'][1] - (1 - r ** 2)) < 1e-12 and rh(wp1['y on x'][1], 4) == 0.2525
assert abs(wp1['PC1'][1] - 2 * (1 - r)) < 1e-12 and rh(wp1['PC1'][1], 4) == 0.2709
assert rh(1 / r, 4) == 1.1567 and rh(wp1['x on y'][1], 4) == 0.3378 and rh(np.degrees(np.arctan(r)), 2) == 40.85
grid = np.linspace(0, np.pi, 100001)
pv = np.array([1 - r * np.sin(2 * t) for t in grid])          # closed form of perp_var
assert abs(grid[pv.argmin()] - np.pi / 4) < 1e-4

# Worked problem 2: covariance-matrix PCA when proline is recorded in grams per liter
print('  WP2: covariance PCA, proline in mg/L against g/L; correlation PCA in both')
Xg = X.copy()
Xg[:, -1] = Xg[:, -1] / 1000
wp2 = {}
for nm, D in (('mg/L', X), ('g/L', Xg)):
    S = np.cov(D.T)
    e, U = np.linalg.eigh(S)
    e, U = e[::-1], U[:, ::-1]
    top1 = int(np.argmax(np.abs(U[:, 0])))
    top2 = int(np.argmax(np.abs(U[:, 1])))
    share = np.diag(S) / np.trace(S)
    wp2[nm] = {'pve': e[:2] / e.sum(), 'top1': (names[top1], abs(U[top1, 0])), 'top2': (names[top2], abs(U[top2, 1])),
               'share_mg': share[names.index('magnesium')], 'R': np.corrcoef(D.T)}
    print(f'    {nm}: PVE {np.round(e[:2] / e.sum(), 4).tolist()}, PC1 mostly {names[top1]} ({abs(U[top1, 0]):.4f}), '
          f'PC2 mostly {names[top2]} ({abs(U[top2, 1]):.4f}); magnesium share of total variance {wp2[nm]["share_mg"]:.4f}')
assert wp2['g/L']['top1'][0] == 'magnesium' and rh(wp2['g/L']['top1'][1], 4) == 0.9989
assert wp2['g/L']['top2'][0] == 'alcalinity of ash' and rh(wp2['g/L']['top2'][1], 4) == 0.9739
assert [rh(v, 4) for v in wp2['g/L']['pve']] == [0.9091, 0.0514] and rh(wp2['g/L']['share_mg'], 4) == 0.9071
assert wp2['mg/L']['top1'][0] == 'proline' and wp2['mg/L']['top2'][0] == 'magnesium'
Sg = np.cov(Xg.T)
eg, Ug = np.linalg.eigh(Sg)
Ug = Ug[:, ::-1]
pro_share = Sg[-1, -1] / np.trace(Sg)
print(f'    g/L: proline share of total variance {pro_share:.4f}, |weights| on PC1, PC2 {abs(Ug[-1, 0]):.3f}, {abs(Ug[-1, 1]):.3f}')
assert rh(pro_share * 100, 2) == 0.04 and rh(abs(Ug[-1, 0]), 3) == 0.009 and rh(abs(Ug[-1, 1]), 3) == 0.039
assert rh(sd[-1] ** 2 / 1e6, 3) == 0.099 and rh(sd[-1] ** 2, 1) == 99166.7
assert np.abs(wp2['mg/L']['R'] - wp2['g/L']['R']).max() < 1e-12      # correlation PCA unchanged

# Worked problem 3: one data-entry error (wine 1's proline recorded ten times too large)
print('  WP3: wine 1 proline 1065 -> 10650, correlation-matrix PCA')
Xe = X.copy()
Xe[0, -1] *= 10
Ze = (Xe - Xe.mean(0)) / Xe.std(0, ddof=1)
ee, Ve = np.linalg.eigh(np.corrcoef(Xe.T))
ee, Ve = ee[::-1], Ve[:, ::-1]
ang = np.degrees(subspace_angles(V[:, :2], Ve[:, :2]))
kp = int(np.argmax(np.abs(Ve[-1, :])))
Te = Ze @ Ve
share1 = Te[0, kp] ** 2 / (Te[:, kp] ** 2).sum()
rmax_before = np.abs(R[-1, :-1]).max()
rmax_after = np.abs(np.corrcoef(Xe.T)[-1, :-1]).max()
print(f'    wine 1 standardized proline {Ze[0, -1]:.2f}, its share of proline variance {Ze[0, -1] ** 2 / (n - 1):.3f}')
print(f'    largest |correlation| of proline with another input {rmax_before:.3f} -> {rmax_after:.3f}')
print(f'    eigenvalues 1-3 {ee[:3].round(3).tolist()}, PVE of two {ee[:2].sum() / p:.4f}; '
      f'angles between the old and new PC1-PC2 planes {ang.round(2).tolist()} deg')
print(f'    |proline loading| on PC1 {abs(V[-1, 0]):.3f} -> {abs(Ve[-1, 0]):.3f}; largest now on PC{kp + 1} '
      f'({abs(Ve[-1, kp]):.3f}), where wine 1 has score {abs(Te[0, kp]):.2f} and {share1:.3f} of the sum of squares')
assert rh(Ze[0, -1], 2) == 12.22 and rh(Ze[0, -1] ** 2 / (n - 1), 3) == 0.843
assert rh(rmax_before, 3) == 0.644 and rh(rmax_after, 3) == 0.353
assert [rh(v, 3) for v in ee[:3]] == [4.502, 2.304, 1.435] and rh(ee[:2].sum() / p, 4) == 0.5236
assert [rh(v, 2) for v in sorted(ang, reverse=True)] == [8.72, 1.2]
assert rh(abs(V[-1, 0]), 3) == 0.287 and rh(abs(Ve[-1, 0]), 3) == 0.174
assert kp == 5 and rh(abs(Ve[-1, kp]), 3) == 0.652 and rh(abs(Te[0, kp]), 2) == 7.53 and rh(share1, 2) == 0.44
print('  review pass: all asserts passed')

# ---------------------------------------------------------------- page check (Dec 2026)
# Appended in the Machine Learning revision: asserts the numbers the page prints from sections 1 to 7,
# rounded as printed (half up, from unrounded values), plus the eigenvalue drops and the condition numbers.
print('\n== Page check (Dec 2026)')
assert (n, p) == (178, 13) and [int((y == c).sum()) for c in range(3)] == [59, 71, 48]
assert p * (p - 1) // 2 == 78
# 1. two inputs
assert [rh(v, 4) for v in (mu[i_tp], mu[i_fl], sd[i_tp], sd[i_fl])] == [2.2951, 2.0293, 0.6259, 0.9989]
assert rh(r, 4) == 0.8646 and rh(r, 3) == 0.865
assert [rh(v, 4) for v in ev2] == [1.8646, 0.1354] and [rh(v, 3) for v in ev2] == [1.865, 0.135]
assert rh(ev2[0] / 2 * 100, 1) == 93.2 and rh(ev2[1] / 2 * 100, 1) == 6.8
assert abs(varproj[0] - 1) < 1e-12 and abs(varproj[45] - ev2[0]) < 1e-12 and abs(varproj[135] - ev2[1]) < 1e-12
assert list(xw) == [2.8, 3.06] and [rh(v, 4) for v in zw] == [0.8067, 1.0319]
assert [rh(v, 4) for v in sc] == [1.3001, 0.1592] and [rh(v, 2) for v in sc] == [1.3, 0.16]
assert [rh(v, 4) for v in scores2.var(0, ddof=1)] == [1.8646, 0.1354] and abs(np.corrcoef(scores2.T)[0, 1]) < 1e-12
# 2. all thirteen
assert [rh(v, 3) for v in ev] == [4.706, 2.497, 1.446, 0.919, 0.853, 0.642, 0.551, 0.348, 0.289, 0.251, 0.226, 0.169, 0.103]
assert abs(ev.sum() - 13) < 1e-12
assert [rh(v, 3) for v in pve[:5]] == [0.362, 0.192, 0.111, 0.071, 0.066]
assert [rh(v, 3) for v in cum[:5]] == [0.362, 0.554, 0.665, 0.736, 0.802]
assert [rh(cum[j] * 100, 1) for j in (1, 4, 7)] == [55.4, 80.2, 92.0]
assert [rh(pve[j] * 100, 1) for j in (0, 1, 12)] == [36.2, 19.2, 0.8]
assert int((ev > 1).sum()) == 3 and [int(np.argmax(cum >= t) + 1) for t in (0.7, 0.8, 0.9)] == [4, 5, 8]
assert sorted(round(float(R[jf, j]), 3) for j in range(p) if j != jf and abs(R[jf, j]) > 0.65) == [0.653, 0.787, 0.865]
table = {'alcohol': (0.144, 0.484, 0.313, 0.764), 'malic acid': (-0.245, 0.225, -0.532, 0.355),
         'ash': (-0.002, 0.316, -0.004, 0.499), 'alcalinity of ash': (-0.239, -0.011, -0.519, -0.017),
         'magnesium': (0.142, 0.300, 0.308, 0.473), 'total phenols': (0.395, 0.065, 0.856, 0.103),
         'flavanoids': (0.423, -0.003, 0.917, -0.005), 'nonflavanoid phenols': (-0.299, 0.029, -0.648, 0.045),
         'proanthocyanins': (0.313, 0.039, 0.680, 0.062), 'color intensity': (-0.089, 0.530, -0.192, 0.837),
         'hue': (0.297, -0.279, 0.644, -0.441), 'OD280/OD315': (0.376, -0.164, 0.816, -0.260),
         'proline': (0.287, 0.365, 0.622, 0.577)}
for j, nm in enumerate(names):
    assert tuple(rh(v, 3) for v in (V[j, 0], V[j, 1], corr[j, 0], corr[j, 1])) == table[nm], nm
assert sorted(nm for j, nm in enumerate(names) if corr[j, 0] > 0.8) == ['OD280/OD315', 'flavanoids', 'total phenols']
assert abs((corr[:, 0] ** 2).sum() - ev[0]) < 1e-12
drops = -np.diff(ev)
print('  eigenvalue drops', [rh(v, 3) for v in drops])
assert [rh(v, 2) for v in drops[:3]] == [2.21, 1.05, 0.53] and rh(drops[3:].max(), 2) == 0.21
# 3. SVD (U was reused by worked problem 2, so the decomposition is recomputed)
U3, d3, _ = np.linalg.svd(Z, full_matrices=False)
assert [rh(v, 3) for v in d3[:3]] == [28.861, 21.023, 15.999] and rh(d3[-1], 3) == 4.278
assert np.abs(d3 ** 2 / (n - 1) - ev).max() < 1e-12
assert np.abs(U3 * d3 * np.sign(((U3 * d3) * T).sum(0)) - T).max() < 1e-13
kappa = d3[0] / d3[-1]
print(f'  condition number of Z {kappa:.3f}; of Z^T Z {kappa ** 2:.2f}; eigenvalue ratio {ev[0] / ev[-1]:.2f}')
assert rh(kappa, 2) == 6.75 and rh(kappa ** 2, 1) == 45.5 and abs(kappa ** 2 - ev[0] / ev[-1]) < 1e-9
# 4. reconstruction
for M, val in ((2, 0.4459), (5, 0.1984)):
    Zm = T[:, :M] @ V[:, :M].T
    assert rh(((Z - Zm) ** 2).sum() / tss, 4) == val and abs(((Z - Zm) ** 2).sum() / tss - (1 - cum[M - 1])) < 1e-12
assert rh(cum[1], 4) == 0.5541
# 5. unscaled
var = sd ** 2
assert rh(var[-1], 1) == 99166.7 and rh(var[4], 1) == 204.0 and np.sort(var)[-3] < 11.2 and rh(np.sort(var)[-3], 1) == 11.2
assert rh(var[-1] / var.sum() * 100, 2) == 99.77
assert rh(pu.explained_variance_ratio_[0] * 100, 1) == 99.8 and rh(pu.explained_variance_ratio_[1] * 100, 2) == 0.17
assert rh(abs(pu.components_[0, -1]), 4) == 0.9998 and int(np.argmax(np.abs(pu.components_[1]))) == 4
# 6. scikit-learn
assert [rh(v, 4) for v in ps.explained_variance_[:3]] == [4.7324, 2.5111, 1.4542] and rh(n / (n - 1), 5) == 1.00565
assert np.allclose(ps.explained_variance_ / ev, n / (n - 1)) and rh(ps.explained_variance_.sum(), 3) == 13.073
assert [rh(v, 4) for v in ps.explained_variance_ratio_[:3]] == [0.362, 0.1921, 0.1112]
assert [int(np.sign(ps.components_[k] @ V[:, k])) for k in (0, 1)] == [1, 1]
# 7. cultivar means
assert [[rh(v, 2) for v in T[y == c, :2].mean(0)] for c in range(3)] == [[2.28, 0.97], [-0.04, -1.64], [-2.74, 1.24]]
# k-means (k = 3, k-means++ starts, n_init = 20, random_state = 0, as introduction-to-unsupervised-learning runs it)
# on the first two correlation-matrix component scores, against the cultivars (used only to check the clustering)
from sklearn.cluster import KMeans  # noqa: E402
from sklearn.metrics import adjusted_rand_score  # noqa: E402

ari2 = adjusted_rand_score(y, KMeans(3, n_init=20, random_state=0).fit(T[:, :2]).labels_)
print(f'  k-means, k = 3, on the first two scores: ARI with the cultivars {ari2:.3f}')
assert rh(ari2, 3) == 0.895
print('  page check: all asserts passed')
