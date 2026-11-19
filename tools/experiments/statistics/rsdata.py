"""Shared data and helpers for the Resampling Methods unit (statistics collection).

Needs the system Python (pandas, through ../applied-statistics/statdata.py). Not run on its own.

- crp_population(): high-sensitivity C-reactive protein (mg/L) of the 5,146 NHANES 2017-2018 adults
  (age 18 and over) with a measurement, loaded exactly as ../applied-statistics/central-limit-theorem.py
  loads it (HSCRP_J.xpt, variable LBXHSCRP, SHA-256 pinned below; values below the detection limit of
  0.15 mg/L are stored by NHANES as 0.15/sqrt(2)). The unit treats these adults as a finite population F
  and draws i.i.d. samples from it WITH replacement, so that F is exactly the distribution sampled.
- running_sample(n=30, seed=20261118): the unit's running sample, n draws with replacement from the
  population with numpy default_rng(seed).
- hba1c_auc_data(): HbA1c scores of the 115 cases (fasting glucose >= 126 mg/dL) and 1,860 non-cases
  of roc-curves-for-diagnostic-tests (../applied-statistics/screendata.py).
- Share-aware median and quartiles: median_iqr (re-exported from statdata).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
APPLIED = os.path.join(os.path.dirname(HERE), 'applied-statistics')
sys.path.insert(0, APPLIED)
sys.path.insert(0, HERE)
import statdata as sd  # noqa: E402

sd.NHANES['HSCRP_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HSCRP_J.xpt',
    '19109fab0661ba23352bdf17dd9828bbd5dd8be34759888a2a64d9e33397bfe6')

median_iqr = sd.median_iqr
share = sd.share
N01 = sd.N01


def crp_population():
    """Array of the 5,146 adults' CRP values (mg/L), in file order."""
    demo = sd.read_xpt('DEMO_J.xpt')
    t = sd.read_xpt('HSCRP_J.xpt').merge(demo[['SEQN', 'RIDAGEYR']], on='SEQN')
    t = t[(t.RIDAGEYR >= 18) & t.LBXHSCRP.notna()]
    x = t.LBXHSCRP.to_numpy(dtype=float)
    assert len(x) == 5146
    return x


def running_sample(n=30, seed=20261118, pop=None):
    """The unit's running sample: n i.i.d. draws from the CRP population."""
    pop = crp_population() if pop is None else pop
    return pop[np.random.default_rng(seed).integers(0, len(pop), n)]


def hba1c_auc_data():
    """(cases, noncases): HbA1c of the 115 adults with FPG >= 126 and the 1,860 without."""
    import screendata as sc
    U = sc.screening_population()
    D = U.dis.to_numpy().astype(bool)
    a = U.a1c.to_numpy(dtype=float)
    x, y = a[D], a[~D]
    assert (len(x), len(y)) == (115, 1860)
    return x, y


def auc(x, y):
    """P(X > Y) + P(X = Y)/2 for the empirical distributions of x (cases) and y (non-cases)."""
    ys = np.sort(y)
    lo = np.searchsorted(ys, x, 'left')
    hi = np.searchsorted(ys, x, 'right')
    return (lo + hi).sum() / (2 * len(x) * len(y))


def delong_se(x, y):
    """DeLong's standard error of the AUC from placement values (ties as 1/2)."""
    ys, xs = np.sort(y), np.sort(x)
    v10 = (np.searchsorted(ys, x, 'left') + np.searchsorted(ys, x, 'right')) / (2 * len(y))
    v01 = 1 - (np.searchsorted(xs, y, 'left') + np.searchsorted(xs, y, 'right')) / (2 * len(x))
    return np.sqrt(np.var(v10, ddof=1) / len(x) + np.var(v01, ddof=1) / len(y))
