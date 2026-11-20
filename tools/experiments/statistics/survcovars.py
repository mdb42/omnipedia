"""Baseline diabetes and smoking for the NHANES 1999-2000 mortality cohort of the Survival Analysis unit.

Needs pandas (system Python 3.13). Builds on survdata.nhanes_1999_survival() (writer A's loader, not
changed here) and adds two NHANES 1999-2000 questionnaire files, downloaded once into the system
temporary directory and checked by SHA-256:

- DIQ.xpt, DIQ010 "ever been told by a doctor or health professional that you have diabetes or sugar
  diabetes?" (1 yes, 2 no, 3 borderline, 7 refused, 9 don't know; asked at all ages). diabetes = 1 for
  DIQ010 = 1 and 0 for DIQ010 = 2; borderline, refused, don't know and missing are left as NaN.
- SMQ.xpt, SMQ020 "smoked at least 100 cigarettes in your entire life?" (1 yes, 2 no) and SMQ040 "Do you
  now smoke cigarettes" (1 every day, 2 some days, 3 not at all), asked of ages 20 and over. smoke is
  'never' (SMQ020 = 2), 'current' (SMQ040 = 1 or 2), 'former' (SMQ040 = 3), else missing.
(Codes and question texts from the NHANES 1999-2000 codebook pages DIQ.htm and SMQ.htm.)

    import survcovars as sc
    d = sc.nhanes_1999_risk()     # survdata columns + diabetes (0/1/NaN), smoke ('never'/'former'/'current'/None)
    c = sc.nhanes_1999_cohort()   # THE UNIT'S COHORT: ages 20-84 (85 is the top code), diabetes and smoke known:
                                  # 4,114 adults, 1,240 deaths
"""
import os
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import survdata as sv  # noqa: E402

FILES = {
    'DIQ.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/1999/DataFiles/DIQ.xpt',
                '85f1816a9d1809290012c2e58741f266ef811a63e51f75f7856538593c89cf7d'),
    'SMQ.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/1999/DataFiles/SMQ.xpt',
                'fb1505ea08e310a5cb703ccae0e220aede3da812674e9e53f832fe76e31c2ce3'),
}


def _read(name):
    import pandas as pd
    url, sha = FILES[name]
    p = sv._get(url, Path(tempfile.gettempdir()) / f'nhanes-1999-2000-{name}', sha)
    d = pd.read_sas(p, format='xport')
    num = d.select_dtypes('number').columns
    d[num] = d[num].mask(d[num].abs() < 1e-30, 0.0)
    return d


def nhanes_1999_risk():
    import numpy as np
    d = sv.nhanes_1999_survival()
    diq = _read('DIQ.xpt')[['SEQN', 'DIQ010']]
    smq = _read('SMQ.xpt')[['SEQN', 'SMQ020', 'SMQ040']]
    diq['seqn'] = diq.SEQN.astype(int)
    smq['seqn'] = smq.SEQN.astype(int)
    d = d.merge(diq[['seqn', 'DIQ010']], on='seqn', how='left', validate='one_to_one')
    d = d.merge(smq[['seqn', 'SMQ020', 'SMQ040']], on='seqn', how='left', validate='one_to_one')
    d['diabetes'] = np.where(d.DIQ010 == 1, 1.0, np.where(d.DIQ010 == 2, 0.0, np.nan))
    smoke = np.full(len(d), None, dtype=object)
    smoke[(d.SMQ020 == 2).to_numpy()] = 'never'
    smoke[((d.SMQ020 == 1) & d.SMQ040.isin([1, 2])).to_numpy()] = 'current'
    smoke[((d.SMQ020 == 1) & (d.SMQ040 == 3)).to_numpy()] = 'former'
    d['smoke'] = smoke
    return d.drop(columns=['DIQ010', 'SMQ020', 'SMQ040'])


def nhanes_1999_cohort():
    d = nhanes_1999_risk()
    c = d[(d.age >= 20) & (d.age <= 84) & d.diabetes.notna() & d.smoke.notna()].reset_index(drop=True)
    c['diabetes'] = c.diabetes.astype(int)
    assert len(c) == 4114 and int(c.death.sum()) == 1240, (len(c), int(c.death.sum()))
    return c


if __name__ == '__main__':
    d = nhanes_1999_risk()
    print(len(d), 'adults;', int(d.death.sum()), 'deaths')
    print(d.diabetes.value_counts(dropna=False).to_dict())
    print(d.smoke.value_counts(dropna=False).to_dict())
