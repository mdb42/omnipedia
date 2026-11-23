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


# ---------------------------------------------------------------------------------------------
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402


def rhu(v, d):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# Positive definiteness of the Hessian: det = 4 n Sxx (exact, five patients)
fx = [Fraction(str(v)) for v in x_all[:5]]
fy = [Fraction(str(v)) for v in y_all[:5]]
n5 = 5
mx = sum(fx) / n5
sxx5 = sum((u - mx) ** 2 for u in fx)
det = (2 * n5) * (2 * sum(u * u for u in fx)) - (2 * sum(fx)) ** 2
assert det == 4 * n5 * sxx5 and sxx5 == Fraction('85.06')
print(f'Hessian determinant for the five patients: {float(det):.1f} = 4 n Sxx = {float(4 * n5 * sxx5):.1f}')

# r = 0 on a symmetric parabola: x = -1, 0, 1 and y = x^2
px = np.array([-1.0, 0.0, 1.0])
assert ((px - px.mean()) * (px ** 2 - (px ** 2).mean())).sum() == 0

# Problem 1: how precisely five patients determine the slope, and which patient matters most
b1_5, b0_5 = hand['b1'], hand['b0']
e5 = np.array(hand['e'])
rss5 = (e5 ** 2).sum()
rse5 = np.sqrt(rss5 / 3)
se5 = rse5 / np.sqrt(float(sxx5))
tq3 = stats.t.ppf(0.975, 3)
lo5, hi5 = b1_5 - tq3 * se5, b1_5 + tq3 * se5
t5 = b1_5 / se5
p5 = 2 * stats.t.sf(abs(t5), 3)
print(f'P1: RSE {rse5:.2f} on 3 df, SE(b1) {se5:.3f}, t quantile {tq3:.3f}, 95% CI [{lo5:.2f}, {hi5:.2f}], '
      f't {t5:.2f}, p {p5:.2f}')
assert rhu(rss5, 2) == 7493.22 and rhu(rse5, 2) == 49.98 and rhu(se5, 3) == 5.419
assert rhu(tq3, 3) == 3.182 and rhu(lo5, 2) == -13.46 and rhu(hi5, 2) == 21.04
assert lo5 < b1 < hi5 and rhu(t5, 2) == 0.70 and rhu(p5, 2) == 0.53
drops = {}
for k in range(5):
    keep = [i for i in range(5) if i != k]
    xk, yk = x_all[:5][keep], y_all[:5][keep]
    drops[k + 1] = ((xk - xk.mean()) * (yk - yk.mean())).sum() / ((xk - xk.mean()) ** 2).sum()
print('    slope without each patient:', {k: round(v, 2) for k, v in drops.items()})
assert [rhu(drops[k], 2) for k in range(1, 6)] == [5.60, -1.55, 5.00, 5.03, 4.21]

# Problem 2: RSS along lines through the means is a parabola with curvature Sxx
for s in (0.0, 8.0, 12.0):
    direct = ((y - (yb + s * (x - xb))) ** 2).sum()
    formula = rss + sxx * (s - b1) ** 2
    assert abs(direct - formula) < 1e-6 * tss
assert abs(rss + sxx * b1 ** 2 - tss) < 1e-6 * tss
assert rhu(sxx, 1) == 8608.2 and rhu(rss + sxx * (8 - b1) ** 2, 0) == 1762510
assert rhu(rss + sxx * (12 - b1) ** 2, 0) == 1746455
assert rhu(sxx * (8 - b1) ** 2, 0) == 42928 and rhu(sxx * (12 - b1) ** 2, 0) == 26873
print(f'P2: Sxx {sxx:.1f}; extra RSS at slope 8: {sxx * (8 - b1) ** 2:,.0f}, at slope 12: {sxx * (12 - b1) ** 2:,.0f}')

# Problem 3: the product of the two regression slopes is r^2
assert abs(b1 * c1 - r * r) < 1e-12
assert rhu(b1 * c1, 4) == 0.3439
print(f'P3: b1 * c1 = {b1 * c1:.4f} = r^2 = {r * r:.4f}')

# Problem 4: regression to the mean among the patients with the highest BMI
top = x >= np.quantile(x, 0.9)
zx = (x[top].mean() - xb) / sx
zy = (y[top].mean() - yb) / sy
zyhat = (fit[top].mean() - yb) / sy
print(f'P4: top tenth by BMI: {top.sum()} patients, mean BMI {x[top].mean():.2f} ({zx:.3f} SD above), '
      f'mean progression {y[top].mean():.1f} ({zy:.3f} SD above), predicted {fit[top].mean():.1f} ({zyhat:.3f} SD)')
assert abs(zyhat - r * zx) < 1e-12
assert top.sum() == 45 and rhu(zx, 3) == 1.922 and rhu(zy, 3) == 1.107 and rhu(zyhat, 3) == 1.127
assert rhu(x[top].mean(), 2) == 34.87 and rhu(y[top].mean(), 1) == 237.4 and rhu(fit[top].mean(), 1) == 239.0
lev5 = [1 / Fraction(5) + (u - mx) ** 2 / sxx5 for u in fx]
print('    leverages of the five patients:', [round(float(v), 3) for v in lev5])
assert [rhu(float(v), 3) for v in lev5] == [0.569, 0.482, 0.388, 0.217, 0.344]
