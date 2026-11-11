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
