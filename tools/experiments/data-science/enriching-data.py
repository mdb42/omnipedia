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
