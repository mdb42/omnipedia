"""Data and Poisson/gamma functions shared by the Rates and Standardization experiment scripts.

Age groups throughout are the 11 used by the National Center for Health Statistics (NCHS) for
age adjustment: under 1, 1-4, 5-14, 15-24, ..., 75-84, 85 and over (AGES).

Downloaded (cached in the system temporary directory)
- us_deaths_by_age(years): deaths and populations of United States residents by age group,
  all causes, from CDC WONDER, Underlying Cause of Death 1999-2020 (database D76), queried
  through the WONDER web service (national data only; the service does not release state data).
  WONDER's reply carries a query date, so the reply itself cannot be pinned; instead the
  parsed table (year, age group, deaths, population) is checked by SHA-256. Deaths with age not
  stated are excluded from the age groups (their counts are kept for the crude rate).
- state_population_2021(state): resident population by single year of age (0-84, 85+) on
  July 1, 2021, Census Bureau Vintage 2021 estimates, sc-est2021-alldata6.csv (summed over sex
  total, Hispanic origin total and the six race groups). NCHS names this file as the source of
  the state populations in Deaths: Final Data for 2021 (Murphy et al., 2024, Table IX).
  Checked by SHA-256.

Transcribed (with table numbers)
- STD2000: the 2000 U.S. standard population, NCHS (Murphy et al., 2024, Table X; the same
  figures as Klein and Schoenborn, 2001, Table 2, Distribution #1, in thousands).
- STD1940: the 1940 U.S. standard million (Anderson and Rosenberg, 1998, Table C).
- WHO_WORLD: the WHO World Standard, percent by 5-year group to 100+ (Ahmad et al., 2001,
  Table 4); SEGI and EUROPEAN: the Segi world and Scandinavian ("European") standards in the
  same paper's Table 1 (0-4 to 85+).
- US2021_DEATHS: deaths of U.S. residents by age group, 2021 (Murphy et al., 2024, Table 2),
  and US2021_PUBLISHED: the published crude, age-specific and age-adjusted rates (Table 2).
- STATES_2021: deaths, crude and age-adjusted rates for selected states, 2021 (Murphy et al.,
  2024, Table 17).
- NVSR_US: published crude and age-adjusted death rates for selected years (Murphy et al., 2024,
  Table 6), used to check the WONDER figures.
- NVSR_TABLE_XI: Poisson 95% confidence limit factors for selected numbers of deaths (Murphy
  et al., 2024, Table XI), used to check poisson_ci().

Functions
- gamma_ppf(p, a): quantile of the standard gamma distribution with shape a, by bisection on
  statdata.gammainc_lower.
- poisson_ci(d): exact (Garwood) limits for a Poisson mean from an observed count d, in the
  gamma form NCHS uses: lower = gamma_ppf(0.025, d), upper = gamma_ppf(0.975, d + 1).
- standards(): weights of the five standards; the 5-year international standards are collapsed to
  10 groups (0-4, 5-14, ..., 85+), for use with data whose first two groups are merged by to10().
- dsr(deaths, pops, weights): directly standardized rate, its Poisson variance, and the normal
  and Fay-Feuer (1997) gamma 95% intervals (variance as in Anderson and Rosenberg, 1998,
  Technical notes, equations 6-8; gamma limits as in Fay and Feuer, whose upper limit has the
  scale (v + k^2)/(x + k) where Anderson and Rosenberg's equations 13 and 16 print v/x).
"""
import hashlib
import math
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

AGES = ['<1', '1-4', '5-14', '15-24', '25-34', '35-44', '45-54', '55-64', '65-74', '75-84', '85+']
AGE_SPANS = [(0, 0), (1, 4), (5, 14), (15, 24), (25, 34), (35, 44), (45, 54), (55, 64),
             (65, 74), (75, 84), (85, 85)]

# 2000 U.S. standard population (Murphy et al., 2024, Table X)
STD2000 = np.array([3_794_901, 15_191_619, 39_976_619, 38_076_743, 37_233_437, 44_659_185,
                    37_030_152, 23_961_506, 18_135_514, 12_314_793, 4_259_173], float)
STD2000_TOTAL = 274_633_642
# 1940 U.S. standard million (Anderson and Rosenberg, 1998, Table C)
STD1940 = np.array([15_343, 64_718, 170_355, 181_677, 162_066, 139_237, 117_811, 80_294,
                    48_426, 17_303, 2_770], float)
# WHO World Standard, percent, 0-4, 5-9, ..., 95-99, 100+ (Ahmad et al., 2001, Table 4)
WHO_WORLD_5YR = np.array([8.86, 8.69, 8.60, 8.47, 8.22, 7.93, 7.61, 7.15, 6.59, 6.04, 5.37,
                          4.55, 3.72, 2.96, 2.21, 1.52, 0.91, 0.44, 0.15, 0.04, 0.005])
# Segi world and Scandinavian ("European") standards, percent, 0-4, ..., 80-84, 85+
# (Ahmad et al., 2001, Table 1)
SEGI_5YR = np.array([12, 10, 9, 9, 8, 8, 6, 6, 6, 6, 5, 4, 4, 3, 2, 1, 0.5, 0.5], float)
EUROPEAN_5YR = np.array([8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 6, 5, 4, 3, 2, 1, 1], float)

# Deaths of U.S. residents by age group, 2021, all causes (Murphy et al., 2024, Table 2);
# 93 deaths with age not stated are in the total of 3,464,231.
US2021_DEATHS = np.array([19_920, 3_816, 5_975, 38_307, 82_274, 124_939, 216_037, 478_171,
                          724_266, 829_653, 940_780], float)
US2021_TOTAL_DEATHS = 3_464_231
US2021_POP = 331_893_745   # Murphy et al., 2024, Table IX
US2021_PUBLISHED = {'crude': 1043.8, 'adjusted': 879.7,
                    'specific': [558.8, 25.0, 14.3, 88.9, 180.8, 287.9, 531.0, 1117.1, 2151.3,
                                 5119.4, 15743.3]}

# Murphy et al., 2024, Table 17 (all causes): deaths, crude rate, age-adjusted rate, 2021.
STATES_2021 = {
    'Maine': dict(deaths=17_269, crude=1258.4, adjusted=889.4),
    'Alaska': dict(deaths=6_208, crude=847.3, adjusted=931.0),
    'Florida': dict(deaths=261_369, crude=1200.0, adjusted=832.9),
    'Utah': dict(deaths=22_569, crude=676.1, adjusted=815.8),
}

# Published crude and age-adjusted rates (Murphy et al., 2024, Table 6, all causes)
NVSR_US = {2007: (804.6, 775.3), 2010: (799.5, 747.0), 2013: (821.5, 731.9),
           2019: (869.7, 715.2)}

# Murphy et al., 2024, Table XI: lower and upper 95% confidence limit factors
NVSR_TABLE_XI = {1: (0.025318, 5.571643), 7: (0.402052, 2.060382), 20: (0.610826, 1.544419),
                 50: (0.742219, 1.318375)}

CENSUS_2021 = ('https://www2.census.gov/programs-surveys/popest/datasets/2020-2021/state/asrh/'
               'sc-est2021-alldata6.csv',
               '10ce680f3343cab8b39c6f0827ff4eb520f9b363ce2216ad597ec0de67e0d008')

WONDER_URL = 'https://wonder.cdc.gov/controller/datarequest/D76'
# SHA-256 of the canonical text of the parsed WONDER table for 1999-2020 (see _canonical)
WONDER_TABLE_SHA = "6138c31023d51dd40ef89500719c8fcfff0729db53c0a0c086e501f0f43e570f"


def _tmp(name):
    return Path(tempfile.gettempdir()) / name


def _fetch_census():
    url, sha = CENSUS_2021
    path = _tmp('census-sc-est2021-alldata6.csv')
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        raise RuntimeError(f'sc-est2021-alldata6.csv: SHA-256 {got} does not match {sha}')
    return path


def state_population_2021(state):
    """Population by single year of age 0..85 (85 = 85 and over), July 1, 2021."""
    import pandas as pd
    p = pd.read_csv(_fetch_census(), dtype={'STATE': str})
    p = p[(p.NAME == state) & (p.SEX == 0) & (p.ORIGIN == 0)]
    by_age = p.groupby('AGE').POPESTIMATE2021.sum()
    return by_age.reindex(range(86)).to_numpy(float)


def us_population_2021():
    """U.S. population by single year of age, the sum of the 50 states and D.C."""
    import pandas as pd
    p = pd.read_csv(_fetch_census(), dtype={'STATE': str})
    p = p[(p.SEX == 0) & (p.ORIGIN == 0) & (p.SUMLEV == 40)]
    return p.groupby('AGE').POPESTIMATE2021.sum().reindex(range(86)).to_numpy(float)


def group_ages(single):
    """Collapse single years 0..85 into the 11 AGES groups."""
    return np.array([single[a:b + 1].sum() for a, b in AGE_SPANS])


def _wonder_xml(years):
    ys = [str(y) for y in years]
    p = [('accept_datause_restrictions', ['true']), ('B_1', ['D76.V1-level1']), ('B_2', ['D76.V5']),
         ('B_3', ['*None*']), ('B_4', ['*None*']), ('B_5', ['*None*']),
         ('F_D76.V1', ys), ('F_D76.V10', ['*All*']), ('F_D76.V2', ['*All*']),
         ('F_D76.V27', ['*All*']), ('F_D76.V9', ['*All*']),
         ('I_D76.V1', [' '.join(ys)]), ('I_D76.V10', ['*All* (The United States)']),
         ('I_D76.V2', ['*All* (All Causes of Death)']), ('I_D76.V27', ['*All* (The United States)']),
         ('I_D76.V9', ['*All* (The United States)']),
         ('M_1', ['D76.M1']), ('M_2', ['D76.M2']), ('M_3', ['D76.M3']),
         ('O_V10_fmode', ['freg']), ('O_V1_fmode', ['freg']), ('O_V27_fmode', ['freg']),
         ('O_V2_fmode', ['freg']), ('O_V9_fmode', ['freg']), ('O_aar', ['aar_none']),
         ('O_aar_pop', ['0000']), ('O_age', ['D76.V5']), ('O_javascript', ['on']),
         ('O_location', ['D76.V9']), ('O_precision', ['1']), ('O_rate_per', ['100000']),
         ('O_show_totals', ['false']), ('O_timeout', ['300']), ('O_title', ['']),
         ('O_ucd', ['D76.V2']), ('O_urban', ['D76.V19']),
         ('V_D76.V1', ['']), ('V_D76.V10', ['']), ('V_D76.V11', ['*All*']), ('V_D76.V12', ['*All*']),
         ('V_D76.V17', ['*All*']), ('V_D76.V19', ['*All*']), ('V_D76.V2', ['']),
         ('V_D76.V20', ['*All*']), ('V_D76.V21', ['*All*']), ('V_D76.V22', ['*All*']),
         ('V_D76.V23', ['*All*']), ('V_D76.V24', ['*All*']), ('V_D76.V25', ['*All*']),
         ('V_D76.V27', ['']), ('V_D76.V4', ['*All*']), ('V_D76.V5', ['*All*']),
         ('V_D76.V51', ['*All*']), ('V_D76.V52', ['*All*']), ('V_D76.V6', ['00']),
         ('V_D76.V7', ['*All*']), ('V_D76.V8', ['*All*']), ('V_D76.V9', ['']),
         ('action-Send', ['Send']), ('finder-stage-D76.V1', ['codeset']),
         ('finder-stage-D76.V10', ['codeset']), ('finder-stage-D76.V2', ['codeset']),
         ('finder-stage-D76.V27', ['codeset']), ('finder-stage-D76.V9', ['codeset']),
         ('stage', ['request'])]
    body = ''.join('<parameter><name>%s</name>%s</parameter>' % (k, ''.join(
        '<value>%s</value>' % v for v in vals)) for k, vals in p)
    return '<request-parameters>' + body + '</request-parameters>'


def _parse_wonder(text):
    i, j = text.find('<data-table'), text.find('</data-table>')
    if i < 0:
        raise RuntimeError('CDC WONDER returned no table:\n' + text[:2000])
    out = {}
    year = None
    for row in re.findall(r'<r>(.*?)</r>', text[i:j], re.S):
        cells = re.findall(r'<c ([^>]*)/>', row)
        labels = [re.search(r'l="([^"]*)"', c).group(1) for c in cells if 'l="' in c]
        values = [re.search(r'v="([^"]*)"', c).group(1) for c in cells if 'v="' in c]
        if len(labels) == 2:
            year, age = int(labels[0]), labels[1]
        else:
            age = labels[0]
        deaths = int(values[0].replace(',', ''))
        pop = None if values[1] == 'Not Applicable' else int(values[1].replace(',', ''))
        out.setdefault(year, []).append((age, deaths, pop))
    return out


def _canonical(table):
    return '\n'.join(f'{y},{a},{d},{p}' for y in sorted(table) for a, d, p in table[y])


def us_deaths_by_age(years=range(1999, 2021)):
    """{year: (deaths[11], pops[11], deaths_age_not_stated)} for U.S. residents, all causes."""
    path = _tmp('wonder-d76-us-age-1999-2020.xml')
    if not path.exists():
        xml = _wonder_xml(range(1999, 2021))
        data = urllib.parse.urlencode({'request_xml': xml,
                                       'accept_datause_restrictions': 'true'}).encode()
        with urllib.request.urlopen(urllib.request.Request(WONDER_URL, data=data), timeout=600) as r:
            path.write_bytes(r.read())
    table = _parse_wonder(path.read_text(encoding='utf-8'))
    got = hashlib.sha256(_canonical(table).encode()).hexdigest()
    if WONDER_TABLE_SHA is not None and got != WONDER_TABLE_SHA:
        raise RuntimeError(f'WONDER table SHA-256 {got} does not match {WONDER_TABLE_SHA}')
    out = {}
    for y in years:
        rows = table[y]
        ns = sum(d for a, d, p in rows if a == 'Not Stated')
        rows = [r for r in rows if r[0] != 'Not Stated']
        assert len(rows) == 11, rows
        out[y] = (np.array([d for _, d, _ in rows], float), np.array([p for _, _, p in rows], float), ns)
    return out


# ---- standards ----------------------------------------------------------------------------

def to10(a):
    """Merge the first two of the 11 groups (<1 and 1-4) into 0-4, for the 5-year standards."""
    a = np.asarray(a, float)
    return np.concatenate([[a[0] + a[1]], a[2:]])


def _five_to_10(pct5):
    """Collapse a standard in 5-year groups (0-4, 5-9, ..., with 85+ last after any merging)
    to 0-4, 5-14, 15-24, ..., 75-84, 85+."""
    p = np.asarray(pct5, float)
    g = [p[0]] + [p[k] + p[k + 1] for k in range(1, 17, 2)] + [p[17:].sum()]
    return np.array(g)


def standards():
    """{name: (weights summing to 1, number of groups)}: the U.S. standards on the 11 NCHS
    groups; the WHO, Segi and European standards on 10 groups (0-4 merged), to be used with
    data passed through to10()."""
    out = {'US 2000': (STD2000 / STD2000.sum(), 11), 'US 1940': (STD1940 / STD1940.sum(), 11)}
    for name, p in [('WHO World', WHO_WORLD_5YR), ('Segi world', SEGI_5YR),
                    ('European', EUROPEAN_5YR)]:
        g = _five_to_10(p)
        out[name] = (g / g.sum(), 10)
    return out


# ---- Poisson and gamma ---------------------------------------------------------------------

def gamma_cdf(x, a):
    return sd.gammainc_lower(a, x)


def gamma_ppf(p, a):
    """x with P(G <= x) = p for G ~ Gamma(shape a, scale 1)."""
    hi = max(1.0, a + 10 * math.sqrt(a) + 10)
    while gamma_cdf(hi, a) < p:
        hi *= 2
    return sd._bisect(lambda x: gamma_cdf(x, a) - p, 0.0, hi, tol=1e-12 * max(1.0, hi))


def poisson_ci(d, level=0.95):
    a = (1 - level) / 2
    lo = 0.0 if d == 0 else gamma_ppf(a, d)
    return lo, gamma_ppf(1 - a, d + 1)


def dsr(deaths, pops, weights, level=0.95):
    """Directly standardized rate (per person) with weights summing to 1.
    Returns dict: rate, var, se, normal (lo, hi), gamma (lo, hi) (Fay and Feuer, 1997)."""
    d = np.asarray(deaths, float)
    n = np.asarray(pops, float)
    w = np.asarray(weights, float)
    w = w / w.sum()
    x = float(np.sum(w * d / n))
    v = float(np.sum(w ** 2 * d / n ** 2))
    z = sd.z(1 - (1 - level) / 2)
    a = (1 - level) / 2
    k = float(np.max(w / n))
    lo = 0.0 if x == 0 else v / x * gamma_ppf(a, x * x / v)
    hi = (v + k * k) / (x + k) * gamma_ppf(1 - a, (x + k) ** 2 / (v + k * k))
    return {'rate': x, 'var': v, 'se': math.sqrt(v), 'normal': (x - z * math.sqrt(v), x + z * math.sqrt(v)),
            'gamma': (lo, hi), 'k': k}
