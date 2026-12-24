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
7. Review pass (Nov 2026), after the JSON is written: the pair-sum identity behind equal shares
   after standardizing; worked problems on the median nearest distance d(p, N), on inverting the
   Cover-Hart bound (with Var r*(X) on the mixture), and on the 101-neighborhoods of cultivar 3
   wines in the cross-validation folds.
8. Fix round (Dec 2026): tie-aware comparison of raw and proline-only nearest neighbors; paired tests of
   equal against distance-weighted votes over the 100 training sets (Holm over six k); the stored curve's
   ranges; and asserts for the page's remaining printed values. Every number on the page that this script
   computes is asserted in sections 7 and 8; site arithmetic on printed values is not.
Writes data/k-nearest-neighbors.json for tools/figures/k-nearest-neighbors.py.

Run: python tools/experiments/data-science/k-nearest-neighbors.py
"""
import math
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
    wa = math.fsum(1 / r['euc'] for r in nb if r['cls'] == 'A')
    wb = math.fsum(1 / r['euc'] for r in nb if r['cls'] == 'B')
    votes[k] = [cnt['A'], cnt['B'], wa, wb]
    print(f'  k = {k}: votes A {cnt["A"]}, B {cnt["B"]}; weights 1/d: A {wa:.3f}, B {wb:.3f}')
r3 = rows[:3]
avg = np.mean([r['y'] for r in r3])
wavg = math.fsum(r['y'] / r['euc'] for r in r3) / math.fsum(1 / r['euc'] for r in r3)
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
ch_errs = {}                                              # per-training-set errors (review pass)
for n in (100, 1000, 10_000, 100_000):
    errs = []
    for r in range(10):
        Xr, yr = mixture_sample(n, np.random.default_rng(5000 + r))
        errs.append(np.mean(KNeighborsClassifier(1).fit(Xr, yr).predict(Xte) != yte))
    ch[n] = [np.mean(errs), np.std(errs, ddof=1)]
    ch_errs[n] = errs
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

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(share[jp], 4) == 0.9977 and rnd(sc['raw'], 3) == 0.675 and rnd(sc['standardized'], 3) == 0.961
assert rnd(rstar, 4) == 0.1816 and rnd(asym, 4) == 0.2505 and rnd(2 * rstar * (1 - rstar), 4) == 0.2972
assert ks[best] == 21 and rnd(mean_te[best], 4) == 0.1987

# Standardized inputs contribute equally: sum over pairs (a_i - a_k)^2 = n * sum_i (a_i - abar)^2.
for j in range(13):
    a = Xw[:, j]
    lhs = math.fsum(((a[:, None] - a[None, :])[iu]) ** 2)
    rhs = len(a) * math.fsum((a - a.mean()) ** 2)
    assert abs(lhs - rhs) < 1e-6 * rhs
print('pair-sum identity sum_{i<k} (a_i - a_k)^2 = n sum (a_i - abar)^2 holds for all 13 inputs')

# Worked problem 1: the median distance from the centre of the unit ball to the nearest of N points.
# P(|X| > r) = 1 - r^p, so P(nearest > r) = (1 - r^p)^N; the median solves (1 - r^p)^N = 1/2.
print('Problem 1: median nearest distance d(p, N) = (1 - (1/2)^(1/N))^(1/p)')
N1 = 500
frac = 1 - 0.5 ** (1 / N1)
print(f'  1 - (1/2)^(1/500) = {frac:.7f}; ln 2 / 500 = {math.log(2) / N1:.7f}')
assert rnd(frac, 7) == 0.0013853 and rnd(math.log(2) / N1, 7) == 0.0013863
for p, val in ((2, 0.037), (10, 0.518), (100, 0.936)):
    d = frac ** (1 / p)
    assert rnd(d, 3) == val and abs(d - dpn[p][0]) < 1e-12
    # the median nearest point leaves fraction frac of the ball's volume inside it
    assert abs(d ** p - frac) < 1e-15
for p, val in ((2, 0.037), (10, 0.516), (100, 0.937)):
    assert rnd(dpn[p][1], 3) == val

# Worked problem 2: inverting the Cover-Hart bound. R <= 2R*(1 - R*) with R* <= 1/2 gives
# R* >= (1 - sqrt(1 - 2R)) / 2; and R* <= R.
print('Problem 2: lower bounds on the Bayes error from the asymptotic 1-NN error')


def lower(Rv):
    return (1 - math.sqrt(1 - 2 * Rv)) / 2


for Rv, val in ((0.10, 0.0528), (asym, 0.1468)):
    lo = lower(Rv)
    assert rnd(lo, 4) == val and abs(2 * lo * (1 - lo) - Rv) < 1e-12
    print(f'  R = {Rv:.4f}: R* >= {lo:.4f}')
rs_grid = np.minimum(eta, 1 - eta)
Er2 = np.sum(px * rs_grid ** 2) * h * h
var_r = Er2 - rstar ** 2
print(f'  Var r*(X) = {var_r:.4f}; (2R*(1 - R*) - R)/2 = {(2 * rstar * (1 - rstar) - asym) / 2:.4f}')
assert abs(var_r - (2 * rstar * (1 - rstar) - asym) / 2) < 1e-9 and rnd(var_r, 4) == 0.0233
assert rnd(math.sqrt(var_r), 3) == 0.153
lo_fin = lower(ch[100][0])
print(f'  plugging in the 100-per-class 1-NN error {ch[100][0]:.4f} gives {lo_fin:.4f}')
assert rnd(lo_fin, 4) == 0.1567

# Worked problem 3: why the equal vote with k = 101 loses cultivar 3, and the weighted vote keeps it.
print('Problem 3: the 101-neighborhoods of cultivar 3 wines in the cross-validation folds')
recs = []
for tr, te in skf.split(Xw, yw):
    scl = StandardScaler().fit(Xw[tr])
    A_, B_ = scl.transform(Xw[tr]), scl.transform(Xw[te])
    Dq = cdist(B_, A_)
    o = np.argsort(Dq, axis=1)[:, :101]
    n3 = int(np.sum(yw[tr] == 2))
    for i, t in enumerate(te):
        if yw[t] != 2:
            continue
        lab = yw[tr][o[i]]
        cnt = np.bincount(lab, minlength=3)
        wts = np.array([math.fsum(1 / Dq[i, o[i]][lab == c]) for c in range(3)])
        recs.append({'n3': n3, 'cnt': cnt, 'w': wts, 'eq': int(np.argmax(cnt)), 'wt': int(np.argmax(wts)),
                     'near10': int(np.sum(lab[:10] == 2))})
n3s = sorted({r['n3'] for r in recs})
eq = np.array([r['eq'] for r in recs])
wt = np.array([r['wt'] for r in recs])
print(f'  cultivar 3 wines in a training fold: {n3s}; equal votes {np.bincount(eq, minlength=3).tolist()}, '
      f'weighted {np.bincount(wt, minlength=3).tolist()}')
assert n3s == [43, 44] and np.bincount(eq, minlength=3).tolist() == [1, 20, 27]
assert np.bincount(wt, minlength=3).tolist() == [0, 1, 47]
mis = eq != 2
C_ = np.array([r['cnt'] for r in recs])
print(f'  misclassified ({mis.sum()}): mean counts {C_[mis].mean(0).round(1)}, cultivar 3 count from '
      f'{C_[mis, 2].min()} to {C_[mis, 2].max()}; correct: from {C_[~mis, 2].min()} to {C_[~mis, 2].max()}')
assert mis.sum() == 21 and [rnd(v, 1) for v in C_[mis].mean(0)] == [15.6, 43.5, 41.9]
assert C_[mis, 2].min() == 37 and C_[mis, 2].max() == 44 and C_[~mis, 2].min() == 42
near = np.array([r['near10'] for r in recs])[mis]
W_ = np.array([r['w'] for r in recs])[mis]
shr = W_[:, 2] / W_.sum(1)
print(f'  among them: cultivar 3 among the 10 nearest, median {np.median(near):g}, min {near.min()}; '
      f'cultivar 3 share of weight {shr.min():.3f} to {shr.max():.3f}; weighted vote right for {np.sum(wt[mis] == 2)}')
assert np.median(near) == 10 and near.min() == 5
assert rnd(shr.min(), 3) == 0.400 and rnd(shr.max(), 3) == 0.581 and np.sum(wt[mis] == 2) == 20

# Review fixes: medians and IQRs of the training-size table (10 training sets per size).
for n_, v_ in ch_errs.items():
    q1, md, q3 = np.percentile(np.asarray(v_, float), [25, 50, 75])
    print(f'  {n_:6d} per class: median {md:.4f}, IQR {q3 - q1:.4f}')
expect_ch = {100: (0.2610, 0.0178), 1000: (0.2504, 0.0078), 10_000: (0.2511, 0.0021), 100_000: (0.2519, 0.0040)}
for n_, (md_, iq_) in expect_ch.items():
    q1, md, q3 = np.percentile(np.asarray(ch_errs[n_], float), [25, 50, 75])
    assert rnd(md, 4) == md_ and rnd(q3 - q1, 4) == iq_, n_
# the toy weighted votes, computed with math.fsum
assert [rnd(v, 3) for v in votes[3][2:]] == [1.000, 0.948] and rnd(wavg, 3) == 11.325


# ---------------------------------------------------------------- fix round (Dec 2026)
print('\n== Fix round (Dec 2026)')
from scipy import stats  # noqa: E402

# 1. Raw nearest neighbor against nearest by proline alone, counting ties in proline (an integer column).
nn_raw = Draw.argmin(1)
pmin = Dpro.min(1)
tied = (Dpro == pmin[:, None]).sum(1) >= 2
is_pnn = Dpro[np.arange(len(Xw)), nn_raw] == pmin
excess = Dpro[np.arange(len(Xw)), nn_raw] - pmin
nearer = (Dpro < Dpro[np.arange(len(Xw)), nn_raw][:, None]).sum(1)
print(f'  wines with two or more equally near by proline: {tied.mean():.3f}; raw nearest neighbor is one of the '
      f'nearest by proline for {is_pnn.mean():.3f}; largest proline excess {excess.max():g} '
      f'(median {np.median(excess[~is_pnn]):g} where it is not); at most two wines strictly nearer by proline for '
      f'{np.mean(nearer <= 2):.3f}')
assert rnd(tied.mean(), 3) == 0.444 and rnd(is_pnn.mean(), 3) == 0.607 and excess.max() == 31
assert rnd(same, 3) == 0.427 and rnd(samez, 3) == 0.056

# 2. Paired tests, equal against 1/d-weighted votes: unit = training set (seeds 1000-1099), all scored on the
#    one test set of 20,000 (seed 743); two-sided paired t-tests, Holm over the six k.
Kp = [5, 15, 21, 29, 51, 101]
pe = {k: [] for k in Kp}
pwt = {k: [] for k in Kp}
for r in range(R):
    Xr, yr = mixture_sample(100, np.random.default_rng(1000 + r))
    e, ew = errors_all_k(Xr, yr, Xte, yte)
    for k in Kp:
        pe[k].append(e[ks.index(k)])
        pwt[k].append(ew[ks.index(k)])
praw = []
for k in Kp:
    a_, b_ = np.array(pe[k]), np.array(pwt[k])
    assert abs(a_.mean() - mean_te[ks.index(k)]) < 1e-12 and abs(b_.mean() - mean_wt[ks.index(k)]) < 1e-12
    praw.append(stats.ttest_rel(b_, a_).pvalue)
order_ = np.argsort(praw)
holm = np.empty(len(Kp))
run_ = 0.0
for i, j in enumerate(order_):
    run_ = max(run_, min(1.0, (len(Kp) - i) * praw[j]))
    holm[j] = run_
better = {}
for i, k in enumerate(Kp):
    d_ = np.array(pwt[k]) - np.array(pe[k])
    better[k] = (int(np.sum(d_ < 0)), int(np.sum(d_ > 0)))
    print(f'  k = {k:3d}: equal {np.mean(pe[k]):.4f}, weighted {np.mean(pwt[k]):.4f}, weighted better in {better[k][0]}, '
          f'worse in {better[k][1]} of {R}; Holm-adjusted p = {holm[i]:.2g}')
assert [better[k] for k in Kp] == [(0, 100), (5, 95), (12, 87), (29, 70), (91, 9), (100, 0)]
assert [float(f'{v:.2g}') for v in holm] == [4.2e-42, 9.7e-28, 6.8e-16, 0.0056, 3.5e-24, 2.1e-33]
e21 = np.array(pe[21])
print(f'  equal votes, k = 21: SD over training sets {e21.std(ddof=1):.4f}, median {np.median(e21):.4f}')
assert rnd(e21.std(ddof=1), 4) == 0.0095 and rnd(np.median(e21), 4) == 0.1964

# 3. The stored curve: where weighted means are higher or lower, and the flat stretch near the minimum.
hi = [k for k, a_, b_ in zip(ks, mean_te, mean_wt) if b_ > a_]
lo = [k for k, a_, b_ in zip(ks, mean_te, mean_wt) if b_ < a_]
eqk = [k for k, a_, b_ in zip(ks, mean_te, mean_wt) if b_ == a_]
flat = [mean_te[ks.index(k)] for k in range(15, 26, 2)]
print(f'  weighted mean higher for k = {hi[0]} to {hi[-1]} ({len(hi)} values), lower for k = {lo[0]} to {lo[-1]} '
      f'({len(lo)} values), equal for {eqk}; mean test error for odd k from 15 to 25: {min(flat):.4f} to {max(flat):.4f}')
assert hi == list(range(3, 34, 2)) and lo == list(range(35, 152, 2)) and eqk == [1]
assert rnd(min(flat), 4) == 0.1987 and rnd(max(flat), 4) == 0.1997

# 4. Asserts for the page's remaining printed values.
assert [r['i'] for r in rows] == [1, 2, 3, 4, 5, 6, 8, 7]
assert [rnd(r['euc'], 3) for r in rows] == [1.0, 2.1, 2.121, 2.4, 2.5, 3.202, 3.606, 3.774]
assert [rnd(r['man'], 1) for r in rows] == [1.0, 2.1, 3.0, 2.4, 3.5, 4.5, 5.0, 5.2]
assert [r['i'] for r in sorted(rows, key=lambda r: r['man'])] == [1, 2, 4, 3, 5, 6, 8, 7]
assert {k: v[:2] for k, v in votes.items()} == {1: [1, 0], 3: [1, 2], 5: [2, 3], 7: [3, 4]}
assert [rnd(v, 3) for v in votes[5][2:] + votes[7][2:]] == [1.400, 1.364, 1.712, 1.642] and rnd(avg, 3) == 10.333
assert [rnd(sds[names.index(n)], 3) for n in ('nonflavanoid_phenols', 'magnesium', 'proline')] == [0.124, 14.282, 314.907]
assert Xw[:, jp].min() == 278 and Xw[:, jp].max() == 1680
assert rnd(share[jm], 4) == 0.0021 and rnd(1 - share[jp] - share[jm], 4) == 0.0002
assert rnd(sc['proline only'], 3) == 0.670 and rnd(sc['min-max'], 3) == 0.955
assert [(rnd(one_tr[ks.index(k)], 3), rnd(one_te[ks.index(k)], 4)) for k in (1, 3, 7, 15, 31, 51, 101, 151)] == [
    (0.0, 0.2505), (0.135, 0.2303), (0.195, 0.2117), (0.19, 0.2006), (0.19, 0.1911), (0.235, 0.1971), (0.3, 0.2787),
    (0.32, 0.3068)]
assert rnd(mean_te[0], 4) == 0.2555 and rnd(mean_te[-1], 4) == 0.2837 and rnd(mean_tr[0], 4) == 0.0
assert [(rnd(mean_te[ks.index(k)], 4), rnd(mean_wt[ks.index(k)], 4)) for k in (5, 15, 51, 101)] == [
    (0.2142, 0.2240), (0.1997, 0.2060), (0.2204, 0.2056), (0.2657, 0.2267)]
assert ks[bestw] == 29 and rnd(mean_wt[bestw], 4) == 0.2020
assert [(rnd(ch[n][0], 4), rnd(ch[n][1], 4)) for n in (100, 1000, 10_000, 100_000)] == [
    (0.2643, 0.0125), (0.2497, 0.0042), (0.2514, 0.0026), (0.2516, 0.0027)]
assert [(rnd(0.01 ** (1 / p), 3), rnd(0.1 ** (1 / p), 3)) for p in (1, 2, 3, 10, 100)] == [
    (0.01, 0.1), (0.1, 0.316), (0.215, 0.464), (0.631, 0.794), (0.955, 0.977)]
assert [(rnd(contrast[p][2], 3), rnd(contrast[p][3], 3), rnd(contrast[p][1], 2)) for p in (2, 10, 100, 1000)] == [
    (0.014, 1.07, 78.97), (0.506, 1.873, 3.66), (3.334, 4.764, 1.43), (12.176, 13.607, 1.12)]
assert [(rnd(noise[m][0], 3), rnd(noise[m][1], 3)) for m in (0, 2, 5, 10, 20, 50, 100)] == [
    (0.961, 0.983), (0.959, 0.983), (0.955, 0.982), (0.949, 0.979), (0.930, 0.967), (0.890, 0.962), (0.813, 0.943)]
wtd = out['weighted']
assert [tuple(rnd(wtd[d][w][wtd[d]['k'].index(k)], 3) for d in ('wine', 'breast cancer') for w in ('uniform', 'distance'))
        for k in (1, 5, 15, 25, 51, 101)] == [
    (0.955, 0.955, 0.953, 0.953), (0.961, 0.961, 0.965, 0.965), (0.978, 0.972, 0.960, 0.961),
    (0.977, 0.977, 0.953, 0.954), (0.956, 0.972, 0.949, 0.949), (0.860, 0.972, 0.933, 0.940)]
assert np.bincount(yw).tolist() == [59, 71, 48] and C_[~mis, 2].max() == 44
print('fix-round asserts pass')
