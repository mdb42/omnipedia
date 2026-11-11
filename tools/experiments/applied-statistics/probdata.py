"""Data shared by the Probability experiment scripts (MTH 645, third unit).

nhanes_risk(): one row per adult in the NHANES 2017-2018 hypertension population of
proportions.nhanes_bp_status() (nonpregnant adults aged 18 and over with a systolic and a
diastolic value; 5,196 adults), joined by respondent number (SEQN) with three more of the CDC's
public files, keeping the adults who have all three of:
- BMX_J: body mass index BMXBMI (kg/m^2); obese means BMI >= 30, the CDC's adult definition;
- DIQ_J: DIQ010, "Other than during pregnancy, has a doctor or health professional ever told you
  that you have diabetes or sugar diabetes?" (1 yes, 2 no, 3 borderline; 7 refused, 9 don't know).
  diabetes means DIQ010 = 1 (diagnosed diabetes); borderline counts as no; 7 and 9 are dropped;
- SMQ_J: SMQ020 "smoked at least 100 cigarettes in your entire life?" (1 yes, 2 no; others
  dropped) and SMQ040 "Do you now smoke cigarettes?" (1 every day, 2 some days, 3 not at all),
  asked of those with SMQ020 = 1. smoke is 'never' (SMQ020 = 2), 'current' (SMQ040 = 1 or 2) or
  'former' (SMQ040 = 3), the usual NHIS/NHANES definitions.
The result is 5,121 adults. As in the other units they are treated as a finite population to
draw from, without the survey's sampling weights, so the proportions describe these examined
adults, not the U.S. population.

The respondent numbers are needed for the joins, so the hypertension status is rebuilt here
with the same definition as proportions.nhanes_bp_status(), and checked against it.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402
import descdata  # noqa: E402,F401  (registers BMX_J)

sd.NHANES['DIQ_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DIQ_J.xpt',
    '1ecbf5360dfc331d1efbf32198553dc30e9a1f4cff0a907ed30ca72bac797f89')
sd.NHANES['SMQ_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SMQ_J.xpt',
    '73c3708e540cbf520a566508aa629c3e4ba53cad77dae9388ca36384646455f4')

AGE_GROUPS = [(18, 39, '18-39'), (40, 59, '40-59'), (60, 80, '60 and over')]


def nhanes_risk():
    """DataFrame, one row per adult: sex (1 male, 2 female), age, agegrp (0, 1, 2 for
    AGE_GROUPS), htn, obese, diabetes (0/1), bmi, and smoke ('never', 'former', 'current')."""
    import pandas as pd
    demo = pd.read_sas(sd._fetch('DEMO_J.xpt'), format='xport')
    bpx = pd.read_sas(sd._fetch('BPX_J.xpt'), format='xport')
    bpq = pd.read_sas(sd._fetch('BPQ_J.xpt'), format='xport')
    bmx = pd.read_sas(sd._fetch('BMX_J.xpt'), format='xport')
    diq = pd.read_sas(sd._fetch('DIQ_J.xpt'), format='xport')
    smq = pd.read_sas(sd._fetch('SMQ_J.xpt'), format='xport')
    m = (bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDEXPRG']], on='SEQN')
         .merge(bpq[['SEQN', 'BPQ050A']], on='SEQN', how='left'))
    a = m[(m.RIDAGEYR >= 18) & (m.RIDEXPRG != 1)]
    out = pd.DataFrame({
        'SEQN': a.SEQN, 'sex': a.RIAGENDR.astype(int), 'age': a.RIDAGEYR.astype(int),
        'sbp': a[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True),
        'dbp': a[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True),
        'med': (a.BPQ050A == 1).astype(int)})
    out = out[out.sbp.notna() & out.dbp.notna()].reset_index(drop=True)
    out['htn'] = ((out.sbp >= 130) | (out.dbp >= 80) | (out.med == 1)).astype(int)
    ref = pr.nhanes_bp_status()
    assert len(out) == len(ref) and (out.htn.to_numpy() == ref.htn.to_numpy()).all()

    out = (out.merge(bmx[['SEQN', 'BMXBMI']], on='SEQN', how='left')
           .merge(diq[['SEQN', 'DIQ010']], on='SEQN', how='left')
           .merge(smq[['SEQN', 'SMQ020', 'SMQ040']], on='SEQN', how='left'))
    out = out[out.BMXBMI.notna() & out.DIQ010.isin([1, 2, 3]) & out.SMQ020.isin([1, 2])]
    out = out[(out.SMQ020 == 2) | out.SMQ040.isin([1, 2, 3])].reset_index(drop=True)
    out['bmi'] = out.BMXBMI
    out['obese'] = (out.bmi >= 30).astype(int)
    out['diabetes'] = (out.DIQ010 == 1).astype(int)
    out['smoke'] = np.select([out.SMQ020 == 2, out.SMQ040 == 3], ['never', 'former'], 'current')
    out['agegrp'] = np.select([out.age <= 39, out.age <= 59], [0, 1], 2)
    return out[['SEQN', 'sex', 'age', 'agegrp', 'htn', 'obese', 'diabetes', 'bmi', 'smoke']]


def table(exposed, outcome):
    """2 x 2 counts (a, b, c, d): exposed with and without the outcome, then unexposed."""
    e = np.asarray(exposed).astype(bool)
    o = np.asarray(outcome).astype(bool)
    return int((e & o).sum()), int((e & ~o).sum()), int((~e & o).sum()), int((~e & ~o).sum())


def rr_or(a, b, c, d):
    """Relative risk and odds ratio of a 2 x 2 table."""
    return (a / (a + b)) / (c / (c + d)), (a * d) / (b * c)


def katz_rr(a, b, c, d, conf=0.95):
    """Relative risk with the log-scale interval of Katz et al. (1978):
    SE(ln RR) = sqrt(1/a - 1/(a+b) + 1/c - 1/(c+d))."""
    k = sd.z(1 - (1 - conf) / 2)
    rr = (a / (a + b)) / (c / (c + d))
    se = np.sqrt(1 / a - 1 / (a + b) + 1 / c - 1 / (c + d))
    return rr, se, rr * np.exp(-k * se), rr * np.exp(k * se)


def woolf_or(a, b, c, d, conf=0.95):
    """Odds ratio with Woolf's (1955) log-scale interval: SE(ln OR) = sqrt(1/a + 1/b + 1/c + 1/d)."""
    k = sd.z(1 - (1 - conf) / 2)
    o = (a * d) / (b * c)
    se = np.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return o, se, o * np.exp(-k * se), o * np.exp(k * se)
