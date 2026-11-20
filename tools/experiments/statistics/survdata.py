"""Data shared by the Survival Analysis unit of the statistics collection.

Needs pandas (system Python 3.13). Files are downloaded once into the system temporary directory and
checked by SHA-256; a changed file stops the script.

NCHS public-use Linked Mortality Files (LMF), 2019 release
    National Center for Health Statistics, Division of Analysis and Epidemiology. Continuous NHANES
    Public-use Linked Mortality Files, 2019. https://www.cdc.gov/nchs/data-linkage/mortality-public.htm (DOI as
    registered: 10.15620/cdc::117142; the form cdc:117142 printed in NCHS citation advice does not resolve). Files at
    https://ftp.cdc.gov/pub/Health_Statistics/NCHS/datalinkage/linked_mortality/, layout from NCHS's
    R_ReadInProgramAllSurveys.R (May 2022): SEQN columns 1-6, ELIGSTAT 15, MORTSTAT 16, UCOD_LEADING
    17-19, DIABETES 20, HYPERTEN 21, PERMTH_INT 43-45, PERMTH_EXM 46-48.
    What NCHS's file description ("Public-use Linked Mortality Files", updated May 2022) says, read in full:
    - follow-up runs "from the date of survey participation through December 31, 2019";
    - adults only: ELIGSTAT 1 eligible, 2 under 18 (not released), 3 not linkage eligible (insufficient
      identifying data); MORTSTAT 0 assumed alive, 1 assumed deceased (linked to the National Death Index);
    - PERMTH_EXM: person months from the mobile examination center (MEC) date to death or to the end of
      follow-up; PERMTH_INT the same from the interview;
    - the public-use files "were subjected to data perturbation techniques": "Synthetic data were
      substituted for follow-up time or underlying cause of death for select records. Information
      regarding vital status was not perturbed." So an individual follow-up time may be synthetic;
      the event indicator never is;
    - for 2015-2018 NHANES the cause of death is given only as heart disease, cancer or other
      (small samples); 1999-2014 have nine leading causes plus "all other".

Functions
- lmf(cycle): the LMF of one NHANES cycle ('2017-2018', '1999-2000') as a DataFrame with columns seqn,
  eligstat, mortstat, ucod, diabetes, hyperten, permth_int, permth_exm (NaN where blank).
- nhanes_2017_survival(): the 5,247 NHANES 2017-2018 adults with a systolic reading (the course
  pages' adults, statdata.nhanes_adults(), same order) joined to the LMF by SEQN; keeps the 5,219
  linkage-eligible. Columns seqn, sex (1 male, 2 female), age (at screening; top-coded 80 by NHANES),
  sbp, months (PERMTH_EXM), death (MORTSTAT), ucod. 116 deaths; follow-up at most 37 months.
- nhanes_1999_survival(): the NHANES 1999-2000 adults (18 and over, DEMO.xpt RIDAGEYR) with at least
  one systolic reading in BPX.xpt (BPXSY1-BPXSY4, mean of those present), joined to the LMF, eligible
  only. Same columns. About 20 years of follow-up (to 249 months), so many more deaths.
Trade-off: 2017-2018 matches the course pages' adults but has few deaths (116 of 5,219, at most about
three years); 1999-2000 has long follow-up and many deaths, and its event times cover the whole
survival curve, at the price of a different sample. Both have monthly (grouped) times, so ties are many.
"""
import hashlib
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import statdata as sd  # noqa: E402

FTP = 'https://ftp.cdc.gov/pub/Health_Statistics/NCHS/datalinkage/linked_mortality/'
LMF = {
    '2017-2018': ('NHANES_2017_2018_MORT_2019_PUBLIC.dat',
                  '42989d4fe35754d696b770f26553b0a309c110a9e26ab0ee504be3eae5987523'),
    '1999-2000': ('NHANES_1999_2000_MORT_2019_PUBLIC.dat',
                  '562bd367107add0b2b40fed36a062d8b194fca31e11aab897a0efad4bebc8b26'),
}
NHANES_1999 = {
    'DEMO.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/1999/DataFiles/DEMO.xpt',
                 'a17bd1ebfd6007b8dc93f16259cb090678eb6c467a39363b7e932bba15febf89'),
    'BPX.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/1999/DataFiles/BPX.xpt',
                'ab99dc870f4d5fbec80642ad4b72bde73cb50d0ae630f01c9e74de5a309759f4'),
}
UCOD = {1: 'heart disease', 2: 'cancer', 3: 'chronic lower respiratory disease', 4: 'accidents',
        5: 'cerebrovascular disease', 6: "Alzheimer's disease", 7: 'diabetes', 8: 'influenza and pneumonia',
        9: 'kidney disease', 10: 'all other causes'}
_UA = {'User-Agent': 'Mozilla/5.0 (statistics teaching script)'}


def _get(url, path, sha):
    path = Path(path)
    if not path.exists():
        req = urllib.request.Request(url, headers=_UA)
        with urllib.request.urlopen(req, timeout=300) as r:
            path.write_bytes(r.read())
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        raise RuntimeError(f'{path.name}: SHA-256 {got} does not match {sha}; the NCHS file changed')
    return path


def lmf(cycle):
    import pandas as pd
    name, sha = LMF[cycle]
    path = _get(FTP + name, Path(tempfile.gettempdir()) / name, sha)
    cols = dict(seqn=(1, 6), eligstat=(15, 15), mortstat=(16, 16), ucod=(17, 19), diabetes=(20, 20),
                hyperten=(21, 21), permth_int=(43, 45), permth_exm=(46, 48))
    rows = []
    for line in path.read_text().splitlines():
        rec = {}
        for k, (a, b) in cols.items():
            s = line[a - 1:b].strip()
            rec[k] = float('nan') if s in ('', '.') else int(s)
        rows.append(rec)
    return pd.DataFrame(rows)


def _join(adults, cycle):
    m = lmf(cycle)
    j = adults.merge(m, left_on='seqn', right_on='seqn', how='left', validate='one_to_one')
    j = j[j.eligstat == 1].copy()
    j['months'] = j.permth_exm.astype(int)
    j['death'] = j.mortstat.astype(int)
    return j[['seqn', 'sex', 'age', 'sbp', 'months', 'death', 'ucod']].reset_index(drop=True)


def nhanes_2017_survival():
    demo = sd.read_xpt('DEMO_J.xpt')
    bpx = sd.read_xpt('BPX_J.xpt')
    m = bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR']], on='SEQN')
    a = m[m.RIDAGEYR >= 18].copy()
    a['sbp'] = a[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True)
    a = a[a.sbp.notna()]
    a = a.rename(columns={'SEQN': 'seqn', 'RIDAGEYR': 'age', 'RIAGENDR': 'sex'})
    a['seqn'] = a.seqn.astype(int)
    assert len(a) == 5247
    j = _join(a[['seqn', 'sex', 'age', 'sbp']], '2017-2018')
    assert len(j) == 5219 and int(j.death.sum()) == 116, (len(j), j.death.sum())
    return j


def nhanes_1999_survival():
    import pandas as pd

    def read(name):
        url, sha = NHANES_1999[name]
        p = _get(url, Path(tempfile.gettempdir()) / f'nhanes-1999-2000-{name}', sha)
        d = pd.read_sas(p, format='xport')
        num = d.select_dtypes('number').columns
        d[num] = d[num].mask(d[num].abs() < 1e-30, 0.0)
        return d
    demo, bpx = read('DEMO.xpt'), read('BPX.xpt')
    m = bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR']], on='SEQN')
    a = m[m.RIDAGEYR >= 18].copy()
    a['sbp'] = a[['BPXSY1', 'BPXSY2', 'BPXSY3', 'BPXSY4']].mean(axis=1, skipna=True)
    a = a[a.sbp.notna()]
    a = a.rename(columns={'SEQN': 'seqn', 'RIDAGEYR': 'age', 'RIAGENDR': 'sex'})
    a['seqn'] = a.seqn.astype(int)
    return _join(a[['seqn', 'sex', 'age', 'sbp']], '1999-2000')


# ---- U.S. deaths by single year of age, 2019, and the NCHS life table for 2019 ----------------------

WONDER_SINGLE_2019_SHA = 'b3c30527c21cfb3606ef2d20490e304d6f1063d8955b9295d08d146ec9dd12d2'
NCHS_TABLE1_2019 = ('https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Publications/NVSR/70-19/Table01.xlsx',
                    'caab57162fd4bf7d498f966f0dbb816cca81de9472257da59282dbb881678ba9')


def us_deaths_single_2019():
    """Deaths of U.S. residents in 2019 by single year of age, all causes, from CDC WONDER (database D76,
    the query of ratedata.us_deaths_by_age with single-year ages D76.V52 in place of ten-year groups).
    Returns dict: deaths (array, ages 0..99 and 100+ as index 100), pops (ages 0..84; WONDER gives no
    single-year population from 85 on), not_stated (deaths with age not stated). The parsed rows
    (label, deaths, population) are checked by SHA-256, as ratedata does."""
    import re
    import numpy as np
    sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
    import ratedata as rd
    path = Path(tempfile.gettempdir()) / 'wonder-d76-us-single-age-2019.xml'
    if not path.exists():
        import urllib.parse
        xml = rd._wonder_xml([2019])
        xml = xml.replace('<name>B_2</name><value>D76.V5</value>', '<name>B_2</name><value>D76.V52</value>')
        xml = xml.replace('<name>O_age</name><value>D76.V5</value>', '<name>O_age</name><value>D76.V52</value>')
        data = urllib.parse.urlencode({'request_xml': xml, 'accept_datause_restrictions': 'true'}).encode()
        with urllib.request.urlopen(urllib.request.Request(rd.WONDER_URL, data=data), timeout=600) as r:
            path.write_bytes(r.read())
    t = path.read_text(encoding='utf-8')
    i, j = t.find('<data-table'), t.find('</data-table>')
    if i < 0:
        raise RuntimeError('CDC WONDER returned no table:\n' + t[:2000])
    rows = []
    for r in re.findall(r'<r>(.*?)</r>', t[i:j], re.S):
        labs = re.findall(r'l="([^"]*)"', r)
        vals = re.findall(r'v="([^"]*)"', r)
        rows.append((labs[-1], vals[0], vals[1]))
    got = hashlib.sha256('\n'.join(','.join(x) for x in rows).encode()).hexdigest()
    if got != WONDER_SINGLE_2019_SHA:
        raise RuntimeError(f'WONDER single-year table SHA-256 {got} does not match {WONDER_SINGLE_2019_SHA}')
    deaths = np.zeros(101)
    pops = np.zeros(85)
    ns = 0
    for lab, d, p in rows:
        d = int(d.replace(',', ''))
        if lab == 'Not Stated':
            ns = d
            continue
        age = 0 if lab.startswith(('<', '&lt;')) else int(lab.split()[0].rstrip('+'))
        deaths[age] = d
        if age < 85:
            pops[age] = int(p.replace(',', ''))
    return {'deaths': deaths, 'pops': pops, 'not_stated': ns}


def nchs_life_table_2019():
    """Table 1 of Arias and Xu (2022), United States Life Tables, 2019 (NVSR 70(19)), total population,
    from NCHS's spreadsheet (full precision). Returns dict of arrays indexed by age 0..100 (100 = 100 and
    over): q, l, d, L, T, e. Read with the standard library (the xlsx is a zip of XML)."""
    import re
    import zipfile
    import numpy as np
    url, sha = NCHS_TABLE1_2019
    p = _get(url, Path(tempfile.gettempdir()) / 'nchs-nvsr70-19-Table01.xlsx', sha)
    z = zipfile.ZipFile(p)
    sheet = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
    cols = {c: [] for c in 'BCDEFG'}
    for rnum in range(4, 105):          # rows 4..104: ages 0-1 .. 99-100, then 100 and over
        for c in 'BCDEFG':
            m = re.search(rf'<c r="{c}{rnum}"[^>]*><v>([^<]*)</v></c>', sheet)
            cols[c].append(float(m.group(1)))
    names = dict(B='q', C='l', D='d', E='L', F='T', G='e')
    return {names[c]: np.array(v) for c, v in cols.items()}


if __name__ == '__main__':
    for f in (nhanes_2017_survival, nhanes_1999_survival):
        d = f()
        print(f.__name__, len(d), 'deaths', int(d.death.sum()), 'max months', d.months.max(),
              'median months', d.months.median(), 'zero-month deaths', int(((d.months == 0) & (d.death == 1)).sum()))
        print('  causes', d[d.death == 1].ucod.value_counts().sort_index().to_dict())
