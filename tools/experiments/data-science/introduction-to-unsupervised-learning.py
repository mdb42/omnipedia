"""Numbers for the Library article introduction-to-unsupervised-learning.

Data: the wine data (Aeberhard and Forina; scikit-learn's load_wine), 178 wines, 13 measurements,
with the cultivar set aside and used only afterwards, to check what was found.

1. Clustering: k-means (k-means++ starts, n_init = 20, random_state = 0) with k = 3 on raw and on
   standardized inputs (sample SD); the cross-tabulation of clusters against cultivars and the
   adjusted Rand index (ARI).
2. Choosing k without labels: within-cluster sum of squares and mean silhouette (Rousseeuw, 1987)
   for k = 2 to 8 on the standardized data (n_init = 1000 here: with 20 starts k-means stops at
   local optima for k = 2 and k >= 4, which overstates the WCSS), and the silhouette of one wine worked out from its
   average distances.
3. Dimension reduction: the share of variance in the first two principal components, and the
   ARI of k-means run on those two components alone.
4. Outliers: the distance from each wine to its 5th nearest other wine in the standardized
   13-dimensional space; the largest values, the median, and the measurements that make the
   most extreme wine unusual (its largest standardized values).
5. Stability: k-means with k = 3 on 50 bootstrap resamples (seeds 0-49), ARI between each
   resample's clustering and the full-data clustering on the resampled wines.
Writes data/introduction-to-unsupervised-learning.json for tools/figures/introduction-to-unsupervised-learning.py.

Run: python tools/experiments/data-science/introduction-to-unsupervised-learning.py
"""
import os
import sys
import warnings

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.datasets import load_wine
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.metrics import silhouette_samples, silhouette_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402

warnings.filterwarnings('ignore')
np.set_printoptions(linewidth=160, suppress=True)
out = {}
w = load_wine()
X, y = w.data, w.target
names = [n.replace('od280/od315_of_diluted_wines', 'OD280/OD315').replace('_', ' ') for n in w.feature_names]
n, p = X.shape
Z = (X - X.mean(0)) / X.std(0, ddof=1)


def km(D, k, seed=0, n_init=20):
    return KMeans(k, n_init=n_init, random_state=seed).fit(D)


def relabel(lab, ref):
    """Rename clusters by the cultivar most common in each, for readable tables."""
    new = np.empty_like(lab)
    for c in np.unique(lab):
        new[lab == c] = np.bincount(ref[lab == c]).argmax()
    return new


# ---------------------------------------------------------------- 1. clustering
print('== 1. k-means, k = 3')
for nm, D in (('raw', X), ('standardized', Z)):
    lab = km(D, 3).labels_
    tab = np.array([[int(((lab == c) & (y == t)).sum()) for t in range(3)] for c in range(3)])
    print(f'  {nm}: ARI {ari(y, lab):.3f}; cluster sizes {np.bincount(lab).tolist()}')
    print('   rows clusters, columns cultivars 1-3:', tab.tolist())
    if nm == 'standardized':
        lab_std = lab
        agree = int((relabel(lab, y) == y).sum())
        print(f'   wines in a cluster whose majority cultivar is their own: {agree} of {n}')
sd = X.std(0, ddof=1)
print('  largest and smallest SDs:', {names[j]: round(float(sd[j]), 3) for j in (np.argmax(sd), np.argmin(sd))})

# ---------------------------------------------------------------- 2. choosing k
print('\n== 2. Choosing k on standardized data')
rows = []
for k in range(2, 9):
    f = km(Z, k, n_init=1000)
    s = silhouette_score(Z, f.labels_)
    rows.append({'k': k, 'wcss': f.inertia_, 'sil': s})
    print(f'  k = {k}: WCSS {f.inertia_:.1f}, mean silhouette {s:.3f}')
print('  total sum of squares (k = 1):', round(float((Z ** 2).sum()), 1))
out['choose'] = rows
sil = silhouette_samples(Z, lab_std)
Dm = cdist(Z, Z)
for j in (0, int(np.argmin(sil))):
    own = lab_std[j]
    a = Dm[j, (lab_std == own) & (np.arange(n) != j)].mean()
    bs = {int(c): Dm[j, lab_std == c].mean() for c in range(3) if c != own}
    b = min(bs.values())
    print(f'  wine {j + 1} (cultivar {y[j] + 1}): a = {a:.3f}, other clusters {[round(float(v), 3) for v in bs.values()]}, '
          f'b = {b:.3f}, s = {(b - a) / max(a, b):.3f} (sklearn {sil[j]:.3f})')
print(f'  silhouettes below 0: {(sil < 0).sum()}; mean by cluster',
      {int(c): round(float(sil[lab_std == c].mean()), 3) for c in range(3)})

# ---------------------------------------------------------------- 3. dimension reduction
print('\n== 3. Two principal components')
ev, V = np.linalg.eigh(np.corrcoef(X.T))
ev, V = ev[::-1], V[:, ::-1]
V[:, 0] *= np.sign(V[names.index('flavanoids'), 0])
V[:, 1] *= np.sign(V[names.index('color intensity'), 1])
T = Z @ V[:, :2]
print(f'  PVE of PC1 + PC2: {ev[:2].sum() / p:.4f}')
lab2 = km(T, 3).labels_
print(f'  k-means on 2 PCs: ARI {ari(y, lab2):.3f}; agreement with 13-D clustering ARI {ari(lab_std, lab2):.3f}')

# ---------------------------------------------------------------- 4. outliers
print('\n== 4. Distance to 5th nearest other wine')
Ds = np.sort(Dm, 1)[:, 5]          # column 0 is the wine itself
order = np.argsort(-Ds)
print(f'  median {np.median(Ds):.3f}, 90th pct {np.quantile(Ds, 0.9):.3f}')
for j in order[:5]:
    top = np.argsort(-np.abs(Z[j]))[:3]
    print(f'  wine {j + 1} (cultivar {y[j] + 1}): {Ds[j]:.3f}; largest |z|: ' +
          ', '.join(f'{names[t]} {Z[j, t]:+.2f} ({X[j, t]:g})' for t in top))
out['map'] = {'T': T, 'y': y, 'lab': relabel(lab_std, y), 'outlier': Ds, 'pve': ev[:2] / p}

# ---------------------------------------------------------------- 5. stability
print('\n== 5. Bootstrap stability, k = 3')
for nm, D in (('standardized', Z), ('raw', X)):
    full = km(D, 3).labels_
    vals = []
    for seed in range(50):
        idx = np.random.default_rng(seed).integers(0, n, n)
        vals.append(ari(full[idx], km(D[idx], 3, seed).labels_))
    print(f'  {nm}: median ARI {np.median(vals):.3f}, IQR {np.quantile(vals, 0.25):.3f}-{np.quantile(vals, 0.75):.3f}, min {min(vals):.3f}')
for k in (2, 4, 5):
    full = km(Z, k).labels_
    vals = [ari(full[idx], km(Z[idx], k, s).labels_)
            for s, idx in ((s, np.random.default_rng(s).integers(0, n, n)) for s in range(50))]
    print(f'  standardized, k = {k}: median ARI {np.median(vals):.3f}, IQR {np.quantile(vals, 0.25):.3f}-{np.quantile(vals, 0.75):.3f}')

save('introduction-to-unsupervised-learning', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from collections import Counter  # noqa: E402


def r1(v, d=1):
    """Round half up at d decimals (for asserts on printed values)."""
    from decimal import ROUND_HALF_UP, Decimal
    return float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# Worked problem 1: the best WCSS never rises with k; how far a few starts fall short of it
print('  WP1: WCSS for k = 2..8 with 1, 20 and 1,000 starts (random_state 0)')
best, w20, w1 = {}, {}, {}
for k in range(2, 9):
    best[k] = km(Z, k, n_init=1000).inertia_
    w20[k] = km(Z, k, n_init=20).inertia_
    w1[k] = km(Z, k, n_init=1).inertia_
    print(f'    k = {k}: 1 start {w1[k]:.1f}, 20 starts {w20[k]:.1f}, 1,000 starts {best[k]:.1f}, '
          f'20-start excess {w20[k] - best[k]:.1f}')
assert all(best[k + 1] < best[k] for k in range(2, 8))
assert all(w20[k] >= best[k] - 1e-9 for k in range(2, 9))
assert all(w20[k + 1] < w20[k] for k in range(2, 8)) and all(w1[k + 1] < w1[k] for k in range(2, 8))
assert abs(w20[3] - best[3]) < 1e-6
assert [r1(w20[k]) for k in (4, 5, 6, 7, 8)] == [1174.1, 1102.3, 1038.6, 981.4, 939.3]
assert r1(w20[4] - best[4]) == 5.4 and r1(w20[8] - best[8]) == 17.5
assert [r1(w1[k]) for k in (4, 6)] == [1190.5, 1094.0]
# Proof check on the data: splitting one point off a cluster lowers its WCSS by at least |x - mean|^2
lab3 = km(Z, 3).labels_
C0 = Z[lab3 == 0]
x0 = C0[0]
old = ((C0 - C0.mean(0)) ** 2).sum()
rest = C0[1:]
new = ((rest - rest.mean(0)) ** 2).sum()
drop = ((x0 - C0.mean(0)) ** 2).sum()
print(f'    split check: cluster WCSS {old:.3f}, after removing one point {new:.3f}, bound {old - drop:.3f}')
assert new <= old - drop + 1e-9

# Worked problem 2: why k = 2 is unstable
print('  WP2: k = 2, which cultivar shares a cluster with cultivar 2')
full2 = km(Z, 2).labels_
tab2 = np.array([[int(((full2 == c) & (y == t)).sum()) for t in range(3)] for c in range(2)])
tab2 = tab2[np.argsort(-tab2[:, 0])]
print('    full data, rows clusters, columns cultivars:', tab2.tolist())
assert tab2.tolist() == [[59, 54, 0], [0, 17, 48]]
kinds, by = Counter(), {'2 with 1': [], '2 with 3': []}
for s in range(50):
    idx = np.random.default_rng(s).integers(0, n, n)
    lab = km(Z[idx], 2, s).labels_
    yy = y[idx]
    maj = [int(np.bincount(lab[yy == t], minlength=2).argmax()) for t in range(3)]
    key = '2 with 1' if maj[1] == maj[0] != maj[2] else ('2 with 3' if maj[1] == maj[2] != maj[0] else 'other')
    kinds[key] += 1
    if key in by:
        by[key].append(ari(full2[idx], lab))
print('    bootstrap partitions:', dict(kinds))
med = {kk: float(np.median(v)) for kk, v in by.items()}
print('    median ARI with the full-data clustering:', {kk: round(v, 3) for kk, v in med.items()})
assert kinds == Counter({'2 with 1': 27, '2 with 3': 23})
assert r1(med['2 with 1'], 3) == 0.977 and r1(med['2 with 3'], 3) == 0.406

# Worked problem 3: the outlier list against the neighbor rank
print('  WP3: five most isolated wines by distance to the k-th nearest other wine')
Dsort = np.sort(Dm, 1)
base5 = set((np.argsort(-Dsort[:, 5])[:5] + 1).tolist())
tops = {}
for k in range(1, 11):
    tops[k] = (np.argsort(-Dsort[:, k])[:5] + 1).tolist()
    print(f'    k = {k}: {tops[k]} (shared with k = 5: {len(base5 & set(tops[k]))})')
assert base5 == {122, 70, 96, 74, 111}
assert all(set(tops[k]) == base5 for k in range(3, 9))
assert set(tops[1]) == {74, 122, 60, 111, 97} and set(tops[2]) == {122, 111, 74, 159, 97}
D_ = Dm.copy()
np.fill_diagonal(D_, np.inf)
nn = {wn: [(int(i) + 1, r1(D_[wn - 1, i], 3)) for i in np.argsort(D_[wn - 1])[:2]] for wn in (70, 96)}
print('    two nearest other wines of 70 and 96:', nn)
assert nn == {70: [(79, 2.752), (96, 3.328)], 96: [(79, 2.971), (70, 3.328)]}
mg = names.index('magnesium')
print('    magnesium of wines 70, 79, 96:', X[[69, 78, 95], mg].tolist(), 'largest four:', np.sort(X[:, mg])[-4:].tolist())
assert X[[69, 78, 95], mg].tolist() == [151.0, 136.0, 162.0]
assert np.sort(X[:, mg])[-4:].tolist() == [136.0, 139.0, 151.0, 162.0]
# silhouette range: |b - a| <= max(a, b) for nonnegative a, b
assert np.all(np.abs(sil) <= 1)
print('  review pass: all asserts passed')
