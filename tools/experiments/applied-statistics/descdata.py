"""Data shared by the Descriptive Statistics experiment scripts (MTH 645, first unit).

nhanes_describe(): one row per adult (age 18 and over) examined in NHANES 2017-2018 with at
least one systolic reading: the same 5,247 adults, in the same order, as statdata.nhanes_sbp()
and statdata.nhanes_adults(). Columns, from the CDC's public files:
- DEMO_J: sex (RIAGENDR: 1 male, 2 female), age (RIDAGEYR, top-coded at 80), race
  (RIDRETH3: 1 Mexican American, 2 Other Hispanic, 3 Non-Hispanic White, 4 Non-Hispanic Black,
  6 Non-Hispanic Asian, 7 Other race including multiracial; code 5 is not used) and hhsize
  (DMDHHSIZ, people in the household, 7 meaning "7 or more");
- BPX_J: sbp1, sbp2, sbp3 (BPXSY1-3, mm Hg, NaN where missing), sbp (their mean, as in
  statdata), dbp (mean of BPXDI1-3 with a reading of 0 treated as missing, as in proportions);
- BMX_J: height (BMXHT, cm), weight (BMXWT, kg), bmi (BMXBMI, kg/m^2);
- HUQ_J: health (HUQ010, "Would you say your health in general is": 1 excellent, 2 very good,
  3 good, 4 fair, 5 poor; refused and don't know (7, 9) set to NaN).
The adults are treated as a finite population, without the survey's sampling weights, as in
the other units.

bp_category(sbp, dbp): the four categories of the 2017 ACC/AHA guideline (Carey and Whelton,
2018): 0 normal (<120 and <80), 1 elevated (120-129 and <80), 2 stage 1 hypertension (130-139
or 80-89), 3 stage 2 hypertension (>=140 or >=90); an adult in two categories takes the higher.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

sd.NHANES['BMX_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BMX_J.xpt',
    '8d675e42d8826ac98714b2c3dd4c5138a5e353fb4424f7eff5e6db4a01ce838a')
sd.NHANES['HUQ_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HUQ_J.xpt',
    '0d8814ca6a72c003eb89885a3a24dcff3b475dfed454089cf4890f9ab9da06d2')

RACE = {1: 'Mexican American', 2: 'Other Hispanic', 3: 'Non-Hispanic White',
        4: 'Non-Hispanic Black', 6: 'Non-Hispanic Asian', 7: 'Other or multiracial'}
HEALTH = {1: 'Excellent', 2: 'Very good', 3: 'Good', 4: 'Fair', 5: 'Poor'}
BPCAT = ['Normal', 'Elevated', 'Stage 1', 'Stage 2']


def nhanes_describe():
    import pandas as pd
    demo = pd.read_sas(sd._fetch('DEMO_J.xpt'), format='xport')
    bpx = pd.read_sas(sd._fetch('BPX_J.xpt'), format='xport')
    bmx = pd.read_sas(sd._fetch('BMX_J.xpt'), format='xport')
    huq = pd.read_sas(sd._fetch('HUQ_J.xpt'), format='xport')
    m = (bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDRETH3', 'DMDHHSIZ']], on='SEQN')
         .merge(bmx[['SEQN', 'BMXHT', 'BMXWT', 'BMXBMI']], on='SEQN', how='left')
         .merge(huq[['SEQN', 'HUQ010']], on='SEQN', how='left'))
    a = m[m.RIDAGEYR >= 18]
    out = pd.DataFrame({
        'sex': a.RIAGENDR.astype(int), 'age': a.RIDAGEYR.astype(int), 'race': a.RIDRETH3.astype(int),
        'hhsize': a.DMDHHSIZ.astype(int),
        'sbp1': a.BPXSY1, 'sbp2': a.BPXSY2, 'sbp3': a.BPXSY3,
        'dbp': a[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True),
        'height': a.BMXHT, 'weight': a.BMXWT, 'bmi': a.BMXBMI,
        'health': a.HUQ010.where(a.HUQ010.isin([1, 2, 3, 4, 5])),
    })
    out['sbp'] = out[['sbp1', 'sbp2', 'sbp3']].mean(axis=1, skipna=True)
    out = out[out.sbp.notna()].reset_index(drop=True)
    return out


def bp_category(sbp, dbp):
    sbp, dbp = np.asarray(sbp, float), np.asarray(dbp, float)
    s = np.select([sbp >= 140, sbp >= 130, sbp >= 120], [3, 2, 1], 0)
    d = np.select([dbp >= 90, dbp >= 80], [3, 2], 0)
    return np.maximum(s, d)
