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
save('why-data-science', out)
