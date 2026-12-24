"""Numbers for the Library article regression-loss-functions.

Data: the diabetes study (442 patients; see dsdata.py).

1. The five patients of simple-linear-regression: residuals of their least-squares line; MSE, RMSE
   and MAE by hand.
2. The best constant prediction: the mean minimizes squared error and the median absolute error;
   MSE and MAE of each for all 442 patients.
3. A train/test split (two thirds / one third, scikit-learn train_test_split, random_state=742).
   Least squares models: mean only, BMI, BMI + BP + S5, all ten inputs, all ten with degree-2 terms.
   Training and test MSE, RMSE, MAE, R squared (test R squared against the training mean, and
   against the test mean as scikit-learn computes it); RMSE / MAE ratio; median absolute error.
4. One bad value: a training patient's progression multiplied by ten (a misplaced decimal point).
   Least squares, least absolute deviations (median regression) and Huber regression of
   progression on BMI, fitted with and without the bad value; their coefficients and test errors.
   The same bad value placed in the test set instead: how MSE, RMSE and MAE change.
5. MAPE of the three-input model, and its largest terms.
6. Writer pass and fix round (Dec 2026, appended after the review pass): asserts for every number the article
   body prints from sections 1-5; paired t-tests (unit: test patient, conditional on the one training set) of
   five model comparisons with Holm's correction, and a sign-flip randomization test of the same differences;
   where the clean least-squares and least-absolute-deviations lines cross; HuberRegressor on an
   intercept-only model, for Problem 3.
Writes data/regression-loss-functions.json for tools/figures/regression-loss-functions.py.

Run: python tools/experiments/data-science/regression-loss-functions.py
"""
import os
import sys
import warnings

import numpy as np
from sklearn.linear_model import HuberRegressor, LinearRegression, QuantileRegressor
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, ols, save  # noqa: E402

warnings.filterwarnings('ignore')
X, y, names = diabetes()
BMI, BP, S5 = names.index('bmi'), names.index('bp'), names.index('s5')
OUT = {}


def metrics(yy, pp):
    e = yy - pp
    mse = float(np.mean(e ** 2))
    return dict(mse=mse, rmse=float(np.sqrt(mse)), mae=float(np.mean(np.abs(e))),
                medae=float(np.median(np.abs(e))), maxae=float(np.max(np.abs(e))))


print('=== 1. Five patients ===')
x5, y5 = X[:5, BMI], y[:5]
b, f5, e5 = ols(x5, y5)
print(f'line: {b[0]:.3f} + {b[1]:.4f} x; residuals {np.round(e5, 2).tolist()}')
print(f'squared: {np.round(e5 ** 2, 1).tolist()}, sum {np.sum(e5 ** 2):.2f}')
print(f'absolute: {np.round(np.abs(e5), 2).tolist()}, sum {np.sum(np.abs(e5)):.2f}')
m5 = metrics(y5, f5)
print(f'MSE {m5["mse"]:.2f}  RMSE {m5["rmse"]:.2f}  MAE {m5["mae"]:.2f}  RMSE/MAE {m5["rmse"] / m5["mae"]:.3f}')
print(f'share of sum of squares from patient 4: {e5[3] ** 2 / np.sum(e5 ** 2):.3f}; '
      f'share of sum of absolute values: {abs(e5[3]) / np.sum(np.abs(e5)):.3f}')

print('\n=== 2. Best constant ===')
mean, med = y.mean(), np.median(y)
print(f'mean {mean:.3f}, median {med:.1f}')
for lab, c in (('mean', mean), ('median', med)):
    print(f'  predict the {lab}: MSE {np.mean((y - c) ** 2):.1f}, RMSE {np.sqrt(np.mean((y - c) ** 2)):.2f}, MAE {np.mean(np.abs(y - c)):.2f}')
grid = np.arange(100, 200.5, 0.5)
OUT['const'] = dict(grid=grid.tolist(), mse=[float(np.mean((y - c) ** 2)) for c in grid],
                    mae=[float(np.mean(np.abs(y - c))) for c in grid], mean=float(mean), median=float(med))
print(f'skewness of progression: {np.mean((y - mean) ** 3) / np.std(y) ** 3:.3f}')

print('\n=== 3. Models on a train/test split ===')
idx = np.arange(len(y))
itr, ite = train_test_split(idx, test_size=1 / 3, random_state=742)
ytr, yte = y[itr], y[ite]
print(f'training {len(itr)}, test {len(ite)}; training mean {ytr.mean():.2f}, test mean {yte.mean():.2f}')
specs = [('mean only', None, 0), ('BMI', [BMI], 1), ('BMI, BP, S5', [BMI, BP, S5], 1),
         ('all ten', list(range(10)), 1), ('all ten, degree 2', list(range(10)), 2)]
rows = []
for name, cols, deg in specs:
    if cols is None:
        ptr, pte = np.full(len(itr), ytr.mean()), np.full(len(ite), ytr.mean())
        k = 0
    else:
        mdl = make_pipeline(PolynomialFeatures(deg, include_bias=False), LinearRegression())
        mdl.fit(X[itr][:, cols], ytr)
        ptr, pte = mdl.predict(X[itr][:, cols]), mdl.predict(X[ite][:, cols])
        k = mdl[0].n_output_features_
    a, t = metrics(ytr, ptr), metrics(yte, pte)
    r2tr = 1 - a['mse'] / np.mean((ytr - ytr.mean()) ** 2)
    r2te_trmean = 1 - t['mse'] / np.mean((yte - ytr.mean()) ** 2)
    r2te_temean = 1 - t['mse'] / np.mean((yte - yte.mean()) ** 2)
    rows.append(dict(name=name, k=k, train=a, test=t, r2tr=r2tr, r2te=r2te_temean, r2te_trmean=r2te_trmean))
    print(f'{name:18s} ({k:2d} columns) train: MSE {a["mse"]:7.1f} RMSE {a["rmse"]:5.2f} MAE {a["mae"]:5.2f} R2 {r2tr:.3f} | '
          f'test: MSE {t["mse"]:7.1f} RMSE {t["rmse"]:5.2f} MAE {t["mae"]:5.2f} medAE {t["medae"]:5.2f} max {t["maxae"]:6.1f} '
          f'R2 {r2te_temean:.3f} (vs training mean {r2te_trmean:.3f}) RMSE/MAE {t["rmse"] / t["mae"]:.3f}')
OUT['models'] = rows
print(f'normal errors: RMSE/MAE = sqrt(pi/2) = {np.sqrt(np.pi / 2):.4f}')

print('\n=== 4. One bad value ===')
xtr, xte = X[itr, BMI], X[ite, BMI]
j = int(np.argmax(xtr))
print(f'training patient with the highest BMI: BMI {xtr[j]:.1f}, progression {ytr[j]:.0f} -> {10 * ytr[j]:.0f}')
ybad = ytr.copy()
ybad[j] = 10 * ytr[j]
fits = {}
for lab, yy in (('clean', ytr), ('bad', ybad)):
    for meth in ('least squares', 'least absolute', 'Huber'):
        if meth == 'least squares':
            m = LinearRegression()
        elif meth == 'least absolute':
            m = QuantileRegressor(quantile=0.5, alpha=0, solver='highs')
        else:
            m = HuberRegressor(epsilon=1.35, alpha=0, max_iter=10000)
        m.fit(xtr.reshape(-1, 1), yy)
        pte = m.predict(xte.reshape(-1, 1))
        t = metrics(yte, pte)
        fits[f'{meth}|{lab}'] = dict(b0=float(m.intercept_), b1=float(m.coef_[0]), **t)
        extra = f' scale {m.scale_:.2f}' if meth == 'Huber' else ''
        print(f'{lab:5s} {meth:15s}: {m.intercept_:8.2f} + {m.coef_[0]:6.3f} BMI  | test MSE {t["mse"]:7.1f} '
              f'RMSE {t["rmse"]:5.2f} MAE {t["mae"]:5.2f}{extra}')
OUT['fits'] = fits
for k in ('least squares|clean', 'least absolute|clean'):
    print(f'  {k} prediction at BMI 20: {fits[k]["b0"] + 20 * fits[k]["b1"]:.1f}')
OUT['xtr'] = xtr.tolist(); OUT['ytr'] = ytr.tolist(); OUT['bad_index'] = j; OUT['bad_value'] = float(ybad[j])
# the bad value in the test set instead
b3 = make_pipeline(LinearRegression()).fit(X[itr][:, [BMI, BP, S5]], ytr)
pte = b3.predict(X[ite][:, [BMI, BP, S5]])
clean = metrics(yte, pte)
ybt = yte.copy()
jt = 0
ybt[jt] = 10 * yte[jt]
dirty = metrics(ybt, pte)
print(f'test patient 0: progression {yte[jt]:.0f} recorded as {ybt[jt]:.0f}; prediction {pte[jt]:.1f}')
for k in ('mse', 'rmse', 'mae', 'medae'):
    print(f'  {k}: {clean[k]:.2f} -> {dirty[k]:.2f} (x {dirty[k] / clean[k]:.2f})')

print('\n=== 5. MAPE ===')
ape = np.abs(yte - pte) / yte
print(f'MAPE of BMI + BP + S5 on test: {100 * ape.mean():.1f}%; median APE {100 * np.median(ape):.1f}%')
o = np.argsort(-ape)
print('largest:', ', '.join(f'y {yte[i]:.0f}, prediction {pte[i]:.0f}, APE {100 * ape[i]:.0f}%' for i in o[:3]))
print(f'share of MAPE from patients with progression below 60: {ape[yte < 60].sum() / ape.sum():.3f} '
      f'({(yte < 60).sum()} of {len(yte)} patients)')
sym = np.mean(np.abs(yte - pte)) / np.mean(yte)
print(f'MAE / mean outcome: {100 * sym:.1f}%')

save('regression-loss-functions', OUT)

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact value (a Fraction, or the exact decimal expansion of a float)."""
    if isinstance(v, Fraction):
        v = Decimal(v.numerator) / Decimal(v.denominator)
    return float(Decimal(v).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


yi = [int(v) for v in y]                 # progression is recorded in whole units
assert all(float(v) == float(int(v)) for v in y)
n_all = len(yi)
ys = sorted(yi)

# Problem 1: the best constant under the pinball loss at tau = 0.9 is the 0.9 quantile.
tau = Fraction(9, 10)


def pinball_total(c):
    return sum((tau * (v - c) if v >= c else (tau - 1) * (v - c)) for v in yi)


k_q = math.ceil(tau * n_all)             # the minimizer is the k-th smallest value when n * tau is not an integer
assert tau * n_all == Fraction(3978, 10) and k_q == 398
c_q = ys[k_q - 1]
cands = sorted(set(yi))
best = min(cands, key=pinball_total)
print(f'Problem 1: n tau = {float(tau * n_all)}; 398th smallest progression {c_q}; best constant {best}; '
      f'mean pinball loss {float(pinball_total(best) / n_all):.3f}')
print(f'  values below {c_q}: {sum(v < c_q for v in yi)}; at or below: {sum(v <= c_q for v in yi)}')
assert best == c_q == 265
assert pinball_total(c_q - Fraction(1, 2)) > pinball_total(c_q) < pinball_total(c_q + Fraction(1, 2))
assert rnd(pinball_total(c_q) / n_all, 3) == 13.983
assert sum(v < c_q for v in yi) == 395 and sum(v <= c_q for v in yi) == 398

# Problem 2: RMSE <= sqrt(n) MAE, and the normal ratio sqrt(pi/2).
mse5, mae5 = Fraction(749322, 100) / 5, Fraction(15123, 100) / 5
print(f'Problem 2: five patients RMSE {math.sqrt(mse5):.2f}, MAE {float(mae5):.2f}, sqrt(5) MAE {math.sqrt(5) * float(mae5):.2f}')
assert rnd(math.sqrt(5) * float(mae5), 2) == 67.63 and rnd(math.sqrt(float(mse5)), 2) == 38.71
zg = np.linspace(0, 12, 1_200_001)
e_abs = 2 * np.trapezoid(zg * np.exp(-zg ** 2 / 2) / math.sqrt(2 * math.pi), zg)
assert abs(e_abs - math.sqrt(2 / math.pi)) < 1e-9 and rnd(math.sqrt(math.pi / 2), 4) == 1.2533
rng_n = np.random.default_rng(742)
zz = rng_n.normal(size=1_000_000)
ratio_sim = math.sqrt(math.fsum(zz ** 2) / zz.size) / (math.fsum(np.abs(zz)) / zz.size)
print(f'  normal errors: sqrt(pi/2) = {math.sqrt(math.pi / 2):.4f}; one million simulated draws {ratio_sim:.4f}')
assert abs(ratio_sim - math.sqrt(math.pi / 2)) < 0.005

# Problem 3: Huber's estimate of a center, before and after one bad value.
def huber_center(vals, delta):
    vals = np.asarray(vals, dtype=float)
    lo, hi = float(vals.min()), float(vals.max())
    for _ in range(200):                 # bisection on the decreasing function sum psi(v - c)
        mid = (lo + hi) / 2
        s_ = math.fsum(np.clip(vals - mid, -delta, delta))
        lo, hi = (mid, hi) if s_ > 0 else (lo, mid)
    return (lo + hi) / 2


med = float(np.median(ys))
mad = float(np.median(np.abs(np.array(ys) - med)))
scale = 1.4826 * mad
delta = 1.35 * scale            # scikit-learn's default epsilon, applied to a MAD-based scale
c_h = huber_center(ys, delta)
inside = sum(abs(v - c_h) <= delta for v in ys)
print(f'Problem 3: median {med}, MAD {mad}, scale 1.4826 MAD = {scale:.2f}, delta = 1.35 scale = {delta:.2f}')
print(f'  Huber center {c_h:.2f} (mean {math.fsum(ys) / n_all:.2f}, median {med}); within delta: {inside} of {n_all}')
bad = list(ys)
bad[-1] = bad[-1] * 10                   # the largest value, 346, recorded as 3,460
c_hb = huber_center(bad, delta)
mean_b = math.fsum(bad) / n_all
print(f'  after 346 -> 3460: mean {mean_b:.2f} (shift {mean_b - math.fsum(ys) / n_all:.2f}), '
      f'median {float(np.median(bad))}, Huber {c_hb:.2f} (shift {c_hb - c_h:.3f})')
assert ys[-1] == 346 and mad == 59.5 and med == 140.5
assert rnd(Fraction(12725, 100) / Fraction(5441, 100), 2) == 2.34 and rnd(Fraction(6127, 100) / Fraction(4814, 100), 3) == 1.273
assert rnd(Fraction(7400, 100) / Fraction(6410, 100), 3) == 1.154 and rnd(2 / math.sqrt(3), 3) == 1.155
assert rnd(scale, 2) == 88.21 and rnd(delta, 2) == 119.09
assert rnd(346 - c_h, 2) == 196.16
assert rnd(c_h, 2) == 149.84 and inside == 399 and ys[-1] - c_h > delta
assert rnd(mean_b - math.fsum(ys) / n_all, 2) == 7.05 and c_hb == c_h
print('review-pass asserts passed')

print('\n== Writer pass (Dec 2026): asserts for the article body, paired tests, and two new checks')
# Every number the article body prints from sections 1-5, rounded half up as printed, asserted
# against the unrounded value.
assert [rnd(v, 2) for v in e5] == [-11.83, -48.03, -15.76, 68.95, 6.67]
assert [rnd(v, 1) for v in e5 ** 2] == [139.8, 2306.7, 248.4, 4753.9, 44.4]
assert rnd(np.sum(e5 ** 2), 2) == 7493.22 and rnd(np.sum(np.abs(e5)), 2) == 151.23
assert (rnd(m5['mse'], 2), rnd(m5['rmse'], 2), rnd(m5['mae'], 2)) == (1498.64, 38.71, 30.25)
assert rnd(m5['rmse'] / m5['mae'], 3) == 1.280
assert rnd(100 * e5[3] ** 2 / np.sum(e5 ** 2), 1) == 63.4 and rnd(100 * abs(e5[3]) / np.sum(np.abs(e5)), 1) == 45.6
assert rnd(mean, 2) == 152.13 and rnd(mean, 1) == 152.1 and float(np.median(y)) == 140.5
assert rnd(np.mean((y - mean) ** 3) / np.std(y) ** 3, 2) == 0.44
for c_, want in ((mean, (5929.9, 77.01, 65.76)), (np.median(y), (6065.2, 77.88, 65.04))):
    mse_c = np.mean((y - c_) ** 2)
    assert (rnd(mse_c, 1), rnd(np.sqrt(mse_c), 2), rnd(np.mean(np.abs(y - c_)), 2)) == want
assert (len(itr), len(ite)) == (294, 148) and rnd(ytr.mean(), 1) == 157.7 and rnd(yte.mean(), 1) == 141.1
want_rows = [  # columns, train RMSE, train MAE, test MSE, test RMSE, test MAE, test R2 (test mean), R2 (training mean)
    (0, 78.77, 67.69, 5476.2, 74.00, 64.10, -0.053, 0.000),
    (1, 64.13, 53.44, 3526.9, 59.39, 49.99, 0.322, 0.356),
    (3, 56.05, 46.51, 3085.0, 55.54, 45.48, 0.407, 0.437),
    (10, 53.27, 43.18, 3096.9, 55.65, 44.26, 0.404, 0.434),
    (65, 47.32, 37.04, 3754.3, 61.27, 48.14, 0.278, 0.314)]
for r_, w_ in zip(rows, want_rows):
    got = (r_['k'], rnd(r_['train']['rmse'], 2), rnd(r_['train']['mae'], 2), rnd(r_['test']['mse'], 1),
           rnd(r_['test']['rmse'], 2), rnd(r_['test']['mae'], 2), rnd(r_['r2te'], 3), rnd(r_['r2te_trmean'], 3))
    assert got == w_, (got, w_)
assert rnd(rows[2]['test']['medae'], 2) == 38.51 and rnd(rows[3]['test']['medae'], 2) == 38.25
assert rnd(rows[2]['test']['maxae'], 1) == 153.2 and rnd(rows[3]['test']['maxae'], 1) == 163.2
assert [rnd(r_['test']['rmse'] / r_['test']['mae'], 3) for r_ in rows] == [1.154, 1.188, 1.221, 1.257, 1.273]
assert rnd(xtr[j], 1) == 42.2 and ytr[j] == 242 and ybad[j] == 2420
want_fits = {'least squares|clean': (-105.97, 9.974, 59.39, 49.99), 'least squares|bad': (-245.37, 15.528, 64.16, 52.02),
             'least absolute|clean': (-153.98, 11.531, 58.00, 47.70), 'least absolute|bad': (-164.40, 12.000, 58.41, 47.87),
             'Huber|clean': (-129.58, 10.845, 59.11, 49.32), 'Huber|bad': (-141.19, 11.315, 59.33, 49.27)}
for k_, w_ in want_fits.items():
    f_ = fits[k_]
    assert (rnd(f_['b0'], 2), rnd(f_['b1'], 3), rnd(f_['rmse'], 2), rnd(f_['mae'], 2)) == w_, (k_, f_)
assert all(abs(fits[f'{m_}|bad']['b1'] - fits[f'{m_}|clean']['b1']) < 0.5 for m_ in ('least absolute', 'Huber'))
assert rnd(fits['least squares|clean']['b0'] + 20 * fits['least squares|clean']['b1'], 1) == 93.5
assert rnd(fits['least absolute|clean']['b0'] + 20 * fits['least absolute|clean']['b1'], 1) == 76.6
assert yte[jt] == 163 and ybt[jt] == 1630 and rnd(pte[jt], 1) == 235.3
assert (rnd(clean['mse'], 1), rnd(dirty['mse'], 1), rnd(dirty['mse'] / clean['mse'], 2)) == (3085.0, 16191.9, 5.25)
assert (rnd(clean['rmse'], 2), rnd(dirty['rmse'], 2), rnd(dirty['rmse'] / clean['rmse'], 2)) == (55.54, 127.25, 2.29)
assert (rnd(clean['mae'], 2), rnd(dirty['mae'], 2), rnd(dirty['mae'] / clean['mae'], 2)) == (45.48, 54.41, 1.20)
assert rnd(dirty['medae'], 2) == rnd(clean['medae'], 2) == 38.51 and rnd(dirty['rmse'] / dirty['mae'], 2) == 2.34
assert rnd(100 * ape.mean(), 1) == 49.2 and rnd(100 * np.median(ape), 1) == 29.2
assert (yte[o[0]], rnd(pte[o[0]], 0), rnd(100 * ape[o[0]], 0)) == (25, 140, 460)
assert (yte < 60).sum() == 18 and rnd(100 * ape[yte < 60].sum() / ape.sum(), 1) == 37.5 and rnd(100 * sym, 1) == 32.2

# Paired tests on the 148 test patients (unit: test patient; conditional on the one training set of 294).
# Two-sided paired t-tests of per-patient squared or absolute errors; Holm's correction over the five.
from scipy import stats  # noqa: E402
P_ = {}
for (name_, cols_, deg_), r_ in zip(specs, rows):
    if cols_ is None:
        P_[name_] = np.full(len(ite), ytr.mean())
    else:
        mdl_ = make_pipeline(PolynomialFeatures(deg_, include_bias=False), LinearRegression()).fit(X[itr][:, cols_], ytr)
        P_[name_] = mdl_.predict(X[ite][:, cols_])
    assert abs(np.mean((yte - P_[name_]) ** 2) - r_['test']['mse']) < 1e-9
pls = LinearRegression().fit(xtr.reshape(-1, 1), ytr).predict(xte.reshape(-1, 1))
plad = QuantileRegressor(quantile=0.5, alpha=0, solver='highs').fit(xtr.reshape(-1, 1), ytr).predict(xte.reshape(-1, 1))
assert abs(np.mean(np.abs(yte - plad)) - fits['least absolute|clean']['mae']) < 1e-9
se_ = lambda p: (yte - p) ** 2  # noqa: E731
ae_ = lambda p: np.abs(yte - p)  # noqa: E731
fam = [('three inputs vs all ten, squared error', se_(P_['BMI, BP, S5']), se_(P_['all ten'])),
       ('three inputs vs all ten, absolute error', ae_(P_['BMI, BP, S5']), ae_(P_['all ten'])),
       ('degree 2 vs three inputs, squared error', se_(P_['all ten, degree 2']), se_(P_['BMI, BP, S5'])),
       ('degree 2 vs all ten, squared error', se_(P_['all ten, degree 2']), se_(P_['all ten'])),
       ('least absolute vs least squares on BMI, absolute error', ae_(plad), ae_(pls))]
praw = [stats.ttest_rel(a_, b_).pvalue for _, a_, b_ in fam]
order_ = np.argsort(praw)
holm = np.empty(len(fam))
run_ = 0.0
for i_, j_ in enumerate(order_):
    run_ = max(run_, min(1.0, (len(fam) - i_) * praw[j_]))
    holm[j_] = run_
lower = []
for (lab_, a_, b_), p_, h_ in zip(fam, praw, holm):
    d_ = a_ - b_
    lower.append(int(np.sum(d_ < 0)))
    print(f'  {lab_}: mean difference {d_.mean():.2f}, first lower for {lower[-1]} of {len(d_)}; p = {p_:.3g}, Holm {h_:.3g}')
assert lower == [74, 74, 73, 68, 88]
assert [rnd(v, 2) for v in praw] == [0.93, 0.35, 0.08, 0.08, 0.00] and rnd(praw[4], 4) == 0.0025
assert [rnd(v, 2) for v in holm] == [0.93, 0.70, 0.31, 0.31, 0.01] and rnd(holm[4], 3) == 0.012
assert rnd(np.mean(ae_(pls) - ae_(plad)), 2) == 2.29

# Where the clean least-squares and least-absolute-deviations lines on BMI cross.
f_ls, f_lad = fits['least squares|clean'], fits['least absolute|clean']
x_cross = (f_ls['b0'] - f_lad['b0']) / (f_lad['b1'] - f_ls['b1'])
print(f'  clean least-squares and least-absolute lines cross at BMI {x_cross:.1f}; '
      f'training BMI {xtr.min():.1f} to {xtr.max():.1f}; {int(np.sum(xtr > x_cross))} of {len(xtr)} training patients above')
assert rnd(x_cross, 1) == 30.8 and int(np.sum(xtr > x_cross)) == 50

# scikit-learn 1.6.1 HuberRegressor on an intercept-only model (one constant input column), for Problem 3:
# it estimates the scale jointly, so its center differs from the bisection with a MAD scale.
Z0 = np.zeros((n_all, 1))
hz = HuberRegressor(epsilon=1.35, alpha=0, max_iter=10000).fit(Z0, y)
ybig = y.copy()
ybig[int(np.argmax(y))] = 3460
hzb = HuberRegressor(epsilon=1.35, alpha=0, max_iter=10000).fit(Z0, ybig)
print(f'  HuberRegressor, intercept only: center {hz.intercept_:.2f}, scale {hz.scale_:.2f}; '
      f'after 346 -> 3460: center {hzb.intercept_:.2f}, scale {hzb.scale_:.2f}')
assert rnd(hz.intercept_, 2) == 144.87 and rnd(hz.scale_, 2) == 61.99 and rnd(hzb.intercept_, 2) == 144.87
print('writer-pass asserts passed')
# For a fixed scale, the center HuberRegressor reports is the Huber center with threshold epsilon * scale.
c_sk = huber_center(ys, 1.35 * hz.scale_)
in_sk = sum(abs(v - c_sk) <= 1.35 * hz.scale_ for v in ys)
print(f'  threshold 1.35 x {hz.scale_:.2f} = {1.35 * hz.scale_:.2f}; bisection center {c_sk:.2f}; within it: {in_sk} of {n_all}')
assert abs(c_sk - hz.intercept_) < 0.01 and rnd(1.35 * hz.scale_, 2) == 83.69
print('writer-pass asserts passed (2)')
assert in_sk == 301
# Robust fits: slope shifts of 0.47 each, and test RMSE and MAE shifts under half a unit.
for m_ in ('least absolute', 'Huber'):
    cl_, bd_ = fits[f'{m_}|clean'], fits[f'{m_}|bad']
    assert rnd(bd_['b1'] - cl_['b1'], 2) == 0.47
    assert abs(bd_['rmse'] - cl_['rmse']) < 0.5 and abs(bd_['mae'] - cl_['mae']) < 0.5
print('writer-pass asserts passed (3)')
# Fix round (Dec 2026): a sign-flip randomization test of the same five mean differences (20,000 random sign
# assignments over the 148 test patients, seed 0; p = (count of |mean| at least the observed + 1) / 20,001),
# Holm over the five; and how much of the degree-2-against-three-inputs squared-error difference five patients carry.
rng_f = np.random.default_rng(0)
S_f = rng_f.choice([-1.0, 1.0], size=(20000, len(ite)))
pflip = []
for _, a_, b_ in fam:
    d_ = a_ - b_
    obs_ = abs(d_.mean())
    null_ = np.abs(S_f @ d_) / len(d_)
    pflip.append((int(np.sum(null_ >= obs_ - 1e-12)) + 1) / 20001)
ordf = np.argsort(pflip)
holm_f = np.empty(len(fam))
run_ = 0.0
for i_, j_ in enumerate(ordf):
    run_ = max(run_, min(1.0, (len(fam) - i_) * pflip[j_]))
    holm_f[j_] = run_
print('  sign-flip p: ' + ', '.join(f'{v:.3g}' for v in pflip) + '; Holm: ' + ', '.join(f'{v:.3g}' for v in holm_f))
assert [rnd(v, 2) for v in holm_f] == [0.93, 0.68, 0.29, 0.29, 0.01] and rnd(holm_f[4], 3) == 0.013
assert [bool(h1 < 0.05) for h1 in holm_f] == [bool(h2 < 0.05) for h2 in holm]
d23 = fam[2][1] - fam[2][2]
top5 = np.sort(d23)[::-1][:5].sum() / d23.sum()
print(f'  degree 2 vs three inputs: five largest per-patient differences carry {100 * top5:.1f}% of the summed difference; '
      f'largest {np.max(d23):.0f}')
assert rnd(100 * top5, 1) == 99.3
print('fix-round asserts passed')
