"""Numbers for the Library article cross-validation.

1. Diabetes (dsdata.diabetes(), 442 patients), linear regression on all ten inputs, 10-fold CV
   with KFold(10, shuffle=True, random_state=0), the folds of multiple-linear-regression:
   fold sizes, fold MSEs, their mean, SD and SD/sqrt(10); training MSE.
2. LOOCV for least squares: 442 refits against the leverage shortcut
   CV = mean(((y - yhat)/(1 - h))^2), for BMI alone and for all ten inputs; GCV.
3. Fold assignment: 10-fold CV MSE over 200 different random fold assignments (seed 742);
   the average of 10 repeats.
4. Simulation, where the true error is known. x ~ Uniform(0, 1), y = sin(5x) + N(0, 0.3^2),
   training sets of n = 40; a cubic fitted by least squares (Legendre basis), and 1-nearest-
   neighbor regression. For 2,000 training sets (seed 742): the conditional error
   Err_T = 0.09 + integral of (fhat - f)^2 over [0, 1] (computed on 2,001 grid points); 2-, 5-,
   10- and 20-fold CV and LOOCV (for the cubic by the leverage shortcut); 10-fold CV repeated 10 times. For each: mean, bias against
   the expected error Err = mean Err_T, SD, root mean squared difference from Err_T, correlation
   with Err_T; the average naive standard error SD(fold MSEs)/sqrt(K) against the actual SD.
   Also the expected error of a fit to n(K-1)/K points (learning curve).
5. Tuning and nested CV. (a) Diabetes, k-NN on standardized BMI and S5, k = 1..100: 10-fold CV
   curve (folds above), its minimum; nested CV with the same outer folds and an inner 10-fold CV
   (inner folds shuffled, random_state=1) that chooses k in each outer training part.
   (b) Null data: n = 50, ten standard normal inputs, y ~ N(0, 1) independent of them. k-NN with
   k = 1..40 tuned by 10-fold CV. 300 data sets (seed 742): the minimum of the CV curve, the nested
   CV estimate, and the true error of the tuned model, 1 + mean squared prediction over 5,000 fresh inputs.
Writes data/cross-validation.json for tools/figures/cross-validation.py.

Run: python tools/experiments/data-science/cross-validation.py
"""
import os
import sys

import numpy as np
from numpy.polynomial import legendre as L
from sklearn.model_selection import KFold

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

X, y, names = diabetes()
n = len(y)
A1 = np.column_stack([np.ones(n), X])
rng = np.random.default_rng(742)
out = {}
folds0 = list(KFold(10, shuffle=True, random_state=0).split(X))


def ls_fold_mse(A, y, folds):
    res = []
    for tr, te in folds:
        b = np.linalg.lstsq(A[tr], y[tr], rcond=None)[0]
        res.append(np.mean((A[te] @ b - y[te]) ** 2))
    return np.array(res)


print('=== 1. 10-fold CV, diabetes, ten inputs ===')
fm = ls_fold_mse(A1, y, folds0)
sizes = [len(te) for _, te in folds0]
b = np.linalg.lstsq(A1, y, rcond=None)[0]
train_mse = np.mean((A1 @ b - y) ** 2)
# R^2 per fold, as in multiple-linear-regression (held-out fold's own mean)
r2 = [1 - np.mean((A1[te] @ np.linalg.lstsq(A1[tr], y[tr], rcond=None)[0] - y[te]) ** 2) / np.var(y[te])
      for tr, te in folds0]
print('fold sizes', sizes)
print('fold MSEs', np.round(fm, 1).tolist())
print(f'CV MSE {fm.mean():.1f}  SD {fm.std(ddof=1):.1f}  SE {fm.std(ddof=1) / np.sqrt(10):.1f}  '
      f'min {fm.min():.1f} max {fm.max():.1f}; training MSE {train_mse:.1f}; mean fold R2 {np.mean(r2):.3f}')
pooled = np.mean(np.concatenate([(A1[te] @ np.linalg.lstsq(A1[tr], y[tr], rcond=None)[0] - y[te]) ** 2
                                 for tr, te in folds0]))
print(f'pooled over all 442 held-out predictions: {pooled:.1f}')
out['cv10'] = dict(sizes=sizes, folds=fm.tolist(), mean=fm.mean(), sd=fm.std(ddof=1),
                   se=fm.std(ddof=1) / np.sqrt(10), train=train_mse)

print('\n=== 2. LOOCV shortcut ===')
loo = {}
for label, A in (('BMI', A1[:, [0, 3]]), ('ten', A1)):
    brute = np.empty(n)
    for i in range(n):
        m = np.ones(n, bool)
        m[i] = False
        bi = np.linalg.lstsq(A[m], y[m], rcond=None)[0]
        brute[i] = y[i] - A[i] @ bi
    H = A @ np.linalg.solve(A.T @ A, A.T)
    h = np.diag(H)
    e = y - H @ y
    short = e / (1 - h)
    gcv = np.mean((e / (1 - h.mean())) ** 2)
    print(f'{label}: LOOCV brute {np.mean(brute ** 2):.3f}  shortcut {np.mean(short ** 2):.3f}  '
          f'max |diff| in deleted residuals {np.max(np.abs(brute - short)):.2e}; GCV {gcv:.3f}; '
          f'training MSE {np.mean(e ** 2):.3f}; trace(H) {h.sum():.3f}; leverage range {h.min():.4f}-{h.max():.4f}')
    i = int(np.argmax(h))
    print(f'   highest-leverage patient #{i}: h = {h[i]:.4f}, residual {e[i]:.2f}, deleted residual {short[i]:.2f}')
    loo[label] = dict(brute=np.mean(brute ** 2), short=np.mean(short ** 2), gcv=gcv, train=np.mean(e ** 2),
                      hmin=h.min(), hmax=h.max(), imax=i, e=e[i], d=short[i])
out['loo'] = loo

print('\n=== 3. Different fold assignments ===')
vals = np.array([ls_fold_mse(A1, y, list(KFold(10, shuffle=True, random_state=int(s)).split(X))).mean()
                 for s in rng.integers(0, 2**31, 200)])
print(f'10-fold CV MSE over 200 assignments: mean {vals.mean():.1f} SD {vals.std(ddof=1):.1f} '
      f'range {vals.min():.1f}-{vals.max():.1f}')
rep = vals.reshape(20, 10).mean(1)
print(f'average of 10 repeats (20 such averages): SD {rep.std(ddof=1):.1f}')
out['assign'] = dict(mean=vals.mean(), sd=vals.std(ddof=1), lo=vals.min(), hi=vals.max(), sd10=rep.std(ddof=1))

print('\n=== 4. Simulation: bias and variance of CV estimates ===')
SIG, NS, RS = 0.3, 40, 2000
grid = np.linspace(0, 1, 2001)
fg = np.sin(5 * grid)


def V(x, d):
    return L.legvander(2 * x - 1, d)


def fit_predict(method, xtr, ytr, xev):
    """Cubic least squares ('cubic') or 1-nearest-neighbor regression ('1nn') in one input."""
    if method == 'cubic':
        c = np.linalg.lstsq(V(xtr, 3), ytr, rcond=None)[0]
        return V(xev, 3) @ c
    j = np.abs(xev[:, None] - xtr[None, :]).argmin(1)
    return ytr[j]


def cv_est(method, x, yy, K, rng):
    fl = np.array_split(rng.permutation(len(x)), K)
    sq = np.empty(len(x))
    errs = []
    for f in fl:
        m = np.ones(len(x), bool)
        m[f] = False
        sq[f] = (fit_predict(method, x[m], yy[m], x[f]) - yy[f]) ** 2
        errs.append(sq[f].mean())
    errs = np.array(errs)
    return sq.mean(), errs.std(ddof=1) / np.sqrt(K)


def loocv(method, x, yy):
    if method == 'cubic':
        A = V(x, 3)
        H = A @ np.linalg.pinv(A)
        e = yy - H @ yy
        return np.mean((e / (1 - np.diag(H))) ** 2)
    return cv_est(method, x, yy, len(x), np.random.default_rng(0))[0]


def err_T(method, x, yy):
    return SIG ** 2 + np.mean((fit_predict(method, x, yy, grid) - fg) ** 2)


sim = {}
for method in ('cubic', '1nn'):
    keys = ['K2', 'K5', 'K10', 'K20', 'LOO', 'K10x10']
    est = {k: np.empty(RS) for k in keys}
    nse = {k: np.empty(RS) for k in ('K5', 'K10')}
    ET = np.empty(RS)
    for r in range(RS):
        x = rng.uniform(0, 1, NS)
        yy = np.sin(5 * x) + rng.normal(0, SIG, NS)
        ET[r] = err_T(method, x, yy)
        for K in (2, 5, 10, 20):
            v, s = cv_est(method, x, yy, K, rng)
            est[f'K{K}'][r] = v
            if K in (5, 10):
                nse[f'K{K}'][r] = s
        est['LOO'][r] = loocv(method, x, yy)
        est['K10x10'][r] = np.mean([cv_est(method, x, yy, 10, rng)[0] for _ in range(10)])
    Err = ET.mean()
    print(f'{method}: expected error Err = {Err:.4f}; SD of Err_T across training sets {ET.std(ddof=1):.4f}')
    rows = {}
    for k in keys:
        e = est[k]
        rows[k] = dict(mean=e.mean(), bias=e.mean() - Err, sd=e.std(ddof=1),
                       rmse_T=np.sqrt(np.mean((e - ET) ** 2)), corr=np.corrcoef(e, ET)[0, 1],
                       med=float(np.median(e)), p10=float(np.percentile(e, 10)), p90=float(np.percentile(e, 90)))
        print(f'  {k:7s}: mean {e.mean():.4f} bias {e.mean() - Err:+.4f} SD {e.std(ddof=1):.4f} '
              f'RMS diff from Err_T {rows[k]["rmse_T"]:.4f} corr with Err_T {rows[k]["corr"]:+.3f} '
              f'median {np.median(e):.4f} 10th-90th {rows[k]["p10"]:.4f}-{rows[k]["p90"]:.4f}')
    for k in ('K5', 'K10'):
        print(f'  naive SE for {k}: mean {nse[k].mean():.4f} vs actual SD of estimate {est[k].std(ddof=1):.4f}')
    lc = {}
    for m in (20, 32, 36, 38, 39, 40):
        vals_ = []
        for _ in range(RS):
            xm = rng.uniform(0, 1, m)
            vals_.append(err_T(method, xm, np.sin(5 * xm) + rng.normal(0, SIG, m)))
        lc[m] = float(np.mean(vals_))
    print('  expected error by training size:', {k: round(v, 4) for k, v in lc.items()})
    sim[method] = dict(Err=Err, sdT=ET.std(ddof=1), rows=rows, lc=lc,
                       nse={k: nse[k].mean() for k in nse},
                       est={k: est[k].tolist() for k in ('K2', 'K5', 'K10', 'LOO')}, ET=ET.tolist())
out['sim'] = sim

print('\n=== 5a. Tuning k for k-NN on BMI and S5, plain vs nested CV ===')
Z = X[:, [2, 8]]
KS = np.arange(1, 101)


def knn_sq(ztr, ytr, zev, yev, ks):
    mu, sd = ztr.mean(0), ztr.std(0)
    a, b_ = (ztr - mu) / sd, (zev - mu) / sd
    dd = ((b_[:, None, :] - a[None, :, :]) ** 2).sum(2)
    order = np.argsort(dd, axis=1, kind='stable')
    csum = np.cumsum(ytr[order], axis=1)
    return (csum[:, ks - 1] / ks - yev[:, None]) ** 2      # m x len(ks)


def cv_curve(z, yy, folds, ks):
    sq = np.zeros((len(yy), len(ks)))
    for tr, te in folds:
        sq[te] = knn_sq(z[tr], yy[tr], z[te], yy[te], ks)
    return sq.mean(0)


curve = cv_curve(Z, y, folds0, KS)
kbest = int(KS[np.argmin(curve)])
print(f'plain 10-fold CV: best k = {kbest}, CV MSE {curve.min():.1f}; at k=1 {curve[0]:.1f}, k=100 {curve[-1]:.1f}')
nested_sq = np.empty(n)
chosen = []
for tr, te in folds0:
    inner = list(KFold(10, shuffle=True, random_state=1).split(tr))
    inner = [(tr[a], tr[b_]) for a, b_ in inner]
    ic = np.zeros(len(KS))
    sq = np.zeros((n, len(KS)))
    for a, b_ in inner:
        sq[b_] = knn_sq(Z[a], y[a], Z[b_], y[b_], KS)
    ic = sq[tr].mean(0)
    kk = int(KS[np.argmin(ic)])
    chosen.append(kk)
    nested_sq[te] = knn_sq(Z[tr], y[tr], Z[te], y[te], np.array([kk]))[:, 0]
print(f'nested CV MSE {nested_sq.mean():.1f}; k chosen in the outer folds: {chosen}')
out['nested_dia'] = dict(curve=curve.tolist(), kbest=kbest, cvmin=curve.min(), nested=nested_sq.mean(), chosen=chosen)

print('\n=== 5b. Null data: tuned k-NN ===')
NN, PN, RN = 50, 10, 300
KN = np.arange(1, 41)
mins, nesteds, trues, kch = [], [], [], []
Xf = rng.standard_normal((5000, PN))
for r in range(RN):
    Xr = rng.standard_normal((NN, PN))
    yr = rng.standard_normal(NN)
    fo = list(KFold(10, shuffle=True, random_state=int(rng.integers(2**31))).split(Xr))
    c = cv_curve(Xr, yr, fo, KN)
    kk = int(KN[np.argmin(c)])
    mins.append(c.min())
    kch.append(kk)
    # y is independent of x with mean 0 and variance 1, so the true error is 1 + E[prediction^2]
    trues.append(1 + np.mean(knn_sq(Xr, yr, Xf, np.zeros(len(Xf)), np.array([kk]))[:, 0]))
    nsq = np.empty(NN)
    for tr, te in fo:
        inner = [(tr[a], tr[b_]) for a, b_ in KFold(10, shuffle=True, random_state=int(rng.integers(2**31))).split(tr)]
        sq = np.zeros((NN, len(KN)))
        for a, b_ in inner:
            sq[b_] = knn_sq(Xr[a], yr[a], Xr[b_], yr[b_], KN)
        k2 = int(KN[np.argmin(sq[tr].mean(0))])
        nsq[te] = knn_sq(Xr[tr], yr[tr], Xr[te], yr[te], np.array([k2]))[:, 0]
    nesteds.append(nsq.mean())
mins, nesteds, trues = map(np.array, (mins, nesteds, trues))
print(f'minimum of CV curve: mean {mins.mean():.3f}; nested CV: mean {nesteds.mean():.3f}; '
      f'true error of tuned model: mean {trues.mean():.3f}; share of data sets with min CV < 1: {np.mean(mins < 1):.3f}')
print(f'chosen k: median {np.median(kch):.0f}')
out['nested_null'] = dict(min=mins.mean(), nested=nesteds.mean(), true=trues.mean(), share=float(np.mean(mins < 1)),
                          kmed=float(np.median(kch)))

save('cross-validation', out)

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: leverages sum to p and lie between 1/n and 1 when the model has an intercept.
for lab, A_ in (('BMI', np.column_stack([np.ones(n), X[:, 2]])), ('ten', A1)):
    H_ = A_ @ np.linalg.solve(A_.T @ A_, A_.T)
    h_ = np.diag(H_)
    rowsq = (H_ ** 2).sum(1)
    Hc = H_ - np.ones((n, n)) / n
    print(f'Problem 1: {lab}: sum of leverages {math.fsum(h_):.6f}; min {h_.min():.5f} (1/n = {1 / n:.5f}); max {h_.max():.4f}; '
          f'max |h_i - sum_j H_ij^2| {np.abs(h_ - rowsq).max():.1e}')
    assert abs(math.fsum(h_) - A_.shape[1]) < 1e-9 and np.allclose(h_, rowsq, atol=1e-12)
    assert np.allclose(Hc @ Hc, Hc, atol=1e-10) and h_.min() >= 1 / n - 1e-12 and h_.max() < 1
assert rnd(1 / n, 5) == 0.00226

# Problem 2: the K-fold shortcut for least squares: held-out residuals of fold k are (I - H_kk)^{-1} e_k.
H1 = A1 @ np.linalg.solve(A1.T @ A1, A1.T)
e1 = y - H1 @ y
sq_short, sq_brute = np.empty(n), np.empty(n)
for tr, te in folds0:
    Hkk = H1[np.ix_(te, te)]
    sq_short[te] = np.linalg.solve(np.eye(len(te)) - Hkk, e1[te]) ** 2
    bk = np.linalg.lstsq(A1[tr], y[tr], rcond=None)[0]
    sq_brute[te] = (y[te] - A1[te] @ bk) ** 2
cv_short = math.fsum(sq_short) / n
print(f'Problem 2: pooled 10-fold CV by the block shortcut {cv_short:.3f}; by refitting {math.fsum(sq_brute) / n:.3f}; '
      f'max |diff| {np.abs(np.sqrt(sq_short) - np.sqrt(sq_brute)).max():.1e}')
assert abs(cv_short - math.fsum(sq_brute) / n) < 1e-6 and rnd(cv_short, 1) == 2987.3
eig_k = [np.linalg.eigvalsh(H1[np.ix_(te, te)]).max() for _, te in folds0]
print(f'  largest eigenvalue of any H_kk: {max(eig_k):.4f}')
assert max(eig_k) < 1 and rnd(max(eig_k), 4) == 0.2682

# Problem 3: the one-standard-error rule for k in k-NN (larger k = smoother = simpler), same ten folds.
sq_all = np.zeros((n, len(KS)))
for tr, te in folds0:
    sq_all[te] = knn_sq(Z[tr], y[tr], Z[te], y[te], KS)
fold_mse = np.array([sq_all[te].mean(0) for _, te in folds0])     # 10 x 100
pooled_curve = sq_all.mean(0)
jb = int(np.argmin(pooled_curve))
se_b = fold_mse[:, jb].std(ddof=1) / math.sqrt(10)
thr = pooled_curve[jb] + se_b
k_1se = int(KS[np.max(np.where(pooled_curve <= thr)[0])])
print(f'Problem 3: minimum at k = {KS[jb]} ({pooled_curve[jb]:.1f}); SE {se_b:.1f}; threshold {thr:.1f}; '
      f'one-SE choice k = {k_1se} (CV MSE {pooled_curve[k_1se - 1]:.1f})')
assert KS[jb] == 22 and rnd(pooled_curve[jb], 1) == 3226.3
assert rnd(se_b, 1) == 131.5 and rnd(thr, 1) == 3357.9 and k_1se == 86
assert rnd(pooled_curve[k_1se - 1], 1) == 3357.1 and rnd(pooled_curve[-1], 1) == 3362.0
assert rnd(pooled_curve[-1] - pooled_curve[jb], 0) == 136
# The same with scikit-learn's KNeighborsRegressor, whose tie-breaking depends on the search algorithm.
from sklearn.neighbors import KNeighborsRegressor  # noqa: E402
sk_res = {}
for alg in ('auto', 'brute'):
    sq_sk = np.zeros((n, len(KS)))
    for tr, te in folds0:
        mu_, sd_ = Z[tr].mean(0), Z[tr].std(0)
        a_, b_ = (Z[tr] - mu_) / sd_, (Z[te] - mu_) / sd_
        for j_, k_ in enumerate(KS):
            sq_sk[te, j_] = (KNeighborsRegressor(n_neighbors=int(k_), algorithm=alg).fit(a_, y[tr]).predict(b_) - y[te]) ** 2
    cur = sq_sk.mean(0)
    jm = int(np.argmin(cur))
    fm_sk = np.array([sq_sk[te].mean(0) for _, te in folds0])
    se_sk = fm_sk[:, jm].std(ddof=1) / math.sqrt(10)
    k_sk = int(KS[np.max(np.where(cur <= cur[jm] + se_sk)[0])])
    sk_res[alg] = (int(KS[jm]), cur[jm], se_sk, k_sk)
    print(f'  scikit-learn ({alg}): minimum at k = {KS[jm]} ({cur[jm]:.1f}); SE {se_sk:.1f}; one-SE choice k = {k_sk}')
assert sk_res['auto'][0] == 22 and rnd(sk_res['auto'][1], 1) == 3228.2 and rnd(sk_res['auto'][2], 1) == 130.1
assert sk_res['auto'][3] == 86
assert sk_res['brute'][0] == 22 and rnd(sk_res['brute'][1], 1) == 3225.3 and sk_res['brute'][3] == 85
print('review-pass asserts passed')

print('\n== Review pass (Dec 2026): values on the page, the variance tests and the scikit-learn code')
# Section 1: the ten folds of the ten-input regression.
assert sizes == [45, 45] + [44] * 8
assert [rnd(v, 1) for v in fm] == [3112.0, 3766.9, 2346.3, 3501.1, 2651.4, 3359.2, 2644.8, 3098.3, 2254.6, 3117.8]
assert rnd(fm.mean(), 1) == 2985.2 and rnd(fm.std(ddof=1), 1) == 498.1 and rnd(fm.std(ddof=1) / math.sqrt(10), 1) == 157.5
assert rnd(train_mse, 1) == 2859.7 and rnd(pooled, 1) == 2987.3 and rnd(fm.min(), 0) == 2255 and rnd(fm.max(), 0) == 3767
print(f'training MSE below pooled CV by {100 * (pooled - train_mse) / pooled:.2f}%')
assert rnd(100 * (pooled - train_mse) / pooled, 0) == 4
# Section 2: leave-one-out, the shortcut and GCV.
Lt, Lb = out['loo']['ten'], out['loo']['BMI']
assert rnd(Lt['brute'], 3) == 3001.753 and rnd(Lt['short'], 3) == 3001.753 and rnd(Lt['short'], 1) == 3001.8
assert rnd(Lt['gcv'], 1) == 3007.5 and rnd(Lt['hmin'], 4) == 0.0072 and rnd(Lt['hmax'], 4) == 0.1276
assert rnd(Lt['e'], 2) == -37.31 and rnd(Lt['d'], 2) == -42.77
assert rnd(Lb['brute'], 1) == 3923.0 and rnd(Lb['train'], 1) == 3890.5 and Lb['hmax'] < 0.032
H10 = A1 @ np.linalg.solve(A1.T @ A1, A1.T)
d10 = (y - H10 @ y) / (1 - np.diag(H10))
br10 = np.array([y[i] - A1[i] @ np.linalg.lstsq(np.delete(A1, i, 0), np.delete(y, i), rcond=None)[0] for i in range(n)])
assert np.abs(br10 - d10).max() < 2e-11
# Section 3: fold assignments.
Ag = out['assign']
assert rnd(Ag['mean'], 1) == 3008.7 and rnd(Ag['sd'], 1) == 21.4 and rnd(Ag['lo'], 0) == 2962 and rnd(Ag['hi'], 0) == 3061
assert rnd(Ag['sd10'], 1) == 6.8
# Section 4: the simulation tables, learning curves, correlations and naive standard errors.
TABLE = {'cubic': {'K2': (0.1279, 0.0229, 0.0858), 'K5': (0.1083, 0.0033, 0.0292), 'K10': (0.1057, 0.0007, 0.0267),
                   'K20': (0.1050, 0.0000, 0.0258), 'LOO': (0.1046, -0.0004, 0.0255), 'K10x10': (0.1059, 0.0009, 0.0260)},
         '1nn': {'K2': (0.1946, 0.0106, 0.0627), 'K5': (0.1871, 0.0031, 0.0567), 'K10': (0.1850, 0.0010, 0.0554),
                 'K20': (0.1845, 0.0005, 0.0556), 'LOO': (0.1840, 0.0000, 0.0551), 'K10x10': (0.1848, 0.0008, 0.0534)}}
for m_, tab in TABLE.items():
    for k_, (mu_, bi_, sd_) in tab.items():
        r_ = sim[m_]['rows'][k_]
        assert (rnd(r_['mean'], 4), rnd(r_['bias'], 4) + 0.0, rnd(r_['sd'], 4)) == (mu_, bi_, sd_), (m_, k_)
Sc, S1 = sim['cubic'], sim['1nn']
assert rnd(Sc['Err'], 4) == 0.1050 and rnd(S1['Err'], 4) == 0.1840
assert rnd(Sc['sdT'], 4) == 0.0124 and rnd(S1['sdT'], 4) == 0.0251
assert rnd(Sc['rows']['K10']['corr'], 2) == -0.03 and rnd(S1['rows']['K10']['corr'], 2) == 0.47
assert rnd(Sc['nse']['K10'], 4) == 0.0228 and rnd(S1['nse']['K10'], 4) == 0.0369
assert [rnd(Sc['lc'][m_], 4) for m_ in (20, 32, 36, 39)] == [0.1289, 0.1094, 0.1068, 0.1058]
LCK = {'K2': 20, 'K5': 32, 'K10': 36, 'LOO': 39}
gc = [Sc['rows'][k_]['mean'] - Sc['lc'][m_] for k_, m_ in LCK.items()]
g1 = [S1['rows'][k_]['mean'] - S1['lc'][m_] for k_, m_ in LCK.items()]
print('CV mean minus learning curve, cubic:', [f'{v:+.5f}' for v in gc], ' 1nn:', [f'{v:+.5f}' for v in g1])
assert all(v < 0 for v in gc) and rnd(-max(gc), 4) == 0.0010 and rnd(-min(gc), 4) == 0.0013
assert all(v > 0 for v in g1) and rnd(min(g1), 4) == 0.0002 and rnd(max(g1), 4) == 0.0015
assert rnd(100 * Sc['rows']['K2']['bias'] / Sc['Err'], 0) == 22
assert all(abs(Sc['rows'][k_]['bias']) / Sc['Err'] < 0.01 for k_ in ('K10', 'K20', 'LOO', 'K10x10'))
assert rnd(Sc['lc'][20] - Sc['lc'][40], 4) == 0.0237 and rnd(S1['lc'][20] - S1['lc'][40], 4) == 0.0091
sd1 = [S1['rows'][k_]['sd'] for k_ in ('K5', 'K10', 'K20', 'LOO')]
assert rnd(max(sd1) - min(sd1), 4) == 0.0017
# The variance steps: bootstrap over the 2,000 training sets (the independent unit), Holm over the six.
rng_b = np.random.default_rng(20261224)
BB_, steps, pvals, bdist = 4000, (('K2', 'K5'), ('K5', 'K10'), ('K10', 'LOO')), [], {}
for m_ in ('cubic', '1nn'):
    E_ = {k_: np.array(v) for k_, v in sim[m_]['est'].items()}
    idx_ = rng_b.integers(0, RS, (BB_, RS))
    for a_, b2_ in steps:
        bd_ = np.array([E_[a_][i_].std(ddof=1) - E_[b2_][i_].std(ddof=1) for i_ in idx_])
        p_ = max(2 * min(np.mean(bd_ <= 0), np.mean(bd_ >= 0)), 2 / BB_)
        pvals.append(p_)
        bdist[(m_, a_, b2_)] = bd_
        print(f'  {m_} SD {a_} - {b2_}: {E_[a_].std(ddof=1) - E_[b2_].std(ddof=1):+.5f}, bootstrap p {p_:.4f}')
order_ = np.argsort(pvals)
adj_, run_ = np.empty(6), 0.0
for r_, j_ in enumerate(order_):
    run_ = max(run_, min(1.0, (6 - r_) * pvals[j_]))
    adj_[j_] = run_
print('  Holm-adjusted:', [f'{v:.4f}' for v in adj_])
assert all(adj_[j_] < 0.005 for j_ in (0, 1, 2, 3)) and all(adj_[j_] > 0.05 for j_ in (4, 5))
assert rnd(pvals[4], 2) == 0.06 and rnd(pvals[5], 2) == 0.35
# Section 5a: tuning and nested cross-validation on the diabetes data.
Nd = out['nested_dia']
assert rnd(curve[0], 1) == 5633.2 and rnd(Nd['cvmin'], 1) == 3226.3 and Nd['kbest'] == 22 and rnd(curve[-1], 1) == 3362.0
assert rnd(Nd['nested'], 1) == 3301.0 and sorted(Nd['chosen']) == [17, 19, 20, 20, 20, 21, 21, 21, 32, 68]
assert rnd(100 * (Nd['nested'] - Nd['cvmin']) / Nd['nested'], 0) == 2
# Section 5b: null data.
Nn = out['nested_null']
assert (rnd(Nn['min'], 3), rnd(Nn['nested'], 3), rnd(Nn['true'], 3), rnd(100 * Nn['share'], 1)) == (0.985, 1.057, 1.063, 54.7)
assert rnd(Nn['true'] - Nn['nested'], 3) == 0.006
# In Python: the page's scikit-learn code, and why its nested estimate differs from the script's.
from sklearn.datasets import load_diabetes  # noqa: E402
from sklearn.linear_model import LinearRegression  # noqa: E402
from sklearn.model_selection import GridSearchCV, cross_val_score, cross_validate  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
import sklearn  # noqa: E402
Xs, ys = load_diabetes(return_X_y=True, scaled=False)
assert np.allclose(Xs, X) and np.allclose(ys, y)
kf0 = KFold(n_splits=10, shuffle=True, random_state=0)
mse_s = -cross_val_score(LinearRegression(), Xs, ys, cv=kf0, scoring='neg_mean_squared_error')
grid_ = GridSearchCV(make_pipeline(StandardScaler(), KNeighborsRegressor()),
                     {'kneighborsregressor__n_neighbors': range(1, 101)},
                     cv=KFold(10, shuffle=True, random_state=1), scoring='neg_mean_squared_error')
res_ = cross_validate(grid_, Xs[:, [2, 8]], ys, cv=kf0, scoring='neg_mean_squared_error', return_estimator=True)
nest_sk = -res_['test_score'].mean()
k_sk_nest = [e_.best_params_['kneighborsregressor__n_neighbors'] for e_ in res_['estimator']]
fold_means = [nested_sq[te].mean() for _, te in folds0]
print(f'scikit-learn {sklearn.__version__}: CV {mse_s.mean():.1f} SE {mse_s.std(ddof=1) / math.sqrt(10):.1f}; '
      f'nested {nest_sk:.1f}, k chosen {k_sk_nest}')
print(f'script neighbors, outer fold MSEs averaged: {np.mean(fold_means):.1f} (pooled {nested_sq.mean():.1f}); '
      f'script k chosen {chosen}')
assert rnd(mse_s.mean(), 1) == 2985.2 and rnd(mse_s.std(ddof=1) / math.sqrt(10), 1) == 157.5
assert rnd(nest_sk, 1) == 3296.3 and rnd(np.mean(fold_means), 1) == 3299.6
diffs_ = [(a_, b2_) for a_, b2_ in zip(chosen, k_sk_nest) if a_ != b2_]
assert sorted(diffs_) == [(20, 19), (68, 69)]
# Worked problems 1 and 2: the remaining printed values.
assert rnd(Lb['hmin'], 5) == 0.00226 and rnd(Lt['hmin'], 5) == 0.00719 and rnd(Lb['hmax'], 4) == 0.0314
assert np.abs(np.sqrt(sq_short) - np.sqrt(sq_brute)).max() < 2e-11 and rnd(cv_short, 3) == 2987.292
# Fix round (Dec 2026): bias by the learning curve, interval for SD(LOO) - SD(10-fold), SD of the 10-fold
# estimate against the naive SE, the 2-fold bias ratio, and the nested estimate under other neighbor searches.
lcb10 = 100 * (Sc['lc'][36] - Sc['lc'][40]) / Sc['lc'][40]
print(f'cubic 10-fold bias: measured {100 * Sc["rows"]["K10"]["bias"] / Sc["Err"]:.2f}%, by the learning curve {lcb10:.2f}%')
assert rnd(100 * Sc['rows']['K10']['bias'] / Sc['Err'], 1) == 0.7 and rnd(lcb10, 1) == 1.5
for m_ in ('cubic', '1nn'):
    lo_, hi_ = np.percentile(-bdist[(m_, 'K10', 'LOO')], [2.5, 97.5])
    print(f'  {m_}: SD(LOO) - SD(10-fold) bootstrap 95% interval {lo_:+.4f} to {hi_:+.4f}')
    if m_ == 'cubic':
        assert hi_ < 0 and (rnd(lo_, 4), rnd(hi_, 4)) == (-0.0020, -0.0005)
    else:
        ci1 = (lo_, hi_)
        assert (rnd(lo_, 4), rnd(hi_, 4)) == (-0.0011, 0.0004) and hi_ / S1['rows']['K10']['sd'] < 0.01
sdb = {}
for m_ in ('cubic', '1nn'):
    e10 = np.array(sim[m_]['est']['K10'])
    bs_ = np.array([e10[rng_b.integers(0, RS, RS)].std(ddof=1) for _ in range(BB_)])
    sdb[m_] = np.percentile(bs_, [2.5, 97.5])
    print(f'  {m_}: SD of the 10-fold estimate, bootstrap 95% interval {sdb[m_][0]:.4f} to {sdb[m_][1]:.4f}; '
          f'naive SE {sim[m_]["nse"]["K10"]:.4f}')
assert [rnd(v, 4) for v in sdb['cubic']] == [0.0255, 0.0279] and sdb['cubic'][0] > Sc['nse']['K10']
assert [rnd(v, 4) for v in sdb['1nn']] == [0.0536, 0.0573] and sdb['1nn'][0] > S1['nse']['K10']
assert rnd(S1['rows']['K2']['bias'] / Sc['rows']['K2']['bias'], 2) == 0.46
nest_alg = {}
for alg in ('brute', 'ball_tree'):
    g_ = GridSearchCV(make_pipeline(StandardScaler(), KNeighborsRegressor(algorithm=alg)),
                      {'kneighborsregressor__n_neighbors': range(1, 101)},
                      cv=KFold(10, shuffle=True, random_state=1), scoring='neg_mean_squared_error')
    nest_alg[alg] = -cross_val_score(g_, Xs[:, [2, 8]], ys, cv=kf0, scoring='neg_mean_squared_error').mean()
    print(f'  scikit-learn nested estimate with algorithm={alg!r}: {nest_alg[alg]:.1f}')
assert rnd(nest_alg['brute'], 1) == 3295.8 and rnd(nest_alg['ball_tree'], 1) == 3297.4
print('December review-pass asserts passed')
