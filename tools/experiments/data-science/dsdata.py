"""Datasets shared by the Data Science experiment scripts.

- diabetes(): the diabetes study of Efron, Hastie, Johnstone and Tibshirani (2004), 442 patients,
  ten baseline variables and a measure of disease progression one year later. Shipped with
  scikit-learn (sklearn.datasets.load_diabetes); loaded here in its original units.
- ANSCOMBE: the four data sets of Anscombe (1973), "Graphs in statistical analysis",
  The American Statistician 27(1), 17-21, Table 1.
- CHALLENGER: the 23 space shuttle flights before the Challenger accident, from the UCI Machine
  Learning Repository, "Challenger USA Space Shuttle O-Ring" (donated by David Draper, 1993),
  file o-ring-erosion-or-blowby.data. Columns: O-rings at risk (6), O-rings with thermal distress
  (erosion or blowby), launch temperature (deg F), leak-check pressure (psi), flight order.
- MIXTURE: a simulated two-class problem in two inputs for the Supervised Learning articles. Each
  class is an equal mixture of three round normal distributions (standard deviation 0.6) with the
  centres below, and the classes are equally likely, so the Bayes classifier and its error rate
  can be computed exactly.
- faithful(): the Old Faithful geyser data as distributed with R (datasets::faithful; Haerdle,
  1991; see also Azzalini and Bowman, 1990): 272 eruptions, eruption time and waiting time to
  the next eruption, both in minutes. Downloaded once from the Rdatasets archive
  (vincentarelbundock.github.io/Rdatasets) into the system temporary directory and checked by
  SHA-256.
- holzinger(): nine mental ability tests taken by 301 seventh- and eighth-grade children at two
  Chicago-area schools (Holzinger and Swineford, 1939), from the Rdatasets copy of sem::HS.data
  (originally from the MBESS package). The nine are the subset popularised by Joreskog (1969)
  and shipped as lavaan::HolzingerSwineford1939 (x1-x9; correlations agree to within 0.003):
  HS.data columns visual, cubes, flags (lavaan's "lozenges"), paragrap, sentence, wordm,
  addition, counting, straight.
- Data Wrangling files (public, downloaded once into the system temporary directory and checked
  by SHA-256):
  nhanes(name): an NHANES file as a DataFrame, read by the Applied Statistics helper
  statdata.read_xpt(), which restores the exact zeros that pandas.read_sas(format='xport')
  returns as tiny positive numbers. 2017-2018 files DEMO_J, BPX_J, BMX_J, HUQ_J (registered in
  statdata and descdata) and WHQ_J (weight history: self-reported height and weight); the
  2015-2016 demographics DEMO_I.
  nhanes_raw(name): the same file read by pandas.read_sas alone, to show the zero problem.
  census_2019(): Census Bureau Vintage 2019 national and state population totals,
  nst-est2019-alldata.csv (estimates for July 1, 2010-2019).
  census_2021_path(): the Vintage 2021 state file by age, sex, race and Hispanic origin,
  sc-est2021-alldata6.csv, as pinned in the Applied Statistics helper ratedata.py.
  weekly_deaths_raw(): the NCHS file "Weekly Counts of Deaths by State and Select Causes,
  2014-2019" (data.cdc.gov 3yf8-kanr) as published, all 30 columns, read with thousands=','
  (the portal's v3 export writes "3,381"; see distdata.py); the parsed table is checked
  through distdata.weekly_deaths(), which pins it by SHA-256.
"""
import csv
import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / 'data'


def diabetes():
    """Return (X, y, names) in original units: age, sex (coded 1/2), bmi, bp, s1..s6."""
    from sklearn.datasets import load_diabetes
    d = load_diabetes(scaled=False)
    return d.data, d.target, list(d.feature_names)


ANSCOMBE = {
    'x123': [10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5],
    'y1': [8.04, 6.95, 7.58, 8.81, 8.33, 9.96, 7.24, 4.26, 10.84, 4.82, 5.68],
    'y2': [9.14, 8.14, 8.74, 8.77, 9.26, 8.10, 6.13, 3.10, 9.13, 7.26, 4.74],
    'y3': [7.46, 6.77, 12.74, 7.11, 7.81, 8.84, 6.08, 5.39, 8.15, 6.42, 5.73],
    'x4': [8, 8, 8, 8, 8, 8, 8, 19, 8, 8, 8],
    'y4': [6.58, 5.76, 7.71, 8.84, 8.47, 7.04, 5.25, 12.50, 5.56, 7.91, 6.89],
}


def anscombe_sets():
    a = ANSCOMBE
    x = np.array(a['x123'], float)
    return [(x, np.array(a['y1'])), (x, np.array(a['y2'])), (x, np.array(a['y3'])),
            (np.array(a['x4'], float), np.array(a['y4']))]


# at risk, distress, temperature F, pressure psi, flight
CHALLENGER = [
    (6, 0, 66, 50, 1), (6, 1, 70, 50, 2), (6, 0, 69, 50, 3), (6, 0, 68, 50, 4),
    (6, 0, 67, 50, 5), (6, 0, 72, 50, 6), (6, 0, 73, 100, 7), (6, 0, 70, 100, 8),
    (6, 1, 57, 200, 9), (6, 1, 63, 200, 10), (6, 1, 70, 200, 11), (6, 0, 78, 200, 12),
    (6, 0, 67, 200, 13), (6, 2, 53, 200, 14), (6, 0, 67, 200, 15), (6, 0, 75, 200, 16),
    (6, 0, 70, 200, 17), (6, 0, 81, 200, 18), (6, 0, 76, 200, 19), (6, 0, 79, 200, 20),
    (6, 2, 75, 200, 21), (6, 0, 76, 200, 22), (6, 1, 58, 200, 23),
]


def challenger():
    """Return (temperature, pressure, any_distress 0/1, distress count, flight)."""
    a = np.array(CHALLENGER, float)
    return a[:, 2], a[:, 3], (a[:, 1] > 0).astype(float), a[:, 1], a[:, 4]


MIXTURE = {
    'centres': [[(-1.0, 1.0), (0.0, 2.5), (1.5, 0.0)],      # class 0
                [(1.0, -1.0), (2.2, 1.2), (0.2, 0.6)]],     # class 1
    'sd': 0.6,
}


def mixture_sample(n_per_class, rng):
    """Draw n_per_class cases of each class. Returns (X, y), shuffled."""
    X, y = [], []
    for k, centres in enumerate(MIXTURE['centres']):
        comp = rng.integers(0, len(centres), n_per_class)
        X.append(np.array(centres)[comp] + MIXTURE['sd'] * rng.standard_normal((n_per_class, 2)))
        y.append(np.full(n_per_class, k))
    X, y = np.vstack(X), np.concatenate(y)
    order = rng.permutation(len(y))
    return X[order], y[order]


def mixture_density(X, k):
    """Density of class k at the rows of X."""
    X = np.atleast_2d(X)
    s2 = MIXTURE['sd'] ** 2
    d = [np.exp(-((X - np.array(c)) ** 2).sum(1) / (2 * s2)) / (2 * np.pi * s2) for c in MIXTURE['centres'][k]]
    return np.mean(d, axis=0)


def mixture_posterior(X):
    """Pr(Y = 1 | X = x) for the simulated mixture (equal priors)."""
    f0, f1 = mixture_density(X, 0), mixture_density(X, 1)
    return f1 / (f0 + f1)


def jsonable(obj):
    """Convert numpy arrays and scalars inside dicts and lists to plain Python for json."""
    if isinstance(obj, dict):
        return {k: jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return jsonable(obj.tolist())
    if isinstance(obj, np.generic):
        return obj.item()
    return obj


def save(slug, obj):
    DATA.mkdir(exist_ok=True)
    path = DATA / f'{slug}.json'
    path.write_text(json.dumps(obj, indent=1, default=float), encoding='utf-8')
    print('wrote', path)


def ols(X, y):
    """Least squares with an intercept column prepended. Returns (b, fitted, residuals)."""
    A = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.solve(A.T @ A, A.T @ y)
    f = A @ b
    return b, f, y - f


RDATASETS = {
    'faithful': ('https://vincentarelbundock.github.io/Rdatasets/csv/datasets/faithful.csv',
                 '5043db1e2c51c8e8fd67e0868c768ae589770cc76ad0ac0c5b7afd1fca31fc57'),
    'HS.data': ('https://vincentarelbundock.github.io/Rdatasets/csv/sem/HS.data.csv',
                '8bfa14d52131ccddde6b13d9a40adbebd6f2702de0cca9ee43ecb3d6a7335a64'),
    'Harman74.cor': ('https://vincentarelbundock.github.io/Rdatasets/csv/datasets/Harman74.cor.csv',
                     'd60daf81e5581d4feb86ad171ca746c34bec2627e68e1c0cf250b134bb39f94e'),
}


def _rdataset(name):
    url, sha = RDATASETS[name]
    path = Path(tempfile.gettempdir()) / f'rdatasets-{name}.csv'
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        raise RuntimeError(f'{name}: SHA-256 {got} does not match {sha}; the file changed')
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def faithful():
    """Return an array of shape (272, 2): eruption time, waiting time (minutes)."""
    return np.array([[float(r['eruptions']), float(r['waiting'])] for r in _rdataset('faithful')])


HOLZINGER = [('visual', 'visual perception'), ('cubes', 'cubes'), ('flags', 'lozenges'),
             ('paragrap', 'paragraph comprehension'), ('sentence', 'sentence completion'),
             ('wordm', 'word meaning'), ('addition', 'speeded addition'),
             ('counting', 'speeded counting of dots'),
             ('straight', 'straight and curved capitals')]


def holzinger():
    """Return (X, names, school): 301 x 9 raw scores, the lavaan-style test names, school names."""
    rows = _rdataset('HS.data')
    X = np.array([[float(r[c]) for c, _ in HOLZINGER] for r in rows])
    return X, [n for _, n in HOLZINGER], [r['school'] for r in rows]


def harman74():
    """Return (names, R): Harman's 24-test correlation matrix for the 145 Grant-White children
    (R datasets::Harman74.cor), as published, for comparison with holzinger()."""
    rows = _rdataset('Harman74.cor')
    names = [r['rownames'] for r in rows]
    R = np.array([[float(r['cov.' + c]) for c in names] for r in rows])
    return names, R


# ---- Data Wrangling: NHANES, Census and NCHS files -------------------------------------------

_AS = Path(__file__).resolve().parent.parent / 'applied-statistics'

WRANGLE_FILES = {
    'WHQ_J.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/WHQ_J.xpt',
                  '7e1037070a4cc89d29a0f083e21f2ded15003d3d2dfbcf182dfd1df7282ea3d4'),
    'DEMO_I.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DEMO_I.xpt',
                   'c9297c6c37ae8f78f29be9568fa2a03cf3b112616a39afee04030fc775a66a0d'),
}
CENSUS_2019 = ('https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/national/totals/'
               'nst-est2019-alldata.csv',
               'd4ba7fe9f8a351418cda2b6209aa05d6fef0f7132803196862e4732dad6c2a8c')


def _statdata():
    import sys
    if str(_AS) not in sys.path:
        sys.path.insert(0, str(_AS))
    import statdata
    import descdata  # noqa: F401  (registers BMX_J and HUQ_J)
    for name, spec in WRANGLE_FILES.items():
        statdata.NHANES.setdefault(name, spec)
    return statdata


def _fetch_pinned(url, sha, local):
    path = Path(tempfile.gettempdir()) / local
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        raise RuntimeError(f'{local}: SHA-256 {got} does not match {sha}; the file changed')
    return path


def nhanes_path(name):
    """Local path of a pinned NHANES file, downloaded and checked by SHA-256."""
    sd = _statdata()
    if name == 'DEMO_I.xpt':
        url, sha = WRANGLE_FILES[name]
        return _fetch_pinned(url, sha, 'nhanes-2015-2016-DEMO_I.xpt')
    return sd._fetch(name)


def nhanes(name):
    """An NHANES file read through statdata.read_xpt (exact zeros)."""
    sd = _statdata()
    if name == 'DEMO_I.xpt':
        import pandas as pd
        d = pd.read_sas(nhanes_path(name), format='xport')
        num = d.select_dtypes('number').columns
        d[num] = d[num].mask(d[num].abs() < 1e-30, 0.0)
        return d
    return sd.read_xpt(name)


def nhanes_raw(name):
    """The same file read by pandas.read_sas(format='xport') with no correction."""
    import pandas as pd
    return pd.read_sas(nhanes_path(name), format='xport')


def census_2019():
    import pandas as pd
    url, sha = CENSUS_2019
    return pd.read_csv(_fetch_pinned(url, sha, 'census-nst-est2019-alldata.csv'))


def census_2019_path():
    url, sha = CENSUS_2019
    return _fetch_pinned(url, sha, 'census-nst-est2019-alldata.csv')


def census_2021_path():
    _statdata()
    import ratedata
    return ratedata._fetch_census()


def weekly_deaths_raw():
    """The published CSV as pandas reads it, after distdata has checked the parsed table."""
    import pandas as pd
    _statdata()
    import distdata
    distdata.weekly_deaths()
    return distdata.weekly_raw()
