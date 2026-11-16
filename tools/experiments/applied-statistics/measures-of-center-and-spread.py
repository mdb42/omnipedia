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

print('\n== Reference pass (Nov 2026)')
SS = float((dev ** 2).sum())
# Adding one value: SS' = SS + n/(n+1) (x - xbar)^2, and s falls iff |x - xbar| < s sqrt((n+1)/n).
dnew = x12v - xbar
SS12 = SS + n / (n + 1) * dnew ** 2
print(f'  adding {x12v}: |x - xbar| = {abs(dnew):.3f}, threshold s sqrt((n+1)/n) = '
      f'{math.sqrt(s2 * (n + 1) / n):.2f}; SS + n/(n+1) d^2 = {SS12:.2f}; new s = {math.sqrt(SS12 / n):.2f}')
assert abs(SS12 - ((x12 - x12.mean()) ** 2).sum()) < 1e-8
assert round(math.sqrt(SS12 / n), 2) == 23.15 == round(x12.std(ddof=1), 2)
assert abs(dnew) < math.sqrt(s2 * (n + 1) / n) and round(math.sqrt(s2 * (n + 1) / n), 2) == 24.57
g = np.random.default_rng(0)
for _ in range(200):                                  # the criterion on random cases
    v = g.normal(size=int(g.integers(2, 9)))
    w = g.normal() * 3
    lower = np.append(v, w).std(ddof=1) < v.std(ddof=1)
    assert lower == (abs(w - v.mean()) < v.std(ddof=1) * math.sqrt((len(v) + 1) / len(v)))
# Proposition 1 at the median, and the shortcut formula.
c = float(np.median(x))
print(f'  Proposition 1 at c = {c}: {SS:.2f} + {n} x ({xbar:.4f} - {c})^2 = {SS + n * (xbar - c) ** 2:.2f}')
assert round(float(((x - c) ** 2).sum()), 2) == 6003.16 and round(SS, 2) == 5531.89   # each summed directly
assert round(n * (xbar - c) ** 2, 2) == 471.27
assert round(float((x ** 2).sum()), 2) == 181683.16 and round(n * xbar ** 2, 2) == 176151.27
# Changes of units: y = a + b x for b > 0 and b < 0, with numpy's default quartiles.
for a_, b_ in ((32.0, 1.8), (0.0, 0.133322), (5.0, -2.0)):
    yv = a_ + b_ * x
    assert abs(yv.mean() - (a_ + b_ * xbar)) < 1e-9 and abs(np.median(yv) - (a_ + b_ * np.median(x))) < 1e-9
    assert abs(yv.std(ddof=1) - abs(b_) * x.std(ddof=1)) < 1e-9
    qx, qy = np.percentile(x, [25, 75]), np.percentile(yv, [25, 75])
    want = a_ + b_ * (qx if b_ > 0 else qx[::-1])
    assert np.allclose(qy, want)
# Quartiles under y = a + b x with b < 0: Q1(y) = a + b Q3(x) for the five methods of the article's
# table, which share the symmetry h(1 - p) = n + 1 - h(p); two other numpy rules do not have it.
for v in (x, x12):
    qx_all, qy_all = quartiles(v), quartiles(5.0 - 2.0 * v)
    for m_ in ('weibull', 'linear', 'median_unbiased', 'halves, median excluded',
               'halves, median included (hinges)'):
        assert np.allclose(qy_all[m_], (5.0 - 2.0 * qx_all[m_][1], 5.0 - 2.0 * qx_all[m_][0])), m_
asym = []
for m_ in ('closest_observation', 'interpolated_inverted_cdf'):
    qx2 = np.percentile(x, [25, 75], method=m_)
    qy2 = np.percentile(-x, [25, 75], method=m_)
    asym.append(not np.allclose(qy2, -qx2[::-1]))
print(f'  quartile rules without the symmetry on the eleven values (closest_observation, '
      f'interpolated_inverted_cdf): {asym}')
assert all(asym)
mh_ = summ['men height']
assert round((180 - pop.mean()) / pop.std(), 3) == 2.665 and round((190 - mh_['mean']) / mh_['sd'], 3) == 2.143
assert round((185 - mh_['mean']) / mh_['sd'], 3) == 1.492
# Chebyshev with s (divisor n - 1) on the eleven adults, k = 1.5.
far = int((np.abs(dev) >= 1.5 * math.sqrt(s2)).sum())
print(f'  Chebyshev, eleven adults, k = 1.5: 1.5 s = {1.5 * math.sqrt(s2):.2f}; values at least that far: {far}; '
      f'bound n/k^2 = {n / 1.5 ** 2:.2f}')
assert far == 1 and round(1.5 * math.sqrt(s2), 2) == 35.28 and round(n / 1.5 ** 2, 2) == 4.89
assert round((n - 1) / 1.5 ** 2, 2) == 4.44        # the sharper bound (n - 1)/k^2 on the count
# The recording lattice: possible positions of a mean pressure inside a class of 10 mm Hg.
lattice = sorted({round(2 * k_ / 3, 4) for k_ in range(15)} | {1.0, 3.0, 5.0, 7.0, 9.0})
seen = sorted(set(np.round(pop % 10, 4).tolist()))
print(f'  lattice positions in a class: {len(lattice)}, mean {np.mean(lattice):.3f}; observed positions {len(seen)}')
assert len(lattice) == 20 and abs(np.mean(lattice) - 4.75) < 1e-4 and set(seen) <= set(lattice)
off_ = pop - (np.floor(pop / 10) * 10 + 5)
print(f'  value minus class midpoint: all {off_.mean():.3f}; from 140 up {off_[pop >= 140].mean():.3f}; '
      f'below 140 {off_[pop < 140].mean():.3f}')
assert round(off_.mean(), 2) == -0.32 and round(off_[pop >= 140].mean(), 2) == -0.83
assert round(off_[pop < 140].mean(), 2) == -0.18 and abs(off_[pop < 140].mean()) < 0.25
# Median by interpolation in the grouped table.
cumf = np.cumsum(f)
j = int(np.searchsorted(cumf, N / 2))
med_g = edges[j] + 10 * (N / 2 - cumf[j - 1]) / f[j]
print(f'  grouped median: class from {edges[j]}, {cumf[j - 1]} below, {f[j]} in class: {med_g:.2f} '
      f'(exact {np.median(pop):.2f})')
assert edges[j] == 120 and cumf[j - 1] == 2209 and f[j] == 1138 and round(med_g, 2) == 123.64
# Every quartile method of the table gives 112.0 and 136.67 on the 5,247 pressures.
for k_, v_ in quartiles(pop).items():
    if k_ != 'inverted_cdf':
        assert (round(v_[0], 2), round(v_[1], 2)) == (112.0, 136.67), k_

print('  Worked problems')
# Problem 1: times to seizure, 13 children (exercise in the course text, chapter 2), months.
t = np.array([0.10, 0.25, 0.50, 4, 12, 12, 24, 24, 31, 36, 42, 55, 96])
tb = t.mean()
tss = ((t - tb) ** 2).sum()
vals_, cts_ = np.unique(t, return_counts=True)
print(f'  problem 1: n {len(t)}, sum {t.sum():.2f}, mean {tb:.2f}, median {np.median(t)}, modes '
      f'{vals_[cts_ == cts_.max()].tolist()}, range {t.max() - t.min():.1f}, SS {tss:.2f}, '
      f's^2 {tss / 12:.2f}, s {math.sqrt(tss / 12):.2f}; sum t^2 {(t ** 2).sum():.4f}, n mean^2 {13 * tb ** 2:.2f}')
for k_, v_ in quartiles(t).items():
    print(f'    quartiles {k_:<34}: Q1 = {v_[0]:.3f}, Q3 = {v_[1]:.3f}, IQR = {v_[1] - v_[0]:.3f}')
assert round(t.sum(), 2) == 336.85 and round(tb, 2) == 25.91 and np.median(t) == 24
assert vals_[cts_ == cts_.max()].tolist() == [12.0, 24.0] and round(t.max() - t.min(), 1) == 95.9
assert round(math.sqrt(tss / 12), 2) == 27.37 == round(t.std(ddof=1), 2)
qt = quartiles(t)
assert qt['linear'] == (4.0, 36.0) and qt['weibull'] == (2.25, 39.0)
assert qt['halves, median excluded'] == (2.25, 39.0) and qt['halves, median included (hinges)'] == (4.0, 36.0)
print(f'    upper fence (type 7) {36 + 1.5 * 32}; mean + 2s = {tb + 2 * math.sqrt(tss / 12):.2f}; z of 96 = '
      f'{(96 - tb) / math.sqrt(tss / 12):.2f}; values below the mean: {int((t < tb).sum())}')
assert int((t > 84).sum()) == 1 and int((t < tb).sum()) == 8
assert round((96 - tb) / math.sqrt(tss / 12), 2) == 2.56

# Problem 2: daily caloric intake (kcal/kg), exercise in the course text, chapter 2.
bul = np.array([15.9, 16.0, 16.5, 17.0, 17.6, 18.1, 18.4, 18.9, 18.9, 19.6, 21.5, 21.6, 22.9, 23.6, 24.1,
                24.5, 25.1, 25.2, 25.6, 28.0, 28.7, 29.2, 30.9])
hea = np.array([20.7, 22.4, 23.1, 23.8, 24.5, 25.3, 25.7, 30.6, 30.6, 33.2, 33.7, 36.6, 37.1, 37.4, 40.8])
assert len(bul) == 23 and len(hea) == 15 and (np.diff(bul) >= 0).all() and (np.diff(hea) >= 0).all()
for nm, v in (('bulimic', bul), ('healthy', hea)):
    q = quartiles(v)
    q1_, q3_ = q['linear']
    iq_ = q3_ - q1_
    lo_f, hi_f = q1_ - 1.5 * iq_, q3_ + 1.5 * iq_
    print(f'  problem 2 {nm}: n {len(v)}, median {np.median(v)}, type 7 Q1 {q1_:.2f} Q3 {q3_:.2f} IQR {iq_:.2f}; '
          f'type 6 {q["weibull"]} IQR {q["weibull"][1] - q["weibull"][0]:.2f}; fences ({lo_f:.2f}, {hi_f:.2f}); '
          f'min {v.min()}, max {v.max()}, beyond {int(((v < lo_f) | (v > hi_f)).sum())}; range {v.max() - v.min():.1f}; '
          f'mean {v.mean():.2f}, s {v.std(ddof=1):.2f}')
qb, qh = quartiles(bul), quartiles(hea)
assert np.median(bul) == 21.6 and np.median(hea) == 30.6
assert np.allclose(qb['linear'], (18.25, 25.15)) and np.allclose(qh['linear'], (24.15, 35.15))
assert np.allclose(qb['weibull'], (18.1, 25.2)) and np.allclose(qh['weibull'], (23.8, 36.6))
assert round(bul.max() - bul.min(), 1) == 15.0 and round(hea.max() - hea.min(), 1) == 20.1
assert int((bul < 30.6).sum()) == 22

# Problem 3: serum zinc, 462 males aged 15 to 17, from the frequency table only.
zf = np.array([6, 35, 110, 116, 91, 63, 30, 5, 2, 2, 2])
zm = np.arange(54.5, 155, 10)
zn = zf.sum()
zmean = (zf * zm).sum() / zn
zvar = (zf * (zm - zmean) ** 2).sum() / (zn - 1)
zc = np.cumsum(zf)
jz = int(np.searchsorted(zc, zn / 2))
zmed = 49.5 + 10 * jz + 10 * (zn / 2 - zc[jz - 1]) / zf[jz]
print(f'  problem 3: n {zn}, sum f m {(zf * zm).sum():.1f}, grouped mean {zmean:.2f}, SS {(zf * (zm - zmean) ** 2).sum():.1f}, '
      f's {math.sqrt(zvar):.2f}, Sheppard s {math.sqrt(zvar - 100 / 12):.2f}; cumulative {zc.tolist()}; '
      f'median class starts {49.5 + 10 * jz}, grouped median {zmed:.2f}')
print('    relative frequencies', np.round(zf / zn, 4).tolist())
qz = []
for p_ in (0.25, 0.75):
    jq = int(np.searchsorted(zc, p_ * zn))
    qz.append(49.5 + 10 * jq + 10 * (p_ * zn - zc[jq - 1]) / zf[jq])
print(f'    grouped quartiles {qz[0]:.2f}, {qz[1]:.2f}, IQR {qz[1] - qz[0]:.2f}')
assert zn == 462 and (zf * zm).sum() == 40689.0 and round(zmean, 2) == 88.07 and round(zmed, 2) == 86.40
assert zc[2] == 151 and zf[3] == 116
assert round(zvar, 2) == 251.21 and round(math.sqrt(zvar), 2) == 15.85 and round(math.sqrt(zvar - 100 / 12), 2) == 15.58
assert round((zf[2] + zf[3]) / zn, 3) == 0.489 and zf[8:].sum() == 6
assert round(qz[0], 2) == 76.27 and round(qz[1], 2) == 98.24 and round((zmean - zmed) / math.sqrt(zvar), 1) == 0.1
# Problem 1, share of the sum of squares due to the largest value
print(f'  problem 1: (96 - mean)^2 = {(96 - tb) ** 2:.1f} of {tss:.2f} = {(96 - tb) ** 2 / tss:.3f}')
assert int((96 - tb) ** 2) == 4912 and (96 - tb) ** 2 / tss > 0.5
assert round((t ** 2).sum(), 2) == 17718.32 and round(13 * tb ** 2, 2) == 8728.30 and round(tss / 12, 2) == 749.17
# Problem 4(b): a twelfth value of 150.0 lowers s, 152.0 raises it; the bounds.
thr = math.sqrt(s2 * (n + 1) / n)
print(f'  problem 4: s falls for a new value between {xbar - thr:.2f} and {xbar + thr:.2f}')
assert round(xbar - thr, 2) == 101.98 and round(xbar + thr, 2) == 151.11
assert np.append(x, 150.0).std(ddof=1) < x.std(ddof=1) < np.append(x, 152.0).std(ddof=1)
# The quartile positions of the 5,247 pressures fall among tied values.
ps = np.sort(pop)
for p_, val in ((0.25, 112.0), (0.75, 136.67)):
    k6 = p_ * (N + 1)
    lo_k, hi_k = int(math.floor(min(k6, 1 + p_ * (N - 1)))), int(math.ceil(max(k6, 1 + p_ * (N - 1))))
    assert ps[lo_k - 1] == ps[hi_k - 1] and round(float(ps[lo_k - 1]), 2) == val
