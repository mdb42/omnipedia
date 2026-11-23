"""Numbers for the Library article introduction-to-regression.

Data: the diabetes study (Efron et al., 2004; scikit-learn's load_diabetes, original units) and
Anscombe's (1973) quartet. Deterministic (no randomness).

Prints: the correlation of each baseline variable with disease progression, the range of BMI and of
the response, the least-squares line of progression on BMI, the prediction and residual for the
first patient, the residual sums of squares of the mean-only model and the line, and the line's
predictions outside the observed BMI range. Writes data/introduction-to-regression.json for
tools/figures/introduction-to-regression.py.

Run: python tools/experiments/data-science/introduction-to-regression.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, anscombe_sets, ols, save  # noqa: E402

X, y, names = diabetes()
n = len(y)
print(f'patients {n}; progression range {y.min():.0f} to {y.max():.0f}, mean {y.mean():.2f}')

print('\nCorrelation of each baseline variable with progression:')
for j, name in enumerate(names):
    r = np.corrcoef(X[:, j], y)[0, 1]
    print(f'  {name:4s} r = {r:+.3f}   range {X[:, j].min():g} to {X[:, j].max():g}')

bmi = X[:, 2]
hdl = X[:, 6]
b, fit, res = ols(bmi, y)
print(f'\nLine: progression-hat = {b[0]:.2f} + {b[1]:.3f} * BMI')
print(f'BMI range {bmi.min():.1f} to {bmi.max():.1f}, mean {bmi.mean():.2f}')
i = 0
print(f'Patient 1: BMI {bmi[i]}, observed {y[i]:.0f}, predicted {fit[i]:.1f}, residual {res[i]:+.1f}')
i = 1
print(f'Patient 2: BMI {bmi[i]}, observed {y[i]:.0f}, predicted {fit[i]:.1f}, residual {res[i]:+.1f}')
print(f'Largest residuals: {res.min():+.1f} and {res.max():+.1f}')
print(f'Residuals sum to {res.sum():.2e}')
print(f'Mean absolute residual {np.abs(res).mean():.1f}')

rss_mean = ((y - y.mean()) ** 2).sum()
rss_line = (res ** 2).sum()
print(f'\nRSS of mean-only model {rss_mean:,.0f}; of the line {rss_line:,.0f}; '
      f'reduction {1 - rss_line / rss_mean:.3f}')
mae_mean = np.abs(y - y.mean()).mean()
print(f'Mean absolute error: mean-only {mae_mean:.1f}, line {np.abs(res).mean():.1f}')

bh, fh, rh = ols(hdl, y)
print(f'\nHDL line: {bh[0]:.2f} + {bh[1]:.3f} * HDL; HDL range {hdl.min():g} to {hdl.max():g}')

print('\nExtrapolation of the BMI line:')
print(f'  crosses zero at BMI {-b[0] / b[1]:.1f}; smallest observed progression {y.min():.0f}')
for v in (15, 18, 42.2, 50, 60):
    print(f'  BMI {v:5.1f}: predicted {b[0] + b[1] * v:7.1f}')

print('\nAnscombe quartet: mean x, var x, mean y, var y, r, line')
quartet = []
for k, (ax, ay) in enumerate(anscombe_sets(), 1):
    bb, _, _ = ols(ax, ay)
    r = np.corrcoef(ax, ay)[0, 1]
    print(f'  set {k}: {ax.mean():.2f} {ax.var(ddof=1):.2f} {ay.mean():.2f} {ay.var(ddof=1):.3f} '
          f'r={r:.3f} y = {bb[0]:.2f} + {bb[1]:.3f} x')
    quartet.append({'x': ax.tolist(), 'y': ay.tolist(), 'b': bb.tolist(), 'r': r})

save('introduction-to-regression', {
    'bmi': bmi.tolist(), 'hdl': hdl.tolist(), 'sex': X[:, 1].tolist(), 'y': y.tolist(),
    'b_bmi': b.tolist(), 'b_hdl': bh.tolist(),
    'r': {nm: float(np.corrcoef(X[:, j], y)[0, 1]) for j, nm in enumerate(names)},
    'quartet': quartet,
})


# ---------------------------------------------------------------------------------------------
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
from math import fsum  # noqa: E402


def rhu(v, d):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# Opening: the prediction at BMI 30 (answered in the first paragraph)
assert rhu(b[0] + b[1] * 30, 1) == 189.2
assert rhu(b[1], 1) == 10.2 and rhu(np.corrcoef(bmi, y)[0, 1], 3) == 0.586

# Problem 1: the best constant under squared and under absolute error
med = float(np.median(y))
mae_med = fsum(np.abs(y - med)) / n
mae_mean = fsum(np.abs(y - y.mean())) / n
rss_med = fsum((y - med) ** 2)
print(f'P1: mean {y.mean():.2f}, median {med}; MAE about the median {mae_med:.2f}, about the mean {mae_mean:.2f}; '
      f'RSS about the median {rss_med:,.0f} = RSS about the mean + n (median - mean)^2 = '
      f'{rss_mean + n * (med - y.mean()) ** 2:,.0f}')
assert med == 140.5
assert rhu(mae_med, 2) == 65.04 and rhu(mae_mean, 2) == 65.76
assert rhu(rss_med, 0) == 2680829 and abs(rss_med - (rss_mean + n * (med - y.mean()) ** 2)) < 1e-6
assert rhu(n * (med - y.mean()) ** 2, 0) == 59819
# the sign changes of the absolute-error slope: below the median more points lie above, and vice versa
assert (y < med).sum() == (y > med).sum() == 221

# Problem 2: an extrapolation that no single input reveals (BMI and BP)
bp = X[:, 3]
A2 = np.column_stack([np.ones(n), bmi, bp])
M2 = np.linalg.inv(A2.T @ A2)
b2 = M2 @ A2.T @ y
lev2 = np.einsum('ij,jk,ik->i', A2, M2, A2)
x0 = np.array([1.0, 40.0, 70.0])
h0 = float(x0 @ M2 @ x0)
near = int(((np.abs(bmi - 40) <= 2) & (np.abs(bp - 70) <= 5)).sum())
print(f'P2: BMI range {bmi.min()} to {bmi.max()}, BP range {bp.min()} to {bp.max()}; '
      f'leverage of (BMI 40, BP 70) {h0:.4f}; largest leverage among the 442 {lev2.max():.4f}; '
      f'mean leverage {lev2.mean():.4f} = 3/n; patients within 2 BMI units and 5 mm Hg: {near}; '
      f'prediction {x0 @ b2:.1f}; r(BMI, BP) {np.corrcoef(bmi, bp)[0, 1]:.3f}')
print(f'    standard error of the mean prediction there is {np.sqrt(h0 / lev2.mean()):.2f} times that at an average leverage')
assert 18.0 <= 40 <= 42.2 and 62 <= 70 <= 133
assert rhu(h0, 4) == 0.0480 and rhu(lev2.max(), 4) == 0.0426 and h0 > lev2.max()
assert near == 0 and rhu(lev2.mean(), 4) == rhu(3 / n, 4)
assert rhu(x0 @ b2, 1) == rhu(b2[0] + 40 * b2[1] + 70 * b2[2], 1)
assert rhu(np.sqrt(h0 / lev2.mean()), 2) == 2.66

# Problem 3: why Anscombe's four sets share the line and r (exact sums)
for k, (ax, ay) in enumerate(anscombe_sets(), 1):
    fx = [Fraction(str(v)) for v in ax]
    fy = [Fraction(str(v)) for v in ay]
    mx, my = sum(fx) / 11, sum(fy) / 11
    sxx = sum((u - mx) ** 2 for u in fx)
    sxy = sum((u - mx) * (v - my) for u, v in zip(fx, fy))
    syy = sum((v - my) ** 2 for v in fy)
    b1k = sxy / sxx
    print(f'P3 set {k}: sum x {sum(fx)}, sum y {float(sum(fy)):.2f}, Sxx {float(sxx)}, Sxy {float(sxy):.4f}, '
          f'Syy {float(syy):.4f}, slope {float(b1k):.4f}, intercept {float(my - b1k * mx):.4f}, '
          f'r {float(sxy) / np.sqrt(float(sxx * syy)):.4f}')
    assert sum(fx) == 99 and sxx == 110
    assert rhu(float(b1k), 3) == 0.500 and rhu(float(my - b1k * mx), 2) == 3.00
    assert rhu(float(sxy) / np.sqrt(float(sxx * syy)), 2) == 0.82

# Problem 2 (revised after review): a new patient's prediction interval widens far less than the mean's
pi_ratio = np.sqrt((1 + h0) / (1 + lev2.mean()))
print(f'P2: prediction-error SE ratio sqrt((1 + h0) / (1 + 3/n)) = {pi_ratio:.3f}')
assert rhu(pi_ratio, 2) == 1.02 and rhu(1 + h0, 4) == 1.0480 and rhu(1 + lev2.mean(), 4) == 1.0068
