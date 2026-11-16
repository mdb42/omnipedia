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
# another labelling: by count, largest first (1819, 1220, 744, 707, 479, 278), built from the counts
alt = {int(k): i + 1 for i, k in enumerate(vc.sort_values(ascending=False).index)}
print('  relabelled by count (' + ', '.join(f'{k}->{v}' for k, v in alt.items())
      + f'): mean = {d.race.map(alt).mean():.3f}')
assert alt == {3: 1, 4: 2, 6: 3, 1: 4, 2: 5, 7: 6} and round(d.race.map(alt).mean(), 3) == 2.550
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

print('\n== Reference pass (Nov 2026)')
# Example (one code changed): code 7 written as 70.
m70 = d.race.replace(7, 70).mean()
print(f'  race codes with 70 in place of 7: mean {m70:.3f} (was {d.race.mean():.3f}); '
      f'rise = 63 x 278 / {N} = {63 * 278 / N:.3f}')
assert round(m70, 3) == 6.847 and round(d.race.mean(), 3) == 3.509 and round(63 * 278 / N, 3) == 3.338
assert d.race.replace(7, 70).value_counts().max() == 1819

# The proposition checked on the four groups and three codings: mean_A - mean_B = -sum g_k delta_k.


def _shares(mask):
    v = d.health[mask].dropna().astype(int)
    return np.array([(v == c).mean() for c in range(1, 6)])


pY, pO = _shares(groups['Age 18-39']), _shares(groups['Age 60+'])
pA, pB = _shares(groups['Age 60-69']), _shares(groups['Age 70+'])
for (a_, b_) in ((pY, pO), (pA, pB)):
    dl = (np.cumsum(a_) - np.cumsum(b_))[:4]
    for c in codings.values():
        c = np.array(c, float)
        assert abs(((a_ - b_) * c).sum() + (np.diff(c) * dl).sum()) < 1e-12
dYO = (np.cumsum(pY) - np.cumsum(pO))[:4]
print('  18-39 minus 60+, cumulative share differences:', np.round(dYO, 4).tolist())
assert (dYO > 0).all()
assert all(row['median'] == 3.0 for row in table.values())   # all four groups: median "Good"

print('  Worked problems')
# Problem 2: codes 1, 2, 3, 4, c for the two older groups (A = 60-69, B = 70+).
dAB = (np.cumsum(pA) - np.cumsum(pB))[:4]
print('  problem 2: cumulative shares 60-69', np.round(np.cumsum(pA)[:4], 4).tolist(),
      '70+', np.round(np.cumsum(pB)[:4], 4).tolist())
print('    delta_k =', np.round(dAB, 4).tolist(), f'; sum of first three {dAB[:3].sum():.4f}')
assert (dAB[:3] < 0).all() and dAB[3] > 0
G = -dAB[:3].sum() / dAB[3]
cstar = 4 + G
print(f'    gap G at which the means tie = {G:.3f}; code for Poor c* = {cstar:.3f}')
for c5, sign in ((5, 1), (6, 1), (7, -1), (10, -1)):
    c = np.array([1, 2, 3, 4, c5], float)
    diff = ((pA - pB) * c).sum()
    print(f'    Poor = {c5}: mean 60-69 {(pA * c).sum():.3f}, mean 70+ {(pB * c).sum():.3f}, difference {diff:+.4f}')
    assert np.sign(diff) == sign
assert round(cstar, 3) == 6.931 and round(G, 3) == 2.931 and round(0.0579 / 0.0198, 2) == 2.92
assert np.round(dAB, 4).tolist() == [-0.0018, -0.0456, -0.0105, 0.0198] and round(-dAB[:3].sum(), 4) == 0.0579
assert np.round(np.cumsum(pA)[:4], 4).tolist() == [0.0725, 0.2870, 0.6846, 0.9510]
assert np.round(np.cumsum(pB)[:4], 4).tolist() == [0.0743, 0.3326, 0.6951, 0.9313]
assert [round(float(((pA - pB) * np.array([1, 2, 3, 4, c5])).sum()), 4) for c5 in (5, 6, 7, 10)] == \
    [0.0382, 0.0184, -0.0014, -0.0607]

# Problem 3: midranks with ties (the eight pressures rounded to whole mm Hg).
x0 = np.round(x)
r0 = sd.midranks(x0)
print('  problem 3: values', x0.astype(int).tolist(), 'midranks', r0.tolist(), 'sum', r0.sum())
assert x0.astype(int).tolist() == [120, 105, 124, 117, 117, 125, 119, 134]
assert r0.tolist() == [5.0, 1.0, 6.0, 2.5, 2.5, 7.0, 4.0, 8.0] and r0.sum() == 8 * 9 / 2
# Example (ranks under a change of scale or a wild value)
y0 = x.copy()
y0[np.argmax(y0)] *= 10
assert sd.midranks(x * 0.133322).tolist() == sd.midranks(x).tolist() == sd.midranks(y0).tolist()

# Problem 4: top-coded household size.
mean_h = d.hhsize.mean()
n7 = int((d.hhsize == 7).sum())
for true_mean in (8, 10):
    print(f'  problem 4: if the {n7} top-coded households averaged {true_mean}: mean = '
          f'{mean_h + n7 * (true_mean - 7) / N:.3f}')
need = 7 + (3.5 - mean_h) * N / n7
print(f'    average true size needed for a mean of 3.5: {need:.2f}; sum of sizes {d.hhsize.sum()}')
assert n7 == 235 and round(need, 2) == 14.86 and round(mean_h, 3) == 3.148 and round(n7 / N, 3) == 0.045
assert round(mean_h + n7 / N, 3) == 3.193 and round(mean_h + 3 * n7 / N, 3) == 3.282
below3, above3 = int((d.hhsize < 3).sum()), int((d.hhsize > 3).sum())
print(f'    adults in households below 3: {below3}; of 3: {int((d.hhsize == 3).sum())}; above 3: {above3}; '
      f'half of {N} = {N / 2}')
assert below3 < N / 2 < below3 + int((d.hhsize == 3).sum())
assert below3 == 2330 and int((d.hhsize == 3).sum()) == 977
assert int(women.sum()) == 2700 and round(women.mean(), 4) == 0.5146
