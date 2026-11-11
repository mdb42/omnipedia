"""Numbers for the wiki article types-of-numerical-data (MTH 645, Descriptive Statistics).

Data: descdata.nhanes_describe(), the 5,247 NHANES 2017-2018 adults with a systolic reading.
Prints: one adult's record; nominal (race and Hispanic origin codes, sex), ordinal (general
health; the 2017 ACC/AHA blood pressure categories), discrete (household size, top-coded at 7)
and continuous (systolic pressure, recorded in even mm Hg; age, top-coded at 80) summaries;
group comparisons of the general health codes under three order-preserving codings; ranks of a
small sample. No randomness except the seeded choice of the record and the small sample.
Writes data/types-of-numerical-data.json.

Run: python tools/experiments/applied-statistics/types-of-numerical-data.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descdata as dd  # noqa: E402
import statdata as sd  # noqa: E402

SLUG = 'types-of-numerical-data'
d = dd.nhanes_describe()
N = len(d)
print(f'=== {N} adults ===')

print('\n=== One record (seed 7, among adults with every variable present) ===')
full = d.dropna()
rec = full.iloc[np.random.default_rng(7).integers(len(full))]
print(rec.to_dict())
print('bp category:', dd.BPCAT[int(dd.bp_category(rec.sbp, rec.dbp))])

print('\n=== Nominal: race and Hispanic origin (RIDRETH3) ===')
vc = d.race.value_counts().sort_index()
for k, v in vc.items():
    print(f'  code {k} {dd.RACE[k]:<22} {v:5d}  {v / N:.4f}')
print(f'  mean of the codes = {d.race.mean():.3f}; median code = {d.race.median()}; mode = code {vc.idxmax()}')
alt = {1: 6, 2: 4, 3: 1, 4: 2, 6: 3, 7: 5}   # another labelling: by count, largest first
print(f'  relabelled by count (3->1, 4->2, 6->3, 2->4, 7->5, 1->6): mean = {d.race.map(alt).mean():.3f}')
women = (d.sex == 2).astype(int)
print(f'\n  sex: men {int((d.sex == 1).sum())}, women {int(women.sum())}; '
      f'mean of 0/1 indicator of female = {women.mean():.4f}')

print('\n=== Ordinal: general health (HUQ010) ===')
h = d.health.dropna().astype(int)
nh = len(h)
vc = h.value_counts().sort_index()
cum = 0
for k, v in vc.items():
    cum += v
    print(f'  {k} {dd.HEALTH[k]:<10} {v:5d}  {v / nh:.4f}  cum {cum / nh:.4f}')
print(f'  n = {nh} (missing {N - nh}); median = {h.median()} ({dd.HEALTH[int(h.median())]}); '
      f'mean code = {h.mean():.3f}')
codings = {'1,2,3,4,5': [1, 2, 3, 4, 5], '1,2,3,4,10': [1, 2, 3, 4, 10], '-5,2,3,4,5': [-5, 2, 3, 4, 5]}
# Two pairs of age groups: 18-39 vs 60+ (cumulative shares never cross) and 60-69 vs 70+ (they
# cross: the older group has more adults at the top three ratings and more at "poor").
groups = {'Age 18-39': d.age <= 39, 'Age 60+': d.age >= 60,
          'Age 60-69': (d.age >= 60) & (d.age <= 69), 'Age 70+': d.age >= 70}
table = {}
for g, mask in groups.items():
    x = d.health[mask].dropna().astype(int)
    p = np.array([(x == c).mean() for c in range(1, 6)])
    row = {'n': int(len(x)), 'p': p.round(4).tolist(), 'median': float(np.median(x)),
           'cum': np.cumsum(p).round(4).tolist()}
    for cn, c in codings.items():
        row[cn] = float((p * np.array(c)).sum())
    table[g] = row
    print(f'  {g:<22} n={len(x):5d} p={np.round(p, 3)} cum={np.round(np.cumsum(p), 3)} median={np.median(x)} '
          + ' '.join(f'[{cn}] {row[cn]:.3f}' for cn in codings))
print('  (higher mean = worse health under every coding, since codes increase toward Poor)')

print('\n=== Ordinal: 2017 ACC/AHA blood pressure category (measured pressures, one visit) ===')
cat = dd.bp_category(d.sbp, d.dbp)
cum = 0
bpcat = []
for k in range(4):
    v = int((cat == k).sum())
    cum += v
    bpcat.append(v)
    print(f'  {dd.BPCAT[k]:<9} {v:5d}  {v / N:.4f}  cum {cum / N:.4f}')
print(f'  median category: {dd.BPCAT[int(np.median(cat))]}')

print('\n=== Discrete: household size (DMDHHSIZ, 7 = 7 or more) ===')
vc = d.hhsize.value_counts().sort_index()
for k, v in vc.items():
    print(f'  {k} {v:5d}  {v / N:.4f}')
print(f'  mean = {d.hhsize.mean():.3f}, median = {d.hhsize.median()}, mode = {vc.idxmax()}, '
      f'share coded 7 = {(d.hhsize == 7).mean():.4f}')

print('\n=== Continuous, as recorded ===')
r = d[['sbp1', 'sbp2', 'sbp3']].stack()
print(f'  systolic readings: {len(r)}, odd values: {int((r % 2 != 0).sum())}, distinct readings: {r.nunique()}, '
      f'min {r.min()}, max {r.max()}')
print(f'  distinct values of the mean of the readings: {d.sbp.nunique()}')
print(f'  age: coded 80 = {(d.age == 80).sum()} ({(d.age == 80).mean():.4f}); mean age = {d.age.mean():.2f}, '
      f'median = {d.age.median()}')
print(f'  if every adult coded 80 were 85: mean age = {(d.age.where(d.age < 80, 85)).mean():.2f}, '
      f'median = {d.age.where(d.age < 80, 85).median()}')
ht = d.height.dropna()
print(f'  height: n = {len(ht)}, recorded to {sorted(set((ht * 10 % 10).round().astype(int)))[:10]} tenths; '
      f'min {ht.min()}, max {ht.max()}')

print('\n=== Ranks of a small sample (seed 3, 8 adults) ===')
x = np.random.default_rng(3).choice(d.sbp.values, 8, replace=False)
print('  values:', np.round(x, 1).tolist())
print('  ranks :', sd.midranks(x).tolist())

sd.save(SLUG, {'race': {int(k): int(v) for k, v in d.race.value_counts().sort_index().items()},
               'health': {int(k): int(v) for k, v in h.value_counts().sort_index().items()},
               'bpcat': bpcat,
               'hhsize': {int(k): int(v) for k, v in d.hhsize.value_counts().sort_index().items()},
               'groups': table})
