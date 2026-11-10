"""Numbers for the Library article simple-linear-regression.

Data: the diabetes study (Efron et al., 2004; scikit-learn's load_diabetes, original units),
disease progression one year after baseline regressed on body mass index (BMI).
Deterministic (no randomness).

Part 1, by hand: the first five patients. Means, deviations, Sxx, Sxy, slope, intercept, fitted
values, residuals, the two normal-equation checks, RSS, TSS, R squared, r.
Part 2, all 442 patients: the least-squares line, r, b1 = r * sy / sx, R squared three ways,
residual standard error, standard errors, t statistic, 95% confidence intervals, a confidence
interval for the mean response and a prediction interval at BMI 30, the regression of BMI on
progression (a different line), and the standardized slope (regression to the mean).
Writes data/simple-linear-regression.json for tools/figures/simple-linear-regression.py.

Run: python tools/experiments/data-science/simple-linear-regression.py
"""
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

X, y_all, names = diabetes()
x_all = X[:, 2]

print('=== Part 1: five patients by hand ===')
x = x_all[:5]
y = y_all[:5]
xb, yb = x.mean(), y.mean()
dx, dy = x - xb, y - yb
sxx, sxy = (dx ** 2).sum(), (dx * dy).sum()
b1 = sxy / sxx
b0 = yb - b1 * xb
fit = b0 + b1 * x
e = y - fit
print(f'x = {x.tolist()}, y = {y.tolist()}')
print(f'xbar = {xb:.2f}, ybar = {yb:.2f}')
print('dx =', np.round(dx, 2).tolist())
print('dy =', np.round(dy, 2).tolist())
print('dx*dy =', np.round(dx * dy, 3).tolist())
print('dx^2 =', np.round(dx ** 2, 4).tolist())
print(f'Sxx = {sxx:.3f}, Sxy = {sxy:.3f}, Syy = {(dy ** 2).sum():.2f}')
print(f'b1 = {b1:.4f}, b0 = {b0:.3f}')
print('fitted =', np.round(fit, 2).tolist())
print('residuals =', np.round(e, 2).tolist())
print('squared residuals =', np.round(e ** 2, 1).tolist(), 'sum x', x.sum(), 'sum y', y.sum())
print(f'sum e = {e.sum():.2e}, sum x*e = {(x * e).sum():.2e}')
rss, tss = (e ** 2).sum(), (dy ** 2).sum()
r = sxy / np.sqrt(sxx * (dy ** 2).sum())
print(f'RSS = {rss:.2f}, TSS = {tss:.2f}, R2 = {1 - rss / tss:.4f}, r = {r:.4f}, r^2 = {r * r:.4f}')
hand = dict(x=x.tolist(), y=y.tolist(), b0=b0, b1=b1, fit=fit.tolist(), e=e.tolist())

print('\n=== Part 2: all patients ===')
x, y = x_all, y_all
n = len(y)
xb, yb = x.mean(), y.mean()
sxx = ((x - xb) ** 2).sum()
sxy = ((x - xb) * (y - yb)).sum()
b1 = sxy / sxx
b0 = yb - b1 * xb
fit = b0 + b1 * x
e = y - fit
sx, sy = x.std(ddof=1), y.std(ddof=1)
r = np.corrcoef(x, y)[0, 1]
rss, tss = (e ** 2).sum(), ((y - yb) ** 2).sum()
ess = ((fit - yb) ** 2).sum()
print(f'n = {n}, xbar = {xb:.3f}, ybar = {yb:.3f}, sx = {sx:.4f}, sy = {sy:.4f}')
print(f'b1 = {b1:.4f}, b0 = {b0:.3f}')
print(f'r = {r:.4f}; r*sy/sx = {r * sy / sx:.4f}')
print(f'TSS = {tss:,.0f}, ESS = {ess:,.0f}, RSS = {rss:,.0f}, ESS + RSS = {ess + rss:,.0f}')
print(f'R2 = 1 - RSS/TSS = {1 - rss / tss:.4f}; ESS/TSS = {ess / tss:.4f}; r^2 = {r * r:.4f}')

from sklearn.linear_model import LinearRegression  # noqa: E402
m = LinearRegression().fit(x[:, None], y)
print(f'scikit-learn: intercept {m.intercept_:.3f}, coef {m.coef_[0]:.4f}, score {m.score(x[:, None], y):.4f}')

rse = np.sqrt(rss / (n - 2))
se_b1 = rse / np.sqrt(sxx)
se_b0 = rse * np.sqrt(1 / n + xb ** 2 / sxx)
tq = stats.t.ppf(0.975, n - 2)
t1 = b1 / se_b1
p1 = 2 * stats.t.sf(abs(t1), n - 2)
print(f'RSE = {rse:.2f} on {n - 2} df; t quantile {tq:.4f}')
print(f'SE(b1) = {se_b1:.4f}, t = {t1:.2f}, p = {p1:.3g}, 95% CI [{b1 - tq * se_b1:.3f}, {b1 + tq * se_b1:.3f}]')
print(f'SE(b0) = {se_b0:.3f}, 95% CI [{b0 - tq * se_b0:.2f}, {b0 + tq * se_b0:.2f}]')
lr = stats.linregress(x, y)
print(f'scipy linregress check: slope {lr.slope:.4f} stderr {lr.stderr:.4f} p {lr.pvalue:.3g}')

for x0 in (25.0, 30.0):
    yhat = b0 + b1 * x0
    se_mean = rse * np.sqrt(1 / n + (x0 - xb) ** 2 / sxx)
    se_pred = rse * np.sqrt(1 + 1 / n + (x0 - xb) ** 2 / sxx)
    print(f'   widths: mean CI {2 * tq * se_mean:.1f}, prediction {2 * tq * se_pred:.1f}, ratio {se_pred / se_mean:.1f}')
    print(f'BMI {x0}: predicted {yhat:.1f}; mean CI [{yhat - tq * se_mean:.1f}, {yhat + tq * se_mean:.1f}]; '
          f'prediction interval [{yhat - tq * se_pred:.1f}, {yhat + tq * se_pred:.1f}]')

# Coverage of the prediction interval on the data itself (rough check of the normal model)
se_pred_i = rse * np.sqrt(1 + 1 / n + (x - xb) ** 2 / sxx)
inside = np.abs(e) <= tq * se_pred_i
print(f'Patients inside their own 95% prediction interval: {inside.sum()} of {n} ({inside.mean():.3f})')

# Regression of x on y is a different line
c1 = sxy / tss
c0 = xb - c1 * yb
print(f'BMI on progression: BMI-hat = {c0:.3f} + {c1:.5f} * progression; '
      f'as a line in the (BMI, progression) plane its slope is {1 / c1:.3f}')

# Standardized slope equals r: regression to the mean
print(f'Patient 1 SD above mean BMI ({xb + sx:.2f}): predicted {b0 + b1 * (xb + sx):.1f} '
      f'= ybar + r*sy = {yb + r * sy:.1f} ({r:.3f} SD above the mean)')

# How many lines are worse: RSS for a few alternative slopes through (xbar, ybar)
for s in (8.0, 10.233, 12.0):
    rs = ((y - (yb + s * (x - xb))) ** 2).sum()
    print(f'slope {s:6.3f} through the means: RSS {rs:,.0f}')
grid_b1 = np.linspace(4, 16, 121)
grid_rss = [float(((y - (yb + s * (x - xb))) ** 2).sum()) for s in grid_b1]

save('simple-linear-regression', {
    'hand': hand, 'x': x.tolist(), 'y': y.tolist(), 'b0': b0, 'b1': b1, 'r': r,
    'c0': c0, 'c1': c1, 'xbar': xb, 'ybar': yb, 'rse': rse, 'sxx': sxx, 'n': n, 'tq': tq,
    'grid_b1': grid_b1.tolist(), 'grid_rss': grid_rss, 'tss': tss,
})
