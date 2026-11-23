"""Numbers for the Library article training-validation-and-test-sets.

Data: the diabetes study (dsdata.diabetes(): 442 patients, ten baseline inputs, disease
progression one year later) and the Breast Cancer Wisconsin (Diagnostic) data shipped with
scikit-learn (569 masses, 212 malignant).

1. One three-way split of the diabetes data, 60/20/20 (seed 742): k-nearest-neighbor regression
   on standardized BMI and S5 (scaled with the training part's means and SDs), k = 1..100.
   The k with the lowest validation MSE, its validation MSE, and its test MSE.
2. Over 1,000 random 60/20/20 splits (seed 742): mean validation MSE of the chosen k against mean
   test MSE of the chosen k (the optimism of the validation score after selection).
3. Choosing by the test set: on each of 1,000 random splits into 60% training, 20% "test" and 20%
   untouched, all 1,023 non-empty subsets of the ten inputs are fitted by least squares on the
   training part; the subset with the lowest "test" MSE is chosen. Mean "test" MSE of the chosen
   subset against its MSE on the untouched part; the same for the full ten-input model.
4. How noisy one holdout estimate is: linear regression on all ten inputs, 2,000 random splits
   at test fractions 0.1, 0.2, 1/3 and 0.5: mean, SD and 10th/90th percentiles of the test MSE.
   Also the standard error of a single test MSE from the spread of its squared errors.
5. Leakage, after Hastie, Tibshirani and Friedman (2009, sec. 7.10.2): N = 50 cases in two equal
   classes, 5,000 standard normal inputs independent of the class; keep the 100 inputs most
   correlated with the class, classify by 1-nearest neighbor, estimate error by 5-fold CV.
   Wrong way: inputs chosen once from all 50 cases. Right way: chosen inside each fold.
   100 simulated data sets (seed 742).
6. Stratification: breast cancer, 1,000 random 90/10 splits, malignant share of the 57-case
   test part, plain and stratified.
Writes data/training-validation-and-test-sets.json for tools/figures/training-validation-and-test-sets.py.

Run: python tools/experiments/data-science/training-validation-and-test-sets.py
"""
import itertools
import os
import sys

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

X, y, names = diabetes()
n = len(y)
rng = np.random.default_rng(742)
KS = np.arange(1, 101)
out = {}


def knn_curve(xtr, ytr, xev, yev, ks=KS):
    """Validation MSE of k-NN regression for every k in ks (one distance computation)."""
    mu, sd = xtr.mean(0), xtr.std(0)
    a, b = (xtr - mu) / sd, (xev - mu) / sd
    d = ((b[:, None, :] - a[None, :, :]) ** 2).sum(2)
    order = np.argsort(d, axis=1, kind='stable')
    csum = np.cumsum(ytr[order], axis=1)
    pred = csum[:, ks - 1] / ks                      # m x len(ks)
    return ((pred - yev[:, None]) ** 2).mean(0)


def split3(rng, n, ftr=0.6, fva=0.2):
    p = rng.permutation(n)
    a, b = int(round(ftr * n)), int(round((ftr + fva) * n))
    return p[:a], p[a:b], p[b:]


Z = X[:, [2, 8]]   # BMI, S5
print('=== 1. One 60/20/20 split, k-NN on BMI and S5 ===')
tr, va, te = split3(rng, n)
print('sizes', len(tr), len(va), len(te))
vcurve = knn_curve(Z[tr], y[tr], Z[va], y[va])
tcurve = knn_curve(Z[tr], y[tr], Z[te], y[te])
kb = int(KS[np.argmin(vcurve)])
print(f'chosen k = {kb}: validation MSE {vcurve.min():.1f}, test MSE {tcurve[kb - 1]:.1f}')
for k in (1, 5, 10, 20, 50, 100):
    print(f'  k={k:3d}: validation {vcurve[k - 1]:8.1f}  test {tcurve[k - 1]:8.1f}')
# refit on training + validation with the chosen k, test once
trva = np.concatenate([tr, va])
final = knn_curve(Z[trva], y[trva], Z[te], y[te], ks=np.array([kb]))[0]
print(f'refit on training+validation ({len(trva)}), k = {kb}: test MSE {final:.1f}, RMSE {np.sqrt(final):.1f}')
out['one'] = dict(sizes=[len(tr), len(va), len(te)], val=vcurve.tolist(), test=tcurve.tolist(), k=kb,
                  final=final)

print('\n=== 2. Optimism of the validation score after choosing k, 1,000 splits ===')
R = 1000
vbest, tbest, kch = np.empty(R), np.empty(R), np.empty(R, int)
for r in range(R):
    tr, va, te = split3(rng, n)
    vc = knn_curve(Z[tr], y[tr], Z[va], y[va])
    j = int(np.argmin(vc))
    vbest[r] = vc[j]
    kch[r] = KS[j]
    tbest[r] = knn_curve(Z[tr], y[tr], Z[te], y[te], ks=np.array([KS[j]]))[0]
print(f'mean validation MSE of chosen k {vbest.mean():.1f}; mean test MSE of chosen k {tbest.mean():.1f};'
      f' gap {tbest.mean() - vbest.mean():.1f} ({(tbest.mean() / vbest.mean() - 1) * 100:.1f}%)')
print(f'chosen k: median {np.median(kch):.0f}, 10th-90th pct {np.percentile(kch, 10):.0f}-{np.percentile(kch, 90):.0f}')
out['opt_knn'] = dict(val=vbest.mean(), test=tbest.mean(), kmed=float(np.median(kch)),
                      k10=float(np.percentile(kch, 10)), k90=float(np.percentile(kch, 90)))

print('\n=== 3. Choosing among 1,023 input subsets by the test set ===')
subsets = [s for r_ in range(1, 11) for s in itertools.combinations(range(10), r_)]
print('subsets', len(subsets))
R3 = 1000
sel_test, sel_fresh, full_test, full_fresh, sizes = [], [], [], [], []
A1 = np.column_stack([np.ones(n), X])
for r in range(R3):
    tr, te, fr = split3(rng, n)
    best = (np.inf, None)
    for s in subsets:
        cols = [0] + [c + 1 for c in s]
        b = np.linalg.lstsq(A1[np.ix_(tr, cols)], y[tr], rcond=None)[0]
        m = np.mean((A1[np.ix_(te, cols)] @ b - y[te]) ** 2)
        if m < best[0]:
            best = (m, cols, b)
    m, cols, b = best
    sel_test.append(m)
    sel_fresh.append(np.mean((A1[np.ix_(fr, cols)] @ b - y[fr]) ** 2))
    sizes.append(len(cols) - 1)
    bf = np.linalg.lstsq(A1[tr], y[tr], rcond=None)[0]
    full_test.append(np.mean((A1[te] @ bf - y[te]) ** 2))
    full_fresh.append(np.mean((A1[fr] @ bf - y[fr]) ** 2))
sel_test, sel_fresh = np.array(sel_test), np.array(sel_fresh)
full_test, full_fresh = np.array(full_test), np.array(full_fresh)
print(f'chosen subset: mean "test" MSE {sel_test.mean():.1f}, mean untouched MSE {sel_fresh.mean():.1f}, '
      f'gap {sel_fresh.mean() - sel_test.mean():.1f} ({(sel_fresh.mean() / sel_test.mean() - 1) * 100:.1f}%)')
print(f'full model:    mean "test" MSE {full_test.mean():.1f}, mean untouched MSE {full_fresh.mean():.1f}')
print(f'chosen subset size: median {np.median(sizes):.0f}, range {min(sizes)}-{max(sizes)}')
print(f'share of splits where chosen subset beats full model on untouched data: {np.mean(sel_fresh < full_fresh):.3f}')
out['choose_test'] = dict(sel_test=sel_test.mean(), sel_fresh=sel_fresh.mean(), full_test=full_test.mean(),
                          full_fresh=full_fresh.mean(), size_med=float(np.median(sizes)),
                          sel_test_all=sel_test.tolist(), sel_fresh_all=sel_fresh.tolist())

print('\n=== 4. Spread of a single holdout estimate (linear regression, ten inputs) ===')
R4 = 2000
spread = {}
for frac in (0.1, 0.2, 1 / 3, 0.5):
    vals = []
    for r in range(R4):
        p = rng.permutation(n)
        m = int(round(frac * n))
        te, tr = p[:m], p[m:]
        b = np.linalg.lstsq(A1[tr], y[tr], rcond=None)[0]
        vals.append(np.mean((A1[te] @ b - y[te]) ** 2))
    vals = np.array(vals)
    spread[f'{frac:.3f}'] = dict(m=m, mean=vals.mean(), sd=vals.std(ddof=1), p10=np.percentile(vals, 10),
                                  p90=np.percentile(vals, 90), vals=vals.tolist() if frac in (0.1, 0.5) else None)
    print(f'test fraction {frac:.3f} (m = {m:3d}, train {n - m}): mean {vals.mean():7.1f}  SD {vals.std(ddof=1):6.1f}'
          f'  10th-90th {np.percentile(vals, 10):7.1f}-{np.percentile(vals, 90):7.1f}')
out['spread'] = spread
# standard error of one test MSE from its squared errors, for one 80/20 split
p = rng.permutation(n)
te, tr = p[:88], p[88:]
b = np.linalg.lstsq(A1[tr], y[tr], rcond=None)[0]
se2 = (A1[te] @ b - y[te]) ** 2
print(f'one 80/20 split: test MSE {se2.mean():.1f}, SD of squared errors {se2.std(ddof=1):.1f}, '
      f'SE {se2.std(ddof=1) / np.sqrt(len(se2)):.1f}')
out['one_se'] = dict(mse=se2.mean(), sd=se2.std(ddof=1), se=se2.std(ddof=1) / np.sqrt(len(se2)))

print('\n=== 5. Leakage: selecting inputs before cross-validation (ESL 7.10.2 setting) ===')
NL, PL, KEEP, R5 = 50, 5000, 100, 100
cls = np.repeat([0, 1], NL // 2)


def top_inputs(Xs, ys, keep=KEEP):
    yc = ys - ys.mean()
    Xc = Xs - Xs.mean(0)
    corr = (Xc * yc[:, None]).sum(0) / np.sqrt((Xc ** 2).sum(0) * (yc ** 2).sum())
    return np.argsort(-np.abs(corr))[:keep]


def nn1_errors(Xtr, ytr, Xte, yte):
    d = ((Xte[:, None, :] - Xtr[None, :, :]) ** 2).sum(2)
    return np.sum(ytr[np.argmin(d, 1)] != yte)


wrong, right, corr_wrong, corr_right = [], [], [], []
for r in range(R5):
    Xn = rng.standard_normal((NL, PL))
    folds = np.array_split(rng.permutation(NL), 5)
    keep_all = top_inputs(Xn, cls)
    ew = er = 0
    for k, f in enumerate(folds):
        trn = np.setdiff1d(np.arange(NL), f)
        ew += nn1_errors(Xn[np.ix_(trn, keep_all)], cls[trn], Xn[np.ix_(f, keep_all)], cls[f])
        keep_f = top_inputs(Xn[trn], cls[trn])
        er += nn1_errors(Xn[np.ix_(trn, keep_f)], cls[trn], Xn[np.ix_(f, keep_f)], cls[f])
        if k == 0:
            # correlation of the selected inputs with the class on the held-out fold
            def fold_corr(keep):
                xs = Xn[np.ix_(f, keep)]
                yc = cls[f] - cls[f].mean()
                xc = xs - xs.mean(0)
                return (xc * yc[:, None]).sum(0) / np.sqrt((xc ** 2).sum(0) * (yc ** 2).sum())
            sgn_all = np.sign(((Xn[:, keep_all] - Xn[:, keep_all].mean(0)) * (cls - cls.mean())[:, None]).sum(0))
            sgn_f = np.sign(((Xn[np.ix_(trn, keep_f)] - Xn[np.ix_(trn, keep_f)].mean(0))
                             * (cls[trn] - cls[trn].mean())[:, None]).sum(0))
            corr_wrong.append(float(np.mean(fold_corr(keep_all) * sgn_all)))
            corr_right.append(float(np.mean(fold_corr(keep_f) * sgn_f)))
    wrong.append(ew / NL)
    right.append(er / NL)
wrong, right = np.array(wrong), np.array(right)
print(f'wrong way: mean CV error {wrong.mean():.3f} (10th-90th {np.percentile(wrong, 10):.2f}-{np.percentile(wrong, 90):.2f})')
print(f'right way: mean CV error {right.mean():.3f} (10th-90th {np.percentile(right, 10):.2f}-{np.percentile(right, 90):.2f})')
print(f'held-out-fold correlation of selected inputs with class (signed as selected): '
      f'wrong {np.mean(corr_wrong):.3f}, right {np.mean(corr_right):.3f}')
out['leak'] = dict(wrong=wrong.tolist(), right=right.tolist(), cw=float(np.mean(corr_wrong)),
                   cr=float(np.mean(corr_right)))

print('\n=== 6. Stratified splits, breast cancer ===')
bc = load_breast_cancer()
ymal = (bc.target == 0).astype(int)
print('malignant', ymal.sum(), 'of', len(ymal), f'share {ymal.mean():.4f}')
plain, strat = [], []
for r in range(1000):
    _, _, _, yt = train_test_split(bc.data, ymal, test_size=0.1, random_state=r)
    plain.append(yt.mean())
    _, _, _, yt = train_test_split(bc.data, ymal, test_size=0.1, random_state=r, stratify=ymal)
    strat.append(yt.mean())
plain, strat = np.array(plain), np.array(strat)
print(f'test size {len(yt)}; plain: share range {plain.min():.3f}-{plain.max():.3f}, '
      f'10th-90th {np.percentile(plain, 10):.3f}-{np.percentile(plain, 90):.3f}; stratified: {strat.min():.3f}-{strat.max():.3f}')
out['strat'] = dict(m=len(yt), pmin=plain.min(), pmax=plain.max(), p10=np.percentile(plain, 10),
                    p90=np.percentile(plain, 90), smin=strat.min(), smax=strat.max())

save('training-validation-and-test-sets', out)

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact value (a Fraction, or the exact decimal expansion of a float)."""
    if isinstance(v, Fraction):
        v = Decimal(v.numerator) / Decimal(v.denominator)
    return float(Decimal(v).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: interval and test-set size from the single 80/20 split (MSE 2,745.3; SD of squared errors 3,460.8).
mse1, s1, m1 = 2745.3, 3460.8, 88
se1 = s1 / math.sqrt(m1)
lo1, hi1 = mse1 - 1.96 * se1, mse1 + 1.96 * se1
m_needed = (s1 / (0.05 * mse1)) ** 2
print(f'Problem 1: SE {se1:.1f}; 95% interval {lo1:.1f} to {hi1:.1f}; ratio s/MSE {s1 / mse1:.3f}; '
      f'cases for a 5% standard error {m_needed:.1f}')
assert rnd(se1, 1) == 368.9 and rnd(lo1, 0) == 2022 and rnd(hi1, 0) == 3468
assert rnd(s1 / mse1, 2) == 1.26 and math.ceil(m_needed) == 636

# Problem 2: the expected maximum of K independent standard normals (the winner's optimism in units of
# the noise SD when K equally good candidates have independent, normal validation errors).
from scipy.stats import norm  # noqa: E402
zgrid = np.linspace(-12, 12, 2_400_001)


def e_max(K):
    dens = K * norm.pdf(zgrid) * norm.cdf(zgrid) ** (K - 1)
    return float(np.trapezoid(zgrid * dens, zgrid))


emax = {K: e_max(K) for K in (2, 10, 100, 1023)}
print('Problem 2: E[max of K standard normals]: ' + ', '.join(f'K={K}: {v:.4f}' for K, v in emax.items()))
assert abs(emax[2] - 1 / math.sqrt(math.pi)) < 1e-9
assert rnd(emax[2], 4) == 0.5642 and rnd(emax[10], 4) == 1.5388 and rnd(emax[100], 4) == 2.5076
assert rnd(emax[1023], 2) == 3.25
rs2 = np.random.default_rng(742)
sim_max = rs2.normal(size=(200_000, 10)).max(1)
assert abs(sim_max.mean() - emax[10]) < 0.01

# Problem 3: leakage from standardizing on all the data, k-NN (k = 20) on BMI and S5, 1,000 random 80/20 splits.
rs3 = np.random.default_rng(742)
d_leak, mse_right, mse_leak = [], [], []
for _ in range(1000):
    p_ = rs3.permutation(n)
    te_, tr_ = p_[:88], p_[88:]
    mu_r, sd_r = Z[tr_].mean(0), Z[tr_].std(0)
    mu_a, sd_a = Z.mean(0), Z.std(0)
    out_mse = []
    for mu_, sd_ in ((mu_r, sd_r), (mu_a, sd_a)):
        a_, b_ = (Z[tr_] - mu_) / sd_, (Z[te_] - mu_) / sd_
        dd = ((b_[:, None, :] - a_[None, :, :]) ** 2).sum(2)
        o_ = np.argsort(dd, axis=1, kind='stable')[:, :20]
        out_mse.append(float(np.mean((y[tr_][o_].mean(1) - y[te_]) ** 2)))
    mse_right.append(out_mse[0])
    mse_leak.append(out_mse[1])
    d_leak.append(out_mse[1] - out_mse[0])
d_leak = np.array(d_leak)
same = int((d_leak == 0).sum())
print(f'Problem 3: mean test MSE scaler on training part {np.mean(mse_right):.1f}, on all data {np.mean(mse_leak):.1f}; '
      f'difference mean {d_leak.mean():+.2f}, 10th-90th {np.percentile(d_leak, 10):+.1f} to {np.percentile(d_leak, 90):+.1f}; '
      f'identical in {same} of 1000 splits')
assert rnd(np.mean(mse_right), 1) == 3292.2 and rnd(np.mean(mse_leak), 1) == 3293.6
assert rnd(d_leak.mean(), 1) == 1.4 and rnd(np.percentile(d_leak, 10), 1) == -23.3 and rnd(np.percentile(d_leak, 90), 1) == 28.0
assert same == 41

# Problem 4: the malignant share of a random 57-case test set is hypergeometric (569 masses, 212 malignant).
from scipy.stats import hypergeom  # noqa: E402
hg = hypergeom(569, 212, 57)
ex = Fraction(57 * 212, 569)
var = ex * Fraction(569 - 212, 569) * Fraction(569 - 57, 569 - 1)
q10, q90 = int(hg.ppf(0.1)), int(hg.ppf(0.9))
p_lo, p_hi = float(hg.cdf(16)), float(hg.sf(25))
print(f'Problem 4: mean {float(ex):.3f} malignant (share {float(ex) / 57:.4f}), SD {math.sqrt(var):.3f}; '
      f'10th and 90th percentiles {q10} and {q90} ({q10 / 57:.3f} and {q90 / 57:.3f}); '
      f'P(X <= 16) {p_lo:.4f}, P(X >= 26) {p_hi:.4f}')
assert rnd(ex, 2) == 21.24 and rnd(math.sqrt(var), 2) == 3.47
assert (q10, q90) == (17, 26) and rnd(p_lo, 3) == 0.084 and rnd(p_hi, 3) == 0.110
assert rnd(1 - p_lo - p_hi, 3) == 0.806 and rnd(Fraction(17, 57), 3) == 0.298 and rnd(Fraction(25, 57), 3) == 0.439
assert rnd(math.sqrt(var) / 57, 3) == 0.061
assert rnd(hypergeom(569, 11, 57).pmf(0), 2) == 0.31
assert rnd(hg.cdf(25), 3) == 0.890 and q90 == 26
# For an error rate p, the ratio SD / mean of 0-1 losses is sqrt((1 - p) / p).
assert rnd(math.sqrt(0.9 / 0.1), 1) == 3.0 and rnd(math.sqrt(0.95 / 0.05), 1) == 4.4
assert rnd(1 / (1 + 1.261 ** 2), 3) == 0.386     # the ratio exceeds 1.26 whenever p < 0.386
# equicorrelated normals: E[max] = sqrt(1 - rho) E[max of independent]
rho = 0.5
u_ = rs2.normal(size=(200_000, 1))
w_ = rs2.normal(size=(200_000, 10))
zc = math.sqrt(rho) * u_ + math.sqrt(1 - rho) * w_
assert abs(zc.max(1).mean() - math.sqrt(1 - rho) * emax[10]) < 0.01
assert rnd(math.sqrt(2 * math.log(1023)), 2) == 3.72 and rnd(1 / math.sqrt(math.pi), 4) == 0.5642
assert rnd(3.25 * 369, -2) == 1200
print('review-pass asserts passed')
