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
