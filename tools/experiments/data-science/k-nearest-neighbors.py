"""Numbers for the Library article k-nearest-neighbors.

1. A hand-sized example: eight labeled points in the plane and a query point; Euclidean and
   Manhattan distances, majority votes for k = 1, 3, 5, 7, distance-weighted votes, and the
   k = 3 regression average of the points' outputs.
2. Scaling on the wine data (Aeberhard and Forina; scikit-learn's load_wine): standard deviations
   of the 13 inputs, the share of squared Euclidean distance contributed by proline over all
   pairs of wines, and 10-fold cross-validated accuracy (StratifiedKFold, shuffled, random_state=0)
   of 5-nearest neighbors on raw, standardized and min-max scaled inputs.
3. The simulated mixture of dsdata.MIXTURE (Bayes error 0.1816): training and test error against
   k for one training set (seed 742) and averaged over 100 training sets (seeds 1000-1099), with
   equal and distance-weighted votes; decision regions for k = 1 and k = 101.
4. Cover and Hart (1967): 1-nearest-neighbor test error as the training set grows, against the
   asymptotic value E[2 eta (1 - eta)] and the bound 2 R* (1 - R*).
5. The curse of dimensionality: the edge length r^(1/p) of a sub-cube holding a fraction r of
   uniform data; the median distance from the centre of the unit ball to the nearest of N = 500
   uniform points, by formula and by simulation (seed 742); the relative contrast
   (Dmax - Dmin) / Dmin for 1,000 uniform points in the unit cube (100 queries, seed 742);
   and 5-nearest neighbors on the wine data with added pure-noise inputs (20 draws per size,
   seeds 0-19), compared with logistic regression.
6. Weighted votes on real data: 10-fold CV accuracy against k for equal and distance weights on
   the wine and breast cancer data; how the k = 101 equal vote classifies each cultivar.
Writes data/k-nearest-neighbors.json for tools/figures/k-nearest-neighbors.py.

Run: python tools/experiments/data-science/k-nearest-neighbors.py
"""
import os
import sys
import warnings
from collections import Counter

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.datasets import load_breast_cancer, load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import mixture_density, mixture_posterior, mixture_sample, save  # noqa: E402

warnings.filterwarnings('ignore')
out = {}

# ---------------------------------------------------------------- 1. hand-sized example
print('== 1. Eight points and a query')
q = np.array([3.0, 3.0])
pts = [((3, 4), 'A', 14), ((5.1, 3), 'B', 9), ((1.5, 4.5), 'B', 8), ((3, 0.6), 'B', 6),
       ((4.5, 5), 'A', 15), ((0.5, 1), 'A', 12), ((1, 6.2), 'A', 13), ((6, 1), 'B', 5)]
rows = []
for i, (xy, c, v) in enumerate(pts, 1):
    d = np.hypot(xy[0] - q[0], xy[1] - q[1])
    m = abs(xy[0] - q[0]) + abs(xy[1] - q[1])
    rows.append({'i': i, 'x': xy, 'cls': c, 'y': v, 'euc': d, 'man': m})
rows.sort(key=lambda r: r['euc'])
for r in rows:
    print(f"  point {r['i']} {r['x']} class {r['cls']} output {r['y']}: Euclidean {r['euc']:.3f}, "
          f"Manhattan {r['man']:.1f}")
print('  order by Manhattan distance:', [r['i'] for r in sorted(rows, key=lambda r: r['man'])])
votes = {}
for k in (1, 3, 5, 7):
    nb = rows[:k]
    cnt = Counter(r['cls'] for r in nb)
    wa = sum(1 / r['euc'] for r in nb if r['cls'] == 'A')
    wb = sum(1 / r['euc'] for r in nb if r['cls'] == 'B')
    votes[k] = [cnt['A'], cnt['B'], wa, wb]
    print(f'  k = {k}: votes A {cnt["A"]}, B {cnt["B"]}; weights 1/d: A {wa:.3f}, B {wb:.3f}')
r3 = rows[:3]
avg = np.mean([r['y'] for r in r3])
wavg = sum(r['y'] / r['euc'] for r in r3) / sum(1 / r['euc'] for r in r3)
print(f'  k = 3 regression: outputs {[r["y"] for r in r3]}, mean {avg:.3f}, 1/d-weighted mean {wavg:.3f}')
out['toy'] = {'q': q.tolist(), 'rows': rows, 'votes': votes}

# ---------------------------------------------------------------- 2. scaling
print('\n== 2. Scaling on the wine data')
w = load_wine()
Xw, yw = w.data, w.target
names = list(w.feature_names)
sds = Xw.std(0, ddof=1)
for n, s, lo, hi in zip(names, sds, Xw.min(0), Xw.max(0)):
    print(f'  {n:30s} SD {s:9.3f}  range {lo:g} to {hi:g}')
D2 = np.zeros(13)
iu = np.triu_indices(len(Xw), 1)
for j in range(13):
    d = Xw[:, j][:, None] - Xw[:, j][None, :]
    D2[j] = (d[iu] ** 2).sum()
share = D2 / D2.sum()
jp = names.index('proline')
jm = names.index('magnesium')
print(f'  share of the total squared distance over all pairs: proline {share[jp]:.4f}, magnesium {share[jm]:.4f}, '
      f'all other 11 inputs {1 - share[jp] - share[jm]:.4f}')
Zw = (Xw - Xw.mean(0)) / Xw.std(0)
D2z = np.array([((Zw[:, j][:, None] - Zw[:, j][None, :])[iu] ** 2).sum() for j in range(13)])
print(f'  after standardizing, each input contributes {D2z[0] / D2z.sum():.4f} (1/13 = {1 / 13:.4f})')
# how often the raw nearest neighbor matches the nearest by proline alone
Draw = cdist(Xw, Xw)
np.fill_diagonal(Draw, np.inf)
Dpro = np.abs(Xw[:, jp][:, None] - Xw[:, jp][None, :])
np.fill_diagonal(Dpro, np.inf)
Dz = cdist(Zw, Zw)
np.fill_diagonal(Dz, np.inf)
same = np.mean(Draw.argmin(1) == Dpro.argmin(1))
samez = np.mean(Draw.argmin(1) == Dz.argmin(1))
print(f'  nearest neighbor on raw inputs = nearest by proline alone for {same:.3f} of wines; '
      f'= nearest on standardized inputs for {samez:.3f}')
skf = StratifiedKFold(10, shuffle=True, random_state=0)
sc = {}
for lab, m in [('raw', KNeighborsClassifier(5)),
               ('proline only', None),
               ('standardized', make_pipeline(StandardScaler(), KNeighborsClassifier(5))),
               ('min-max', make_pipeline(MinMaxScaler(), KNeighborsClassifier(5)))]:
    if m is None:
        s = cross_val_score(KNeighborsClassifier(5), Xw[:, [jp]], yw, cv=skf)
    else:
        s = cross_val_score(m, Xw, yw, cv=skf)
    sc[lab] = s.mean()
    print(f'  5-NN 10-fold CV accuracy, {lab:13s}: {s.mean():.3f}')
out['scaling'] = {'share_proline': share[jp], 'share_mg': share[jm], 'cv': sc}

# ---------------------------------------------------------------- 3. simulation: error against k
print('\n== 3. Simulated mixture: error against k')
Xte, yte = mixture_sample(10_000, np.random.default_rng(743))
ks = list(range(1, 152, 2))


def errors_all_k(Xr, yr, Xq, yq):
    """Error rates of equal and 1/d-weighted k-NN votes for every k in ks at once.

    Sorting the distances once per query gives the same neighbors scikit-learn's
    KNeighborsClassifier finds (inputs are continuous, so distances do not tie); a query that is
    itself a training point is its own nearest neighbor, as in scikit-learn's predict.
    """
    D = cdist(Xq, Xr)
    order = np.argsort(D, axis=1)[:, :max(ks)]
    lab = yr[order]
    dist = np.take_along_axis(D, order, axis=1)
    votes1 = np.cumsum(lab, axis=1)                       # neighbors of class 1 among the first k
    with np.errstate(divide='ignore'):
        wgt = 1 / dist
    zero = ~np.isfinite(wgt)
    w1 = np.cumsum(np.where(zero, 0, wgt * lab), axis=1)
    w0 = np.cumsum(np.where(zero, 0, wgt * (1 - lab)), axis=1)
    # scikit-learn: a query at distance 0 from training points takes their labels only
    hit = zero.any(1)
    e_eq, e_wt = [], []
    for k in ks:
        pred = (votes1[:, k - 1] > k / 2).astype(int)
        pw = (w1[:, k - 1] > w0[:, k - 1]).astype(int)
        if hit.any():
            pw[hit] = (np.where(zero[hit, :k], lab[hit, :k], 0).sum(1)
                       > 0.5 * zero[hit, :k].sum(1)).astype(int)
        e_eq.append(np.mean(pred != yq))
        e_wt.append(np.mean(pw != yq))
    return np.array(e_eq), np.array(e_wt)


Xtr, ytr = mixture_sample(100, np.random.default_rng(742))
one_tr = errors_all_k(Xtr, ytr, Xtr, ytr)[0].tolist()
one_te = errors_all_k(Xtr, ytr, Xte, yte)[0].tolist()
for k in (1, 15, 101):                                    # check against scikit-learn
    m = KNeighborsClassifier(k).fit(Xtr, ytr)
    assert abs(np.mean(m.predict(Xte) != yte) - one_te[ks.index(k)]) < 1e-12
    assert abs(np.mean(m.predict(Xtr) != ytr) - one_tr[ks.index(k)]) < 1e-12
    mw = KNeighborsClassifier(k, weights='distance').fit(Xtr, ytr)
    assert abs(np.mean(mw.predict(Xte) != yte) - errors_all_k(Xtr, ytr, Xte, yte)[1][ks.index(k)]) < 1e-12
print('  vectorized errors agree with KNeighborsClassifier for k = 1, 15, 101')
print('  one training set: k, training error, test error')
for k in (1, 3, 7, 15, 31, 51, 101, 151):
    i = ks.index(k)
    print(f'    k = {k:3d}: {one_tr[i]:.3f}  {one_te[i]:.4f}')
mean_te = np.zeros(len(ks))
mean_tr = np.zeros(len(ks))
mean_wt = np.zeros(len(ks))
R = 100
for r in range(R):
    Xr, yr = mixture_sample(100, np.random.default_rng(1000 + r))
    e, ew = errors_all_k(Xr, yr, Xte, yte)
    mean_te += e / R
    mean_wt += ew / R
    mean_tr += errors_all_k(Xr, yr, Xr, yr)[0] / R
best = int(np.argmin(mean_te))
bestw = int(np.argmin(mean_wt))
print(f'  mean over {R} training sets: best k = {ks[best]} with test error {mean_te[best]:.4f}; '
      f'k = 1: {mean_te[0]:.4f} (training {mean_tr[0]:.4f}); k = 151: {mean_te[-1]:.4f}')
for k in (1, 5, 15, 25, 51, 101, 151):
    i = ks.index(k)
    print(f'    k = {k:3d}: train {mean_tr[i]:.4f}  test {mean_te[i]:.4f}  distance-weighted test {mean_wt[i]:.4f}')
print(f'  distance-weighted: best k = {ks[bestw]} with {mean_wt[bestw]:.4f}')
out['curve'] = {'k': ks, 'one_tr': one_tr, 'one_te': one_te, 'tr': mean_tr.tolist(), 'te': mean_te.tolist(),
                'wt': mean_wt.tolist(), 'bayes': 0.1816}
gx = np.linspace(-3, 4.5, 121)
gy = np.linspace(-3, 4.5, 121)
FX, FY = np.meshgrid(gx, gy)
FP = np.c_[FX.ravel(), FY.ravel()]
out['regions'] = {'x': gx.tolist(), 'y': gy.tolist(), 'train': Xtr.round(3).tolist(), 'lab': ytr.tolist(),
                  'bayes': mixture_posterior(FP).reshape(FX.shape).round(3).tolist()}
for k in (1, 101):
    out['regions'][f'k{k}'] = KNeighborsClassifier(k).fit(Xtr, ytr).predict(FP).reshape(FX.shape).tolist()

# ---------------------------------------------------------------- 4. Cover and Hart
print('\n== 4. 1-NN error as n grows')
g = np.linspace(-5, 6, 1101)
h = g[1] - g[0]
GX, GY = np.meshgrid(g, g)
P = np.c_[GX.ravel(), GY.ravel()]
f0, f1 = mixture_density(P, 0), mixture_density(P, 1)
px = 0.5 * (f0 + f1)
eta = f1 / (f0 + f1)
rstar = np.sum(px * np.minimum(eta, 1 - eta)) * h * h
asym = np.sum(px * 2 * eta * (1 - eta)) * h * h
print(f'  Bayes error R* = {rstar:.4f}; asymptotic 1-NN error E[2 eta(1-eta)] = {asym:.4f}; '
      f'bound 2R*(1-R*) = {2 * rstar * (1 - rstar):.4f}')
ch = {}
for n in (100, 1000, 10_000, 100_000):
    errs = []
    for r in range(10):
        Xr, yr = mixture_sample(n, np.random.default_rng(5000 + r))
        errs.append(np.mean(KNeighborsClassifier(1).fit(Xr, yr).predict(Xte) != yte))
    ch[n] = [np.mean(errs), np.std(errs, ddof=1)]
    print(f'  {n:6d} per class: 1-NN test error {np.mean(errs):.4f} (SD over 10 training sets {np.std(errs, ddof=1):.4f})')
out['cover_hart'] = {'rstar': rstar, 'asym': asym, 'bound': 2 * rstar * (1 - rstar), 'n': ch}

# ---------------------------------------------------------------- 5. curse of dimensionality
print('\n== 5. Curse of dimensionality')
for p in (1, 2, 3, 10, 100):
    print(f'  p = {p:3d}: edge length to hold 1% {0.01 ** (1 / p):.3f}, 10% {0.1 ** (1 / p):.3f}')
rng = np.random.default_rng(742)
N = 500
dpn = {}
for p in (1, 2, 3, 10, 20, 100):
    formula = (1 - 0.5 ** (1 / N)) ** (1 / p)
    sims = []
    for r in range(400):
        Z = rng.standard_normal((N, p))
        rad = rng.random(N) ** (1 / p)
        Xb = Z / np.linalg.norm(Z, axis=1, keepdims=True) * rad[:, None]
        sims.append(np.linalg.norm(Xb, axis=1).min())
    dpn[p] = [formula, float(np.median(sims))]
    print(f'  N = 500, p = {p:3d}: median nearest distance to centre, formula {formula:.3f}, simulation (400 samples) '
          f'{np.median(sims):.3f}')
contrast = {}
for p in (1, 2, 5, 10, 20, 50, 100, 1000):
    Xu = rng.random((1000, p))
    Q = rng.random((100, p))
    Dq = cdist(Q, Xu)
    rc = (Dq.max(1) - Dq.min(1)) / Dq.min(1)
    ratio = Dq.max(1) / Dq.min(1)
    contrast[p] = [float(np.median(rc)), float(np.median(ratio)), float(np.median(Dq.min(1))),
                   float(np.median(Dq.max(1)))]
    print(f'  p = {p:4d}: median nearest {np.median(Dq.min(1)):.3f}, farthest {np.median(Dq.max(1)):.3f}, '
          f'farthest/nearest {np.median(ratio):.2f}, relative contrast {np.median(rc):.3f}')
out['contrast'] = contrast
out['dpn'] = dpn
noise = {}
for m_noise in (0, 2, 5, 10, 20, 50, 100):
    acc_knn, acc_lr = [], []
    for r in range(20 if m_noise else 1):
        E = np.random.default_rng(r).standard_normal((len(yw), m_noise))
        Xn = np.hstack([Xw, E])
        acc_knn.append(cross_val_score(make_pipeline(StandardScaler(), KNeighborsClassifier(5)), Xn, yw, cv=skf).mean())
        acc_lr.append(cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)), Xn, yw,
                                      cv=skf).mean())
    noise[m_noise] = [float(np.mean(acc_knn)), float(np.mean(acc_lr))]
    print(f'  wine + {m_noise:3d} noise inputs: 5-NN CV accuracy {np.mean(acc_knn):.3f}, '
          f'logistic {np.mean(acc_lr):.3f}')
out['noise'] = noise

# ---------------------------------------------------------------- 6. weighted votes on real data
print('\n== 6. Equal and distance-weighted votes')
bc = load_breast_cancer()
wt = {}
for dname, X, y in [('wine', Xw, yw), ('breast cancer', bc.data, bc.target)]:
    kk = [1, 3, 5, 9, 15, 25, 51, 101]
    res = {'uniform': [], 'distance': []}
    for k in kk:
        for wgt in ('uniform', 'distance'):
            res[wgt].append(cross_val_score(make_pipeline(StandardScaler(), KNeighborsClassifier(k, weights=wgt)),
                                            X, y, cv=skf).mean())
    wt[dname] = {'k': kk, **res}
    print(f'  {dname}:')
    for i, k in enumerate(kk):
        print(f'    k = {k:3d}: equal {res["uniform"][i]:.3f}, distance {res["distance"][i]:.3f}')
out['weighted'] = wt
pw = cross_val_predict(make_pipeline(StandardScaler(), KNeighborsClassifier(101)), Xw, yw, cv=skf)
for c in range(3):
    print(f'  wine, k = 101, equal votes: cultivar {c + 1} ({np.sum(yw == c)} wines) predicted as '
          f'{np.bincount(pw[yw == c], minlength=3).tolist()}')

save('k-nearest-neighbors', out)
