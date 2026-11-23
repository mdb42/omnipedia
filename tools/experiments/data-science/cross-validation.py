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
