"""Numbers for /library/enriching-data.

Data (public, pinned by SHA-256 in dsdata.py and the Applied Statistics helpers):
- NCHS Weekly Counts of Deaths by State and Select Causes, 2014-2019 (data.cdc.gov 3yf8-kanr);
- Census Bureau Vintage 2019 national and state population totals, nst-est2019-alldata.csv,
  and Vintage 2021 state population by age, sex, race and Hispanic origin, sc-est2021-alldata6.csv;
- NHANES DEMO_J, BPX_J, BMX_J and WHQ_J (2017-2018) and DEMO_I (2015-2016);
- the published 2019 U.S. crude death rate, Murphy et al. (2024), Table 6, as transcribed in
  the Applied Statistics helper ratedata.NVSR_US.
Joins with key checks, a join that multiplies rows, enriching death counts with populations,
stacking two survey cycles with different columns, and derived features. Deterministic.
Writes data/enriching-data.json.

Run: python tools/experiments/data-science/enriching-data.py
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402

ds._statdata()
import ratedata  # noqa: E402

SLUG = 'enriching-data'
out = {}

print('=== Joining NHANES files on SEQN ===')
demo = ds.nhanes('DEMO_J.xpt')
bpx = ds.nhanes('BPX_J.xpt')
bmx = ds.nhanes('BMX_J.xpt')
whq = ds.nhanes('WHQ_J.xpt')
j = {}
for name, how, right in [('demo_bpx_left', 'left', bpx), ('demo_bpx_inner', 'inner', bpx), ('demo_whq_outer', 'outer', whq)]:
    r = demo[['SEQN', 'RIDAGEYR']].merge(right[['SEQN']], on='SEQN', how=how, validate='one_to_one', indicator=True)
    j[name] = dict(rows=len(r), **{k: int(v) for k, v in r._merge.value_counts().items()})
    print(name, j[name])
wb = whq[['SEQN']].merge(bmx[['SEQN']], on='SEQN', how='outer', indicator=True)
j['whq_bmx_outer'] = dict(rows=len(wb), **{k: int(v) for k, v in wb._merge.value_counts().items()})
print('whq_bmx_outer', j['whq_bmx_outer'])
ages_whq_only = demo.set_index('SEQN').loc[wb.loc[wb._merge == 'right_only', 'SEQN'], 'RIDAGEYR']
print('examined but no WHQ record: ages', ages_whq_only.min(), '-', ages_whq_only.max())
j['bmx_not_whq_max_age'] = float(ages_whq_only.max())
out['nhanes_joins'] = j

print('\n=== Weekly deaths to annual counts (MMWR year 2019) ===')
w = ds.weekly_deaths_raw()
y = w[w['MMWR Year'] == 2019]
print('weeks', y['MMWR Week'].nunique(), 'from', y['Week Ending Date'].min(), 'to', y['Week Ending Date'].max())
deaths = y.groupby('Jurisdiction of Occurrence', as_index=False)['All  Cause'].sum() \
    .rename(columns={'Jurisdiction of Occurrence': 'name', 'All  Cause': 'deaths'})
print('jurisdictions', len(deaths))

pop = ds.census_2019()[['SUMLEV', 'NAME', 'POPESTIMATE2019']].rename(columns={'NAME': 'name', 'POPESTIMATE2019': 'pop'})
print('census rows', len(pop), 'by SUMLEV', pop.SUMLEV.value_counts().sort_index().to_dict())

print('\n--- a join that multiplies rows ---')
c21 = pd.read_csv(ds.census_2021_path(), dtype={'STATE': str})
wk = y[['Jurisdiction of Occurrence', 'MMWR Week', 'All  Cause']].rename(columns={'Jurisdiction of Occurrence': 'name'})
blow = wk.merge(c21[['NAME', 'POPESTIMATE2021']].rename(columns={'NAME': 'name'}), on='name', how='inner')
print('weekly rows', len(wk), 'census 2021 rows', len(c21), 'joined rows', len(blow),
      'deaths summed after the join', int(blow['All  Cause'].sum()), 'true total', int(wk['All  Cause'].sum()))
try:
    wk.merge(c21[['NAME', 'POPESTIMATE2021']].rename(columns={'NAME': 'name'}), on='name', validate='many_to_one')
    msg = None
except pd.errors.MergeError as e:
    msg = str(e)
print('validate=many_to_one ->', msg)
out['blowup'] = dict(weekly=len(wk), census=len(c21), joined=len(blow), per_state=int(c21.groupby('NAME').size().iloc[0]),
                     summed=int(blow['All  Cause'].sum()), true=int(wk['All  Cause'].sum()), message=msg)

print('\n--- first attempt: outer join with an indicator ---')
first = deaths.merge(pop, on='name', how='outer', indicator=True, validate='one_to_one')
print(first._merge.value_counts().to_dict())
print('left only:', first.loc[first._merge == 'left_only', 'name'].tolist())
print('right only:', first.loc[first._merge == 'right_only', 'name'].tolist())
out['first_join'] = dict(counts={k: int(v) for k, v in first._merge.value_counts().items()},
                         left_only=first.loc[first._merge == 'left_only', 'name'].tolist(),
                         right_only=first.loc[first._merge == 'right_only', 'name'].tolist())

print('\n--- fix: fold New York City into New York, keep states, D.C., Puerto Rico and the U.S. ---')
d2 = deaths.copy()
d2['name'] = d2.name.replace({'New York City': 'New York'})
d2 = d2.groupby('name', as_index=False).deaths.sum()
p2 = pop[pop.SUMLEV.isin([10, 40])]
rates = d2.merge(p2, on='name', how='outer', validate='one_to_one', indicator=True)
print(rates._merge.value_counts().to_dict())
assert (rates._merge == 'both').all()
rates['crude'] = rates.deaths / rates['pop'] * 1e5
us = rates[rates.name == 'United States'].iloc[0]
pub = ratedata.NVSR_US[2019][0]
adj = us.crude * 365 / 364
print('U.S.: deaths %d, population %d, crude %.1f per 100,000; published %.1f; scaled to 365 days %.1f' % (
    us.deaths, us['pop'], us.crude, pub, adj))
# Murphy et al. (2024), NVSR 73(8), Table 1: 2,854,838 deaths of U.S. residents in 2019.
PUB_DEATHS = 2854838
print('published deaths over the same population: %.1f; weekly file has %d fewer; one day of deaths %.0f' % (
    PUB_DEATHS / us['pop'] * 1e5, PUB_DEATHS - us.deaths, us.deaths / 364))
st = rates[~rates.name.isin(['United States', 'Puerto Rico'])].sort_values('crude')
print('states + D.C.:', len(st))
print(st.head(3)[['name', 'deaths', 'pop', 'crude']].round(1).to_string())
print(st.tail(3)[['name', 'deaths', 'pop', 'crude']].round(1).to_string())
ny = rates[rates.name == 'New York'].iloc[0]
pr = rates[rates.name == 'Puerto Rico'].iloc[0]
print('New York (with NYC) %.1f; Puerto Rico %.1f' % (ny.crude, pr.crude))
sum_pop = int(st['pop'].sum())
print('states + D.C. population sum', sum_pop, 'equals U.S.:', sum_pop == int(us['pop']))
out['rates'] = dict(rows=len(rates), us_deaths=int(us.deaths), us_pop=int(us['pop']), us_crude=round(us.crude, 1),
                    published=pub, scaled=round(adj, 1),
                    lowest=[dict(name=r['name'], crude=round(r.crude, 1)) for _, r in st.head(3).iterrows()],
                    highest=[dict(name=r['name'], crude=round(r.crude, 1)) for _, r in st.tail(3).iloc[::-1].iterrows()],
                    ny=round(ny.crude, 1), pr=round(pr.crude, 1), states_pop=sum_pop)

print('\n=== Stacking two survey cycles ===')
di = ds.nhanes('DEMO_I.xpt')
dj = demo
only_i = sorted(set(di.columns) - set(dj.columns))
only_j = sorted(set(dj.columns) - set(di.columns))
both = pd.concat([di.assign(cycle='2015-2016'), dj.assign(cycle='2017-2018')], ignore_index=True)
print('DEMO_I', di.shape, 'DEMO_J', dj.shape, 'stacked', both.shape, 'only I', only_i, 'only J', only_j)
print('SEQN unique after stacking:', both.SEQN.is_unique)
print('DMDHRAGE missing in 2017-2018 rows:', int(both.loc[both.cycle == '2017-2018', 'DMDHRAGE'].isna().sum()))
inner = pd.concat([di, dj], join='inner', ignore_index=True)
print('join=inner keeps', inner.shape[1], 'columns')
cats = pd.cut(di.DMDHRAGE, [0, 19, 39, 59, 200], labels=[1, 2, 3, 4]).astype(float)
dist_i = cats.value_counts(normalize=True).sort_index()
dist_j = dj.DMDHRAGZ.value_counts(normalize=True).sort_index()
print('harmonized reference-person age, 2015-2016:', dist_i.round(3).to_dict(), ' 2017-2018:', dist_j.round(3).to_dict())
print('DMDHRAGE range', di.DMDHRAGE.min(), di.DMDHRAGE.max(), 'missing', int(di.DMDHRAGE.isna().sum()))
out['stack'] = dict(i=list(di.shape), j=list(dj.shape), stacked=list(both.shape), only_i=only_i, only_j=only_j,
                    inner_cols=inner.shape[1], dist_i={int(k): round(v, 3) for k, v in dist_i.items()},
                    dist_j={int(k): round(v, 3) for k, v in dist_j.items()})

print('\n=== Derived features ===')
b = bmx.dropna(subset=['BMXWT', 'BMXHT', 'BMXBMI'])
calc = b.BMXWT / (b.BMXHT / 100) ** 2
print('BMI recomputed for', len(b), 'people; largest difference %.4f; differ after rounding to 0.1: %d' % (
    (calc - b.BMXBMI).abs().max(), int((calc.round(1) != b.BMXBMI).sum())))
out['bmi_check'] = dict(n=len(b), maxdiff=round(float((calc - b.BMXBMI).abs().max()), 4),
                        mismatch=int((calc.round(1) != b.BMXBMI).sum()))
ad = demo[demo.RIDAGEYR >= 18]
bad = pd.cut(ad.RIDAGEYR, [18, 40, 60, 80])
good = pd.cut(ad.RIDAGEYR, [18, 40, 60, 81], right=False)
print('pd.cut [18,40,60,80] right-closed: missing', int(bad.isna().sum()), '(age 18:', int((ad.RIDAGEYR == 18).sum()), ')',
      'counts', bad.value_counts().sort_index().to_dict())
print('right=False [18,40),[40,60),[60,81):', good.value_counts().sort_index().to_dict())
out['cut'] = dict(dropped=int(bad.isna().sum()), age18=int((ad.RIDAGEYR == 18).sum()),
                  right_closed={str(k): int(v) for k, v in bad.value_counts().sort_index().items()},
                  left_closed={str(k): int(v) for k, v in good.value_counts().sort_index().items()})
aw = ad[['SEQN']].merge(bmx[['SEQN', 'BMXBMI']], on='SEQN').dropna()
ob = (aw.BMXBMI >= 30)
print('adults with BMI', len(aw), 'obese (BMI >= 30)', int(ob.sum()), '%.1f%%' % (100 * ob.mean()))
out['obese'] = dict(n=len(aw), obese=int(ob.sum()), pct=round(100 * ob.mean(), 1))

ds.save(SLUG, ds.jsonable(out))

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(x, nd):
    """Round half up from the exact binary value of x."""
    return float(Decimal(float(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('pandas', pd.__version__, 'numpy', np.__version__)
print('MergeError text under this version:', msg.splitlines()[0])

print('\n-- Worked problem 1: predicting the size of the many-to-many join --')
nL = wk.groupby('name').size()
nR = c21.groupby('NAME').size()
common = sorted(set(nL.index) & set(nR.index))
pred_rows = int(sum(int(nL[k]) * int(nR[k]) for k in common))
dsum = wk.groupby('name')['All  Cause'].sum()
pred_deaths = int(sum(int(dsum[k]) * int(nR[k]) for k in common))
print('matched names', len(common), 'predicted rows', pred_rows, 'predicted deaths', pred_deaths,
      'deaths of matched names', int(dsum[common].sum()), 'ratio to the true total %.1f' % (pred_deaths / int(wk['All  Cause'].sum())))
assert len(common) == 51 and pred_rows == len(blow) == 51 * 52 * 4644 == 12315888
assert pred_deaths == int(blow['All  Cause'].sum()) == 4644 * int(dsum[common].sum())
assert int(dsum[common].sum()) == 2845957 - 54052 == 2791905
wp1 = dict(ratio=rhu(pred_deaths / int(wk['All  Cause'].sum()), 0))
print(wp1)

print('\n-- Worked problem 2: where the 8,881 missing deaths went --')
usw = y[y['Jurisdiction of Occurrence'] == 'United States'].sort_values('MMWR Week')
first_wk, last_wk = usw.iloc[0], usw.iloc[-1]
print('first week ends', first_wk['Week Ending Date'], int(first_wk['All  Cause']), '; last week ends', last_wk['Week Ending Date'], int(last_wk['All  Cause']))
day_first, day_last = first_wk['All  Cause'] / 7, last_wk['All  Cause'] / 7
est_cal = int(us.deaths) - 2 * day_first + 3 * day_last
print('daily deaths: first week %.0f, last week %.0f; calendar-year estimate %.0f; short of the published total by %.0f' % (
    day_first, day_last, est_cal, PUB_DEATHS - est_cal))
wp2 = dict(day_first=rhu(day_first, 0), day_last=rhu(day_last, 0), cal=rhu(est_cal, 0), short=rhu(PUB_DEATHS - est_cal, 0),
           avg_day=rhu(int(us.deaths) / 364, 0))
print(wp2)

print('\n-- Worked problem 3: reconciling the two sets of age bins --')
n18, n40, n60 = (int((ad.RIDAGEYR == a).sum()) for a in (18, 40, 60))
rc = bad.value_counts().sort_index().tolist(); lc = good.value_counts().sort_index().tolist()
print('adults aged exactly 18, 40, 60:', n18, n40, n60)
assert lc[0] == rc[0] + n18 - n40 and lc[1] == rc[1] + n40 - n60 and lc[2] == rc[2] + n60
wp3 = dict(n18=n18, n40=n40, n60=n60)
print(wp3)
assert wp1 == dict(ratio=2266.0)
assert int(first_wk['All  Cause']) == 58305 and int(last_wk['All  Cause']) == 58466
assert wp2 == dict(day_first=8329.0, day_last=8352.0, cal=2854355.0, short=483.0, avg_day=7819.0)
assert rhu(100 * (PUB_DEATHS - est_cal) / PUB_DEATHS, 2) == 0.02
assert wp3 == dict(n18=144, n40=76, n60=141)
assert PUB_DEATHS - int(us.deaths) - 7819 == 1062
five = 0.02 * (2 * day_first + 3 * day_last)
print('2%% of the five daily counts: %.0f' % five)
assert rhu(five, -1) == 830
assert rhu(4644 * 2791905 / 5721228, 1) == 2266.2
inner_c = pd.concat([di.assign(cycle='a'), dj.assign(cycle='b')], join='inner', ignore_index=True)
print('inner concat with cycle:', inner_c.shape[1])
assert inner_c.shape[1] == 43 and both.shape[1] == 52
print('review checks passed')

print('\n== Revision checks (Dec 2026)')
import warnings  # noqa: E402

PD3 = int(pd.__version__.split('.')[0]) >= 3


def pct(a, b, nd=1):
    return rhu(100 * a / b, nd)


print('\n-- NHANES joins: counts, ages and keys --')
assert j['demo_bpx_left'] == dict(rows=9254, both=8704, left_only=550, right_only=0)
assert j['demo_bpx_inner']['rows'] == 8704
assert j['demo_whq_outer'] == dict(rows=9254, both=6161, left_only=3093, right_only=0)
assert j['whq_bmx_outer'] == dict(rows=9037, both=5828, right_only=2876, left_only=333)
assert j['bmx_not_whq_max_age'] == 15.0
whq_ages = demo.set_index('SEQN').loc[whq.SEQN, 'RIDAGEYR']
n16 = int((demo.RIDAGEYR >= 16).sum())
print('WHQ_J respondents aged', whq_ages.min(), 'to', whq_ages.max(), '; participants aged 16 and over:', n16)
assert whq_ages.min() == 16 and n16 == len(whq) == 6161
whq[['SEQN']].merge(bmx[['SEQN']], on='SEQN', how='outer', validate='one_to_one')  # passes: SEQN unique in both
for f in (demo, bpx, bmx, whq, di):
    assert f.SEQN.is_unique
print('SEQN unique in DEMO_J, BPX_J, BMX_J, WHQ_J and DEMO_I; every SEQN join above passes validate="one_to_one"')

print('\n-- Weekly file read with no options: counts as text (the check that catches it) --')
import distdata  # noqa: E402
raw = pd.read_csv(distdata.weekly_path())
raw19 = raw[raw['MMWR Year'] == 2019]
print('pd.read_csv with no options: All Cause dtype', raw['All  Cause'].dtype, '; first values', raw['All  Cause'].iloc[:2].tolist())
txt = raw19.groupby('Jurisdiction of Occurrence')['All  Cause'].sum()
print('groupby sum of the text column, United States:', repr(txt['United States'][:24]) + '...', 'length', len(txt['United States']))
assert not pd.api.types.is_numeric_dtype(raw['All  Cause'])   # the dtype check fires
assert isinstance(txt['United States'], str) and txt['United States'].startswith('58,305')
try:
    txt / 100.0
    div_err = None
except TypeError as e:
    div_err = type(e).__name__
print('dividing the summed text by a number raises', div_err)
assert div_err == 'TypeError'
fixed = pd.read_csv(distdata.weekly_path(), thousands=',')
assert pd.api.types.is_integer_dtype(fixed['All  Cause'])
assert int(fixed[(fixed['MMWR Year'] == 2019) & (fixed['Jurisdiction of Occurrence'] == 'United States')]['All  Cause'].sum()) == 2845957
print("thousands=',' gives", fixed['All  Cause'].dtype, 'and the same 2019 U.S. total, 2,845,957')

print('\n-- Weekly pattern and coverage of the national row --')
usw_rank = usw.set_index('MMWR Week')['All  Cause'].rank(ascending=False)
low = usw.sort_values('All  Cause').iloc[0]
print('rank of week 1 and week 52 among the 52 weeks:', int(usw_rank[1]), int(usw_rank[52]),
      '; lowest week ends', low['Week Ending Date'], int(low['All  Cause']))
assert int(usw_rank[1]) == 5 and int(usw_rank[52]) == 3
assert low['Week Ending Date'] == '08/24/2019' and int(low['All  Cause']) == 51024
nat = int(dsum['United States']); parts = int(dsum[common].sum()) + int(dsum['New York City'])
assert int(wk['All  Cause'].sum()) == 2 * nat + int(dsum['Puerto Rico']) == 5721228   # the weekly rows count the nation twice, plus Puerto Rico
print('national row', nat, '= 50 states + D.C. + New York City', parts, '; Puerto Rico not included')
assert nat == parts == 2845957 and int(dsum['New York City']) == 54052

print('\n-- Death rates: values on the page --')
assert out['first_join']['counts'] == {'both': 53, 'right_only': 4, 'left_only': 1}
assert len(pop) == 57 and len(deaths) == 54 and len(wk) == 2808 and out['blowup']['per_state'] == 4644
assert int(us.deaths) == 2845957 and int(us['pop']) == 328239523 == sum_pop
assert rhu(us.crude, 1) == 867.0 and pub == 869.7 and rhu(adj, 1) == 869.4
assert rhu(PUB_DEATHS / us['pop'] * 1e5, 1) == 869.7 and PUB_DEATHS - int(us.deaths) == 8881
assert pct(PUB_DEATHS - int(us.deaths), PUB_DEATHS) == 0.3
crude = rates.set_index('name').crude
want = {'Utah': 602.9, 'Alaska': 615.5, 'California': 680.2, 'Maine': 1102.4, 'Tennessee': 1105.7,
        'West Virginia': 1273.2, 'New York': 792.2, 'Puerto Rico': 917.9}
assert all(rhu(crude[k], 1) == v for k, v in want.items())
assert st.name.head(3).tolist() == ['Utah', 'Alaska', 'California']
assert st.name.tail(3).tolist() == ['Maine', 'Tennessee', 'West Virginia']
dj_ = rates.set_index('name').deaths
assert int(dj_['California']) == 268775 and int(dj_['West Virginia']) == 22817
tot57 = int(pop['pop'].sum()); pr_pop = int(pop.loc[pop.name == 'Puerto Rico', 'pop'].iloc[0])
print('sum over all 57 Census rows', tot57, '= 3 x U.S. + Puerto Rico:', tot57 == 3 * int(us['pop']) + pr_pop)
assert tot57 == 3 * int(us['pop']) + pr_pop   # nation, regions and states each count the 50 states and D.C. once
print('West Virginia over California: %.3f' % (crude['West Virginia'] / crude['California']))
assert 1.8 < crude['West Virginia'] / crude['California'] < 1.9

print('\n-- Age structure of the states (Census, 1 July 2020, Vintage 2021 file) --')
t20 = c21[(c21.SEX == 0) & (c21.ORIGIN == 0)]
sh65 = 100 * t20[t20.AGE >= 65].groupby('NAME').POPESTIMATE2020.sum() / t20.groupby('NAME').POPESTIMATE2020.sum()
cr51 = crude.drop(['United States', 'Puerto Rico']).reindex(sh65.index)
assert cr51.notna().all() and len(cr51) == 51
r_desc = sh65.rank(ascending=False)
six = {k: rhu(sh65[k], 1) for k in ['Utah', 'Alaska', 'California', 'Maine', 'Tennessee', 'West Virginia']}
print('share aged 65 and over, %:', six)
print('rank by share (1 = oldest): Maine', int(r_desc['Maine']), 'West Virginia', int(r_desc['West Virginia']),
      'Tennessee', int(r_desc['Tennessee']), '; from the youngest: Utah', int(sh65.rank()['Utah']),
      'Alaska', int(sh65.rank()['Alaska']), 'California', int(sh65.rank()['California']))
assert six == {'Utah': 11.4, 'Alaska': 12.8, 'California': 14.7, 'Maine': 21.2, 'Tennessee': 16.7, 'West Virginia': 20.4}
assert int(r_desc['Maine']) == 1 and int(r_desc['West Virginia']) == 3 and int(r_desc['Tennessee']) == 28
assert int(sh65.rank()['Utah']) == 1 and int(sh65.rank()['Alaska']) == 3 and int(sh65.rank()['California']) == 7
rho = float(np.corrcoef(cr51.rank(), sh65.rank())[0, 1])
print('Spearman rank correlation, crude rate 2019 against share 65+ 2020, 51 states and D.C.: %.4f' % rho)
assert rhu(rho, 2) == 0.50
try:
    from scipy.stats import spearmanr
    sp = spearmanr(cr51, sh65)
    print('scipy spearmanr: rho %.4f, two-sided p %.5f' % (sp.statistic, sp.pvalue))
    assert abs(sp.statistic - rho) < 1e-12 and sp.pvalue < 0.001 and rhu(sp.pvalue, 4) == 0.0002
except ImportError:
    print('scipy not installed: p-value not computed under this interpreter')

print('\n-- Stacking: shapes, columns and harmonized shares --')
assert list(di.shape) == [9971, 47] and list(dj.shape) == [9254, 46] and list(both.shape) == [19225, 52]
assert only_i == ['DMDHRAGE', 'DMDHRBR4', 'DMDHREDU', 'DMDHRMAR', 'DMDHSEDU']
assert only_j == ['DMDHRAGZ', 'DMDHREDZ', 'DMDHRMAZ', 'DMDHSEDZ'] and inner.shape[1] == 42
assert both.SEQN.is_unique and di.DMDHRAGE.min() == 18 and di.DMDHRAGE.max() == 80
assert int((di.DMDHRAGE == 80).sum()) == 392   # the codebook's top code: 80 = 80 years and over
assert dj.DMDHRAGZ.value_counts().sort_index().tolist() == [121, 3411, 3364, 2358]   # the codebook's counts (participants)
cnt_i = cats.value_counts().sort_index()
hi = [pct(v, len(di)) for v in cnt_i.tolist()]
hj = [pct(v, len(dj)) for v in dj.DMDHRAGZ.value_counts().sort_index().tolist()]
print('harmonized shares of participants, by household reference person age group, %:', hi, hj)
assert hi == [0.6, 40.1, 37.0, 22.3] and hj == [1.3, 36.9, 36.4, 25.5]

print('\n-- Derived features --')
assert out['bmi_check'] == dict(n=8005, maxdiff=0.05, mismatch=0)
assert len(ad) == 5856 and out['cut']['dropped'] == 144 and int(ad.RIDAGEYR.isna().sum()) == 0   # missing after binning 144, before 0
assert list(out['cut']['right_closed'].values()) == [1906, 1797, 2009]
assert list(out['cut']['left_closed'].values()) == [1974, 1732, 2150]
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always')
    pd.cut(ad.RIDAGEYR, [18, 40, 60, 80])
print('warnings raised by pd.cut while dropping the 144:', len(caught))
assert len(caught) == 0
il = pd.cut(ad.RIDAGEYR, [18, 40, 60, 80], include_lowest=True)
print('include_lowest=True:', {str(k): int(v) for k, v in il.value_counts().sort_index().items()})
assert il.value_counts().sort_index().tolist() == [2050, 1797, 2009] and str(il.cat.categories[0]) == '(17.999, 40.0]'
assert ad.RIDAGEYR.max() == 80 and int((ad.RIDAGEYR == 80).sum()) == 427   # 80 = 80 and over (codebook)
assert out['obese'] == dict(n=5434, obese=2236, pct=41.1) and pct(2236, 5434) == 41.1

print('\n-- pandas 3: anti joins and the longer MergeError --')
if PD3:
    la = deaths.merge(pop, on='name', how='left_anti').name.tolist()
    ra = deaths.merge(pop, on='name', how='right_anti').name.tolist()
    print("how='left_anti':", la, "; how='right_anti':", ra)
    assert la == ['New York City'] and sorted(ra) == ['Midwest Region', 'Northeast Region', 'South Region', 'West Region']
    assert 'Duplicates in right' in msg and 'Alabama' in msg
else:
    try:
        deaths.merge(pop, on='name', how='left_anti')
        anti_err = None
    except Exception as e:  # pandas 2.2.3: UnboundLocalError on these string keys (ValueError on integer keys)
        anti_err = type(e).__name__
    print("pandas", pd.__version__, "how='left_anti' raises", anti_err, "; the MergeError is one line")
    assert anti_err is not None
    assert msg == 'Merge keys are not unique in right dataset; not a many-to-one merge'
assert len(txt['United States']) == 312 == 52 * 6   # 52 five-digit weekly counts, each written with a comma
assert txt['United States'].startswith('58,30558,363')
print('revision checks passed')
