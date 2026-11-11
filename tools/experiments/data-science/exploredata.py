"""Data shared by the Data Exploration experiment scripts (Library, Data Science collection).

adults(): one row per adult (age 18 and over) examined in the National Health and Nutrition
Examination Survey (NHANES) 2017-2018 (DEMO_J RIDSTATR = 2, "interviewed and MEC examined"),
joined by the respondent number SEQN from the CDC's public files. Every file is downloaded once
into the system temporary directory, checked by SHA-256, and read by the Applied Statistics
helper statdata.read_xpt(), which restores the exact zeros that pandas.read_sas(format='xport')
returns as numbers near 5e-79. Columns:
- DEMO_J: seqn, sex (RIAGENDR: 1 male, 2 female), age (RIDAGEYR, top-coded at 80), race
  (RIDRETH3 codes, see descdata.RACE);
- BPX_J: sbp (mean of BPXSY1-3), dbp (mean of BPXDI1-3, a reading of 0 treated as missing),
  each NaN when the adult has no reading;
- BMX_J: height (BMXHT, cm), weight (BMXWT, kg), bmi (BMXBMI, kg/m^2), waist (BMXWAIST, cm);
- GHB_J: hba1c (LBXGH, glycohemoglobin, %);
- TCHOL_J: chol (LBXTC, total cholesterol, mg/dL); HDL_J: hdl (LBDHDD, HDL cholesterol, mg/dL);
- HSCRP_J: crp (LBXHSCRP, high-sensitivity C-reactive protein, mg/L) and crp_below (LBDHRPLC = 1:
  below the detection limit of 0.15 mg/L, value filled as 0.15/sqrt(2));
- PBCD_J: cadmium (LBXBCD, blood cadmium, ug/L) and cd_below (LBDBCDLC = 1: below the detection
  limit of 0.100 ug/L, filled as 0.100/sqrt(2)), lead (LBXBPB, ug/dL);
- SMQ_J: smoking ('never' if SMQ020 = 2, 'former' if SMQ020 = 1 and SMQ040 = 3, 'current' if
  SMQ020 = 1 and SMQ040 in (1, 2); NaN otherwise);
- RXQ_RX_J: n_rx (RXDCOUNT, number of prescription medicines taken in the past month; 0 when
  RXDUSE = 2).
Missing values are NaN; nothing is imputed. The adults are treated as a finite data set, without
the survey's sampling weights, as in the other Data Science and Applied Statistics articles.

rx_drugs(): the drug-level prescription file for the same adults: one row per reported medicine
(SEQN, RXDDRUG generic name), with the codes 55555 (unknown), 77777 (refused) and 99999 (don't know)
kept as strings so that they can be counted.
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
import descdata  # noqa: E402,F401  (registers BMX_J and HUQ_J)
import screendata  # noqa: E402,F401  (registers GLU_J and GHB_J)

BASE = 'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/'
FILES = {
    'HSCRP_J.xpt': '19109fab0661ba23352bdf17dd9828bbd5dd8be34759888a2a64d9e33397bfe6',
    'SMQ_J.xpt': '73c3708e540cbf520a566508aa629c3e4ba53cad77dae9388ca36384646455f4',
    'TCHOL_J.xpt': '0291a6a4f6d82dac8392c8c992b519946824dfeda01647935520cf506ed9f4ab',
    'HDL_J.xpt': '9f4eb41b89f0c9f3d6262f873e671eeb2f2eb40581a8426b2a3c8fd4fc19439e',
    'PBCD_J.xpt': '66859650ceda3969f2b20da86eaca22197cfc93544598bd7a738329515e8c895',
    'RXQ_RX_J.xpt': '6196e6753f9bf23b47456f4fcc2d32de05f89388b512594d02b0735949165545',
}
for _name, _sha in FILES.items():
    sd.NHANES.setdefault(_name, (BASE + _name, _sha))

RACE = descdata.RACE
CD_LOD, CRP_LOD = 0.100, 0.15


def _text(s):
    return s.map(lambda v: v.decode('latin-1') if isinstance(v, bytes) else v)


def adults():
    import pandas as pd
    demo = sd.read_xpt('DEMO_J.xpt')
    demo = demo[(demo.RIDSTATR == 2) & (demo.RIDAGEYR >= 18)]
    m = demo[['SEQN', 'RIAGENDR', 'RIDAGEYR', 'RIDRETH3']]
    parts = {
        'BPX_J.xpt': ['BPXSY1', 'BPXSY2', 'BPXSY3', 'BPXDI1', 'BPXDI2', 'BPXDI3'],
        'BMX_J.xpt': ['BMXHT', 'BMXWT', 'BMXBMI', 'BMXWAIST'],
        'GHB_J.xpt': ['LBXGH'],
        'TCHOL_J.xpt': ['LBXTC'],
        'HDL_J.xpt': ['LBDHDD'],
        'HSCRP_J.xpt': ['LBXHSCRP', 'LBDHRPLC'],
        'PBCD_J.xpt': ['LBXBCD', 'LBDBCDLC', 'LBXBPB'],
        'SMQ_J.xpt': ['SMQ020', 'SMQ040'],
    }
    for name, cols in parts.items():
        f = sd.read_xpt(name)[['SEQN'] + cols]
        assert f.SEQN.is_unique, name
        m = m.merge(f, on='SEQN', how='left', validate='one_to_one')
    rx = sd.read_xpt('RXQ_RX_J.xpt')[['SEQN', 'RXDUSE', 'RXDCOUNT']].drop_duplicates('SEQN')
    m = m.merge(rx, on='SEQN', how='left', validate='one_to_one')

    out = pd.DataFrame({
        'seqn': m.SEQN.astype(int), 'sex': m.RIAGENDR.astype(int), 'age': m.RIDAGEYR.astype(int),
        'race': m.RIDRETH3.astype(int),
        'sbp': m[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True),
        'dbp': m[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True),
        'height': m.BMXHT, 'weight': m.BMXWT, 'bmi': m.BMXBMI, 'waist': m.BMXWAIST,
        'hba1c': m.LBXGH, 'chol': m.LBXTC, 'hdl': m.LBDHDD,
        'crp': m.LBXHSCRP, 'crp_below': m.LBDHRPLC == 1,
        'cadmium': m.LBXBCD, 'cd_below': m.LBDBCDLC == 1, 'lead': m.LBXBPB,
    })
    smk = np.where(m.SMQ020 == 2, 'never',
                   np.where((m.SMQ020 == 1) & (m.SMQ040 == 3), 'former',
                            np.where((m.SMQ020 == 1) & m.SMQ040.isin([1, 2]), 'current', None)))
    out['smoking'] = pd.Series(smk, index=out.index).where(lambda s: s.notna(), np.nan)
    out['n_rx'] = np.where(m.RXDUSE == 2, 0.0, np.where(m.RXDUSE == 1, m.RXDCOUNT, np.nan))
    return out.reset_index(drop=True)


def rx_drugs(seqns):
    """Drug-level rows (seqn, drug) for the given respondents who reported taking any."""
    import pandas as pd
    rx = sd.read_xpt('RXQ_RX_J.xpt')
    rx = rx[rx.SEQN.isin(set(seqns)) & (rx.RXDUSE == 1)]
    drug = _text(rx.RXDDRUG).str.strip()
    return pd.DataFrame({'seqn': rx.SEQN.astype(int).to_numpy(), 'drug': drug.to_numpy()})
