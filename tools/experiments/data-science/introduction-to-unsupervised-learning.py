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
6. Appended checks (Dec 2026): the PCA shares and cultivar means, the WCSS drops, the raw clusters as proline
   bands, the isolated wines on the map, resample-by-resample stability counts, and every headline number as printed.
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
# (independent review) the 20-start full-data clustering is not the best k = 2 partition
fb = km(Z, 2, n_init=1000)
tabb = np.array([[int(((fb.labels_ == c) & (y == t)).sum()) for t in range(3)] for c in range(2)])
tabb = tabb[np.argsort(-tabb[:, 0])]
f20 = km(Z, 2)
print(f'    best of 1,000 starts: WCSS {fb.inertia_:.3f}, {tabb.tolist()}; 20 starts: WCSS {f20.inertia_:.3f}; '
      f'ARI between them {ari(fb.labels_, f20.labels_):.3f}')
assert tabb.tolist() == [[59, 28, 0], [0, 43, 48]]
assert r1(fb.inertia_, 2) == 1649.44 and r1(f20.inertia_, 2) == 1649.69 and r1(ari(fb.labels_, f20.labels_), 3) == 0.498
# 2,000 single starts: local minima by how many cultivar 2 wines share the cluster of cultivar 3
fam = {}
for s in range(2000):
    f = km(Z, 2, s, n_init=1)
    c3 = np.bincount(f.labels_[y == 2], minlength=2).argmax()
    cut = int(((f.labels_ == c3) & (y == 1)).sum())
    fam[cut] = min(fam.get(cut, np.inf), f.inertia_)
near = {c: v for c, v in fam.items() if v <= fb.inertia_ * 1.004}
print('    local minima within 0.4% of the best WCSS, by cultivar 2 wines with cultivar 3:',
      {c: round(float(v), 2) for c, v in sorted(near.items())})
assert sorted(near) == [17, 20, 21, 22, 23, 28, 33, 39, 40, 42, 43, 45, 46]
assert r1(max(near.values()), 2) == 1655.88 and r1(min(near.values()), 2) == 1649.44
assert all(v > 1.1 * fb.inertia_ for c, v in fam.items() if c not in near)
# stability measured against the best full-data partitions instead of the 20-start ones
print('    bootstrap stability against the best-of-1,000 full-data clustering:')
stab_best = {}
for k in (2, 3, 4, 5):
    ref = km(Z, k, n_init=1000).labels_
    v = [ari(ref[idx], km(Z[idx], k, s).labels_)
         for s, idx in ((s, np.random.default_rng(s).integers(0, n, n)) for s in range(50))]
    stab_best[k] = (float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75)))
    print(f'      k = {k}: median {stab_best[k][0]:.3f}, IQR {stab_best[k][1]:.3f}-{stab_best[k][2]:.3f}')
assert [r1(stab_best[k][0], 3) for k in (2, 3, 4, 5)] == [0.652, 0.945, 0.806, 0.719]
assert r1(stab_best[2][1], 3) == 0.530 and r1(stab_best[2][2], 3) == 0.906
# lower WCSS found with more starts (the table's values are best found, not proven minima)
more = {4: km(Z, 4, 7, n_init=300), 6: km(Z, 6, 7, n_init=300), 8: km(Z, 8, 1832, n_init=1)}
for k, f in more.items():
    print(f'    k = {k}: WCSS {f.inertia_:.2f} (table {best[k]:.1f}), mean silhouette {silhouette_score(Z, f.labels_):.3f}')
assert [r1(more[k].inertia_, 2) for k in (4, 6, 8)] == [1168.61, 1033.31, 919.53]
assert all(more[k].inertia_ < best[k] for k in (4, 6, 8))
assert [r1(silhouette_score(Z, more[k].labels_), 3) for k in (4, 6, 8)] == [0.258, 0.199, 0.206]
assert r1(f20.inertia_ - fb.inertia_, 2) == 0.25 and r1(100 * (f20.inertia_ - fb.inertia_) / fb.inertia_, 3) == 0.015
# the drop after k = 3 is under a third of the drop to k = 3, for 1, 20 and 1,000 starts
tss = float((Z ** 2).sum())
for seq in (w1, w20, best):
    assert seq[3] - seq[4] < (seq[2] - seq[3]) / 3
sd2 = {k: (tss if k == 2 else best[k - 1]) - 2 * best[k] + best[k + 1] for k in (2, 3)}
print(f'    second differences of the best WCSS: k = 2 {sd2[2]:.1f}, k = 3 {sd2[3]:.1f}')
assert r1(sd2[2], 0) == 273 and r1(sd2[3], 0) == 277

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
# silhouette range: |b - a| <= max(a, b) for nonnegative a, b; scikit-learn gives a one-point cluster s = 0
assert np.all(np.abs(sil) <= 1)
toy = np.array([[0.0], [0.1], [0.2], [5.0]])
assert silhouette_samples(toy, np.array([0, 0, 0, 1]))[3] == 0
# masking rule: a member of a group of g points has g - 1 others, so its k-th neighbor leaves the group iff k >= g
assert set(tops[3]) == base5 and not ({70, 96} <= set(tops[2]))
print('  review pass: all asserts passed')

# ---------------------------------------------------------------- revision checks (Dec 2026)
print('\n== Revision checks (Dec 2026)')

# share of the total variance in each of the first two components (correlation-matrix PCA)
pve = ev[:2] / p
print(f'  PVE of PC1 and PC2: {pve[0]:.4f}, {pve[1]:.4f}')
assert [r1(100 * v, 1) for v in pve] == [36.2, 19.2] and r1(100 * pve.sum(), 1) == 55.4
# cultivar means on the first component: cultivar 2 lies between the other two
pc1 = [float(T[y == c, 0].mean()) for c in range(3)]
print('  mean PC1 score by cultivar:', [round(v, 2) for v in pc1])
assert pc1[0] > pc1[1] > pc1[2] and [r1(v, 2) for v in pc1] == [2.28, -0.04, -2.74]

# drops in the best WCSS from k - 1 to k clusters (k = 1: the total sum of squares), from unrounded values
drops = {k: (tss if k == 2 else best[k - 1]) - best[k] for k in range(2, 9)}
print('  drops in the best WCSS:', {k: round(float(v), 3) for k, v in drops.items()})
assert [r1(v, 0) for v in drops.values()] == [652, 379, 102, 74, 62, 61, 50]
assert r1(tss, 1) == 2301.0
# the 20-start excess over the best WCSS does not rise at every step; it is largest at k = 8
exc = {k: w20[k] - best[k] for k in range(2, 9)}
assert exc[6] < exc[5] and max(exc, key=exc.get) == 8

# the raw-data clustering is three bands of proline
pr = names.index('proline')
lab_raw = km(X, 3).labels_
lab_pro = km(X[:, [pr]], 3).labels_
bands = sorted((float(X[lab_raw == c, pr].min()), float(X[lab_raw == c, pr].max())) for c in range(3))
print(f'  raw k = 3 against k-means on proline alone: ARI {ari(lab_raw, lab_pro):.3f}; proline ranges {bands}')
assert ari(lab_raw, lab_pro) == 1.0 and bands == [(278.0, 590.0), (600.0, 937.0), (970.0, 1680.0)]

# the five most isolated wines on the two-component map
share = (T ** 2).sum(1) / (Z ** 2).sum(1)      # share of squared standardized distance from the mean in the PC1-PC2 plane
D2 = np.sort(cdist(T, T), 1)[:, 5]              # distance to the 5th nearest other wine on the map
top5 = [int(j) for j in order[:5]]
rank2 = {j: int((D2 > D2[j]).sum()) + 1 for j in top5}
print(f'  share in the plane: median {np.median(share):.3f}; five most isolated wines (13-D):',
      {j + 1: (round(float(share[j]), 3), rank2[j]) for j in top5}, '(share, rank of map distance of 178)')
assert [j + 1 for j in top5] == [122, 70, 96, 74, 111]
assert r1(np.median(share), 3) == 0.599 and [r1(share[j], 3) for j in top5] == [0.049, 0.190, 0.204, 0.229, 0.149]
assert [rank2[j] for j in top5] == [114, 62, 61, 72, 73]
# wine 79's magnesium, 136, is the fourth highest and not tied
assert (X[:, mg] > 136).sum() == 3 and (X[:, mg] == 136).sum() == 1

# bootstrap stability: the stored medians, and paired tests over the 50 resamples (unit: resample, seeds 0-49)
idxs = [np.random.default_rng(s).integers(0, n, n) for s in range(50)]


def stab(D, k, ref):
    return np.array([ari(ref[idx], km(D[idx], k, s).labels_) for s, idx in enumerate(idxs)])


S20 = {k: stab(Z, k, km(Z, k).labels_) for k in (2, 3, 4, 5)}
SB = {k: stab(Z, k, km(Z, k, n_init=1000).labels_) for k in (2, 3, 4, 5)}
Sraw = stab(X, 3, km(X, 3).labels_)
assert [r1(np.median(S20[k]), 3) for k in (2, 3, 4, 5)] == [0.748, 0.945, 0.750, 0.708]
assert [r1(np.median(SB[k]), 3) for k in (2, 3, 4, 5)] == [0.652, 0.945, 0.806, 0.719]
assert r1(np.median(Sraw), 3) == 0.982 and r1(Sraw.min(), 3) == 0.381 and r1(S20[3].min(), 3) == 0.828
fam = [('k=3 vs 2, 20-start ref', S20[3], S20[2]), ('k=3 vs 4, 20-start ref', S20[3], S20[4]),
       ('k=3 vs 5, 20-start ref', S20[3], S20[5]), ('k=3 vs 2, best ref', SB[3], SB[2]),
       ('k=3 vs 4, best ref', SB[3], SB[4]), ('k=3 vs 5, best ref', SB[3], SB[5]),
       ('raw vs standardized, k=3', Sraw, S20[3])]
# Resamples of one dataset are not independent samples: these counts describe the bootstrap distribution and carry
# no p-value, whose size would depend on the number of resamples.
for nm, a, b in fam:
    d = a - b
    print(f'    {nm}: first higher {(d > 0).sum()}, lower {(d < 0).sum()}, tied {(d == 0).sum()}')
d = Sraw - S20[3]
assert ((d > 0).sum(), (d < 0).sum(), (d == 0).sum()) == (28, 17, 5)
d = S20[3] - S20[2]
assert ((d > 0).sum(), (d < 0).sum(), (d == 0).sum()) == (33, 13, 4)
print('  revision checks: all asserts passed')

# headline numbers of sections 1-5 and the worked problems, rounded as the page prints them
tab_of = lambda lab: sorted([int(((lab == c) & (y == t)).sum()) for t in range(3)] for c in range(3))
assert tab_of(lab_raw) == sorted([[46, 1, 0], [0, 50, 19], [13, 20, 29]])
assert tab_of(lab_std) == sorted([[59, 3, 0], [0, 65, 0], [0, 3, 48]])
# the raw clusters pair with the proline bands by size: 47 wines (cultivar 1 cluster) 970-1,680, 69 wines 278-590, 62 wines 600-937
assert sorted((int((lab_raw == c).sum()), float(X[lab_raw == c, pr].min())) for c in range(3)) == [(47, 970.0), (62, 600.0), (69, 278.0)]
assert r1(ari(y, lab_raw), 3) == 0.371 and r1(ari(y, lab_std), 3) == 0.897
rl = relabel(lab_std, y)
assert int((rl == y).sum()) == 172 and set(y[rl != y].tolist()) == {1}
assert r1(sd[pr], 1) == 314.9 and names[int(np.argmin(sd))] == 'nonflavanoid phenols' and r1(sd.min(), 3) == 0.124
assert [r1(r['wcss'], 1) for r in rows] == [1649.4, 1270.7, 1168.7, 1095.2, 1033.6, 972.1, 921.7]
assert [r1(r['sil'], 3) for r in rows] == [0.259, 0.285, 0.260, 0.233, 0.196, 0.202, 0.204]
for j, (a_, others, s_) in {0: (3.148, [5.707, 6.746], 0.448), 71: (4.763, [6.482, 4.655], -0.023)}.items():
    own = lab_std[j]
    aa = Dm[j, (lab_std == own) & (np.arange(n) != j)].mean()
    bb = [Dm[j, lab_std == c].mean() for c in range(3) if c != own]
    assert r1(aa, 3) == a_ and [r1(v, 3) for v in bb] == others and r1(sil[j], 3) == s_
assert int((sil < 0).sum()) == 7 and int(np.argmin(sil)) == 71 and y[71] == 1
assert r1(ari(y, lab2), 3) == 0.895 and r1(ari(lab_std, lab2), 3) == 0.932
assert r1(np.median(Ds), 3) == 2.302 and r1(np.quantile(Ds, 0.9), 3) == 3.246
assert [r1(Ds[j], 3) for j in top5] == [5.072, 4.826, 4.678, 4.396, 4.365]
ztab = {122: {'ash': 3.15, 'flavanoids': 3.05, 'alcalinity of ash': 2.70},
        70: {'magnesium': 3.59, 'ash': -2.25, 'nonflavanoid phenols': -1.78},
        96: {'magnesium': 4.36, 'proanthocyanins': 2.95},
        74: {'alcalinity of ash': 3.15, 'magnesium': 2.75},
        111: {'proanthocyanins': 3.48, 'ash': -1.99, 'alcohol': -1.90}}
for wn, zs in ztab.items():
    lead = [names[t] for t in np.argsort(-np.abs(Z[wn - 1]))[:len(zs)]]
    assert lead == list(zs) and all(r1(Z[wn - 1, names.index(nm)], 2) == v for nm, v in zs.items())
assert X[95, mg] == 162 and X[121, names.index('flavanoids')] == 5.08 and X[121, names.index('ash')] == 3.23
q = lambda v: [r1(np.quantile(v, 0.25), 3), r1(np.quantile(v, 0.75), 3)]
assert q(S20[3]) == [0.907, 0.983] and q(S20[2]) == [0.422, 0.977] and q(S20[4]) == [0.694, 0.802]
assert q(S20[5]) == [0.639, 0.776] and q(Sraw) == [0.945, 1.0]
assert [((SB[3] - SB[k]) > 0).sum() for k in (2, 4, 5)] == [38, 44, 50]
assert [((S20[3] - S20[k]) > 0).sum() for k in (4, 5)] == [49, 48]
# worked problem 1: the 20-start excess and the split check, as printed
assert [r1(exc[k], 1) for k in range(2, 9)] == [0.2, 0.0, 5.4, 7.1, 5.0, 9.3, 17.5]
assert (r1(old, 3), r1(new, 3), r1(old - drop, 3)) == (558.697, 529.963, 530.405)
assert tab_of(lab3)[0] == [0, 3, 48] and int((lab3 == 0).sum()) == 65 and set(y[lab3 == 0].tolist()) == {1}
# fix round: the five most isolated wines are all cultivar 2; 20 runs fall short for six of seven k;
# silhouette margins of k = 3 over k = 2 and k = 4; the share of wines a bootstrap sample leaves out on average
assert all(y[j] == 1 for j in top5)
assert sum(w20[k] - best[k] > 1e-6 for k in range(2, 9)) == 6
sil_k = {r['k']: r['sil'] for r in rows}
assert r1(sil_k[3] - sil_k[2], 3) == 0.026 and r1(sil_k[3] - sil_k[4], 3) == 0.025
assert r1((1 - 1 / n) ** n, 3) == 0.367 and n == 178
print('  headline numbers: all asserts passed')
