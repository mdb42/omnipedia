"""Numbers for the Library article dbscan-outlier-detection.

1. A hand-sized example: twelve points in the plane, Eps = 1.5, MinPts = 4 (counting the point
   itself, as in Ester et al., 1996, and scikit-learn). Neighbourhood counts, core, border and
   noise points, the clusters, and how the one point that is a border point of both clusters is
   assigned under two processing orders.
2. Shapes: two interleaved half-moons and two concentric rings (scikit-learn make_moons and
   make_circles, 400 points, seed 742). Adjusted Rand index of k-means (k = 2, 10 starts,
   random_state 0) and of DBSCAN (MinPts = 4) at several Eps against the generating labels.
3. Old Faithful (dsdata.faithful): 272 eruptions, standardized. The sorted 3-nearest-neighbour
   distances (MinPts = 4) for the k-distance plot, DBSCAN at a range of Eps, the noise points of
   the chosen setting, and agreement with k-means. The share of squared Euclidean distance due to
   waiting time if the data are not standardized.
4. Varying density: two tight clusters close together and one diffuse cluster (seed 742). No
   single Eps separates the tight pair while keeping the diffuse cluster.
Writes data/dbscan-outlier-detection.json for tools/figures/dbscan-outlier-detection.py.

Run: python tools/experiments/data-science/dbscan-outlier-detection.py
"""
import os
import sys
import warnings

import numpy as np
from scipy.spatial.distance import cdist, pdist
from sklearn.cluster import DBSCAN, KMeans
from sklearn.datasets import make_circles, make_moons
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.neighbors import NearestNeighbors

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import faithful, jsonable, save  # noqa: E402

warnings.filterwarnings('ignore')
out = {}

# ---------------------------------------------------------------- 1. hand example
print('== 1. Twelve points, Eps = 1.5, MinPts = 4')
EPS, MINPTS = 1.5, 4
P = {'a': (1, 1), 'b': (2, 1), 'c': (1, 2), 'd': (2, 2), 'e': (0.2, 3), 'f': (5, 1), 'g': (6, 1),
     'h': (5, 2), 'i': (6, 2), 's': (3.5, 2), 'm': (-0.8, 4), 'n': (4, 4.5)}
lab = list(P)
A = np.array([P[k] for k in lab], float)
D = cdist(A, A)
nb = {k: [lab[j] for j in np.where(D[i] <= EPS + 1e-12)[0]] for i, k in enumerate(lab)}
core = {k for k in lab if len(nb[k]) >= MINPTS}
kind = {}
for k in lab:
    if k in core:
        kind[k] = 'core'
    elif any(q in core for q in nb[k]):
        kind[k] = 'border'
    else:
        kind[k] = 'noise'
for i, k in enumerate(lab):
    others = [f'{q} ({D[i, lab.index(q)]:.2f})' for q in nb[k] if q != k]
    print(f'  {k} {P[k]}: neighbourhood size {len(nb[k])}; others within Eps: {", ".join(others) or "none"} -> {kind[k]}')
for order_name, order in (('alphabetical', lab), ('f first', ['f', 'g', 'h', 'i'] + [k for k in lab if k not in 'fghi'])):
    idx = [lab.index(k) for k in order]
    L = DBSCAN(eps=EPS, min_samples=MINPTS).fit(A[idx]).labels_
    res = {order[j]: int(L[j]) for j in range(len(order))}
    print(f'  scikit-learn, {order_name} order: {res}')
print('  d(s, d) =', round(float(D[lab.index('s'), lab.index('d')]), 3), 'd(s, h) =', round(float(D[lab.index('s'), lab.index('h')]), 3),
      'd(m, e) =', round(float(D[lab.index('m'), lab.index('e')]), 3), 'd(e, c) =', round(float(D[lab.index('e'), lab.index('c')]), 3))
out['toy'] = {'labels': lab, 'xy': A, 'kind': [kind[k] for k in lab], 'eps': EPS}

# ---------------------------------------------------------------- 2. shapes
print('\n== 2. Moons and rings')
shapes = {}
for nm, (Xs, ys) in (('moons', make_moons(400, noise=0.07, random_state=742)),
                     ('rings', make_circles(400, noise=0.05, factor=0.45, random_state=742))):
    km = KMeans(2, n_init=10, random_state=0).fit(Xs).labels_
    print(f'  {nm}: k-means ARI {ari(ys, km):.3f}')
    for eps in (0.1, 0.15, 0.2, 0.25):
        dl = DBSCAN(eps=eps, min_samples=4).fit(Xs).labels_
        print(f'    Eps {eps}: DBSCAN ARI {ari(ys, dl):.3f}, clusters {dl.max() + 1}, noise {(dl == -1).sum()}')
    dl = DBSCAN(eps=0.2, min_samples=4).fit(Xs).labels_
    shapes[nm] = {'X': Xs, 'km': km, 'db': dl}
out['shapes'] = shapes

# ---------------------------------------------------------------- 3. Old Faithful
print('\n== 3. Old Faithful')
F = faithful()
m, s = F.mean(0), F.std(0, ddof=1)
print(f'  n {len(F)}; means {m.round(3)}, SDs {s.round(3)}')
dd = pdist(F, 'sqeuclidean')
dw = pdist(F[:, [1]], 'sqeuclidean')
print(f'  unscaled: share of total squared distance due to waiting time {dw.sum() / dd.sum():.4f}')
Z = (F - m) / s
kd = {}
for mp in (4, 8):
    d = NearestNeighbors(n_neighbors=mp).fit(Z).kneighbors(Z)[0][:, -1]   # column 0 is the point itself
    kd[mp] = np.sort(d)[::-1]
    print(f'  MinPts {mp}: {mp - 1}-NN distance, largest 10 {kd[mp][:10].round(3)}; median {np.median(d):.3f}; '
          f'95th pct {np.quantile(d, 0.95):.3f}')
rows = []
for eps in (0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5):
    L = DBSCAN(eps=eps, min_samples=4).fit(Z).labels_
    sizes = sorted(np.bincount(L[L >= 0]).tolist(), reverse=True)
    rows.append({'eps': eps, 'clusters': int(L.max() + 1), 'noise': int((L == -1).sum()), 'sizes': sizes})
    print(f'  Eps {eps}: clusters {L.max() + 1}, noise {(L == -1).sum()}, sizes {sizes}')
EPS_F = 0.35
L = DBSCAN(eps=EPS_F, min_samples=4).fit(Z).labels_
db = DBSCAN(eps=EPS_F, min_samples=4).fit(Z)
ncore = len(db.core_sample_indices_)
print(f'  chosen Eps {EPS_F}: core {ncore}, border {int((L >= 0).sum()) - ncore}, noise {(L == -1).sum()}')
for j in np.where(L == -1)[0]:
    d3 = NearestNeighbors(n_neighbors=4).fit(Z).kneighbors(Z[[j]])[0][0, -1]
    print(f'    noise: eruption {F[j, 0]} min, waiting {F[j, 1]} min, standardized {Z[j].round(2)}, 3-NN distance {d3:.3f}')
for c in range(L.max() + 1):
    print(f'    cluster {c}: n {(L == c).sum()}, mean eruption {F[L == c, 0].mean():.2f}, mean waiting {F[L == c, 1].mean():.1f}')
L03 = DBSCAN(eps=0.3, min_samples=4).fit(Z).labels_
small = np.argmin(np.bincount(L03[L03 >= 0]))
print('  Eps 0.3, smallest cluster members:', F[L03 == small].tolist())
print('  Eps 0.3 noise:', F[L03 == -1].tolist())
km = KMeans(2, n_init=10, random_state=0).fit(Z).labels_
keep = L >= 0
print(f'  k-means (k = 2) vs DBSCAN on the non-noise points: ARI {ari(km[keep], L[keep]):.4f}; '
      f'k-means cluster of the noise point(s): {km[~keep].tolist()}')
Zn = (F - m) / F.std(0)          # StandardScaler divides by the SD with n, not n - 1
for eps in (0.15, 0.35):
    Ln = DBSCAN(eps=eps, min_samples=4).fit(Zn).labels_
    print(f'  SD with divisor n, Eps {eps}: clusters {Ln.max() + 1}, noise {(Ln == -1).sum()}, '
          f'sizes {sorted(np.bincount(Ln[Ln >= 0]).tolist(), reverse=True)}')
for mp in (3, 4, 6, 8):
    Lm = DBSCAN(eps=EPS_F, min_samples=mp).fit(Z).labels_
    print(f'  Eps {EPS_F}, MinPts {mp}: clusters {Lm.max() + 1}, noise {(Lm == -1).sum()}')
out['faithful'] = {'F': F, 'Z': Z, 'labels': L, 'kd4': kd[4], 'kd8': kd[8], 'eps': EPS_F, 'table': rows}

# ---------------------------------------------------------------- 4. varying density
print('\n== 4. Varying density')
rng = np.random.default_rng(742)
V = np.vstack([rng.normal((0, 0), 0.15, (150, 2)), rng.normal((1.0, 0), 0.15, (150, 2)),
               rng.normal((4.5, 0.5), 0.9, (100, 2))])
yv = np.repeat([0, 1, 2], [150, 150, 100])
vd = {}
for eps in (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8):
    Lv = DBSCAN(eps=eps, min_samples=4).fit(V).labels_
    noise_sparse = int((Lv[yv == 2] == -1).sum())
    merged = len(set(Lv[yv == 0]) & set(Lv[yv == 1]) - {-1}) > 0
    print(f'  Eps {eps}: clusters {Lv.max() + 1}, noise {(Lv == -1).sum()} (diffuse cluster {noise_sparse} of 100), '
          f'tight pair merged {merged}, ARI {ari(yv, Lv):.3f}')
    vd[str(eps)] = Lv
d_gap = cdist(V[yv == 0], V[yv == 1]).min()
print(f'  smallest distance between the two tight clusters {d_gap:.3f}')
out['density'] = {'X': V, 'y': yv, 'L': vd}

save('dbscan-outlier-detection', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from scipy.cluster.hierarchy import fcluster, linkage  # noqa: E402

n_f = len(F)
print(f'  waiting times {F[:, 1].min():g} to {F[:, 1].max():g} min; eruptions {F[:, 0].min():g} to {F[:, 0].max():g} min')
assert (F[:, 1].min(), F[:, 1].max(), F[:, 0].min(), F[:, 0].max()) == (43.0, 96.0, 1.6, 5.1)
# rings: each Eps tested from 0.15 to 0.25 recovers them exactly (stated for the tested values only)
Xr, yr = make_circles(400, noise=0.05, factor=0.45, random_state=742)
assert all(ari(yr, DBSCAN(eps=e, min_samples=4).fit(Xr).labels_) == 1.0 for e in (0.15, 0.2, 0.25))

# Worked problem 1: MinPts = 2 is single-link clustering cut at height Eps
print('  WP1: DBSCAN with MinPts = 2 against single linkage cut at Eps (standardized Old Faithful)')
H = linkage(Z, 'single')
wp1 = {}
for eps in (0.1, 0.15, 0.2, 0.25, 0.35):
    L2 = DBSCAN(eps=eps, min_samples=2).fit(Z).labels_
    c = fcluster(H, t=eps, criterion='distance')
    single = np.bincount(c)[c] == 1
    same_noise = bool(np.array_equal(single, L2 == -1))
    agree = ari(L2[L2 >= 0], c[~single])
    wp1[eps] = (int(L2.max() + 1), int((L2 == -1).sum()))
    print(f'    Eps {eps}: DBSCAN {wp1[eps][0]} clusters, {wp1[eps][1]} noise; singletons = noise {same_noise}; '
          f'ARI on the rest {agree:.3f}')
    assert same_noise and agree == 1.0
    core2 = DBSCAN(eps=eps, min_samples=2).fit(Z).core_sample_indices_
    assert len(core2) == int((L2 >= 0).sum())          # no border points when MinPts = 2
assert wp1 == {0.1: (26, 44), 0.15: (11, 26), 0.2: (6, 8), 0.25: (4, 4), 0.35: (2, 1)}

# Worked problem 2: what the processing order can change on Old Faithful
print('  WP2: border points at Eps 0.35 and the clusters whose core points reach them')
dbf = DBSCAN(eps=EPS_F, min_samples=4).fit(Z)
Lf = dbf.labels_
core = np.zeros(n_f, bool)
core[dbf.core_sample_indices_] = True
Df = cdist(Z, Z)
reach_counts = []
for j in np.where(~core & (Lf >= 0))[0]:
    reach = sorted({int(Lf[i]) for i in np.where(core & (Df[j] <= EPS_F))[0]})
    reach_counts.append(len(reach))
    print(f'    border eruption {F[j, 0]:g} min, wait {F[j, 1]:g} min: reached by cluster(s) {reach}')
assert len(reach_counts) == 6 and all(r == 1 for r in reach_counts)
changed = 0
for s in range(30):
    perm = np.random.default_rng(s).permutation(n_f)
    Lp = np.empty(n_f, int)
    Lp[perm] = DBSCAN(eps=EPS_F, min_samples=4).fit(Z[perm]).labels_
    changed += int(ari(Lf, Lp) < 1 or not np.array_equal(Lp == -1, Lf == -1))
print(f'    random orders (seeds 0-29) that change any assignment: {changed}')
assert changed == 0

# Worked problem 3: the k-distance plot counts non-core points, an upper bound on noise
print('  WP3: points with 3-NN distance above Eps, non-core points and noise points')
d3 = NearestNeighbors(n_neighbors=4).fit(Z).kneighbors(Z)[0][:, -1]
wp3 = {}
for eps in (0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5):
    dbe = DBSCAN(eps=eps, min_samples=4).fit(Z)
    noncore = n_f - len(dbe.core_sample_indices_)
    above = int((d3 > eps).sum())
    noise = int((dbe.labels_ == -1).sum())
    wp3[eps] = (above, noncore, noise)
    print(f'    Eps {eps}: 3-NN distance > Eps {above}, non-core {noncore}, noise {noise}')
    assert above == noncore and noise <= noncore
assert wp3 == {0.15: (67, 67, 43), 0.2: (31, 31, 16), 0.25: (19, 19, 6), 0.3: (15, 15, 3),
               0.35: (7, 7, 1), 0.4: (6, 6, 0), 0.5: (1, 1, 0)}
print('  review pass: all asserts passed')

# ---------------------------------------------------------------- page check (Dec 2026)
# Every number on the page that the blocks above print, asserted as the page rounds it
# (half up from the unrounded value), plus the two values the December revision added.
print('\n== Page check (Dec 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402


def r(x, nd):
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# twelve points: kinds, the four distances printed, and the two orders
assert [kind[k] for k in lab] == ['core'] * 4 + ['border'] + ['core'] * 4 + ['border', 'noise', 'noise']
assert [len(nb[k]) for k in lab] == [4, 4, 5, 5, 3, 4, 4, 5, 4, 3, 2, 1]
assert (r(D[lab.index('e'), lab.index('c')], 2), r(D[lab.index('m'), lab.index('e')], 2)) == (1.28, 1.41)
for order, s_with in ((lab, 'a'), (['f', 'g', 'h', 'i'] + [k for k in lab if k not in 'fghi'], 'f')):
    idx = [lab.index(k) for k in order]
    Lt = dict(zip(order, DBSCAN(eps=EPS, min_samples=MINPTS).fit(A[idx]).labels_))
    assert Lt['s'] == Lt[s_with] and Lt['m'] == Lt['n'] == -1

# moons and rings: the table (ARI to 3 places, clusters, noise) and k-means
want = {'moons': {0.1: (0.490, 4, 15), 0.15: (0.985, 2, 3), 0.2: (1.000, 2, 0), 0.25: (0.000, 1, 0)},
        'rings': {0.1: (0.532, 16, 4), 0.15: (1.000, 2, 0), 0.2: (1.000, 2, 0), 0.25: (1.000, 2, 0)}}
for nm, (Xs, ys) in (('moons', make_moons(400, noise=0.07, random_state=742)),
                     ('rings', make_circles(400, noise=0.05, factor=0.45, random_state=742))):
    for eps, (a3, nc, nn) in want[nm].items():
        dl = DBSCAN(eps=eps, min_samples=4).fit(Xs).labels_
        assert (r(ari(ys, dl), 3), int(dl.max() + 1), int((dl == -1).sum())) == (a3, nc, nn), (nm, eps)
    kma = ari(ys, KMeans(2, n_init=10, random_state=0).fit(Xs).labels_)
    assert r(kma, 3) == {'moons': 0.263, 'rings': -0.002}[nm]

# Old Faithful: scale, k-distances, the Eps table, the chosen setting
sd = F.std(0, ddof=1)
assert [r(v, 3) for v in F.mean(0)] == [3.488, 70.897] and [r(v, 3) for v in sd] == [1.141, 13.595]
assert r(100 * dw.sum() / dd.sum(), 1) == 99.3
d3s = kd[4]
assert [r(v, 3) for v in d3s[:8]] == [0.521, 0.493, 0.459, 0.435, 0.421, 0.415, 0.366, 0.314]
assert r(np.median(d3s), 3) == 0.094
assert [r(v, 3) for v in (kd[8][0], kd[8][9], np.median(kd[8]))] == [0.617, 0.462, 0.158]
assert np.all(kd[8] >= kd[4])                            # larger at every rank
assert [(q['eps'], q['clusters'], q['noise'], q['sizes']) for q in rows] == [
    (0.15, 7, 43, [125, 74, 10, 7, 6, 4, 3]), (0.2, 3, 16, [162, 90, 4]), (0.25, 3, 6, [168, 93, 5]),
    (0.3, 3, 3, [168, 96, 5]), (0.35, 2, 1, [175, 96]), (0.4, 2, 0, [175, 97]), (0.5, 1, 0, [272])]
assert r(100 * 43 / n_f, 0) == 16 and r(100 * 3 / n_f, 1) == 1.1
assert (ncore, int((L >= 0).sum()) - ncore, int((L == -1).sum())) == (265, 6, 1)
assert F[L == -1].tolist() == [[2.383, 71.0]]
means = sorted((r(F[L == c, 0].mean(), 2), r(F[L == c, 1].mean(), 1)) for c in range(2))
assert means == [(2.03, 54.3), (4.29, 80.0)]
assert sorted(F[L03 == small].tolist()) == sorted([[3.067, 69.0], [3.367, 66.0], [3.5, 66.0], [3.333, 68.0], [3.417, 64.0]])
assert sorted(F[L03 == -1].tolist()) == sorted([[3.833, 64.0], [5.1, 96.0], [2.383, 71.0]])
assert r(ari(km[keep], L[keep]), 3) == 0.985
assert [int((DBSCAN(eps=EPS_F, min_samples=mp).fit(Z).labels_ == -1).sum()) for mp in (3, 4, 6, 8)] == [1, 1, 2, 8]
assert all(DBSCAN(eps=EPS_F, min_samples=mp).fit(Z).labels_.max() + 1 == 2 for mp in (3, 4, 6, 8))
# StandardScaler (divisor n): factor, noise at 0.15 and 0.35, and the In Python block's core count
assert r(np.sqrt(n_f / (n_f - 1)), 3) == 1.002
dbn = DBSCAN(eps=0.35, min_samples=4).fit(Zn)
assert int((DBSCAN(eps=0.15, min_samples=4).fit(Zn).labels_ == -1).sum()) == 44
assert (int(dbn.labels_.max() + 1), int((dbn.labels_ == -1).sum()), len(dbn.core_sample_indices_)) == (2, 1, 265)
# label against score: the largest 3-distance belongs to a border point, the noise point has the second
o3 = np.argsort(-d3)
assert len(set(np.round(d3[o3[:3]], 12))) == 3                          # no ties at the top
assert F[o3[0]].tolist() == [5.1, 96.0] and Lf[o3[0]] >= 0 and not core[o3[0]]
assert F[o3[1]].tolist() == [2.383, 71.0] and Lf[o3[1]] == -1
assert (r(d3[o3[0]], 3), r(d3[o3[1]], 3)) == (0.521, 0.493)
print(f'  largest 3-distance {d3[o3[0]]:.4f} (border, {F[o3[0]].tolist()}); second {d3[o3[1]]:.4f} (noise)')

# varying density: noise in the diffuse cluster, merging of the tight pair, the gap
for eps, (ns, mg) in {0.1: (100, False), 0.15: (100, False), 0.2: (91, False), 0.25: (64, False),
                      0.3: (37, True), 0.4: (23, True), 0.5: (9, True), 0.6: (8, True), 0.8: (4, True)}.items():
    Lv = vd[str(eps)]
    assert int((Lv[yv == 2] == -1).sum()) == ns
    assert (len(set(Lv[yv == 0]) & set(Lv[yv == 1]) - {-1}) > 0) == mg
assert r(d_gap, 3) == 0.264 and r(d_gap, 2) == 0.26

# Ester et al. (1996), Table 1 (p. 231): the site's ratios of CLARANS to DBSCAN run time
t_db = [3.1, 6.7, 11.3, 16.0, 17.8, 24.5, 28.2, 32.7, 41.7]
t_cl = [758, 3026, 6845, 11745, 18029, 29826, 39265, 60540, 80638]
ratios = [c / d for c, d in zip(t_cl, t_db)]
assert (r(ratios[0], 0), r(ratios[-1], 0)) == (245, 1934)
assert ratios == sorted(ratios)                                         # grows with size
print(f'  Ester et al. Table 1 ratios: {ratios[0]:.1f} to {ratios[-1]:.1f}')
# Ester et al.'s own pairing (4-distance plot with MinPts = 4) at Eps 0.35: points left of Eps, and how many are core
d4 = NearestNeighbors(n_neighbors=5).fit(Z).kneighbors(Z)[0][:, -1]    # 4th nearest other point
left4 = d4 > EPS_F
assert (int(left4.sum()), int((left4 & core).sum())) == (10, 3)
print(f'  4-distance plot, Eps {EPS_F}: {int(left4.sum())} left of Eps, {int((left4 & core).sum())} of them core')
print('  page check: all asserts passed')
