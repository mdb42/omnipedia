"""Data shared by the Linear Models unit of the statistics collection. Not run on its own.

System Python (pandas, through ../applied-statistics/descdata.py, which pins the NHANES files
DEMO_J, BPX_J and BMX_J by SHA-256 and caches them in the system temp folder).

nhanes_lm(): the unit's running population. The adults (age 18 and over) examined in NHANES
2017-2018 who have at least one systolic reading AND a body mass index: 5,176 of the 5,247 adults
of statdata.nhanes_sbp(), in the same order. Columns:
    sbp     mean of the available systolic readings BPXSY1-3 (mm Hg), as in statdata
    age     RIDAGEYR (years, top-coded at 80)
    sex     RIAGENDR (1 male, 2 female)
    female  1 for sex 2, else 0
    bmi     BMXBMI (kg/m^2)
As in the other units, the adults are a finite population; the survey weights are ignored.

small_sample(): the unit's hand-sized sample, 12 adults drawn without replacement from
nhanes_lm() with numpy.random.default_rng(SMALL_SEED). Returned in the order drawn.

design(df, cols): the n x p design matrix with a first column of ones, then the named columns
(so p = len(cols) + 1, the intercept counted in p), as a float array.

Notation of the unit (topic page `linear-models`): y = X beta + epsilon, X is n x p of rank p
with the intercept column counted in p, H = X (X'X)^{-1} X', e = (I - H) y, RSS = |e|^2,
s^2 = RSS / (n - p).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import descdata as dd  # noqa: E402  (registers BMX_J with statdata)

N_POP = 5176
SMALL_SEED = 20261118
SMALL_N = 12


def nhanes_lm():
    d = dd.nhanes_describe()
    d = d[d.bmi.notna()].reset_index(drop=True)
    out = d[['sbp', 'age', 'sex', 'bmi']].copy()
    out['female'] = (out.sex == 2).astype(int)
    out = out[['sbp', 'age', 'sex', 'female', 'bmi']]
    assert len(out) == N_POP, len(out)
    return out


def small_sample(pop=None):
    pop = nhanes_lm() if pop is None else pop
    rng = np.random.default_rng(SMALL_SEED)
    idx = rng.choice(len(pop), size=SMALL_N, replace=False)
    return pop.iloc[idx].reset_index(drop=True)


def design(df, cols):
    cols = list(cols)
    return np.column_stack([np.ones(len(df))] + [df[c].to_numpy(dtype=float) for c in cols])
