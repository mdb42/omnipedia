"""Shared data and statistics for the Categorical Data Analysis unit (statistics collection).

System Python (pandas for the NHANES loaders in ../applied-statistics, NumPy, SciPy). Not run on
its own. The NHANES 2017-2018 adults are treated as a finite population to draw samples from, as
in the course pages; the survey's sampling weights are ignored.

Populations
- health_age(): the 5,242 adults of descdata.nhanes_describe() with a self-rated health answer
  (HUQ010: 1 excellent, 2 very good, 3 good, 4 fair, 5 poor), as two integer arrays: health
  category 0..4 and age group 0..2 (18-39, 40-59, 60 and over).
- risk(): the 5,107 adults of probdata.nhanes_risk(): arrays diabetes (0/1), smoke (0 never,
  1 former, 2 current), agegrp (0..2), bmicat (0: under 25, 1: 25 to under 30, 2: 30 to under 35,
  3: 35 to under 40, 4: 40 and over) and bmi.
- sample_rows(N, n, seed): indices of a simple random sample of n of N, without replacement,
  from numpy.random.default_rng(seed).

Statistics
- expected_independence(t): row total x column total / n.
- pearson(O, E), g2(O, E) (0 ln 0 = 0), pearson_residuals, adjusted_residuals.
- compositions(n, k): every vector of k nonnegative integers summing to n (for exact
  enumeration of a multinomial), and multinomial_logpmf(counts, pi).
"""
import os
import sys
from itertools import combinations

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
APPLIED = os.path.join(os.path.dirname(HERE), 'applied-statistics')
if APPLIED not in sys.path:
    sys.path.insert(0, APPLIED)

HEALTH = ['Excellent', 'Very good', 'Good', 'Fair', 'Poor']
AGE = ['18-39', '40-59', '60 and over']
SMOKE = ['never', 'former', 'current']
BMI = ['under 25', '25-30', '30-35', '35-40', '40 and over']


def health_age():
    import descdata
    d = descdata.nhanes_describe()
    d = d[d.health.notna()]
    h = d.health.to_numpy().astype(int) - 1
    a = np.select([d.age.to_numpy() <= 39, d.age.to_numpy() <= 59], [0, 1], 2)
    assert len(h) == 5242
    return h, a


def risk():
    import probdata
    r = probdata.nhanes_risk()
    assert len(r) == 5107
    bmi = r.bmi.to_numpy()
    bmicat = np.select([bmi < 25, bmi < 30, bmi < 35, bmi < 40], [0, 1, 2, 3], 4)
    smoke = np.select([r.smoke == 'never', r.smoke == 'former'], [0, 1], 2)
    return {'diabetes': r.diabetes.to_numpy().astype(int), 'smoke': smoke,
            'agegrp': r.agegrp.to_numpy().astype(int), 'bmicat': bmicat, 'bmi': bmi}


def crosstab(a, b, ra, rb):
    return np.bincount(np.asarray(a) * rb + np.asarray(b), minlength=ra * rb).reshape(ra, rb).astype(np.int64)


def sample_rows(N, n, seed):
    return np.random.default_rng(seed).choice(N, size=n, replace=False)


def expected_independence(t):
    t = np.asarray(t, float)
    return np.outer(t.sum(1), t.sum(0)) / t.sum()


def pearson(O, E):
    O, E = np.asarray(O, float), np.asarray(E, float)
    return float(np.sum((O - E) ** 2 / E))


def g2(O, E):
    O, E = np.asarray(O, float), np.asarray(E, float)
    with np.errstate(divide='ignore', invalid='ignore'):
        terms = np.where(O > 0, O * np.log(O / E), 0.0)
    return float(2 * np.sum(terms))


def pearson_residuals(t):
    E = expected_independence(t)
    return (np.asarray(t, float) - E) / np.sqrt(E)


def adjusted_residuals(t):
    t = np.asarray(t, float)
    n = t.sum()
    E = expected_independence(t)
    a = 1 - t.sum(1) / n
    b = 1 - t.sum(0) / n
    return (t - E) / np.sqrt(E * np.outer(a, b))


def compositions(n, k):
    """All k-vectors of nonnegative integers summing to n, as an array (stars and bars)."""
    out = []
    for bars in combinations(range(n + k - 1), k - 1):
        prev = -1
        row = []
        for b in bars:
            row.append(b - prev - 1)
            prev = b
        row.append(n + k - 1 - prev - 1)
        out.append(row)
    return np.array(out, dtype=np.int64)


def multinomial_logpmf(counts, pi):
    from scipy.special import gammaln
    counts = np.asarray(counts, float)
    n = counts.sum(axis=-1)
    with np.errstate(divide='ignore'):
        lp = np.log(np.asarray(pi, float))
    return gammaln(n + 1) - gammaln(counts + 1).sum(axis=-1) + np.where(counts > 0, counts * lp, 0).sum(axis=-1)


def median_iqr(counts, reps):
    """Median and quartiles of the shares counts[s]/reps over seeds, as exact Fractions, with the
    interpolation NumPy uses by default (position q(m - 1) in the sorted list), so that a value
    half-way at the shown precision is rounded half up by pagecheck."""
    from fractions import Fraction
    v = sorted(int(c) for c in counts)
    m = len(v)

    def q(p):
        pos = Fraction(p) * (m - 1)
        lo = int(pos)
        frac = pos - lo
        hi = min(lo + 1, m - 1)
        return (v[lo] + frac * (v[hi] - v[lo])) / reps
    return q(Fraction(1, 2)), q(Fraction(1, 4)), q(Fraction(3, 4))
