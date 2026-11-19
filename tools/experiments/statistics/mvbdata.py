"""NHANES data for two Multivariate Statistics articles (hotellings-t-squared,
linear-discriminant-analysis). Not run on its own. System Python (pandas, through
../applied-statistics/statdata.py and descdata.py, which pin the CDC files DEMO_J, BPX_J and BMX_J by
SHA-256 and cache them in the system temp folder). The unit's shared loaders are in mvdata.py; this module
adds the body measures of BMX_J that LDA uses and keeps the 5,247 adults in the order of the course
scripts, so that their seeded samples can be reproduced.

adults(): one row per adult (age 18 and over) examined in NHANES 2017-2018 with at least one systolic
reading: the same 5,247 adults, in the same order, as statdata.nhanes_adults() and
descdata.nhanes_describe() (asserted). Columns:
    sex (1 male, 2 female), age,
    sbp, dbp        the means used by the course pages (descdata's definitions: systolic BPXSY1-3,
                    diastolic BPXDI1-3 with a reading of 0 treated as missing),
    height, weight, waist, arm_circ, leg, arm_len   BMX_J BMXHT, BMXWT, BMXWAIST, BMXARMC, BMXLEG,
                    BMXARML (cm, kg; NaN where missing).
As in the other units, the adults are a finite population; the survey weights are ignored.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import descdata as dd  # noqa: E402  (registers BMX_J with statdata)
import statdata as sd  # noqa: E402

N_ADULTS = 5247


def adults():
    import pandas as pd
    demo = sd.read_xpt('DEMO_J.xpt')
    bpx = sd.read_xpt('BPX_J.xpt')
    bmx = sd.read_xpt('BMX_J.xpt')
    m = (bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR']], on='SEQN')
         .merge(bmx[['SEQN', 'BMXHT', 'BMXWT', 'BMXWAIST', 'BMXARMC', 'BMXLEG', 'BMXARML']],
                on='SEQN', how='left'))
    a = m[m.RIDAGEYR >= 18]
    out = pd.DataFrame({
        'sex': a.RIAGENDR.astype(int), 'age': a.RIDAGEYR.astype(int),
        'sbp': a[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True),
        'dbp': a[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True),
        'height': a.BMXHT, 'weight': a.BMXWT, 'waist': a.BMXWAIST, 'arm_circ': a.BMXARMC,
        'leg': a.BMXLEG, 'arm_len': a.BMXARML,
    })
    out = out[out.sbp.notna()].reset_index(drop=True)
    assert len(out) == N_ADULTS
    ref = dd.nhanes_describe()
    assert np.array_equal(out.sbp.to_numpy(), ref.sbp.to_numpy())
    assert np.array_equal(out.dbp.to_numpy(), ref.dbp.to_numpy(), equal_nan=True)
    assert np.array_equal(out.height.to_numpy(), ref.height.to_numpy(), equal_nan=True)
    assert np.array_equal(out.sex.to_numpy(), ref.sex.to_numpy())
    return out
