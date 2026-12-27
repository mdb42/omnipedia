"""Numbers for /library/structuring-data.

Data (public, pinned by SHA-256 in dsdata.py and the Applied Statistics helpers):
- NHANES 2017-2018 DEMO_J, BPX_J and BMX_J (National Center for Health Statistics);
- Census Bureau Vintage 2021 state population by age, sex, race and Hispanic origin,
  sc-est2021-alldata6.csv, and Vintage 2019 national and state totals, nst-est2019-alldata.csv;
- NCHS Weekly Counts of Deaths by State and Select Causes, 2014-2019 (data.cdc.gov 3yf8-kanr).
Reshaping between wide and long layouts, header values and combined variables, types and
codes, dates, and scaling. The only randomness is the seeded 70/30 split used to show fitting
a scaler on training data (seed 0). Writes data/structuring-data.json.

Run: python tools/experiments/data-science/structuring-data.py
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402

SLUG = 'structuring-data'
out = {}

demo = ds.nhanes('DEMO_J.xpt')
bpx = ds.nhanes('BPX_J.xpt')
bmx = ds.nhanes('BMX_J.xpt')
m = bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDRETH3', 'INDHHIN2']], on='SEQN')
sy = ['BPXSY1', 'BPXSY2', 'BPXSY3']
di = ['BPXDI1', 'BPXDI2', 'BPXDI3']
adults = m[(m.RIDAGEYR >= 18) & m[sy].notna().any(axis=1)].copy()
print('adults', len(adults))

print('\n=== Wide to long: three readings per adult ===')
wide = adults[['SEQN'] + sy + di].copy()
wide.columns = ['SEQN', 'sys_1', 'sys_2', 'sys_3', 'dia_1', 'dia_2', 'dia_3']
long = pd.wide_to_long(wide, stubnames=['sys', 'dia'], i='SEQN', j='reading', sep='_').reset_index()
long = long.sort_values(['SEQN', 'reading']).reset_index(drop=True)
print('wide', wide.shape, 'long', long.shape)
long_obs = long.dropna(subset=['sys'])
print('long rows with a systolic reading', len(long_obs))
three = wide.dropna(subset=['sys_1', 'sys_2', 'sys_3']).SEQN
lt = long[long.SEQN.isin(three)]
by_reading = lt.groupby('reading').sys.mean()
print('adults with all three systolic readings', len(three), by_reading.round(2).to_dict())
n_read = wide[['sys_1', 'sys_2', 'sys_3']].notna().sum(axis=1).value_counts().sort_index()
print('readings per adult', n_read.to_dict())
first3 = wide.head(3)
print(first3.to_string())
print(long[long.SEQN.isin(first3.SEQN)].to_string())
back = long.pivot(index='SEQN', columns='reading', values=['sys', 'dia'])
print('pivot back to wide', back.shape)
out['tidy'] = dict(wide=list(wide.shape), long=list(long.shape), long_obs=len(long_obs), three=len(three),
                   by_reading={int(k): round(v, 2) for k, v in by_reading.items()},
                   readings_per_adult={int(k): int(v) for k, v in n_read.items()},
                   first3=[{k: (None if pd.isna(v) else float(v)) for k, v in r.items()} for r in first3.to_dict('records')])
d12 = (wide.sys_1 - wide.sys_2)[wide.sys_1.notna() & wide.sys_2.notna()]
print('first minus second reading: n %d mean %.2f; first higher in %.1f%%, equal %.1f%%' % (
    len(d12), d12.mean(), 100 * (d12 > 0).mean(), 100 * (d12 == 0).mean()))
out['d12'] = dict(n=len(d12), mean=round(d12.mean(), 2), higher=round(100 * (d12 > 0).mean(), 1), equal=round(100 * (d12 == 0).mean(), 1))

print('\n=== Census: header values and total rows ===')
c = pd.read_csv(ds.census_2021_path(), dtype={'STATE': str})
print(c.shape, list(c.columns))
print('rows per state', c.groupby('NAME').size().iloc[0], 'SEX', sorted(c.SEX.unique()), 'ORIGIN', sorted(c.ORIGIN.unique()),
      'RACE', sorted(c.RACE.unique()), 'AGE', c.AGE.min(), c.AGE.max())
allrows = c.POPESTIMATE2021.sum()
tot = c[(c.SEX == 0) & (c.ORIGIN == 0)].POPESTIMATE2021.sum()
print('sum of every row', allrows, 'sum of total rows', tot, 'ratio', allrows / tot)
melted = c.melt(id_vars=['NAME', 'SEX', 'ORIGIN', 'RACE', 'AGE'], value_vars=['POPESTIMATE2020', 'POPESTIMATE2021'],
                var_name='year', value_name='population')
melted['year'] = melted.year.str.removeprefix('POPESTIMATE').astype(int)
print('melted', melted.shape)
detail = melted[(melted.SEX > 0) & (melted.ORIGIN > 0)]
print('detail rows only', detail.shape, 'sum 2021', detail[detail.year == 2021].population.sum())
out['census'] = dict(shape=list(c.shape), per_state=int(c.groupby('NAME').size().iloc[0]), sum_all=int(allrows),
                     total=int(tot), ratio=float(allrows / tot), melted=list(melted.shape), detail=list(detail.shape))

c_default = pd.read_csv(ds.census_2021_path())
print('STATE read without dtype:', c_default.STATE.dtype, c_default.STATE.iloc[0], ' with dtype=str:', repr(c.STATE.iloc[0]))
c19 = pd.read_csv(ds.census_2019_path())
print('2019 file dtypes REGION', c19.REGION.dtype, sorted(c19.REGION.astype(str).unique()), 'STATE', c19.STATE.dtype)
print(c19.loc[c19.REGION.astype(str) == 'X', ['NAME', 'REGION', 'DIVISION', 'STATE']].to_string())
out['types_csv'] = dict(state_default=str(c_default.STATE.dtype), state_first=int(c_default.STATE.iloc[0]),
                        region_dtype=str(c19.REGION.dtype), region_values=sorted(c19.REGION.astype(str).unique()))

print('\n=== Weekly deaths: a header that holds two variables ===')
w = ds.weekly_deaths_raw()
print(w.shape)
cause_cols = [col for col in w.columns if '(' in col]
print(len(cause_cols), cause_cols[:3])
lw = w.melt(id_vars=['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week'], value_vars=cause_cols,
            var_name='cause_col', value_name='deaths')
parts = lw.cause_col.str.extract(r'^(?P<cause>.*) \((?P<icd10>[^)]*)\)$')
lw = pd.concat([lw.drop(columns='cause_col'), parts], axis=1)
print('long', lw.shape, 'causes', lw.cause.nunique())
print(lw[['cause', 'icd10']].drop_duplicates().head(4).to_string())
print('header with two spaces:', [col for col in w.columns if '  ' in col])
print('flag values', sorted(set(w.filter(like='flag').stack().dropna().unique())))   # pandas 3 stack() keeps NaN
out['weekly'] = dict(shape=list(w.shape), causes=len(cause_cols), long=list(lw.shape),
                     double_space=[col for col in w.columns if '  ' in col])

print('\n=== Dates ===')
print('as read:', w['Week Ending Date'].dtype, w['Week Ending Date'].iloc[0])
dt = pd.to_datetime(w['Week Ending Date'], format='%m/%d/%Y')
print('range', dt.min().date(), dt.max().date(), 'weekdays', sorted(dt.dt.day_name().unique()))
mism = w[dt.dt.year != w['MMWR Year']]
print('rows whose MMWR year differs from the calendar year of the week end:', len(mism))
print(mism[['MMWR Year', 'MMWR Week', 'Week Ending Date']].drop_duplicates().to_string())
weeks = w.groupby('MMWR Year')['MMWR Week'].max()
print('weeks per MMWR year', weeks.to_dict())
first = w[(w['MMWR Week'] == 1)][['MMWR Year', 'Week Ending Date']].drop_duplicates().sort_values('MMWR Year')
print(first.to_string())
out['dates'] = dict(first=w['Week Ending Date'].iloc[0], mismatched_rows=len(mism),
                    mismatched=mism[['MMWR Year', 'MMWR Week', 'Week Ending Date']].drop_duplicates().to_dict('records'),
                    weeks={int(k): int(v) for k, v in weeks.items()},
                    week1={int(r['MMWR Year']): r['Week Ending Date'] for _, r in first.iterrows()})

print('\n=== Codes and their order: household income ===')
INCOME = {1: '$0-4,999', 2: '$5,000-9,999', 3: '$10,000-14,999', 4: '$15,000-19,999', 5: '$20,000-24,999',
          6: '$25,000-34,999', 7: '$35,000-44,999', 8: '$45,000-54,999', 9: '$55,000-64,999',
          10: '$65,000-74,999', 12: '$20,000 and over', 13: 'Under $20,000', 14: '$75,000-99,999',
          15: '$100,000 and over', 77: 'Refused', 99: "Don't know"}
inc = demo.INDHHIN2
print(inc.value_counts(dropna=False).sort_index().to_dict())
print('mean of the codes %.2f' % inc.mean())
order = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 14, 15]
# codes outside the order (coarse answers, refusals) are set to missing explicitly: pandas 3.1 warns
# that building a Categorical from values outside its categories will raise in a future version
cat = pd.Categorical(inc.map(INCOME).where(inc.isin(order)), categories=[INCOME[k] for k in order], ordered=True)
print('ordered categories cover', int(pd.notna(cat).sum()), 'rows; coarse 12/13:', int(inc.isin([12, 13]).sum()),
      'refused/dk:', int(inc.isin([77, 99]).sum()), 'blank:', int(inc.isna().sum()))
med = pd.Series(cat).dropna().sort_values().iloc[(int(pd.notna(cat).sum()) - 1) // 2]
print('median household income category (detailed answers only):', med)
out['income'] = dict(counts={str(int(k)) if pd.notna(k) else 'NaN': int(v) for k, v in inc.value_counts(dropna=False).sort_index().items()},
                     code_mean=round(inc.mean(), 2), detailed=int(pd.notna(cat).sum()), coarse=int(inc.isin([12, 13]).sum()),
                     special=int(inc.isin([77, 99]).sum()), blank=int(inc.isna().sum()), median=str(med))

print('\n=== Types: everything arrives as float64 ===')
print(demo.dtypes.value_counts().to_dict(), 'SEQN', demo.SEQN.iloc[0])
mem0 = demo[['SEQN', 'RIAGENDR', 'RIDRETH3']].memory_usage(deep=True, index=False).sum()
typed = demo[['SEQN', 'RIAGENDR', 'RIDRETH3']].astype({'SEQN': 'int32', 'RIAGENDR': 'category', 'RIDRETH3': 'category'})
mem1 = typed.memory_usage(deep=True, index=False).sum()
print('memory of three columns: float64 %d bytes, typed %d bytes' % (mem0, mem1))
out['types'] = dict(mem_float=int(mem0), mem_typed=int(mem1))

print('\n=== One-hot encoding of race and Hispanic origin ===')
RACE = {1: 'Mexican American', 2: 'Other Hispanic', 3: 'Non-Hispanic White', 4: 'Non-Hispanic Black',
        6: 'Non-Hispanic Asian', 7: 'Other or multiracial'}
oh = pd.get_dummies(adults.RIDRETH3.map(RACE), prefix='race', dtype=int)
oh1 = pd.get_dummies(adults.RIDRETH3.map(RACE), prefix='race', drop_first=True, dtype=int)
print('columns', oh.shape[1], 'with drop_first', oh1.shape[1], 'every row sums to 1:', bool((oh.sum(axis=1) == 1).all()))
print(list(oh1.columns))
out['onehot'] = dict(cols=oh.shape[1], drop_first=oh1.shape[1], dropped=sorted(set(oh.columns) - set(oh1.columns))[0])

print('\n=== Scaling ===')
b = adults[['SEQN', 'RIDAGEYR']].merge(bmx[['SEQN', 'BMXHT', 'BMXWT']], on='SEQN').dropna()
b['sbp'] = adults.set_index('SEQN').loc[b.SEQN, sy].mean(axis=1).to_numpy()
X = b[['RIDAGEYR', 'BMXHT', 'BMXWT', 'sbp']].rename(columns={'RIDAGEYR': 'age', 'BMXHT': 'height_cm', 'BMXWT': 'weight_kg'})
print('complete cases', len(X))
desc = X.agg(['mean', 'std', 'min', 'max', 'median']).T
desc['iqr'] = X.quantile(0.75) - X.quantile(0.25)
print(desc.round(2).to_string())
out['scale_desc'] = {k: {s: round(v, 2) for s, v in r.items()} for k, r in desc.iterrows()}
n = len(X)
print('sd with ddof=1 / ddof=0 = %.6f; sqrt(n/(n-1)) = %.6f' % (X.weight_kg.std() / X.weight_kg.std(ddof=0), np.sqrt(n / (n - 1))))
out['ddof_ratio'] = round(float(X.weight_kg.std() / X.weight_kg.std(ddof=0)), 6)

z = (X - X.mean()) / X.std()
mm = (X - X.min()) / (X.max() - X.min())
rb = (X - X.median()) / (X.quantile(0.75) - X.quantile(0.25))
row = X.iloc[0]
print('first adult', row.round(2).to_dict())
print(' z', z.iloc[0].round(3).to_dict())
print(' min-max', mm.iloc[0].round(3).to_dict())
print(' robust', rb.iloc[0].round(3).to_dict())
out['scale_row'] = dict(raw=row.round(2).to_dict(), z=z.iloc[0].round(3).to_dict(), mm=mm.iloc[0].round(3).to_dict(),
                        rb=rb.iloc[0].round(3).to_dict())
heavy = X.weight_kg.max()
print('heaviest %.1f kg; share of min-max weights below 0.5: %.3f; median min-max weight %.3f' % (
    heavy, (mm.weight_kg < 0.5).mean(), mm.weight_kg.median()))
out['minmax_weight'] = dict(max=round(heavy, 1), below_half=round((mm.weight_kg < 0.5).mean(), 3), median=round(mm.weight_kg.median(), 3))


def nn_index(A):
    A = np.asarray(A, float)
    sq = (A * A).sum(1)
    D = sq[:, None] + sq[None, :] - 2 * A @ A.T
    np.fill_diagonal(D, np.inf)
    return D.argmin(1)


cols = ['height_cm', 'weight_kg']
H = X[cols].to_numpy()
nn_cm = nn_index(H)
nn_m = nn_index(np.column_stack([H[:, 0] / 100, H[:, 1]]))
nn_z = nn_index(z[cols].to_numpy())
print('nearest neighbour on (height, weight): cm vs m differ for %.1f%%; cm vs standardized differ for %.1f%%' % (
    100 * (nn_cm != nn_m).mean(), 100 * (nn_cm != nn_z).mean()))
four = X.columns.tolist()
nn4_raw = nn_index(X[four].to_numpy())
nn4_z = nn_index(z[four].to_numpy())
print('four features raw vs standardized differ for %.1f%%' % (100 * (nn4_raw != nn4_z).mean()))
r = X.iloc[0]
j_m = nn_m[0]; j_cm = nn_cm[0]
print('adult 1 nearest in metres:', X.iloc[j_m][cols].round(1).to_dict(), ' in cm:', X.iloc[j_cm][cols].round(1).to_dict())
out['nn'] = dict(cm_vs_m=round(100 * (nn_cm != nn_m).mean(), 1), cm_vs_z=round(100 * (nn_cm != nn_z).mean(), 1),
                 four_raw_vs_z=round(100 * (nn4_raw != nn4_z).mean(), 1),
                 adult1=X.iloc[0][cols].round(1).to_dict(), nn_m=X.iloc[j_m][cols].round(1).to_dict(),
                 nn_cm=X.iloc[j_cm][cols].round(1).to_dict())
var_share = (X[cols].var() / X[cols].var().sum()).round(4).to_dict()
Xm = X[cols].assign(height_cm=X.height_cm / 100)
var_share_m = (Xm.var() / Xm.var().sum()).round(6).to_dict()
print('share of squared distance (variance) cm/kg', var_share, ' m/kg', var_share_m)
out['var_share'] = dict(cm=var_share, m=var_share_m)

rng = np.random.default_rng(0)
idx = rng.permutation(n)
tr, te = idx[: int(0.7 * n)], idx[int(0.7 * n):]
mu_tr, sd_tr = X.iloc[tr].mean(), X.iloc[tr].std()
print('training mean/sd vs all-data mean/sd (weight): %.2f/%.2f vs %.2f/%.2f' % (
    mu_tr.weight_kg, sd_tr.weight_kg, X.weight_kg.mean(), X.weight_kg.std()))
out['split'] = dict(n_train=len(tr), n_test=len(te), mu_tr=round(mu_tr.weight_kg, 2), sd_tr=round(sd_tr.weight_kg, 2),
                    mu_all=round(X.weight_kg.mean(), 2), sd_all=round(X.weight_kg.std(), 2))

ds.save(SLUG, ds.jsonable(out))

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
import warnings  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(x, nd):
    """Round half up from the exact binary value of x."""
    return float(Decimal(float(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('pandas', pd.__version__, 'numpy', np.__version__)

print('\n-- Body: ties among nearest neighbours (exact integer distances, cm and kg to 0.1) --')
Hi = np.rint(H * 10).astype(np.int64)
sqi = (Hi * Hi).sum(1)
Di = sqi[:, None] + sqi[None, :] - 2 * Hi @ Hi.T
np.fill_diagonal(Di, np.iinfo(np.int64).max)
mins = Di.min(1)
nties = (Di == mins[:, None]).sum(1)
tie_share = (nties >= 2).mean()
print('adults with two or more equally near neighbours: %.1f%%' % (100 * tie_share))
assert rhu(100 * tie_share, 0) == 7

print('\n-- Body: dates without a format --')
amb = pd.Series(['01/02/2016', '12/25/2016'])
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    guess = pd.to_datetime(amb)
print('inferred:', guess.dt.strftime('%Y-%m-%d').tolist())
assert guess.dt.month.tolist() == [1, 12] and guess.dt.day.tolist() == [2, 25]
try:
    pd.to_datetime(pd.Series(['01/02/2016', '25/12/2016']))
    mixed = 'parsed'
except ValueError:
    mixed = 'ValueError'
print('a day-first value after a month-first one ->', mixed)
assert mixed == 'ValueError'

print('\n-- Worked problem 1: is the first reading higher than the second? (paired) --')
sd12 = d12.std(ddof=1)
se12 = sd12 / math.sqrt(len(d12))
t12 = d12.mean() / se12
lo, hi = d12.mean() - 1.96 * se12, d12.mean() + 1.96 * se12
print('n %d mean %.3f sd %.3f se %.4f t %.2f 95%% CI (%.2f, %.2f)' % (len(d12), d12.mean(), sd12, se12, t12, lo, hi))
assert len(d12) == 4811 and rhu(d12.mean(), 2) == 0.34
wp1 = dict(sd=rhu(sd12, 2), se=rhu(se12, 3), t=rhu(t12, 2), lo=rhu(lo, 2), hi=rhu(hi, 2))
print(wp1)
d23 = (wide.sys_2 - wide.sys_3)[wide.sys_2.notna() & wide.sys_3.notna()]
t23 = d23.mean() / (d23.std(ddof=1) / math.sqrt(len(d23)))
print('second minus third: n %d mean %.3f t %.2f' % (len(d23), d23.mean(), t23))
wp1b = dict(n=len(d23), mean=rhu(d23.mean(), 2), t=rhu(t23, 2))
print(wp1b)

print('\n-- Worked problem 2: the average squared distance over pairs is twice the variance --')
def pair_mean_sq(x):
    x = np.asarray(x, float)
    n = len(x)
    # sum over ordered pairs i != j of (x_i - x_j)^2 = 2 n sum x^2 - 2 (sum x)^2
    return (2 * n * math.fsum(x * x) - 2 * math.fsum(x) ** 2) / (n * (n - 1))


for c in cols:
    lhs = pair_mean_sq(X[c]); rhs = 2 * X[c].var(ddof=1)
    print(c, 'pair mean of squared differences %.4f, 2 s^2 %.4f' % (lhs, rhs))
    assert abs(lhs - rhs) / rhs < 1e-9
xs = X[c].to_numpy()[:400]
brute = math.fsum(((xs[:, None] - xs[None, :]) ** 2).ravel()) / (400 * 399)
assert abs(brute - pair_mean_sq(xs)) < 1e-9
vh, vw = X.height_cm.var(ddof=1), X.weight_kg.var(ddof=1)
share_h = vh / (vh + vw); share_hm = (vh / 1e4) / (vh / 1e4 + vw)
print('height share in cm %.4f, in m %.6f' % (share_h, share_hm))
assert rhu(100 * share_h, 1) == 16.1 and rhu(100 * share_hm, 3) == 0.002

print('\n-- Worked problem 3: min-max scaling fitted on training rows, applied to test rows --')
wtr, wte = X.weight_kg.iloc[tr], X.weight_kg.iloc[te]
mm_te = (wte - wtr.min()) / (wtr.max() - wtr.min())
print('training weight range %.1f-%.1f; test range %.1f-%.1f; test rows outside [0, 1]: %d (below %d, above %d)' % (
    wtr.min(), wtr.max(), wte.min(), wte.max(), int(((mm_te < 0) | (mm_te > 1)).sum()), int((mm_te < 0).sum()), int((mm_te > 1).sum())))
wp3 = dict(tr_min=rhu(wtr.min(), 1), tr_max=rhu(wtr.max(), 1), te_min=rhu(wte.min(), 1), te_max=rhu(wte.max(), 1),
           out=int(((mm_te < 0) | (mm_te > 1)).sum()), lo=rhu(mm_te.min(), 3), hi=rhu(mm_te.max(), 3))
print(wp3)
z_te = (wte - wtr.mean()) / wtr.std()
print('test z-scores (training mean and sd): mean %.3f sd %.3f' % (z_te.mean(), z_te.std()))
wp3z = dict(mean=rhu(z_te.mean(), 3), sd=rhu(z_te.std(), 3))
print(wp3z)
assert wp1 == dict(sd=5.13, se=0.074, t=4.65, lo=0.2, hi=0.49)
assert wp1b == dict(n=5036, mean=0.44, t=6.37)
assert wp3 == dict(tr_min=36.8, tr_max=219.6, te_min=36.2, te_max=198.7, out=1, lo=-0.003, hi=0.886)
assert wp3z == dict(mean=-0.046, sd=0.973)
assert rhu((4.65 / 2) ** 2, 1) == 5.4
print('review checks passed')

print('\n== Silent failures and their checks (Dec 2026)')
# Each block runs a silent failure the page shows, runs the check the page offers on it and asserts
# that the check fires, then runs the same check on the correct step and asserts that it passes.
PD3 = int(pd.__version__.split('.')[0]) >= 3

print('\n-- The fourth reading column --')
n4 = int(adults.BPXSY4.notna().sum())
only4 = int(((m.RIDAGEYR >= 18) & m.BPXSY4.notna() & m[sy].isna().all(axis=1)).sum())
print('adults with a fourth systolic reading: %d of %d; adults whose only systolic reading is the fourth: %d' % (
    n4, len(adults), only4))
assert (n4, only4) == (451, 3)
assert int(bpx.BPXSY4.notna().sum()) == 556

print('\n-- Wide to long: row counts and the round trip --')
# check 1: rows after reshaping = rows x columns reshaped (explicit missing kept) or = values present
assert len(long) == 3 * len(wide) == 15741
assert len(long_obs) == int(wide[['sys_1', 'sys_2', 'sys_3']].notna().sum().sum()) == 15146
assert 3 * 4730 + 2 * 439 + 78 == 15146
with warnings.catch_warnings(record=True) as st_warn:
    warnings.simplefilter('always')
    st = wide.set_index('SEQN')[['sys_1', 'sys_2', 'sys_3']].stack()
print('stack() on the three systolic columns: %d rows under pandas %s; warnings: %d' % (len(st), pd.__version__, len(st_warn)))
assert len(st_warn) == 0
assert len(st) == (15741 if PD3 else 15146)   # pandas 2.2 drops missing values by default; 3.x keeps them
# check 2: pivoting back reproduces the wide table exactly
bk = long.pivot(index='SEQN', columns='reading', values=['sys', 'dia'])
bk.columns = ['%s_%d' % (a, b) for a, b in bk.columns]
w_idx = wide.set_index('SEQN').sort_index()
round_trip = bool(bk.sort_index().equals(w_idx[bk.columns]))
print('pivot back equals the wide table:', round_trip)
assert round_trip
# what the round trip cannot see: a column left out of both directions (the fourth reading)
assert 'sys_4' not in bk.columns

print('\n-- Census: a total checked against the total rows --')
# the census table again: the name c was reused by the loop of worked problem 2
cen = pd.read_csv(ds.census_2021_path(), dtype={'STATE': str})

def pop21(mask):
    return int(cen.loc[mask, 'POPESTIMATE2021'].sum())
TOTAL21 = pop21((cen.SEX == 0) & (cen.ORIGIN == 0))
cases = {'every row': pop21(cen.SEX >= 0), 'SEX > 0 only': pop21(cen.SEX > 0),
         'SEX > 0 and ORIGIN > 0': pop21((cen.SEX > 0) & (cen.ORIGIN > 0)),
         'SEX > 0 and ORIGIN == 0': pop21((cen.SEX > 0) & (cen.ORIGIN == 0)),
         'SEX == 0 and ORIGIN > 0': pop21((cen.SEX == 0) & (cen.ORIGIN > 0))}
for k, v in cases.items():
    print('  %-26s %13d  ratio to total %.1f' % (k, v, v / TOTAL21))
assert TOTAL21 == 331893745
assert cases['every row'] == 4 * TOTAL21 and cases['SEX > 0 only'] == 2 * TOTAL21          # check fires
assert cases['SEX > 0 and ORIGIN > 0'] == TOTAL21                                         # check passes
assert cases['SEX > 0 and ORIGIN == 0'] == TOTAL21 == cases['SEX == 0 and ORIGIN > 0']      # passes a wrong table
# a check that identifies the total rows: in every cell, SEX 0 = SEX 1 + SEX 2 and ORIGIN 0 = ORIGIN 1 + ORIGIN 2
ps = cen.pivot_table(index=['NAME', 'ORIGIN', 'RACE', 'AGE'], columns='SEX', values='POPESTIMATE2021', aggfunc='sum')
po = cen.pivot_table(index=['NAME', 'SEX', 'RACE', 'AGE'], columns='ORIGIN', values='POPESTIMATE2021', aggfunc='sum')
print('cells where SEX 0 = SEX 1 + SEX 2: %d of %d; ORIGIN 0 = 1 + 2: %d of %d' % (
    int((ps[1] + ps[2] == ps[0]).sum()), len(ps), int((po[1] + po[2] == po[0]).sum()), len(po)))
assert (ps[1] + ps[2] == ps[0]).all() and (po[1] + po[2] == po[0]).all() and len(ps) == len(po) == 78948
assert not cen.duplicated(['NAME', 'SEX', 'ORIGIN', 'RACE', 'AGE']).any() and cen.NAME.nunique() == 51

print('\n-- State codes: a lost leading zero in a join --')
s19 = c19[c19.SUMLEV == 40][['STATE', 'NAME', 'POPESTIMATE2019']]
st21 = cen[(cen.SEX == 0) & (cen.ORIGIN == 0)].groupby(['STATE', 'NAME'], as_index=False).POPESTIMATE2021.sum()
try:
    st21.merge(s19[['STATE', 'POPESTIMATE2019']], on='STATE')
    merge_int_text = 'merged'
except ValueError as e:
    merge_int_text = 'ValueError'
    print('merge on text and int64 keys:', str(e)[:110])
assert merge_int_text == 'ValueError'
s19s = s19.assign(STATE=s19.STATE.astype(str))
j = st21.merge(s19s[['STATE', 'POPESTIMATE2019']], on='STATE', how='left', indicator=True)
lost = j.loc[j._merge == 'left_only', 'NAME'].tolist()
print('after astype(str): first code %r; %d of %d states matched; unmatched: %s' % (
    s19s.STATE.iloc[0], int((j._merge == 'both').sum()), len(j), ', '.join(lost)))
assert len(st21) == 51 and len(s19) == 52 and len(lost) == 7 and lost[0] == 'Alabama' and 'California' in lost
# check: every key of the left table is found in the right one (fires), and fixed with zfill (passes)
assert not st21.STATE.isin(s19s.STATE).all()
s19z = s19.assign(STATE=s19.STATE.astype(str).str.zfill(2))
assert st21.STATE.isin(s19z.STATE).all() and len(st21.merge(s19z[['STATE']], on='STATE', validate='one_to_one')) == 51
print('REGION == 1 selects %d rows; REGION == "1" selects %d (dtype %s)' % (
    int((c19.REGION == 1).sum()), int((c19.REGION == '1').sum()), c19.REGION.dtype))
assert int((c19.REGION == 1).sum()) == 0 and int((c19.REGION == '1').sum()) == 10
assert not pd.api.types.is_numeric_dtype(c19.REGION)                                      # dtype check fires

print('\n-- Weekly deaths: counts written with thousands separators --')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'applied-statistics'))
import distdata  # noqa: E402
wpath = distdata.weekly_path()
raw = pd.read_csv(wpath)
count_cols = [col for col in raw.columns if not col.startswith('flag')][4:]
text_cols = [col for col in count_cols if not pd.api.types.is_numeric_dtype(raw[col])]
print('file %d bytes; %d count columns, %d of them read as text with no options (dtype %s)' % (
    os.path.getsize(wpath), len(count_cols), len(text_cols), raw[text_cols[0]].dtype))
assert len(count_cols) == 13 and len(text_cols) == 12
assert count_cols[0] == 'All  Cause' and [col for col in count_cols if col not in text_cols][0].startswith('Symptoms')
raw_sum = raw['All  Cause'].sum()
print('sum of the raw All Cause column: %s... (%s)' % (str(raw_sum)[:20], type(raw_sum).__name__))
assert isinstance(raw_sum, str) and raw_sum.startswith('3,3813,501')
assert all(pd.api.types.is_numeric_dtype(w[col]) for col in count_cols)                  # check passes on thousands=','
assert int((raw['All  Cause'].astype(str).str.contains(',')).sum()) == 6398

print('\n-- Dates read day first: the Saturday check and the spacing check --')
wd = w['Week Ending Date']
day, mon = wd.str[3:5].astype(int), wd.str[:2].astype(int)
swap = (day <= 12) & (day != mon)
read_df = dt.where(~swap, pd.to_datetime(wd.where(swap), format='%d/%m/%Y'))
not_sat = read_df.dt.day_of_week != 5
print('dates that change when read day first: %d of %d distinct (%d rows); not a Saturday: %d dates (%d rows)' % (
    wd[swap].nunique(), wd.nunique(), int(swap.sum()), wd[not_sat].nunique(), int(not_sat.sum())))
assert (wd.nunique(), wd[swap].nunique(), int(swap.sum()), wd[not_sat].nunique()) == (313, 112, 6048, 100)
assert (dt.dt.day_of_week == 5).all()                                                    # passes on the correct read
o = w.assign(d=read_df).sort_values(['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week'])
gap = o.groupby('Jurisdiction of Occurrence').d.diff().dt.days
badgap = gap.notna() & (gap != 7)
near = badgap | badgap.groupby(o['Jurisdiction of Occurrence']).shift(-1, fill_value=False)
print('swapped rows beside a gap other than 7 days: %d of %d' % (int((near & swap.loc[o.index]).sum()), int(swap.sum())))
assert int((near & swap.loc[o.index]).sum()) == int(swap.sum())
o2 = w.assign(d=dt).sort_values(['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week'])
assert (o2.groupby('Jurisdiction of Occurrence').d.diff().dt.days.dropna() == 7).all()      # passes when correct

print('\n-- MMWR year against calendar year: key uniqueness --')
keyd = w.assign(cy=dt.dt.year).duplicated(['Jurisdiction of Occurrence', 'cy', 'MMWR Week'])
print('duplicate (jurisdiction, calendar year, week) keys: %d; with MMWR Year: %d' % (
    int(keyd.sum()), int(w.duplicated(['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week']).sum())))
assert int(keyd.sum()) == 54 and w['Jurisdiction of Occurrence'].nunique() == 54
assert set(w.assign(cy=dt.dt.year)[keyd].cy) == {2016} and set(w[keyd]['MMWR Week']) == {52}
assert int(w.duplicated(['Jurisdiction of Occurrence', 'MMWR Year', 'MMWR Week']).sum()) == 0
# what it cannot see: week 53 of 2014 moved into calendar 2015, which has no week 53 of its own
assert int(((dt.dt.year == 2015) & (w['MMWR Week'] == 53)).sum()) == 54

print('\n-- Income: a count before and after the ordered categorical --')
labels = inc.map(INCOME)
with warnings.catch_warnings(record=True) as wl:
    warnings.simplefilter('always')
    cat_all = pd.Categorical(labels, categories=[INCOME[k] for k in order], ordered=True)
n_lab, n_cat = int(labels.notna().sum()), int(pd.notna(cat_all).sum())
print('labels present %d; present after the categorical %d; lost %d; warnings: %s' % (
    n_lab, n_cat, n_lab - n_cat, [type(x.message).__name__ for x in wl]))
assert (n_lab, n_cat) == (8763, 7925) and n_lab - n_cat == 448 + 390                     # check fires
assert (len(wl) > 0) == PD3
n_set = int(inc.isin(order).sum())
assert n_set == int(pd.notna(cat).sum()) == 7925                                          # passes when set first
print('silent-failure checks passed')

print('\n-- Nearest neighbours: the range of each share over every way of breaking ties --')
# Hi holds height and weight in tenths (exact integers). A share of "nearest neighbour changes" depends on
# which of several equally near neighbours argmin picks (the first); the range below covers every choice.
def nn_sets(wh, ww):
    dh = Hi[:, 0][:, None] - Hi[:, 0][None, :]
    dw = Hi[:, 1][:, None] - Hi[:, 1][None, :]
    D = wh * dh * dh + ww * dw * dw
    if D.dtype.kind == 'f':
        np.fill_diagonal(D, np.inf)
        return D <= D.min(1)[:, None] * (1 + 1e-12)
    np.fill_diagonal(D, np.iinfo(np.int64).max)
    return D == D.min(1)[:, None]


S_cm = nn_sets(1, 1)                                     # centimetres and kilograms
S_m = nn_sets(1, 10 ** 4)                                # metres and kilograms (distance scaled by 10^6)
S_z = nn_sets(1 / X.height_cm.var(), 1 / X.weight_kg.var())   # standardized (common factor 1/100 dropped)


def share_range(A, B):
    meet = (A & B).any(1)
    single_same = meet & (A.sum(1) == 1) & (B.sum(1) == 1)
    return 100 * (~meet).mean(), 100 * (1 - single_same.mean())


r_m, r_z = share_range(S_cm, S_m), share_range(S_cm, S_z)
print('ties: cm %.1f%%, m %.1f%%, standardized %.1f%%' % (100 * (S_cm.sum(1) > 1).mean(), 100 * (S_m.sum(1) > 1).mean(),
                                                            100 * (S_z.sum(1) > 1).mean()))
print('cm vs m: %.1f%% to %.1f%% (argmin %.1f%%); cm vs standardized: %.1f%% to %.1f%% (argmin %.1f%%)' % (
    r_m[0], r_m[1], 100 * (nn_cm != nn_m).mean(), r_z[0], r_z[1], 100 * (nn_cm != nn_z).mean()))
assert [rhu(v, 1) for v in r_m] == [83.4, 84.7] and [rhu(v, 1) for v in r_z] == [27.6, 33.2]
assert rhu(100 * (S_cm.sum(1) > 1).mean(), 1) == 7.0 and rhu(100 * (S_m.sum(1) > 1).mean(), 1) == 2.0
assert rhu(100 * (nn_cm != nn_m).mean(), 1) == 84.0 and rhu(100 * (nn_cm != nn_z).mean(), 1) == 30.0
assert rhu(100 * (nn4_raw != nn4_z).mean(), 1) == 34.8
print('tie ranges checked')

print('\n-- Page values printed above, asserted (Dec 2026) --')
sym = [col for col in count_cols if col.startswith('Symptoms')][0]
assert w[sym].max() == 827 and w[sym].isna().sum() == 8100
for col in count_cols:   # a comma appears exactly in the counts of 1,000 or more
    present = w[col].notna()
    assert ((w[col] >= 1000) == raw[col].astype(str).str.contains(','))[present].all()
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    allamb = pd.to_datetime(pd.Series(['01/02/2016', '03/04/2016']))
assert allamb.dt.month.tolist() == [1, 3]          # day-first values with days up to 12 read month first, silently
assert bool((oh.sum(axis=1) == 1).all()) and out['onehot'] == dict(cols=6, drop_first=5, dropped='race_Mexican American')
assert out['tidy']['wide'] == [5247, 7] and out['tidy']['long'] == [15741, 4] and out['tidy']['long_obs'] == 15146
assert out['tidy']['three'] == 4730 and out['tidy']['readings_per_adult'] == {1: 78, 2: 439, 3: 4730}
assert out['tidy']['by_reading'] == {1: 125.74, 2: 125.4, 3: 124.96} and back.shape == (5247, 6)
assert out['d12'] == dict(n=4811, mean=0.34, higher=44.9, equal=16.1)
assert out['census']['shape'] == [236844, 12] and out['census']['per_state'] == 4644 == 3 * 3 * 6 * 86
assert out['census']['sum_all'] == 1327574980 and out['census']['total'] == 331893745
assert out['census']['melted'] == [473688, 7] and out['census']['detail'] == [210528, 7] and 210528 == 2 * 105264
assert out['types_csv']['state_first'] == 1 and len(c19) == 57
assert out['weekly']['shape'] == [16902, 30] and out['weekly']['causes'] == 11 and out['weekly']['long'] == [185922, 6]
assert out['weekly']['double_space'] == ['All  Cause']
assert (str(dt.min().date()), str(dt.max().date())) == ('2014-01-04', '2019-12-28')
assert out['dates']['mismatched_rows'] == 108 and out['dates']['weeks'] == {2014: 53, 2015: 52, 2016: 52, 2017: 52, 2018: 52, 2019: 52}
assert out['income']['code_mean'] == 12.5 and (out['income']['detailed'], out['income']['coarse'], out['income']['special'],
                                               out['income']['blank']) == (7925, 448, 390, 491)
assert out['income']['median'] == '$45,000-54,999'
assert out['types']['mem_float'] == 222096 and out['types']['mem_typed'] == (55588 if PD3 else 55868)
assert len(demo) == 9254 and demo.shape[1] == 46 and (demo.dtypes == 'float64').all()
assert bpx.shape[1] == bmx.shape[1] == 21 and (bpx.dtypes == 'float64').all() and (bmx.dtypes == 'float64').all()
assert len(X) == 5176 and out['scale_desc'] == {
    'age': dict(mean=49.75, std=18.52, min=18.0, max=80.0, median=51.0, iqr=30.25),
    'height_cm': dict(mean=166.47, std=10.04, min=139.0, max=197.7, median=166.0, iqr=14.72),
    'weight_kg': dict(mean=82.54, std=22.89, min=36.2, max=219.6, median=79.0, iqr=28.12),
    'sbp': dict(mean=126.19, std=19.9, min=72.67, max=238.0, median=123.33, iqr=24.67)}
assert out['ddof_ratio'] == 1.000097
assert out['scale_row'] == dict(raw=dict(age=66.0, height_cm=158.3, weight_kg=79.5, sbp=202.0),
                                z=dict(age=0.878, height_cm=-0.814, weight_kg=-0.133, sbp=3.809),
                                mm=dict(age=0.774, height_cm=0.329, weight_kg=0.236, sbp=0.782),
                                rb=dict(age=0.496, height_cm=-0.523, weight_kg=0.018, sbp=3.189))
assert out['minmax_weight'] == dict(max=219.6, below_half=0.957, median=0.233)
assert out['nn']['nn_cm'] == dict(height_cm=158.2, weight_kg=79.9) and out['nn']['nn_m'] == dict(height_cm=159.8, weight_kg=79.5)
assert rhu(100 * var_share['weight_kg'], 1) == 83.9 and rhu(100 * var_share_m['height_cm'], 4) == 0.0019
assert out['split'] == dict(n_train=3623, n_test=1553, mu_tr=82.86, sd_tr=23.08, mu_all=82.54, sd_all=22.89)
print('page values asserted')
