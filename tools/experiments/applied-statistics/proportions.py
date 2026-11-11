"""Data and binomial functions shared by the Inference on Proportions experiment scripts.

Data
- nhanes_bp_status(): hypertension status of the nonpregnant adults (age 18 and over) examined
  in NHANES 2017-2018, from the CDC's public files DEMO_J.xpt (RIAGENDR sex, RIDAGEYR age,
  RIDEXPRG pregnancy status), BPX_J.xpt (systolic readings BPXSY1-BPXSY3, diastolic readings
  BPXDI1-BPXDI3) and BPQ_J.xpt (BPQ050A, "now taking prescribed medicine" for high blood
  pressure). Each adult's systolic and diastolic pressures are the means of their available
  readings; a diastolic reading of 0 (recorded when sounds are heard down to zero) is treated as
  missing. Adults without a systolic or a diastolic value, and women with a positive pregnancy
  test (RIDEXPRG = 1), are dropped. Hypertension follows the definition of the NCHS data brief
  on 2017-2018 (Ostchega et al., 2020), after the 2017 ACC/AHA guideline: mean systolic
  >= 130 mm Hg, or mean diastolic >= 80 mm Hg, or currently taking medication to lower blood
  pressure (BPQ050A = 1). As in statdata, the adults are treated as a finite population to
  sample from, without the survey's sampling weights.

Binomial distribution, intervals and tests, with numpy only (no scipy); the regularized
incomplete beta function comes from statdata. Checked against scipy by
check_proportions_against_scipy.py.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

sd.NHANES['BPQ_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPQ_J.xpt',
    '63cfe1c331a1e7d3534328ac86312a21ffee3e01aa189bc1f74d06855239e5aa')


def nhanes_bp_status():
    """DataFrame, one row per nonpregnant adult with a systolic and a diastolic value:
    sex (1 male, 2 female), age, sbp, dbp, med (taking blood pressure medication) and htn
    (hypertension, 2017 ACC/AHA definition), with med and htn as 0/1."""
    import pandas as pd
    demo = pd.read_sas(sd._fetch('DEMO_J.xpt'), format='xport')
    bpx = pd.read_sas(sd._fetch('BPX_J.xpt'), format='xport')
    bpq = pd.read_sas(sd._fetch('BPQ_J.xpt'), format='xport')
    m = (bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDEXPRG']], on='SEQN')
         .merge(bpq[['SEQN', 'BPQ050A']], on='SEQN', how='left'))
    a = m[(m.RIDAGEYR >= 18) & (m.RIDEXPRG != 1)]
    sbp = a[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True)
    dbp = a[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True)
    out = pd.DataFrame({'sex': a.RIAGENDR.astype(int), 'age': a.RIDAGEYR.astype(int),
                        'sbp': sbp, 'dbp': dbp, 'med': (a.BPQ050A == 1).astype(int)})
    out = out[out.sbp.notna() & out.dbp.notna()].reset_index(drop=True)
    out['htn'] = ((out.sbp >= 130) | (out.dbp >= 80) | (out.med == 1)).astype(int)
    return out


# ---- binomial distribution -----------------------------------------------------------------

def binom_pmf(n, p):
    """Array of P(X = x), x = 0..n, for X ~ Binomial(n, p)."""
    x = np.arange(n + 1)
    if p <= 0:
        return (x == 0).astype(float)
    if p >= 1:
        return (x == n).astype(float)
    lg = np.array([math.lgamma(k + 1) for k in range(n + 1)])
    logpmf = lg[n] - lg - lg[::-1] + x * math.log(p) + (n - x) * math.log1p(-p)
    return np.exp(logpmf)


def binom_cdf(x, n, p):
    """P(X <= x) = I_{1-p}(n - x, x + 1)."""
    if x < 0:
        return 0.0
    if x >= n:
        return 1.0
    return sd.betainc(n - x, x + 1, 1 - p)


def binom_sf(x, n, p):
    """P(X >= x)."""
    return 1.0 - binom_cdf(x - 1, n, p)


def beta_ppf(q, a, b):
    """Quantile of the Beta(a, b) distribution, by bisection on the incomplete beta."""
    return sd._bisect(lambda u: sd.betainc(a, b, u) - q, 0.0, 1.0, tol=1e-14)


# ---- intervals ----------------------------------------------------------------------------

def wald(x, n, conf=0.95):
    k = sd.z(1 - (1 - conf) / 2)
    ph = np.asarray(x, float) / n
    h = k * np.sqrt(ph * (1 - ph) / n)
    return ph - h, ph + h


def wilson(x, n, conf=0.95):
    k = sd.z(1 - (1 - conf) / 2)
    ph = np.asarray(x, float) / n
    centre = (ph + k * k / (2 * n)) / (1 + k * k / n)
    h = k * np.sqrt(ph * (1 - ph) / n + k * k / (4 * n * n)) / (1 + k * k / n)
    return centre - h, centre + h


def agresti_coull(x, n, conf=0.95):
    k = sd.z(1 - (1 - conf) / 2)
    nt = n + k * k
    pt = (np.asarray(x, float) + k * k / 2) / nt
    h = k * np.sqrt(pt * (1 - pt) / nt)
    return pt - h, pt + h


def clopper_pearson(x, n, conf=0.95):
    a = 1 - conf
    xs = np.atleast_1d(x)
    lo = np.array([0.0 if v == 0 else beta_ppf(a / 2, v, n - v + 1) for v in xs])
    hi = np.array([1.0 if v == n else beta_ppf(1 - a / 2, v + 1, n - v) for v in xs])
    if np.ndim(x) == 0:
        return float(lo[0]), float(hi[0])
    return lo, hi


METHODS = {'Wald': wald, 'Wilson': wilson, 'Agresti-Coull': agresti_coull,
           'Clopper-Pearson': clopper_pearson}


def limits(method, n, conf=0.95):
    """Lower and upper limits for every possible count x = 0..n."""
    return METHODS[method](np.arange(n + 1), n, conf)


def coverage(lo, hi, n, p):
    """Exact coverage: the probability, for X ~ Binomial(n, p), that the interval computed
    from X contains p. lo, hi are the limits for x = 0..n."""
    pmf = binom_pmf(n, p)
    return float(np.sum(pmf[(lo <= p) & (p <= hi)]))


def expected_length(lo, hi, n, p):
    pmf = binom_pmf(n, p)
    return float(np.sum(pmf * (np.minimum(hi, 1) - np.maximum(lo, 0))))


# ---- tests --------------------------------------------------------------------------------

def binom_test_two_sided(x, n, p0):
    """Exact two-sided binomial test p-value, as scipy.stats.binomtest computes it: the total
    probability of all outcomes no more likely than the observed one (with a small relative
    tolerance for ties)."""
    pmf = binom_pmf(n, p0)
    return float(min(1.0, pmf[pmf <= pmf[x] * (1 + 1e-7)].sum()))


def z_one_sample(x, n, p0):
    ph = x / n
    return (ph - p0) / math.sqrt(p0 * (1 - p0) / n)


def p_two_sided_z(zv):
    return 2 * (1 - sd.N01.cdf(abs(zv)))


def pooled_z(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    pp = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return (p1 - p2) / se, pp, se
