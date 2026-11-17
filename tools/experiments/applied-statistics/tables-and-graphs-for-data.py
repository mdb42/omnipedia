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

print('\n== Reference pass (Nov 2026)')
# Tukey's fences for a normal distribution, in standard deviations.
print(f'  normal quartile {zq:.4f}, IQR {2 * zq:.4f}, fence {zq + 3 * zq:.4f}, share beyond both '
      f'{share_out:.4f}, expected among {N}: {share_out * N:.1f}')
assert round(zq, 4) == 0.6745 and round(2 * zq, 3) == 1.349 and round(4 * zq, 3) == 2.698
assert round(share_out, 4) == 0.0070 and round(share_out * N, 1) == 36.6
# The density scale: areas sum to 1 for the unequal classes.
dens = uc / N / np.diff(ue)
assert np.round(dens * 10, 4).tolist() == [0.0156, 0.1542, 0.2201, 0.2169, 0.1500, 0.0852, 0.0604, 0.0083]
assert round(dens[0] * 30, 4) == 0.0467                       # area of the first bar = its share# The correlation coefficient from its definition, and its invariance under changes of units.
ag = d.age.to_numpy(float)
r_def = ((ag - ag.mean()) * (x - x.mean())).sum() / math.sqrt(((ag - ag.mean()) ** 2).sum()
                                                               * ((x - x.mean()) ** 2).sum())
r_units = np.corrcoef(12 * ag, 0.133322 * x)[0, 1]
print(f'  r from the definition {r_def:.4f}; with age in months and pressure in kPa {r_units:.4f}')
assert abs(r_def - r) < 1e-12 and abs(r_units - r) < 1e-12 and round(r, 3) == 0.487
# A reversed scale changes the sign of r and keeps its size.
assert abs(np.corrcoef(100 - ag, x)[0, 1] + r) < 1e-12 and abs(np.corrcoef(100 - ag, -x)[0, 1] - r) < 1e-12
# The truncated axis: the ratio of the visible bars equals the true ratio only at baseline 0.
pmr, pwr = 0.5856, 0.5108
assert round(pm, 4) == pmr and round(pw, 4) == pwr
for b_, want in ((0.50, 7.93), (0.40, 1.68), (0.25, 1.29), (0.0, 1.15)):
    assert round((pmr - b_) / (pwr - b_), 2) == want

print('  Worked problems')
# Problem 1: serum cotinine, smokers and nonsmokers (exercise in the course text, chapter 2).
smk = np.array([78, 133, 142, 206, 197, 220, 151, 412])
non = np.array([3300, 72, 23, 15, 7, 8, 9, 11])
lab = ['0-13', '14-49', '50-99', '100-149', '150-199', '200-249', '250-299', '300+']
width = np.array([14, 36, 50, 50, 50, 50, 50, np.nan])
assert smk.sum() == 1539 and non.sum() == 3445
rs, rn = smk / smk.sum(), non / non.sum()
for l_, a_, b_, w_ in zip(lab, rs, rn, width):
    print(f'    {l_:>8}: smokers {a_:.4f} nonsmokers {b_:.4f}; per 50 ng/ml: '
          f'{a_ * 50 / w_:.4f} {b_ * 50 / w_:.4f}')
assert np.round(rs, 4).tolist() == [0.0507, 0.0864, 0.0923, 0.1339, 0.1280, 0.1429, 0.0981, 0.2677]
assert np.round(rn, 4).tolist() == [0.9579, 0.0209, 0.0067, 0.0044, 0.0020, 0.0023, 0.0026, 0.0032]
assert np.round(rs[:2] * 50 / width[:2], 4).tolist() == [0.1810, 0.1200]
assert np.round(rn[:2] * 50 / width[:2], 4).tolist() == [3.4211, 0.0290]
cs, cn_ = np.cumsum(smk), np.cumsum(non)
print(f'    smokers cumulative {cs.tolist()}, half = {smk.sum() / 2}; nonsmokers at 14 or more: '
      f'{non[1:].sum()} ({non[1:].sum() / non.sum():.4f}); at 100 or more: {non[3:].sum()} '
      f'({non[3:].sum() / non.sum():.4f}); smokers at 0-13: {rs[0]:.4f}; smokers below 100: {cs[2] / smk.sum():.4f}')
assert cs[4] < smk.sum() / 2 < cs[5]                      # the middle smoker is in 200-249
assert non[1:].sum() == 145 and non[3:].sum() == 50
assert round(non[1:].sum() / non.sum(), 4) == 0.0421 and round(cs[2] / smk.sum(), 4) == 0.2294

# Problem 2: the ECDF and the frequency table between 120 and 140 mm Hg.
F120, F140 = (x <= 120).mean(), (x <= 140).mean()
at120, at140 = int((x == 120).sum()), int((x == 140).sum())
in_table = int(cnt[5] + cnt[6])
print(f'  problem 2: F(140) - F(120) = {F140 - F120:.4f} ({int(((x > 120) & (x <= 140)).sum())} adults); '
      f'classes [120, 140): {in_table} ({in_table / N:.4f}); exactly 120: {at120}; exactly 140: {at140}')
assert round(F120, 4) == 0.4324 and round(F140, 4) == 0.7951
assert in_table == 1138 + 787 and int(((x > 120) & (x <= 140)).sum()) == in_table - at120 + at140
assert round(F140 - F120, 4) == 0.3627 and round(in_table / N, 4) == 0.3669

# Problem 3: bin rules for the adults aged 60 and over.
y = x[(d.age >= 60).to_numpy()]
n60 = len(y)
q1o, q3o = np.percentile(y, [25, 75])
k_s = 1 + math.log2(n60)
h_f = 2 * (q3o - q1o) / n60 ** (1 / 3)
rng60 = y.max() - y.min()
print(f'  problem 3: n = {n60}, 1 + log2 n = {k_s:.2f} -> {math.ceil(k_s)} bins of width '
      f'{rng60 / math.ceil(k_s):.2f}; range {y.min():.1f} to {y.max():.1f} ({rng60:.1f}); IQR {q3o - q1o:.2f}; '
      f'n^(1/3) = {n60 ** (1 / 3):.3f}; FD h = {h_f:.2f} -> {math.ceil(rng60 / h_f)} bins')
assert n60 == 1923 and math.ceil(k_s) == 12 and round(k_s, 2) == 11.91
assert len(np.histogram_bin_edges(y, 'sturges')) - 1 == 12
assert len(np.histogram_bin_edges(y, 'fd')) - 1 == math.ceil(rng60 / h_f)

# Problem 4: the baseline at which the men's bar looks twice the women's.
b2 = 2 * pwr - pmr
print(f'  problem 4: baseline {b2:.4f}: visible bars {pmr - b2:.4f} and {pwr - b2:.4f}, '
      f'ratio {(pmr - b2) / (pwr - b2):.2f}; for a ratio of 1.5: {(1.5 * pwr - pmr) / 0.5:.4f}')
assert abs((pmr - b2) / (pwr - b2) - 2) < 1e-9 and round(b2, 4) == 0.4360
b15 = (1.5 * pwr - pmr) / 0.5
assert abs((pmr - b15) / (pwr - b15) - 1.5) < 1e-9
