"""Numbers for the wiki article measures-of-center-and-spread (MTH 645, Descriptive Statistics).

Data: descdata.nhanes_describe(), the 5,247 NHANES 2017-2018 adults with a systolic reading,
treated as a finite population.
Prints: a sample of 11 adults (seed 11) worked by hand: mean, deviations, median, variance and
standard deviation, range, quartiles by several published methods; the same with a twelfth
adult; the effect of one recording error; population summaries of systolic pressure, BMI,
men's height and household size (mean, median, trimmed means, SD, IQR, MAD, skewness); the
mean and standard deviation from the grouped frequency table; how range, IQR and SD of samples
change with sample size (30 seeds); shares within 1, 2, 3 SD against the normal and Chebyshev
figures; the effect of a change of units; software defaults for the standard deviation.
Writes data/measures-of-center-and-spread.json for the figure script.

Run: python tools/experiments/applied-statistics/measures-of-center-and-spread.py
"""
import math
import os
import statistics
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descdata as dd  # noqa: E402
import statdata as sd  # noqa: E402

SLUG = 'measures-of-center-and-spread'
d = dd.nhanes_describe()
pop = d.sbp.to_numpy()
N = len(pop)
out = {}


def quartiles(y):
    """Lower and upper quartiles by several methods."""
    y = np.sort(np.asarray(y, float))
    n = len(y)
    res = {}
    for m in ('weibull', 'linear', 'median_unbiased', 'inverted_cdf'):
        res[m] = tuple(float(v) for v in np.percentile(y, [25, 75], method=m))
    h = n // 2
    if n % 2:
        lo_ex, hi_ex = y[:h], y[h + 1:]     # halves without the median
        lo_in, hi_in = y[:h + 1], y[h:]     # halves with the median (Tukey's hinges)
    else:
        lo_ex = lo_in = y[:h]
        hi_ex = hi_in = y[h:]
    res['halves, median excluded'] = (float(np.median(lo_ex)), float(np.median(hi_ex)))
    res['halves, median included (hinges)'] = (float(np.median(lo_in)), float(np.median(hi_in)))
    return res


print('=== A sample of 11 adults (seed 11, without replacement) ===')
x = np.round(np.random.default_rng(11).choice(pop, 11, replace=False), 1)
print('  in drawn order:', x.tolist())
xs = np.sort(x)
print('  sorted       :', xs.tolist())
n = len(x)
xbar = x.mean()
dev = x - xbar
print(f'  n = {n}, sum = {x.sum():.1f}, mean = {xbar:.4f}')
print('  deviations   :', np.round(dev, 2).tolist(), f'sum = {dev.sum():.2e}')
print('  squared devs :', np.round(dev ** 2, 2).tolist(), f'sum = {(dev ** 2).sum():.4f}')
s2 = (dev ** 2).sum() / (n - 1)
print(f'  s^2 = {s2:.4f}, s = {math.sqrt(s2):.4f}; divisor n: {(dev ** 2).sum() / n:.4f}, '
      f'sqrt {math.sqrt((dev ** 2).sum() / n):.4f}')
print(f'  shortcut: sum x^2 = {(x ** 2).sum():.2f}, n xbar^2 = {n * xbar ** 2:.2f}, '
      f'difference = {(x ** 2).sum() - n * xbar ** 2:.4f}')
print(f'  median = {np.median(x)}, range = {x.max() - x.min():.1f} ({x.min()} to {x.max()})')
for k, v in quartiles(x).items():
    print(f'  quartiles {k:<34}: Q1 = {v[0]:.3f}, Q3 = {v[1]:.3f}, IQR = {v[1] - v[0]:.3f}')
print(f'  mean absolute deviation from mean = {np.abs(dev).mean():.4f}; '
      f'MAD (median |x - median|) = {np.median(np.abs(x - np.median(x))):.2f}')
out['sample'] = x.tolist()

# sums of squared and absolute deviations as functions of c, for the figure
cgrid = np.linspace(xs[0] - 5, xs[-1] + 5, 801)
sq = [float(((x - c) ** 2).sum()) for c in cgrid]
ab = [float(np.abs(x - c).sum()) for c in cgrid]
out['ssd'] = {'c': cgrid.tolist(), 'sq': sq, 'ab': ab, 'mean': float(xbar), 'median': float(np.median(x))}
print(f'  sum of squares at mean {((x - xbar) ** 2).sum():.2f}, at median {((x - np.median(x)) ** 2).sum():.2f}')
print(f'  sum |x - c| at median {np.abs(x - np.median(x)).sum():.2f}, at mean {np.abs(x - xbar).sum():.2f}')

print('\n=== Twelfth adult (seed 12) ===')
x12v = float(np.round(np.random.default_rng(12).choice(pop), 1))
x12 = np.append(x, x12v)
print(f'  added {x12v}; sorted: {np.sort(x12).tolist()}')
print(f'  mean = {x12.mean():.4f}, median = {np.median(x12)}, s = {x12.std(ddof=1):.4f}')
for k, v in quartiles(x12).items():
    print(f'  quartiles {k:<34}: Q1 = {v[0]:.3f}, Q3 = {v[1]:.3f}, IQR = {v[1] - v[0]:.3f}')

print('\n=== One recording error: the largest value entered with an extra digit ===')
y = x.copy()
i = int(np.argmax(y))
y[i] = y[i] * 10
print(f'  {x[i]} -> {y[i]}')
for name, z in (('correct', x), ('error', y)):
    q1, q3 = np.percentile(z, [25, 75])
    print(f'  {name:<8} mean {z.mean():.2f}, median {np.median(z):.2f}, trimmed mean (drop 1 each end) '
          f'{np.mean(np.sort(z)[1:-1]):.2f}, s {z.std(ddof=1):.2f}, IQR {q3 - q1:.2f}, range {z.max() - z.min():.1f}')

print('\n=== Population summaries ===')
summ = {}
for name, v in (('sbp', pop), ('bmi', d.bmi.dropna().to_numpy()),
                ('men height', d.height[d.sex == 1].dropna().to_numpy()),
                ('hhsize', d.hhsize.to_numpy().astype(float))):
    m, sdv = v.mean(), v.std()
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    g1 = ((v - m) ** 3).mean() / sdv ** 3
    galton = (q1 + q3 - 2 * med) / (q3 - q1) if q3 > q1 else float('nan')
    sv = np.sort(v)
    k5, k10 = int(0.05 * len(v)), int(0.10 * len(v))
    tm5, tm10 = sv[k5:len(v) - k5].mean(), sv[k10:len(v) - k10].mean()
    mad = np.median(np.abs(v - med))
    within = [float((np.abs(v - m) <= k * sdv).mean()) for k in (1, 2, 3)]
    summ[name] = {'n': len(v), 'mean': m, 'median': med, 'sd': sdv, 'q1': q1, 'q3': q3, 'within': within,
                  'values': v.tolist() if name in ('men height', 'sbp') else None}
    print(f'  {name}: n {len(v)}, mean {m:.2f}, median {med:.2f}, 5% trimmed {tm5:.2f}, 10% trimmed {tm10:.2f}, '
          f'SD(N) {sdv:.2f}, SD(N-1) {v.std(ddof=1):.3f}, Q1 {q1:.2f}, Q3 {q3:.2f}, IQR {q3 - q1:.2f}, '
          f'MAD {mad:.2f}, 1.4826 MAD {1.4826 * mad:.2f}, min {v.min()}, max {v.max()}, skew g1 {g1:.3f}, '
          f'Galton {galton:.3f}, CV {sdv / m:.3f}')
    print(f'    within 1, 2, 3 SD of mean: {within[0]:.4f}, {within[1]:.4f}, {within[2]:.4f}')
out['summ'] = summ
nd = [sd.N01.cdf(k) - sd.N01.cdf(-k) for k in (1, 2, 3)]
cheb = [max(0.0, 1 - 1 / k ** 2) for k in (1, 2, 3)]
print(f'  normal: {nd[0]:.4f}, {nd[1]:.4f}, {nd[2]:.4f}; Chebyshev lower bounds: {cheb}')
print(f'  beyond 3 SD: sbp {1 - summ["sbp"]["within"][2]:.4f}, normal {1 - nd[2]:.4f}, '
      f'ratio {(1 - summ["sbp"]["within"][2]) / (1 - nd[2]):.2f}')
mh = summ['men height']
print(f'  z-scores: sbp 180 -> {(180 - pop.mean()) / pop.std():.3f}; man 190 cm -> {(190 - mh["mean"]) / mh["sd"]:.3f}; '
      f'man 185 cm -> {(185 - mh["mean"]) / mh["sd"]:.3f}')
modal = np.histogram(pop, np.arange(70, 250, 10))
print(f'  modal 10 mm Hg class of sbp: starts at {70 + 10 * int(np.argmax(modal[0]))}')
vals, cts = np.unique(pop, return_counts=True)
order = np.argsort(-cts)
print('  most frequent single sbp values:', [(round(float(vals[j]), 2), int(cts[j])) for j in order[:4]])

print('\n=== Mean and SD from the grouped table (classes [a, a + 10), midpoints a + 5) ===')
edges = np.arange(70, 250, 10)
f, _ = np.histogram(pop, edges)
mid = edges[:-1] + 5
gm = (f * mid).sum() / f.sum()
gv = (f * (mid - gm) ** 2).sum() / (f.sum() - 1)
print(f'  grouped mean {gm:.2f} vs exact {pop.mean():.2f}; grouped SD {math.sqrt(gv):.2f} vs exact {pop.std(ddof=1):.2f}')
print(f'  with Sheppard correction (h^2/12 = {100 / 12:.2f}): SD {math.sqrt(gv - 100 / 12):.2f}')
cls = np.digitize(pop, edges) - 1
off = pop - mid[cls]
print(f'  mean of (value - class midpoint): all {off.mean():.3f}; values from 140 up {off[pop >= 140].mean():.3f}; '
      f'values below 140 {off[pop < 140].mean():.3f}')
for k, v in quartiles(pop).items():
    print(f'  population quartiles {k:<34}: Q1 = {v[0]:.3f}, Q3 = {v[1]:.3f}')

print('\n=== Sample size and spread: 30 seeds, samples drawn with replacement ===')
growth = {}
for m in (10, 100, 1000):
    rr, ii, ss = [], [], []
    for seed in range(30):
        z = np.random.default_rng(seed).choice(pop, m)
        rr.append(z.max() - z.min())
        q1, q3 = np.percentile(z, [25, 75])
        ii.append(q3 - q1)
        ss.append(z.std(ddof=1))
    growth[m] = [sd.median_iqr(rr), sd.median_iqr(ii), sd.median_iqr(ss)]
    print(f'  n = {m:4d}: range median {growth[m][0][0]:.1f} (IQR {growth[m][0][1]:.1f} to {growth[m][0][2]:.1f}); '
          f'IQR median {growth[m][1][0]:.2f} ({growth[m][1][1]:.2f} to {growth[m][1][2]:.2f}); '
          f's median {growth[m][2][0]:.2f} ({growth[m][2][1]:.2f} to {growth[m][2][2]:.2f})')
print(f'  population: range {pop.max() - pop.min():.1f}, '
      f'IQR {np.subtract(*np.percentile(pop, [75, 25])):.2f}, sigma {pop.std():.2f}')

print('\n=== Change of units: mm Hg to kPa (1 mm Hg = 0.133322 kPa) ===')
k = 0.133322
print(f'  mean {pop.mean() * k:.3f} kPa, SD {pop.std() * k:.3f} kPa, median {np.median(pop) * k:.3f} kPa, '
      f'CV {pop.std() / pop.mean():.4f} in both units')

print('\n=== Software defaults for the 11-adult sample ===')
import pandas as pd  # noqa: E402
s = pd.Series(x)
print(f'  numpy x.std() = {x.std():.4f} (ddof 0); pandas Series.std() = {s.std():.4f} (ddof 1); '
      f'statistics.stdev = {statistics.stdev(x.tolist()):.4f}; statistics.pstdev = {statistics.pstdev(x.tolist()):.4f}')
print('  pandas describe:', {k: round(v, 3) for k, v in s.describe().to_dict().items()})
sd.save(SLUG, out)
