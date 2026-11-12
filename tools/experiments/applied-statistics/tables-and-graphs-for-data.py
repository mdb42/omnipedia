"""Numbers for the wiki article tables-and-graphs-for-data (MTH 645, Descriptive Statistics).

Data: descdata.nhanes_describe() (5,247 NHANES 2017-2018 adults with a systolic reading) and,
for the hypertension bar chart, proportions.nhanes_bp_status() (5,182 nonpregnant adults, the
population of the Inference on Proportions unit).
Prints: the frequency table of systolic pressure in 10 mm Hg classes; bin counts from the
Sturges, Freedman-Diaconis and Scott rules; a table with unequal classes on the frequency and
density scales; relative frequencies for three age groups; box plot statistics (quartiles by
numpy's default method, fences, whisker ends, points outside); points of the empirical
distribution function; the correlation of systolic pressure with age; mean pressure by year
of age; hypertension prevalence by sex and the bar-height ratio on a truncated axis.
No randomness. Writes data/tables-and-graphs-for-data.json for the figure script.

Run: python tools/experiments/applied-statistics/tables-and-graphs-for-data.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descdata as dd  # noqa: E402
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'tables-and-graphs-for-data'
d = dd.nhanes_describe()
x = d.sbp.to_numpy()
N = len(x)
out = {}

print('=== Frequency table, systolic pressure, classes [a, a + 10) ===')
edges = np.arange(70, 250, 10)
cnt, _ = np.histogram(x, edges)
cum = np.cumsum(cnt)
for a, c, cc in zip(edges[:-1], cnt, cum):
    print(f'  {a:3d} to <{a + 10:3d}: {c:5d}  {c / N:.4f}  cum {cc:5d} {cc / N:.4f}')
print(f'  total {cnt.sum()}')
print(f'  values exactly on a multiple of 10: {int((x % 10 == 0).sum())}')
out['freq'] = {'edges': edges.tolist(), 'counts': cnt.tolist()}

print('\n=== Bin rules ===')
q1, q3 = np.percentile(x, [25, 75])
iqr = q3 - q1
rng_ = x.max() - x.min()
k_st = math.log2(N) + 1
h_fd = 2 * iqr / N ** (1 / 3)
h_sc = x.std() * (24 * math.sqrt(math.pi) / N) ** (1 / 3)
print(f'  n = {N}, range = {x.min():.1f} to {x.max():.1f} ({rng_:.1f}), IQR = {iqr:.2f}, SD = {x.std():.2f}')
print(f'  Sturges: 1 + log2(n) = {k_st:.2f} -> {math.ceil(k_st)} bins of width {rng_ / math.ceil(k_st):.2f}; '
      f'1 + 3.322 log10(n) = {1 + 3.322 * math.log10(N):.2f}')
print(f'  Freedman-Diaconis: h = 2 IQR / n^(1/3) = {h_fd:.2f} -> {math.ceil(rng_ / h_fd)} bins')
print(f'  Scott: h = {h_sc:.2f} -> {math.ceil(rng_ / h_sc)} bins')
for rule in ('sturges', 'fd', 'scott', 'auto'):
    e = np.histogram_bin_edges(x, rule)
    print(f'  numpy {rule}: {len(e) - 1} bins, width {e[1] - e[0]:.2f}')
hists = {}
for name, nb in (('5', 5), ('sturges', 'sturges'), ('fd', 'fd'), ('200', 200)):
    c, e = np.histogram(x, nb)
    hists[name] = {'edges': e.tolist(), 'counts': c.tolist()}
out['hists'] = hists

print('\n=== Unequal classes ===')
ue = np.array([70, 100, 110, 120, 130, 140, 150, 160, 240])
uc, _ = np.histogram(x, ue)
for a, b, c in zip(ue[:-1], ue[1:], uc):
    print(f'  {a:3d} to <{b:3d} width {b - a:3d}: count {c:5d}  rel {c / N:.4f}  density per 10 mm Hg '
          f'{c / N / (b - a) * 10:.4f}')
out['unequal'] = {'edges': ue.tolist(), 'counts': uc.tolist()}

print('\n=== Age groups ===')
groups = [('18 to 39', (d.age >= 18) & (d.age <= 39)), ('40 to 59', (d.age >= 40) & (d.age <= 59)),
          ('60 and over', d.age >= 60)]
gstats = {}
flagged = 0
for g, mask in groups:
    y = x[mask.to_numpy()]
    c, _ = np.histogram(y, edges)
    q1, med, q3 = np.percentile(y, [25, 50, 75])
    iq = q3 - q1
    lo_f, hi_f = q1 - 1.5 * iq, q3 + 1.5 * iq
    lo_w, hi_w = y[y >= lo_f].min(), y[y <= hi_f].max()
    n_out_lo, n_out_hi = int((y < lo_f).sum()), int((y > hi_f).sum())
    print(f'  {g}: n = {len(y)}, mean {y.mean():.2f}, Q1 {q1:.2f}, median {med:.2f}, Q3 {q3:.2f}, IQR {iq:.2f}, '
          f'fences [{lo_f:.2f}, {hi_f:.2f}], whiskers [{lo_w:.1f}, {hi_w:.1f}], beyond fences: {n_out_lo} low, '
          f'{n_out_hi} high, min {y.min():.1f}, max {y.max():.1f}')
    print('    rel freq by class:', np.round(c / len(y), 4).tolist())
    print(f'    share in [100, 120): {((y >= 100) & (y < 120)).mean():.4f}; share >= 150: {(y >= 150).mean():.4f}')
    flagged += n_out_lo + n_out_hi
    gstats[g] = {'n': int(len(y)), 'rel': (c / len(y)).tolist(), 'q1': q1, 'med': med, 'q3': q3,
                 'lo_w': float(lo_w), 'hi_w': float(hi_w),
                 'outliers': np.sort(y[(y < lo_f) | (y > hi_f)]).tolist(), 'mean': float(y.mean())}
out['groups'] = gstats
print(f'  flagged in the three groups together: {flagged}')
zq = sd.z(0.75)
print(f'  normal: Q3 = {zq:.4f} sigma, fence = {zq + 1.5 * 2 * zq:.4f} sigma, '
      f'share beyond the fences = {2 * (1 - sd.N01.cdf(zq + 3 * zq)):.4f}')
q1, med, q3 = np.percentile(x, [25, 50, 75])
iq = q3 - q1
print(f'  all adults: Q1 {q1:.2f}, median {med:.2f}, Q3 {q3:.2f}, IQR {iq:.2f}, upper fence {q3 + 1.5 * iq:.2f}, '
      f'beyond: {int((x > q3 + 1.5 * iq).sum())} high, {int((x < q1 - 1.5 * iq).sum())} low')
share_out = 2 * (1 - sd.N01.cdf(zq + 3 * zq))
print(f'  expected beyond the fences if the {len(x)} pressures were normal: {share_out * len(x):.1f}; '
      f'observed {int(((x > q3 + 1.5 * iq) | (x < q1 - 1.5 * iq)).sum())}')

print('\n=== Empirical distribution function ===')
xs = np.sort(x)
for v in (110, 120, 130, 140, 160, 180):
    print(f'  F({v}) = share <= {v}: {(x <= v).mean():.4f}')
out['ecdf_x'] = np.unique(xs).tolist()
out['ecdf_y'] = [float((x <= v).mean()) for v in np.unique(xs)]
out['all_q'] = [q1, med, q3]

print('\n=== Scatter: systolic pressure and age ===')
r = np.corrcoef(d.age, x)[0, 1]
print(f'  correlation r = {r:.3f}')
out['scatter'] = {'age': d.age.tolist(), 'sbp': x.tolist()}

print('\n=== Mean systolic pressure by year of age ===')
byage = d.groupby('age').sbp.agg(['mean', 'size'])
print(f'  ages {byage.index.min()} to {byage.index.max()}; group sizes {byage["size"].min()} to {byage["size"].max()} '
      f'(age 80 coded group: {byage.loc[80, "size"]})')
for a in (18, 30, 40, 50, 60, 70, 79, 80):
    print(f'  age {a}: mean {byage.loc[a, "mean"]:.2f} (n = {byage.loc[a, "size"]})')
out['byage'] = {'age': byage.index.tolist(), 'mean': byage['mean'].tolist(), 'n': byage['size'].tolist()}
dec = d.assign(dec=(d.age // 10) * 10).groupby('dec').sbp.mean()
print('  by decade:', {int(k): round(v, 2) for k, v in dec.items()})

print('\n=== Hypertension by sex (Inference on Proportions population) ===')
b = pr.nhanes_bp_status()
pm, pw = b.htn[b.sex == 1].mean(), b.htn[b.sex == 2].mean()
print(f'  men {pm:.4f} (n {int((b.sex == 1).sum())}), women {pw:.4f} (n {int((b.sex == 2).sum())}), ratio {pm / pw:.3f}')
base = 0.50
print(f'  bars from {base}: heights {pm - base:.4f} and {pw - base:.4f}, ratio {(pm - base) / (pw - base):.2f}')
for base2 in (0.40, 0.25):
    print(f'  bars from {base2}: heights {pm - base2:.4f} and {pw - base2:.4f}, ratio {(pm - base2) / (pw - base2):.2f}')
out['htn'] = {'men': pm, 'women': pw}

print('\n=== Categorical counts for bar charts ===')
out['race'] = {dd.RACE[int(k)]: int(v) for k, v in d.race.value_counts().items()}
out['health'] = [int((d.health == k).sum()) for k in range(1, 6)]
print(out['race'], out['health'])
sd.save(SLUG, out)
