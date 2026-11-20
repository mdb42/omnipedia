"""Data shared by the Statistical Learning Theory unit of the statistics collection.

Needs pandas (system Python 3.13). Files are downloaded once into the system temporary directory and
checked by SHA-256 (statdata.read_xpt); a changed file stops the script.

nhanes_a1c(): one row per adult (age 18 and over) examined in NHANES 2017-2018 with a glycohemoglobin
(HbA1c) result and an answer of yes, no or borderline to the diabetes question. Files (hashes registered
by applied-statistics/probdata.py and screendata.py, the course pages' loaders):
- DEMO_J: RIDAGEYR age, RIAGENDR sex, RIDEXPRG pregnancy status (women with a positive test,
  RIDEXPRG = 1, are dropped, as in screendata.nhanes_glycemia());
- GHB_J: LBXGH glycohemoglobin (%), reported to one decimal place (rounded to one place here);
- DIQ_J: DIQ010, "Other than during pregnancy, has a doctor or health professional ever told you
  that you have diabetes or sugar diabetes?" (1 yes, 2 no, 3 borderline; 7 and 9 dropped).
The label is y = 1 for diagnosed diabetes (DIQ010 = 1) and 0 otherwise (borderline counts as no,
as in probdata). Columns: seqn, age, sex, a1c, y. As on the course pages the adults are treated as a
finite population to sample from, without the survey's sampling weights.

Threshold classifiers h_theta(x) = 1{x >= theta} on a1c: since a1c takes values on a 0.1 grid,
every threshold acts on the data like one of the grid values, and the class is represented by the
integer codes t (tenths of a percent), h_t(x) = 1{code >= t}; t above the largest value predicts 0 for all.

Functions
- nhanes_a1c(): the DataFrame described above.
- grid_codes(x): HbA1c in integer tenths of a percent (exact).
- erm_threshold(codes, y): the ERM threshold t over h_t(x) = 1{code >= t}, ties broken toward the
  smallest t, and its number of training errors.
- errors_at(codes, y, t): the number of errors of h_t on (codes, y).
The population has 5,210 adults, 806 of them diagnosed (asserted by the unit's scripts).
"""
import os
import sys
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import statdata as sd  # noqa: E402
import screendata  # noqa: E402,F401  (registers GHB_J, DIQ_J)


def nhanes_a1c():
    import pandas as pd
    demo = sd.read_xpt('DEMO_J.xpt')
    ghb = sd.read_xpt('GHB_J.xpt')
    diq = sd.read_xpt('DIQ_J.xpt')
    m = (demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDEXPRG']].merge(ghb[['SEQN', 'LBXGH']], on='SEQN')
         .merge(diq[['SEQN', 'DIQ010']], on='SEQN', how='left'))
    a = m[(m.RIDAGEYR >= 18) & (m.RIDEXPRG != 1) & m.LBXGH.notna() & m.DIQ010.isin([1, 2, 3])]
    out = pd.DataFrame({'seqn': a.SEQN.astype(int), 'age': a.RIDAGEYR.astype(int),
                        'sex': a.RIAGENDR.astype(int),
                        'a1c': np.round(a.LBXGH.to_numpy(float), 1),
                        'y': (a.DIQ010 == 1).astype(int)})
    return out.sort_values('seqn').reset_index(drop=True)


def grid_codes(x):
    """a1c in tenths of a percent, as integers (exact)."""
    return np.rint(np.asarray(x, float) * 10).astype(int)


def erm_threshold(codes, y):
    """ERM over thresholds h_t(x) = 1{code >= t}, t an integer code (t = max+1 predicts all 0).
    Returns (t, errors): the smallest t attaining the fewest training errors, errors an int.
    errors(t) = #{y=1, code < t} + #{y=0, code >= t}."""
    codes = np.asarray(codes)
    y = np.asarray(y)
    lo, hi = int(codes.min()), int(codes.max()) + 1
    ts = np.arange(lo, hi + 1)
    pos = np.bincount(codes[y == 1] - lo, minlength=hi - lo + 1)
    neg = np.bincount(codes[y == 0] - lo, minlength=hi - lo + 1)
    fn = np.concatenate([[0], np.cumsum(pos)])[:len(ts)]          # positives below t
    fp = int(neg.sum()) - np.concatenate([[0], np.cumsum(neg)])[:len(ts)]   # negatives at or above t
    err = fn + fp
    k = int(np.argmin(err))
    return int(ts[k]), int(err[k])


def errors_at(codes, y, t):
    codes = np.asarray(codes)
    y = np.asarray(y)
    pred = codes >= t
    return int(np.sum(pred != (y == 1)))
