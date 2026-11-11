"""Data and functions shared by the Screening and Diagnostic Tests experiment scripts (MTH 645).

nhanes_glycemia(): one row per adult examined in NHANES 2017-2018 who was in the fasting
subsample and has both a fasting plasma glucose and a glycohemoglobin (HbA1c) result. Files:
- DEMO_J: RIDAGEYR age, RIAGENDR sex, RIDEXPRG pregnancy status (women with a positive test,
  RIDEXPRG = 1, are dropped);
- GLU_J: LBXGLU fasting plasma glucose (mg/dL), measured on participants aged 12 and over
  examined in the morning session; WTSAF2YR, the fasting subsample weight, is zero for the 325
  participants with no result or who had not fasted for 8 to 24 hours, and they are dropped.
  pandas reads these SAS-transport zeros as 5.4e-79, not 0.0, so the test is WTSAF2YR > 1 (the
  smallest real weight is about 9,134); a test for > 0 would keep 180 nonfasting glucose results;
- GHB_J: LBXGH glycohemoglobin (%), reported to one decimal place;
- DIQ_J: DIQ010 doctor-diagnosed diabetes (1 yes, 2 no, 3 borderline; 7 and 9 dropped);
- BMX_J: BMXBMI body mass index (kg/m^2; missing for some adults).
Adults aged 18 and over. diagnosed = (DIQ010 == 1). The screening population is the adults
without a diagnosis (DIQ010 = 2 or 3): 1,975 adults.

The reference standard is the American Diabetes Association's fasting criterion, FPG >= 126
mg/dL, applied to the single NHANES measurement; the index test is HbA1c >= 6.5%, the ADA's
A1C criterion (ADA Standards of Care 2025, Table 2.1). As in the other units, the adults are a
finite population, and the survey's sampling weights are not used, so the proportions describe
these examined adults, not the U.S. population.

Functions: 2 x 2 accuracy measures, Katz log-scale intervals for likelihood ratios, the
empirical ROC curve with ties, the AUC as a Mann-Whitney count, its Hanley-McNeil and DeLong
standard errors.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import probdata  # noqa: E402,F401  (registers DIQ_J)
import descdata  # noqa: E402,F401  (registers BMX_J)

sd.NHANES['GLU_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/GLU_J.xpt',
    '5b38897d0d7bfbc69dd9ca74ffdaf2f6a9bed5a91d4a7bf46e07f1332cc3379e')
sd.NHANES['GHB_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/GHB_J.xpt',
    '35f07094573a0061a03ed609a5a363b34eb1b1c7065d1623b43d72e132a8a654')

FPG_CUT = 126.0     # mg/dL, ADA diabetes criterion
A1C_CUT = 6.5       # %, ADA diabetes criterion
AGE_GROUPS = [(18, 39, '18-39'), (40, 59, '40-59'), (60, 80, '60 and over')]


def nhanes_glycemia():
    """DataFrame: SEQN, age, sex, fpg, a1c, bmi (may be NaN), diagnosed (0/1)."""
    import pandas as pd
    demo = pd.read_sas(sd._fetch('DEMO_J.xpt'), format='xport')
    glu = pd.read_sas(sd._fetch('GLU_J.xpt'), format='xport')
    ghb = pd.read_sas(sd._fetch('GHB_J.xpt'), format='xport')
    diq = pd.read_sas(sd._fetch('DIQ_J.xpt'), format='xport')
    bmx = pd.read_sas(sd._fetch('BMX_J.xpt'), format='xport')
    m = (demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDEXPRG']].merge(glu, on='SEQN')
         .merge(ghb, on='SEQN').merge(diq[['SEQN', 'DIQ010']], on='SEQN', how='left')
         .merge(bmx[['SEQN', 'BMXBMI']], on='SEQN', how='left'))
    a = m[(m.RIDAGEYR >= 18) & (m.RIDEXPRG != 1) & (m.WTSAF2YR > 1) & m.LBXGLU.notna()
          & m.LBXGH.notna() & m.DIQ010.isin([1, 2, 3])]
    out = pd.DataFrame({'SEQN': a.SEQN.astype(int), 'age': a.RIDAGEYR.astype(int),
                        'sex': a.RIAGENDR.astype(int), 'fpg': a.LBXGLU, 'a1c': a.LBXGH.round(1),
                        'bmi': a.BMXBMI, 'diagnosed': (a.DIQ010 == 1).astype(int)})
    return out.reset_index(drop=True)


def screening_population():
    """The adults without a diagnosis of diabetes, with dis (FPG >= 126) and pos (A1C >= 6.5)."""
    g = nhanes_glycemia()
    u = g[g.diagnosed == 0].reset_index(drop=True)
    u['dis'] = (u.fpg >= FPG_CUT).astype(int)
    u['pos'] = (u.a1c >= A1C_CUT - 1e-9).astype(int)
    return u


def cells(test, disease):
    """(TP, FP, FN, TN) for boolean arrays."""
    t = np.asarray(test).astype(bool)
    d = np.asarray(disease).astype(bool)
    return int((t & d).sum()), int((t & ~d).sum()), int((~t & d).sum()), int((~t & ~d).sum())


def measures(tp, fp, fn, tn):
    se = tp / (tp + fn)
    sp = tn / (tn + fp)
    return {'sens': se, 'spec': sp, 'ppv': tp / (tp + fp) if tp + fp else float('nan'),
            'npv': tn / (tn + fn) if tn + fn else float('nan'),
            'prev': (tp + fn) / (tp + fp + fn + tn), 'lrp': se / (1 - sp), 'lrn': (1 - se) / sp,
            'youden': se + sp - 1, 'acc': (tp + tn) / (tp + fp + fn + tn)}


def ppv(prev, se, sp):
    return prev * se / (prev * se + (1 - prev) * (1 - sp))


def npv(prev, se, sp):
    return (1 - prev) * sp / ((1 - prev) * sp + prev * (1 - se))


def katz_lr(x1, n1, x0, n0, conf=0.95):
    """Ratio (x1/n1)/(x0/n0) with the log-scale interval of a risk ratio:
    SE(ln) = sqrt(1/x1 - 1/n1 + 1/x0 - 1/n0)."""
    k = sd.z(1 - (1 - conf) / 2)
    r = (x1 / n1) / (x0 / n0)
    se = np.sqrt(1 / x1 - 1 / n1 + 1 / x0 - 1 / n0)
    return r, se, r * np.exp(-k * se), r * np.exp(k * se)


def roc_points(score, disease):
    """Empirical ROC with ties: thresholds from high to low; positive means score >= c.
    Returns arrays (thresholds, fpr, tpr), starting at (0, 0)."""
    s = np.asarray(score, float)
    d = np.asarray(disease).astype(bool)
    cs = np.unique(s)[::-1]
    n1, n0 = d.sum(), (~d).sum()
    fpr, tpr = [0.0], [0.0]
    for c in cs:
        t = s >= c
        tpr.append((t & d).sum() / n1)
        fpr.append((t & ~d).sum() / n0)
    return np.r_[np.inf, cs], np.array(fpr), np.array(tpr)


def auc_mw(score, disease):
    """AUC as U / (n1 n0) from midranks: U = W - n1(n1+1)/2 for the diseased."""
    s = np.asarray(score, float)
    d = np.asarray(disease).astype(bool)
    r = sd.midranks(s)
    n1, n0 = d.sum(), (~d).sum()
    U = r[d].sum() - n1 * (n1 + 1) / 2
    return U / (n1 * n0), U, int(n1), int(n0)


def hanley_mcneil_se(A, n1, n0):
    """Hanley and McNeil (1982), with Q1 = A/(2 - A), Q2 = 2A^2/(1 + A)."""
    q1, q2 = A / (2 - A), 2 * A * A / (1 + A)
    return np.sqrt((A * (1 - A) + (n1 - 1) * (q1 - A * A) + (n0 - 1) * (q2 - A * A)) / (n1 * n0))


def _placements(score, disease):
    """DeLong's structural components: V10 for each diseased, V01 for each non-diseased."""
    s = np.asarray(score, float)
    d = np.asarray(disease).astype(bool)
    x, y = np.sort(s[~d]), np.sort(s[d])
    # V10_i = P(Y_healthy < x_i) + 1/2 P(=) over the healthy; V01_j over the diseased
    v10 = (np.searchsorted(x, s[d], 'left') + np.searchsorted(x, s[d], 'right')) / (2 * len(x))
    v01 = 1 - (np.searchsorted(y, s[~d], 'left') + np.searchsorted(y, s[~d], 'right')) / (2 * len(y))
    return v10, v01


def delong(scores, disease):
    """AUCs of several scores on the same subjects and their DeLong covariance matrix."""
    V10 = np.array([_placements(s, disease)[0] for s in scores])
    V01 = np.array([_placements(s, disease)[1] for s in scores])
    auc = V10.mean(axis=1)
    S10 = np.atleast_2d(np.cov(V10))
    S01 = np.atleast_2d(np.cov(V01))
    S = S10 / V10.shape[1] + S01 / V01.shape[1]
    return auc, S
