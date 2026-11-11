"""Data and survey helpers shared by the Probability and Statistics scripts (Library, Data Science).

survey_persons(): every person examined in NHANES 2017-2018 (DEMO_J RIDSTATR = 2), all ages,
with the survey design variables: the examination weight WTMEC2YR (w), the masked variance
stratum SDMVSTRA (stratum) and pseudo-PSU SDMVPSU (psu). For adults (age 18 and over) it adds
sex (RIAGENDR: 1 male, 2 female), age (RIDAGEYR, top-coded at 80), race (RIDRETH3 codes),
pregnant (RIDEXPRG = 1), sbp and dbp (means of the available readings BPXSY1-3 and BPXDI1-3,
a diastolic reading of 0 treated as missing), med (BPQ050A = 1, "now taking prescribed
medicine" for high blood pressure), bmi (BMXBMI), and htn: hypertension by the 2017 ACC/AHA
definition used in NCHS Data Brief 364 (Ostchega et al., 2020): mean systolic >= 130 mm Hg, or
mean diastolic >= 80 mm Hg, or taking medication. htn is NaN for anyone outside the analysis
domain `elig` (adults, not pregnant, with a systolic and a diastolic value), which is the
same 5,182 adults as applied-statistics/proportions.nhanes_bp_status().

Files are fetched once into the system temporary directory, checked by SHA-256 and read by
statdata.read_xpt(), which restores the exact zeros that pandas.read_sas(format='xport')
returns as numbers near 5e-79.

Design-based estimation for a (domain) mean or proportion, the weighted ratio
ybar = sum(w d y) / sum(w d), with d the domain indicator:
- taylor_se(): Taylor series linearization. The linearized values are
  z_k = w_k d_k (y_k - ybar) / sum(w d); their totals z_hi over PSU i of stratum h give
  v = sum_h n_h/(n_h - 1) sum_i (z_hi - zbar_h)^2 (with-replacement approximation at the
  first stage, the standard approximation in survey software).
- jackknife_se(): delete-one-PSU jackknife (JKn): PSU (h, i) is dropped and the weights of the
  other PSUs of stratum h are multiplied by n_h/(n_h - 1);
  v = sum_h (n_h - 1)/n_h sum_i (ybar_(hi) - ybar)^2.
Records outside the domain stay in the data with d = 0, so that every stratum and PSU is used,
as the NHANES analytic guidelines require for subgroup estimates.
"""
import os
import sys
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
_AS = _HERE.parent / 'applied-statistics'
for p in (str(_HERE), str(_AS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import statdata as sd  # noqa: E402
import descdata  # noqa: E402,F401  (registers BMX_J)
import proportions  # noqa: E402,F401  (registers BPQ_J)

SEEDS = range(30)
AGE_BINS = [17, 39, 59, 80]
AGE_LABELS = ['18-39', '40-59', '60+']


def survey_persons():
    import pandas as pd
    demo = sd.read_xpt('DEMO_J.xpt')
    demo = demo[demo.RIDSTATR == 2]
    bpx = sd.read_xpt('BPX_J.xpt')[['SEQN', 'BPXSY1', 'BPXSY2', 'BPXSY3', 'BPXDI1', 'BPXDI2', 'BPXDI3']]
    bpq = sd.read_xpt('BPQ_J.xpt')[['SEQN', 'BPQ050A']]
    bmx = sd.read_xpt('BMX_J.xpt')[['SEQN', 'BMXBMI']]
    m = (demo[['SEQN', 'RIAGENDR', 'RIDAGEYR', 'RIDRETH3', 'RIDEXPRG', 'WTMEC2YR', 'SDMVSTRA', 'SDMVPSU']]
         .merge(bpx, on='SEQN', how='left', validate='one_to_one')
         .merge(bpq, on='SEQN', how='left', validate='one_to_one')
         .merge(bmx, on='SEQN', how='left', validate='one_to_one'))
    out = pd.DataFrame({
        'seqn': m.SEQN.astype(int), 'sex': m.RIAGENDR.astype(int), 'age': m.RIDAGEYR.astype(int),
        'race': m.RIDRETH3.astype(int), 'pregnant': m.RIDEXPRG == 1,
        'w': m.WTMEC2YR.astype(float), 'stratum': m.SDMVSTRA.astype(int), 'psu': m.SDMVPSU.astype(int),
        'sbp': m[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True),
        'dbp': m[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True),
        'med': (m.BPQ050A == 1).astype(int), 'bmi': m.BMXBMI,
    })
    out['adult'] = out.age >= 18
    out['elig'] = out.adult & ~out.pregnant & out.sbp.notna() & out.dbp.notna()
    htn = ((out.sbp >= 130) | (out.dbp >= 80) | (out.med == 1)).astype(float)
    out['htn'] = htn.where(out.elig)
    out['age_group'] = pd.cut(out.age, AGE_BINS, labels=AGE_LABELS)
    return out.reset_index(drop=True)


def population():
    """The 5,182 eligible adults as a finite population (no weights), for sampling experiments."""
    p = survey_persons()
    return p[p.elig].reset_index(drop=True)


def wmean(y, w, d=None):
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    d = np.ones_like(w) if d is None else np.asarray(d, float)
    y = np.where(d > 0, y, 0.0)
    return float(np.sum(w * d * y) / np.sum(w * d))


def taylor_se(y, w, stratum, psu, d=None):
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    d = np.ones_like(w) if d is None else np.asarray(d, float)
    y = np.where(d > 0, y, 0.0)
    ybar = wmean(y, w, d)
    z = w * d * (y - ybar) / np.sum(w * d)
    v = 0.0
    stratum = np.asarray(stratum)
    psu = np.asarray(psu)
    for h in np.unique(stratum):
        ins = stratum == h
        units = np.unique(psu[ins])
        tot = np.array([z[ins & (psu == i)].sum() for i in units])
        nh = len(units)
        v += nh / (nh - 1) * np.sum((tot - tot.mean()) ** 2)
    return ybar, float(np.sqrt(v))


def jackknife_se(y, w, stratum, psu, d=None):
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    d = np.ones_like(w) if d is None else np.asarray(d, float)
    ybar = wmean(y, w, d)
    stratum = np.asarray(stratum)
    psu = np.asarray(psu)
    v = 0.0
    reps = []
    for h in np.unique(stratum):
        ins = stratum == h
        units = np.unique(psu[ins])
        nh = len(units)
        for i in units:
            wr = w.copy()
            wr[ins & (psu == i)] = 0.0
            wr[ins & (psu != i)] *= nh / (nh - 1)
            r = wmean(y, wr, d)
            reps.append(r)
            v += (nh - 1) / nh * (r - ybar) ** 2
    return ybar, float(np.sqrt(v)), np.array(reps)


def median_iqr(values):
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    return float(med), float(q1), float(q3)


def fmt(m):
    med, q1, q3 = m
    return f'{med:.4f} (IQR {q1:.4f} to {q3:.4f})'
