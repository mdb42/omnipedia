"""Figure for the library article `least-squares-geometry`: the added-variable plot for age.

System Python (matplotlib; pandas for the NHANES loader through ../experiments/statistics/lmdata.py).
Writes app/static/wiki/least-squares-geometry/added-variable.svg.

Residuals of pressure and of age after regressing each on (1, female, BMI) for the 5,176 adults; the
least squares line through them has slope 0.5170, the age coefficient of the full model
(Frisch-Waugh-Lovell). The point cloud is rasterized inside the SVG to keep the file small.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'statistics'))
import lmdata  # noqa: E402
from wikifig import C, new, save  # noqa: E402

pop = lmdata.nhanes_lm()
X1 = lmdata.design(pop, ['female', 'bmi'])
age = pop.age.to_numpy(float)
y = pop.sbp.to_numpy(float)


def resid(v):
    return v - X1 @ np.linalg.lstsq(X1, v, rcond=None)[0]


ra, ry = resid(age), resid(y)
slope = float(ra @ ry / (ra @ ra))
Xf = lmdata.design(pop, ['age', 'female', 'bmi'])
b = np.linalg.lstsq(Xf, y, rcond=None)[0]
assert abs(slope - b[1]) < 1e-10
assert f'{slope:.4f}' == '0.5170'

fig, ax = new(7.0, 4.2)
ax.scatter(ra, ry, s=3, color=C.series[0], alpha=0.35, linewidths=0, rasterized=True)
xs = np.array([ra.min(), ra.max()])
ax.plot(xs, slope * xs, color=C.series[1], lw=2)
ax.annotate(f'slope {slope:.4f} = age coefficient\nof the full model', xy=(xs[1] * 0.55, slope * xs[1] * 0.55),
            xytext=(xs[1] * 0.05, 85), color=C.text, fontsize=11,
            arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
ax.axhline(0, color=C.grid, lw=0.8)
ax.axvline(0, color=C.grid, lw=0.8)
ax.set_xlabel('age, residual after sex and BMI (years)')
ax.set_ylabel('pressure, residual after\nsex and BMI (mm Hg)')
save(fig, 'least-squares-geometry', 'added-variable.svg')
print('slope', slope)
