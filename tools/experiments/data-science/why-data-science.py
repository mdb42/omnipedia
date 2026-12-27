"""Numbers for the Library article why-data-science. Synthetic data only.

Prediction against counterfactual prediction (Hernan, Hsu and Healy, 2019), in a seeded
simulation where the true causal effect is known. For each of 30 seeds, n = 5,000 people:
  Z ~ N(0, 1)                         a common cause (for example, age, standardized)
  X ~ Bernoulli(1 / (1 + exp(-1.5 Z)))  a binary exposure, more common when Z is high
  Y = 2 Z - 0.5 X + e,  e ~ N(0, 1)    the outcome; the exposure lowers it by 0.5
Reported (median and IQR over seeds):
  - the difference in mean Y between exposed and unexposed (the slope of Y on X alone);
  - the coefficient of X when Z is also in the least-squares model;
  - R squared of the model with X alone, and of the model with X and Z, as measures of how well
    each predicts Y;
  - the share of people exposed.
The first model predicts Y better than chance while giving the wrong sign for the effect of X;
the second recovers the effect because Z is the only common cause, which is true here by
construction and is an assumption, not a finding, with real data.

Run: python tools/experiments/data-science/why-data-science.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402

N, EFFECT = 5000, -0.5
rows = {k: [] for k in ('naive', 'adjusted', 'r2_x', 'r2_xz', 'exposed')}
for seed in range(30):
    rng = np.random.default_rng(seed)
    z = rng.normal(size=N)
    x = (rng.random(N) < 1 / (1 + np.exp(-1.5 * z))).astype(float)
    y = 2 * z + EFFECT * x + rng.normal(size=N)
    ones = np.ones(N)
    for name, cols in (('x', [ones, x]), ('xz', [ones, x, z])):
        A = np.column_stack(cols)
        b, *_ = np.linalg.lstsq(A, y, rcond=None)
        resid = y - A @ b
        r2 = 1 - resid @ resid / ((y - y.mean()) @ (y - y.mean()))
        rows['r2_' + name].append(r2)
        if name == 'x':
            rows['naive'].append(b[1])
        else:
            rows['adjusted'].append(b[1])
    rows['exposed'].append(x.mean())

out = {'n': N, 'true_effect': EFFECT}
for k, v in rows.items():
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    out[k] = {'median': med, 'q1': q1, 'q3': q3}
    print(f'{k:9s} median {med:7.3f}  IQR {q1:7.3f} to {q3:7.3f}')
# ---- Review pass (Nov 2026): worked problems ------------------------------------------------
print('\n== Review pass (Nov 2026)')
from scipy import integrate, optimize  # noqa: E402


def m_of(g):
    """m = E[Z sigma(g Z)] for Z standard normal, by numerical integration."""
    f = lambda z: z / (1 + np.exp(-g * z)) * np.exp(-z * z / 2) / np.sqrt(2 * np.pi)  # noqa: E731
    return integrate.quad(f, -15, 15, epsabs=1e-13, epsrel=1e-12, limit=200)[0]  # the normal density is below 1e-48 beyond 15


rev = {}
# Problem 1: the naive slope and both R^2 values exactly. P(X=1) = 1/2 by symmetry, E[Z|X=1] = 2m,
# E[Z|X=0] = -2m, so the naive slope is 2 * 4m + EFFECT; Cov(Z, X) = m; Var(Y) = 4 + 1/16 - 2m + 1.
m = m_of(1.5)
naive = 8 * m + EFFECT
var_y = 4 + EFFECT ** 2 / 4 + 2 * 2 * EFFECT * m + 1
r2_x = naive ** 2 * 0.25 / var_y
r2_xz = 1 - 1 / var_y
rev['exact'] = {'m': m, 'naive': naive, 'var_y': var_y, 'r2_x': r2_x, 'r2_xz': r2_xz}
print(f'exact: m = {m:.5f}; naive slope {naive:.4f}; Var(Y) {var_y:.4f}; R2 X alone {r2_x:.4f}; R2 X and Z {r2_xz:.4f}')
assert round(m, 4) == 0.2651 and round(naive, 3) == 1.621 and round(var_y, 3) == 4.532
assert round(r2_x, 3) == 0.145 and round(r2_xz, 3) == 0.779
# the simulated medians (1.631, 0.147, 0.780) sit within sampling error of these values
assert out['naive']['q1'] < naive < out['naive']['q3'] and out['r2_x']['q1'] < r2_x < out['r2_x']['q3']
assert out['r2_xz']['q1'] < r2_xz < out['r2_xz']['q3']
assert round(out['r2_x']['median'], 3) == 0.147 and round(out['r2_xz']['median'], 3) == 0.780

# Problem 2: how much confounding reverses the sign? Solve 8 m(g) = 0.5 for the exposure slope g.
g0 = optimize.brentq(lambda g: 8 * m_of(g) + EFFECT, 1e-6, 1.5, xtol=1e-12)
p_hi = 1 / (1 + np.exp(-g0)) - 1 / (1 + np.exp(g0))   # P(X=1 | Z=1) - P(X=1 | Z=-1)
rev['sign_flip'] = {'gamma': g0, 'exposure_gap_pm1sd': p_hi, 'delta_z': 4 * m_of(g0)}
print(f'sign flips at gamma = {g0:.4f}: E[Z|X=1] - E[Z|X=0] = {4 * m_of(g0):.4f}; exposure probability at Z = +1 vs -1 '
      f'differs by {p_hi:.3f}')
assert round(4 * m, 2) == 1.06 and round(1 / (1 + np.exp(-g0)), 3) == 0.563 and round(1 / (1 + np.exp(g0)), 3) == 0.437
assert round(g0, 3) == 0.254 and round(4 * m_of(g0), 4) == 0.25 and round(p_hi, 3) == 0.126

# Problem 3: adjusting for a consequence of the outcome. W = Y + U, U ~ N(0, s^2), s = 0.5.
# Exact: E[Y | X, Z, W] = s^2/(1+s^2) (b X + c Z) + W/(1+s^2), so the X coefficient is b s^2/(1+s^2).
S = 0.5
k = S ** 2 / (1 + S ** 2)
coef_x_exact, coef_z_exact, coef_w_exact = EFFECT * k, 2 * k, 1 / (1 + S ** 2)
r2_xzw_exact = 1 - k / var_y
cw = {key: [] for key in ('x', 'z', 'w', 'r2')}
for seed in range(30):
    rng = np.random.default_rng(seed)
    z = rng.normal(size=N)
    x = (rng.random(N) < 1 / (1 + np.exp(-1.5 * z))).astype(float)
    y = 2 * z + EFFECT * x + rng.normal(size=N)
    w = y + S * np.random.default_rng(10_000 + seed).normal(size=N)
    A = np.column_stack([np.ones(N), x, z, w])
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ b
    cw['x'].append(b[1]); cw['z'].append(b[2]); cw['w'].append(b[3])
    cw['r2'].append(1 - res @ res / ((y - y.mean()) @ (y - y.mean())))
rev['consequence'] = {'exact': {'x': coef_x_exact, 'z': coef_z_exact, 'w': coef_w_exact, 'r2': r2_xzw_exact}}
for key, v in cw.items():
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    rev['consequence'][key] = {'median': med, 'q1': q1, 'q3': q3}
    print(f'with W: coefficient/R2 {key:3s} median {med:7.3f}  IQR {q1:7.3f} to {q3:7.3f}')
print(f'with W exact: x {coef_x_exact:.3f}, z {coef_z_exact:.3f}, w {coef_w_exact:.3f}, R2 {r2_xzw_exact:.4f}')
assert [round(v, 12) for v in (coef_x_exact, coef_z_exact, coef_w_exact)] == [-0.1, 0.4, 0.8] and round(r2_xzw_exact, 3) == 0.956
cx = rev['consequence']['x']
assert round(cx['median'], 3) == -0.094 and round(rev['consequence']['r2']['median'], 3) == 0.956
assert round(cx['q1'], 3) == -0.105 and round(cx['q3'], 3) == -0.088 and cx['q1'] < coef_x_exact < cx['q3']
out['review'] = rev

save('why-data-science', out)

# ---- Writer pass (Dec 2026): the remaining simulated values the page prints --------------------
# Rounded as printed (three decimals), from the unrounded percentiles.
_r = lambda v: round(v, 3)  # noqa: E731
assert [_r(out['naive'][k]) for k in ('median', 'q1', 'q3')] == [1.631, 1.596, 1.665]
assert [_r(out['adjusted'][k]) for k in ('median', 'q1', 'q3')] == [-0.492, -0.518, -0.473]
assert [_r(out['r2_x'][k]) for k in ('q1', 'q3')] == [0.140, 0.153]
assert [_r(out['r2_xz'][k]) for k in ('q1', 'q3')] == [0.776, 0.782]
assert round(1 - 1 / 1.25, 12) == round(k, 12) == 0.2  # Problem 3: the residual variance 0.2
print('writer pass (Dec 2026): simulated table and interquartile ranges asserted')
