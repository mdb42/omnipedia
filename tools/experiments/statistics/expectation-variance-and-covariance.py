"""Numbers for the library article "Expectation, Variance and Covariance"
(app/content/library/expectation-variance-and-covariance.md).

Populations (finite populations, no survey weights, as on the course pages):
- age and systolic blood pressure of the 5,247 NHANES 2017-2018 adults with a reading
  (statdata.nhanes_adults(): age RIDAGEYR, top-coded at 80; sbp = mean of the available readings);
- the three readings of the 4,730 adults who have all three;
- C-reactive protein of the 5,146 adults with a result (as central-limit-theorem.py loads it).

Parts
1. Means, variances, covariance and correlation of age and pressure; the best linear predictor and
   its mean squared error; the tail formula for the mean checked on the population.
2. The covariance matrix of the three readings; the variance of their mean and of a difference from
   the matrix and directly; the correlation matrix; the bounds on the correlation of two indicators.
3. C-reactive protein: mean, median, and the two "best constants".
4. Exact examples: the Cauchy integral over unbalanced ranges; the mixed variable R = max(Y, 1/2).
5. Seeded simulation (30 seeds, 10,000 samples each, numpy default_rng(seed)): the sample covariance
   (divisor n - 1) and the sample correlation of age and pressure in samples of 25 drawn with replacement.
6. Worked problems.

Needs the system Python (pandas for the NHANES files, NumPy). About 15 seconds.
Run: python tools/experiments/statistics/expectation-variance-and-covariance.py
"""
import math
import os
import sys
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import fmt  # noqa: E402
from ptcheck import Page  # noqa: E402  (whole-token and in-context checks)

SLUG = 'expectation-variance-and-covariance'
SEEDS = range(30)
REPS = 10_000
page = Page(SLUG)
sd.NHANES['HSCRP_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HSCRP_J.xpt',
    '19109fab0661ba23352bdf17dd9828bbd5dd8be34759888a2a64d9e33397bfe6')


def note(label, value, places=4):
    print(f'  [not on the page] {label}: {float(value):.{places}f}')


def fmean(v):
    return math.fsum(v) / len(v)


def cov(u, v):
    """Population covariance (divisor N), with math.fsum."""
    mu, mv = fmean(u), fmean(v)
    return math.fsum((a - mu) * (b - mv) for a, b in zip(u, v)) / len(u)


# ------------------------------------------------------------------ 1. age and pressure
print('=== 1. Age and systolic pressure ===')
a = sd.nhanes_adults()
N = len(a)
age = [float(v) for v in a.age]
sbp = [float(v) for v in a.sbp]
page.text('N', f'{N:,}')
mx, my = fmean(age), fmean(sbp)
vx, vy, cxy = cov(age, age), cov(sbp, sbp), cov(age, sbp)
rho = cxy / math.sqrt(vx * vy)
page.show('mean age', mx, 2)
page.show('mean sbp', my, 2)
page.show('var age', vx, 2)
page.show('var sbp', vy, 2)
page.show('sd age', math.sqrt(vx), 2)
page.show('sd sbp', math.sqrt(vy), 2)
page.show('cov', cxy, 2)
page.show('rho', rho, 4)
page.show('E[XY]', fmean([x * y for x, y in zip(age, sbp)]), 2)
page.show('mean age * mean sbp', mx * my, 2)
b = cxy / vx
a0 = my - b * mx
page.show('slope', b, 4)
page.show('intercept', a0, 2)
page.show('rho^2', rho * rho, 4)
mse_line = vy * (1 - rho * rho)
page.show('mse of the line', mse_line, 2)
page.show('rmse of the line', math.sqrt(mse_line), 2)
direct = fmean([(y - a0 - b * x) ** 2 for x, y in zip(age, sbp)])
assert abs(direct - mse_line) < 1e-8
page.show('prediction at 30', a0 + b * 30, 2)
page.show('prediction at 70', a0 + b * 70, 2)
page.ctx('share removed, percent', f'age removes {fmt(100 * rho * rho, 2)}% of the variance')
page.ctx('share removed, closing', f'{fmt(100 * rho * rho, 2)}% for systolic pressure on age')
page.ctx('opening', f'the mean age is {fmt(mx, 2)} years and the mean systolic pressure is {fmt(my, 2)} mm Hg, '
         f'with variances {fmt(vx, 2)} and {fmt(vy, 2)}')
page.ctx('rho as a quotient', f'$\\rho = {fmt(cxy, 2)}/({fmt(math.sqrt(vx), 2)} \\times {fmt(math.sqrt(vy), 2)}) = {fmt(rho, 4)}$')
# standardized sum and difference: Var = 2(1 +- rho)
zs = [(x - mx) / math.sqrt(vx) + (y - my) / math.sqrt(vy) for x, y in zip(age, sbp)]
zd = [(x - mx) / math.sqrt(vx) - (y - my) / math.sqrt(vy) for x, y in zip(age, sbp)]
assert abs(cov(zs, zs) - 2 * (1 + rho)) < 1e-9 and abs(cov(zd, zd) - 2 * (1 - rho)) < 1e-9
page.show('2(1 + rho)', 2 * (1 + rho), 4)
page.show('2(1 - rho)', 2 * (1 - rho), 4)
# invariance: pressure in kPa (1 mm Hg = 0.133322 kPa), age in months
kpa = [0.133322 * y for y in sbp]
months = [12 * x for x in age]
assert abs(cov(months, kpa) / math.sqrt(cov(months, months) * cov(kpa, kpa)) - rho) < 1e-12
page.show('cov in months and kPa', cov(months, kpa), 2)
# the tail formula on the population: E[Y] = integral of P(Y > t) over t >= 0 (Y > 0 here), exact by steps
ys = sorted(sbp)
tail = 0.0
prev = 0.0
terms = []
for i, y in enumerate(ys):              # between consecutive order statistics P(Y > t) is constant
    terms.append((y - prev) * (N - i) / N)
    prev = y
tail = math.fsum(terms)
assert abs(tail - my) < 1e-9
print(f'  tail formula on the pressures: {tail:.6f} = mean {my:.6f}')
# E|Y - c| is minimized at the median, E(Y - c)^2 at the mean
med_y = ys[math.ceil(N / 2) - 1]
page.show('median sbp', med_y, 2)
mad = lambda c: fmean([abs(y - c) for y in sbp])            # noqa: E731
page.show('E|Y - median|', mad(med_y), 2)
page.show('E|Y - mean|', mad(my), 2)
assert all(mad(med_y) <= mad(c) + 1e-12 for c in np.linspace(80, 180, 1001))
page.show('E(Y - median)^2', fmean([(y - med_y) ** 2 for y in sbp]), 2)
page.show('(mean - median)^2', (my - med_y) ** 2, 2)

# ------------------------------------------------------------------ 2. three readings
print('\n=== 2. The three readings ===')
full = a.dropna(subset=['sbp1', 'sbp2', 'sbp3'])
M = len(full)
page.text('adults with three readings', f'{M:,}')
r = [[float(v) for v in full[c]] for c in ('sbp1', 'sbp2', 'sbp3')]
S = [[cov(r[i], r[j]) for j in range(3)] for i in range(3)]
for i in range(3):
    page.show(f'mean reading {i + 1}', fmean(r[i]), 2)
    for j in range(i, 3):
        page.show(f'S[{i + 1}{j + 1}]', S[i][j], 2)
total = math.fsum(S[i][j] for i in range(3) for j in range(3))
page.show('sum of the nine entries', total, 2)
diag = S[0][0] + S[1][1] + S[2][2]
off = 2 * (S[0][1] + S[0][2] + S[1][2])
tex = lambda s: s.replace(',', '{,}')          # noqa: E731  (thousands separators inside math)
page.ctx('P3 diagonal sum', f'= {tex(fmt(diag, 2))}$ and the six off-diagonal entries')
page.ctx('P3 off-diagonal sum', f'= {tex(fmt(off, 2))}$, a total of {fmt(total, 2)}')
assert abs(diag + off - total) < 1e-9
page.ctx('P3 nine entries', f'a total of {fmt(total, 2)}, so the variance of the mean is {fmt(total / 9, 2)}')
page.ctx('matrix row 1', f'{fmt(S[0][0], 2)} & {fmt(S[0][1], 2)} & {fmt(S[0][2], 2)}')
page.ctx('matrix row 2', f'{fmt(S[0][1], 2)} & {fmt(S[1][1], 2)} & {fmt(S[1][2], 2)}')
page.ctx('matrix row 3', f'{fmt(S[0][2], 2)} & {fmt(S[1][2], 2)} & {fmt(S[2][2], 2)}')
var_mean = total / 9
page.show('Var(mean of three)', var_mean, 2)
mean3 = [(x + y + z) / 3 for x, y, z in zip(*r)]
assert abs(cov(mean3, mean3) - var_mean) < 1e-8
avg_var = (S[0][0] + S[1][1] + S[2][2]) / 3
page.show('average variance', avg_var, 2)
page.show('average variance / 3', avg_var / 3, 2)
page.show('ratio to independence', var_mean / (avg_var / 3), 3)
d13 = [x - z for x, z in zip(r[0], r[2])]
vd = S[0][0] + S[2][2] - 2 * S[0][2]
assert abs(cov(d13, d13) - vd) < 1e-8
page.show('Var(R1 - R3)', vd, 2)
page.show('Var(R1) + Var(R3)', S[0][0] + S[2][2], 2)
note('E[R1 - R3]', fmean(d13), 2)
corr = [[S[i][j] / math.sqrt(S[i][i] * S[j][j]) for j in range(3)] for i in range(3)]
for i, j in ((0, 1), (0, 2), (1, 2)):
    page.show(f'corr {i + 1}{j + 1}', corr[i][j], 4)
rbar = (corr[0][1] + corr[0][2] + corr[1][2]) / 3
page.show('average correlation', rbar, 4)
page.show('1 + 2 rbar', 1 + 2 * rbar, 3)
# a quadratic form: a = (1, -2, 1), the second difference
av = (1, -2, 1)
q = math.fsum(av[i] * av[j] * S[i][j] for i in range(3) for j in range(3))
sec = [x - 2 * y + z for x, y, z in zip(*r)]
assert abs(cov(sec, sec) - q) < 1e-8 and q >= 0
page.show('Var(R1 - 2R2 + R3)', q, 2)
sq = S[0][0] + 4 * S[1][1] + S[2][2]
cr = 2 * (-2 * S[0][1] + S[0][2] - 2 * S[1][2])
assert abs(sq + cr - q) < 1e-9 and cr < 0
page.ctx('P3 second difference', f'= {tex(fmt(sq, 3))} - {tex(fmt(-cr, 3))} = {fmt(q, 3)},$$')
assert abs(float(fmt(sq, 3).replace(',', '')) - float(fmt(-cr, 3).replace(',', '')) - float(fmt(q, 3))) < 1e-9   # the shown subtraction is exact
page.ctx('P3 second difference, two places', f'To two places the variance is {fmt(q, 2)}.')
R = [[round(S[i][j], 2) for j in range(3)] for i in range(3)]       # the entries as the page prints them
page.ctx('P3 second difference from the rounded entries',
         f'(The rounded entries shown give {fmt(R[0][0] + 4 * R[1][1] + R[2][2], 2)} and '
         f'{fmt(-2 * (-2 * R[0][1] + R[0][2] - 2 * R[1][2]), 2)}.)')
eig = np.linalg.eigvalsh(np.array(S))
assert eig.min() > 0
print('  eigenvalues of the covariance matrix:', np.round(eig, 3))
# indicators of a reading at or above 130 (first and second readings), as on the course page
n11 = sum(1 for x, y in zip(r[0], r[1]) if x >= 130 and y >= 130)
n1 = sum(1 for x in r[0] if x >= 130)
n2 = sum(1 for y in r[1] if y >= 130)
assert (n11, n1, n2) == (1525, 1697, 1709)
p, qq, p11 = Fr(n1, M), Fr(n2, M), Fr(n11, M)
page.show('p', p, 4)
page.show('q', qq, 4)
page.show('P(both)', p11, 4)
cv = p11 - p * qq
page.show('cov of indicators', cv, 4)
den = math.sqrt(float(p * (1 - p) * qq * (1 - qq)))
page.show('corr of indicators', float(cv) / den, 4)
hi = min(p, qq) - p * qq
lo = max(Fr(0), p + qq - 1) - p * qq
page.show('max cov', hi, 4)
page.show('min cov', lo, 4)
page.show('max corr', float(hi) / den, 4)
page.show('min corr', float(lo) / den, 4)
page.ctx('observed as percent of max', f'The observed {fmt(float(cv) / den, 4)} is '
         f'{fmt(100 * float(cv) / float(hi), 0)}% of the way from 0 to the largest value possible')
page.ctx('P4 counts', f'{n1:,} have a first reading at or above 130 mm Hg, {n2:,} have a second reading at or above 130, '
         f'and {n11:,} have both')
page.show('p + q', p + qq, 4)
assert abs(float(hi) / den - math.sqrt(float(p * (1 - qq) / (qq * (1 - p))))) < 1e-12
assert abs(float(lo) / den + math.sqrt(float(p * qq / ((1 - p) * (1 - qq))))) < 1e-12
# a second pair with very different probabilities: reading 1 >= 130 and reading 1 >= 160
n160 = sum(1 for x in r[0] if x >= 160)
p2 = Fr(n160, M)
page.ctx('adults with first reading >= 160', f'{n160} have a first reading at or above 160 mm Hg, a share $p = {fmt(p2, 4)}$, '
         f'and {n1:,} have a first reading at or above 130, a share $q = {fmt(p, 4)}$')
page.show('P(first >= 160)', p2, 4)
c2 = p2 - p * p2                       # the event {>= 160} is inside {>= 130}: P(both) = p2 = min
nested = float(c2) / math.sqrt(float(p * (1 - p) * p2 * (1 - p2)))
page.ctx('corr of nested indicators', f'for these margins. It is {fmt(nested, 4)}.')
page.ctx('corr of nested indicators, heading', f'**Example (a correlation of {fmt(nested, 2)} between an event and one that implies it).**')
assert abs(float(c2) / math.sqrt(float(p * (1 - p) * p2 * (1 - p2))) - math.sqrt(float(p2 * (1 - p) / (p * (1 - p2))))) < 1e-12

# ------------------------------------------------------------------ 3. CRP
print('\n=== 3. C-reactive protein ===')
demo = sd.read_xpt('DEMO_J.xpt')
crp_t = sd.read_xpt('HSCRP_J.xpt').merge(demo[['SEQN', 'RIDAGEYR']], on='SEQN')
crp_t = crp_t[(crp_t.RIDAGEYR >= 18) & crp_t.LBXHSCRP.notna()]
crp = sorted(float(v) for v in crp_t.LBXHSCRP)
K = len(crp)
page.text('CRP adults', f'{K:,}')
mc = fmean(crp)
medc = crp[math.ceil(K / 2) - 1]
page.show('CRP mean', mc, 2)
page.show('CRP median', medc, 2)
note('CRP sd', math.sqrt(fmean([(v - mc) ** 2 for v in crp])), 2)
page.show('CRP percent above the mean', Fr(100 * sum(1 for v in crp if v > mc), K), 2)
page.show('CRP E|X - median|', fmean([abs(v - medc) for v in crp]), 2)
page.show('CRP E|X - mean|', fmean([abs(v - mc) for v in crp]), 2)
page.ctx('CRP sentence', f'the mean is {fmt(mc, 2)} mg/L and the median {fmt(medc, 2)}')

# ------------------------------------------------------------------ 4. exact examples
print('\n=== 4. Exact examples ===')


def integrate(f, lo_, hi_, n=400_000):
    h = (hi_ - lo_) / n
    x = lo_ + h * (np.arange(n) + 0.5)
    return float(np.sum(f(x)) * h)


cauchy_x = lambda x: x / (math.pi * (1 + x * x))        # noqa: E731
for A in (10.0, 1000.0):
    val = integrate(cauchy_x, -A, 2 * A)
    exact = math.log((1 + 4 * A * A) / (1 + A * A)) / (2 * math.pi)
    assert abs(val - exact) < 1e-6
    assert abs(integrate(cauchy_x, -A, A)) < 1e-9
page.show('ln 2 / pi', math.log(2) / math.pi, 4)
page.show('Cauchy, [-10, 20]', math.log(401 / 101) / (2 * math.pi), 4)
page.show('Cauchy E|X| up to 1000: ln(1 + 10^6)/pi', math.log(1 + 1e6) / math.pi, 2)
# R = max(Y, 1/2), Y exponential with mean 1
ER = 0.5 + math.exp(-0.5)
page.show('E[R]', ER, 4)
atom = 1 - math.exp(-0.5)
page.show('atom', atom, 4)
page.show('atom part', 0.5 * atom, 4)
page.show('density part', 1.5 * math.exp(-0.5), 4)
assert abs(0.5 * atom + 1.5 * math.exp(-0.5) - ER) < 1e-12
assert abs(integrate(lambda x: x * np.exp(-x), 0.5, 60) - 1.5 * math.exp(-0.5)) < 1e-8
ER2 = 0.25 * atom + 3.25 * math.exp(-0.5)
assert abs(integrate(lambda x: x * x * np.exp(-x), 0.5, 80) - 3.25 * math.exp(-0.5)) < 1e-8
# E[R^2] by the tail formula: integral of P(R^2 > t) = 1 on (0, 1/4), exp(-sqrt t) beyond
assert abs(0.25 + integrate(lambda s: 2 * s * np.exp(-s), 0.5, 80) - ER2) < 1e-8
page.show('E[R^2]', ER2, 4)
page.show('Var(R)', ER2 - ER * ER, 4)
page.show('E[R]^2', ER * ER, 4)
rng = np.random.default_rng(0)
rr = np.maximum(rng.exponential(1.0, 2_000_000), 0.5)
assert abs(rr.mean() - ER) < 0.003 and abs(rr.var() - (ER2 - ER * ER)) < 0.006
# uniform on (-1, 1) and its square: covariance 0, dependent
assert abs(integrate(lambda x: x ** 3 / 2, -1, 1)) < 1e-12

# ------------------------------------------------------------------ 5. simulation
print('\n=== 5. Simulation: samples of 25 with replacement, 30 seeds x 10,000 samples ===')
X = np.array(age)
Y = np.array(sbp)
n = 25
mean_cov, mean_r, sd_r, mean_covn = [], [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, N, size=(REPS, n))
    xs, ys_ = X[idx], Y[idx]
    dx = xs - xs.mean(axis=1, keepdims=True)
    dy = ys_ - ys_.mean(axis=1, keepdims=True)
    sxy = (dx * dy).sum(axis=1)
    c = sxy / (n - 1)
    rr_ = sxy / np.sqrt((dx * dx).sum(axis=1) * (dy * dy).sum(axis=1))
    mean_cov.append(float(c.mean()))
    mean_covn.append(float((sxy / n).mean()))
    mean_r.append(float(rr_.mean()))
    sd_r.append(float(rr_.std()))
for label, v, places in (('mean sample covariance (n - 1)', mean_cov, 2), ('mean sample covariance (n)', mean_covn, 2),
                         ('mean sample correlation', mean_r, 4), ('sd of sample correlation', sd_r, 4)):
    med, q1, q3 = sd.median_iqr(v)
    page.show(f'{label}: median', med, places)
    page.show(f'{label}: Q1', q1, places)
    page.show(f'{label}: Q3', q3, places)
page.show('(n-1)/n * cov', cxy * (n - 1) / n, 2)
NAMES = {'mean sample covariance (n - 1)': '| Sample covariance, divisor $n - 1$ | ' + fmt(cxy, 2),
         'mean sample covariance (n)': '| Sample covariance, divisor $n$ | ' + fmt(cxy, 2),
         'mean sample correlation': '| Sample correlation | ' + fmt(rho, 4)}
for label, v, places in (('mean sample covariance (n - 1)', mean_cov, 2), ('mean sample covariance (n)', mean_covn, 2),
                         ('mean sample correlation', mean_r, 4)):
    med, q1, q3 = sd.median_iqr(v)
    page.ctx(f'{label}: table row', f'{NAMES[label]} | {fmt(med, places)} | {fmt(q1, places)} to {fmt(q3, places)} |')
med, q1, q3 = sd.median_iqr(sd_r)
page.ctx('sd of sample correlation, sentence', f'was {fmt(med, 4)} (interquartile range {fmt(q1, 4)} to {fmt(q3, 4)})')
page.ctx('simulation size', f'drew {REPS:,} samples of {n} adults, with replacement, for each of {len(SEEDS)} seeds')
page.ctx('factor', f'low by the factor ${n - 1}/{n}$, which gives {fmt(cxy * (n - 1) / n, 2)}')

# ------------------------------------------------------------------ 6. worked problems
print('\n=== 6. Worked problems ===')
# Problem 2: P(X = 2^k) = 2^-k: E[min(X, 2^m)] = m + 1
for m in (5, 10, 20):
    e = sum(Fr(2 ** k, 2 ** k) for k in range(1, m + 1)) + Fr(2 ** m, 2 ** m)   # tail mass 2^-m at the cap
    assert e == m + 1
print('  P2: E[min(X, 2^m)] = m + 1 checked for m = 5, 10, 20')
# sample mean of 1,000,000 draws is typically about log2 of the sample size
dr = np.random.default_rng(1).geometric(0.5, 1_000_000)             # k with P(k) = 2^-k
assert abs((dr == 1).mean() - 0.5) < 0.002
note('P2 mean of a million draws of 2^K', float(np.mean(2.0 ** dr)), 1)
# Problem 5: unbiasedness of the sample covariance, exact on a small population by enumeration
pop = [(1, 2), (2, 1), (4, 5), (5, 8)]
mxp = Fr(sum(x for x, _ in pop), 4)
myp = Fr(sum(y for _, y in pop), 4)
cp = sum((x - mxp) * (y - myp) for x, y in pop) / 4
tot = Fr(0)
count = 0
for i in range(4):
    for j in range(4):
        for k in range(4):
            smp = [pop[i], pop[j], pop[k]]
            xb = Fr(sum(x for x, _ in smp), 3)
            yb = Fr(sum(y for _, y in smp), 3)
            tot += sum((x - xb) * (y - yb) for x, y in smp) / 2
            count += 1
assert tot / count == cp
vxp = sum((x - mxp) ** 2 for x, _ in pop) / 4
vyp = sum((y - myp) ** 2 for _, y in pop) / 4
assert (mxp, myp, vxp, vyp, cp) == (3, 4, Fr(5, 2), Fr(15, 2), 4)
bs = cp / vxp
as_ = myp - bs * mxp
errs = [y - as_ - bs * x for x, y in pop]
assert (bs, as_) == (Fr(8, 5), Fr(-4, 5)) and errs == [Fr(6, 5), Fr(-7, 5), Fr(-3, 5), Fr(4, 5)]
assert sum(e * e for e in errs) / 4 == Fr(11, 10) == vyp - cp ** 2 / vxp
assert sum(errs) == 0 and sum((x - mxp) * e for (x, _), e in zip(pop, errs)) == 0
page.show('P5 correlation', float(cp) / math.sqrt(float(vxp * vyp)), 4)
prods = [(x - mxp) * (y - myp) for x, y in pop]
assert prods == [4, 3, 1, 8] and cp == 4
page.ctx('P5 population covariance', r'\operatorname{Cov}(X, Y) = \frac{4 + 3 + 1 + 8}{4} = 4')
page.show('P5 product of the variances', float(vxp * vyp), 2)
preds = [as_ + bs * x for x, _ in pop]
dec = lambda v: fmt(v, 1).replace('\u2212', '-')          # noqa: E731  (the page writes these in math)
page.ctx('P5 predictions', 'are $' + '$, $'.join(dec(v) for v in preds[:3]) + '$ and $' + dec(preds[3]) + '$')
page.ctx('P5 errors', 'the errors are $' + '$, $'.join(dec(v) for v in errs[:3]) + '$ and $' + dec(errs[3]) + '$')
page.ctx('P5 squares', 'Their squares, $' + '$, $'.join(fmt(e * e, 2) for e in errs[:3]) + '$ and $' + fmt(errs[3] ** 2, 2)
         + '$, add to $' + fmt(sum(e * e for e in errs), 1) + '$, a mean of $' + fmt(sum(e * e for e in errs) / 4, 1) + ' = ')
page.ctx('P5 samples', f'every one of the $4^3 = {count}$ ordered samples')
terms = [(x - mxp) * e for (x, _), e in zip(pop, errs)]
sg = lambda v: ('- ' if v < 0 else '+ ') + fmt(abs(v), 1)          # noqa: E731
page.ctx('P5 covariance of the error with X', r'\tfrac14(' + dec(terms[0]) + ' ' + ' '.join(sg(v) for v in terms[1:]) + ') = 0')
assert sum(terms) == 0
page.ctx('number of terms of the mean', f'the sum has {len(set(round(6 * y) for y in sbp))} terms')
print(f'  P5: mean of the sample covariance over all {count} ordered samples of 3 = {tot / count} = population covariance')
page.done()
