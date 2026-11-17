"""Numbers for the library article "Conditional Expectation and the Laws of Total Expectation and
Variance" (app/content/library/conditional-expectation.md).

Population (finite, no survey weights, as on the course pages): the 5,247 NHANES 2017-2018 adults
with a systolic reading (statdata.nhanes_adults(): age RIDAGEYR top-coded at 80, sex, the three
readings and their mean sbp).

Parts
1. E[pressure | age]: the conditional means at each of the 63 ages, the laws of total expectation
   and total variance (exact identities, checked to rounding error with math.fsum), the three mean
   squared errors (constant, best line, conditional mean) and the decomposition between them, the
   tower property with sex, the law of total covariance for the first two readings.
2. Readings within a person: one of an adult's three readings chosen at random; within-person and
   between-person variance.
3. Exact corollaries: binomial with a uniform probability; Poisson with an exponential rate; a
   Poisson number of exponential terms.
4. Seeded simulation (30 seeds, numpy default_rng(seed)):
   (a) a random sum: N Poisson(4) terms, each exponential with mean 2; 200,000 sums per seed;
   (b) conditioning on a thin event: X, Y independent exponential(1), 1,000,000 pairs per seed;
       the mean of X among pairs with |X - Y| < 0.01 and among pairs with |X/Y - 1| < 0.01.
5. Worked problems (exact fractions; numerical integration checks).
Writes data/conditional-expectation.json for the figure.

Needs the system Python (pandas for the NHANES files, NumPy). About 40 seconds.
Run: python tools/experiments/statistics/conditional-expectation.py
"""
import json
import math
import os
import sys
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

SLUG = 'conditional-expectation'
SEEDS = range(30)
page = Page(SLUG)
out = {}


def note(label, value, places=4):
    print(f'  [not on the page] {label}: {float(value):.{places}f}')


def fmean(v):
    return math.fsum(v) / len(v)


def pvar(v):
    m = fmean(v)
    return math.fsum((a - m) ** 2 for a in v) / len(v)


def pcov(u, v):
    mu, mv = fmean(u), fmean(v)
    return math.fsum((a - mu) * (b - mv) for a, b in zip(u, v)) / len(u)


# ------------------------------------------------------------------ 1. pressure given age
print('=== 1. Pressure given age ===')
a = sd.nhanes_adults()
N = len(a)
age = [int(v) for v in a.age]
sbp = [float(v) for v in a.sbp]
sex = [int(v) for v in a.sex]
page.text('N', f'{N:,}')
ages = sorted(set(age))
page.text('number of ages', str(len(ages)))
groups = {x: [y for xx, y in zip(age, sbp) if xx == x] for x in ages}
cnt = {x: len(g) for x, g in groups.items()}
m = {x: fmean(g) for x, g in groups.items()}
v = {x: pvar(g) for x, g in groups.items()}
for x in (20, 30, 50, 70, 80):
    page.text(f'adults aged {x}', str(cnt[x]))
    page.show(f'm({x})', m[x], 2)
    page.show(f'Var(Y | X = {x})', v[x], 2)
page.show('sd at 30', math.sqrt(v[30]), 2)
page.show('sd at 70', math.sqrt(v[70]), 2)
mu = fmean(sbp)
var = pvar(sbp)
page.show('mean', mu, 2)
page.show('variance', var, 2)
tot_exp = math.fsum(cnt[x] * m[x] for x in ages) / N
assert abs(tot_exp - mu) < 1e-9
within = math.fsum(cnt[x] * v[x] for x in ages) / N
between = math.fsum(cnt[x] * (m[x] - mu) ** 2 for x in ages) / N
assert abs(within + between - var) < 1e-8
page.show('E[Var(Y | X)]', within, 2)
page.show('Var(E[Y | X])', between, 2)
page.show('eta^2', between / var, 4)
page.show('rmse of the conditional mean', math.sqrt(within), 2)
agef = [float(x) for x in age]
cxy = pcov(agef, sbp)
vx = pvar(agef)
rho = cxy / math.sqrt(vx * var)
b = cxy / vx
a0 = mu - b * fmean(agef)
mse_line = var * (1 - rho * rho)
page.show('rho^2', rho * rho, 4)
page.show('mse of the line', mse_line, 2)
gap = math.fsum(cnt[x] * (m[x] - a0 - b * x) ** 2 for x in ages) / N
assert abs(mse_line - within - gap) < 1e-8
page.show('E[(m(X) - line)^2]', gap, 2)
page.show('line at 20', a0 + b * 20, 2)
page.show('line at 80', a0 + b * 80, 2)
page.show('line at 50', a0 + b * 50, 2)
page.show('line at 30', a0 + b * 30, 2)
page.show('line at 70', a0 + b * 70, 2)
page.show('line minus m at 50', a0 + b * 50 - m[50], 2)
page.show('intercept', a0, 2)
page.show('slope', b, 4)
# a rival predictor: a step function of age (three groups), worse than m(X), better than nothing
grp = lambda x: 0 if x < 40 else (1 if x < 60 else 2)          # noqa: E731
gm = [fmean([y for xx, y in zip(age, sbp) if grp(xx) == g]) for g in range(3)]
mse_step = fmean([(y - gm[grp(x)]) ** 2 for x, y in zip(age, sbp)])
for g in range(3):
    page.show(f'mean of age group {g}', gm[g], 2)
page.show('mse of three age groups', mse_step, 2)
assert within <= mse_step <= var and within <= mse_line <= var
# orthogonality: E[(Y - m(X)) g(X)] = 0 for g(x) = x and g(x) = x^2
for gfun in (lambda x: x, lambda x: x * x, lambda x: math.sin(x)):
    assert abs(fmean([(y - m[x]) * gfun(x) for x, y in zip(age, sbp)])) < 1e-8
# tower property with sex: E[ E[Y | age, sex] | age ] = E[Y | age]
cell = {}
for x, s, y in zip(age, sex, sbp):
    cell.setdefault((x, s), []).append(y)
for x in ages:
    t = math.fsum(len(cell[(x, s)]) * fmean(cell[(x, s)]) for s in (1, 2) if (x, s) in cell) / cnt[x]
    assert abs(t - m[x]) < 1e-9
for s, name in ((1, 'men'), (2, 'women')):
    page.text(f'{name} aged 50', str(len(cell[(50, s)])))
    page.show(f'mean of {name} aged 50', fmean(cell[(50, s)]), 2)
within2 = math.fsum(len(g) * pvar(g) for g in cell.values()) / N
page.show('E[Var(Y | age, sex)]', within2, 2)
assert within2 <= within
# total covariance for readings 1 and 2 given age (adults with all three readings)
full = a.dropna(subset=['sbp1', 'sbp2', 'sbp3'])
M = len(full)
page.text('adults with three readings', f'{M:,}')
fa = [int(x) for x in full.age]
r1 = [float(x) for x in full.sbp1]
r2 = [float(x) for x in full.sbp2]
r3 = [float(x) for x in full.sbp3]
c12 = pcov(r1, r2)
g1, g2 = {}, {}
for x, u, w in zip(fa, r1, r2):
    g1.setdefault(x, []).append(u)
    g2.setdefault(x, []).append(w)
ecov = math.fsum(len(g1[x]) * pcov(g1[x], g2[x]) for x in g1) / M
m1 = {x: fmean(g1[x]) for x in g1}
m2 = {x: fmean(g2[x]) for x in g2}
covm = pcov([m1[x] for x in fa], [m2[x] for x in fa])
assert abs(ecov + covm - c12) < 1e-8
page.show('Cov(R1, R2)', c12, 2)
page.show('E[Cov(R1, R2 | age)]', ecov, 2)
page.show('Cov(E[R1 | age], E[R2 | age])', covm, 2)

# ------------------------------------------------------------------ 2. readings within a person
print('\n=== 2. A reading chosen at random from a person ===')
allr = r1 + r2 + r3
pm = [(u + w + z) / 3 for u, w, z in zip(r1, r2, r3)]
pv = [((u - mm) ** 2 + (w - mm) ** 2 + (z - mm) ** 2) / 3 for u, w, z, mm in zip(r1, r2, r3, pm)]
vt = pvar(allr)
ew = fmean(pv)
vb = pvar(pm)
assert abs(ew + vb - vt) < 1e-8
page.show('Var(R)', vt, 2)
page.show('within person', ew, 2)
page.show('between persons', vb, 2)
page.show('within-person sd', math.sqrt(ew), 2)
page.show('share between persons, percent', 100 * vb / vt, 1)

# ------------------------------------------------------------------ 3. exact corollaries
print('\n=== 3. Exact corollaries ===')


def integrate(f, lo, hi, n=200_000):
    h = (hi - lo) / n
    x = lo + h * (np.arange(n) + 0.5)
    return float(np.sum(f(x)) * h)


# binomial with a uniform probability: P(X = k) = 1/(n + 1), variance n(n + 2)/12
for n in (2, 10, 50):
    for k in (0, 1, n // 2, n):
        val = integrate(lambda p: math.comb(n, k) * p ** k * (1 - p) ** (n - k), 0, 1)
        assert abs(val - 1 / (n + 1)) < 1e-9
    varx = Fr(n * (n + 2), 12)
    assert sum(Fr(k * k, n + 1) for k in range(n + 1)) - Fr(n, 2) ** 2 == varx
    assert Fr(n, 4) * (1 + Fr(n - 1, 3)) == varx
    print(f'  n = {n}: variance {varx} = {float(varx):.4f}; binomial n/4 = {n / 4}; design effect {float(1 + Fr(n - 1, 3)):.4f}')
page.show('uniform-binomial variance, n = 10', Fr(10 * 12, 12), 0)
page.show('binomial variance, n = 10', Fr(10, 4), 1)
page.show('design effect, n = 10', 1 + Fr(9, 3), 0)
# Poisson with an exponential rate of mean mu: P(X = k) = mu^k / (1 + mu)^(k + 1)
mu_r = 3.0
for k in range(6):
    val = integrate(lambda lam: np.exp(-lam) * lam ** k / math.factorial(k) * np.exp(-lam / mu_r) / mu_r, 0, 200, 800_000)
    assert abs(val - mu_r ** k / (1 + mu_r) ** (k + 1)) < 1e-8
pk = [Fr(3 ** k, 4 ** (k + 1)) for k in range(400)]
mean_g = sum(k * p for k, p in enumerate(pk))
var_g = sum(k * k * p for k, p in enumerate(pk)) - mean_g ** 2
assert abs(float(mean_g) - 3) < 1e-12 and abs(float(var_g) - 12) < 1e-9
page.show('P(X = 0), exponential rate', Fr(1, 4), 2)
page.show('P(X = 0), Poisson(3)', math.exp(-3), 4)
page.show('P(X >= 10), exponential rate', Fr(3, 4) ** 10, 4)
pois_tail = 1 - math.fsum(math.exp(-3) * 3 ** k / math.factorial(k) for k in range(10))
page.show('P(X >= 10), Poisson(3)', pois_tail, 4)

# ------------------------------------------------------------------ 4. simulation
print('\n=== 4. Simulation ===')
LAM, MEAN = 4.0, 2.0
REPS_A, REPS_B, DELTA = 200_000, 1_000_000, 0.01
sm, sv, d_mean, r_mean, d_n, r_n = [], [], [], [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    n = rng.poisson(LAM, REPS_A)
    # the sum of n exponential(mean 2) terms is gamma with shape n and scale 2; 0 when n = 0
    s = np.where(n > 0, rng.gamma(np.maximum(n, 1), MEAN), 0.0)
    sm.append(float(s.mean()))
    sv.append(float(s.var()))
    x = rng.exponential(1.0, REPS_B)
    y = rng.exponential(1.0, REPS_B)
    kd = np.abs(x - y) < DELTA
    kr = np.abs(x / y - 1) < DELTA
    d_mean.append(float(x[kd].mean()))
    r_mean.append(float(x[kr].mean()))
    d_n.append(int(kd.sum()))
    r_n.append(int(kr.sum()))
for label, vals, places in (('random sum mean', sm, 3), ('random sum variance', sv, 2),
                            ('E[X | |X - Y| < 0.01]', d_mean, 3), ('E[X | |X/Y - 1| < 0.01]', r_mean, 3)):
    med, q1, q3 = sd.median_iqr(vals)
    page.show(f'{label}: median', med, places)
    page.show(f'{label}: Q1', q1, places)
    page.show(f'{label}: Q3', q3, places)
page.show('random sum: exact mean', LAM * MEAN, 0)
page.show('random sum: exact variance', LAM * (MEAN ** 2 + MEAN ** 2), 0)
print(f'  pairs kept per seed: difference {min(d_n)} to {max(d_n)}, ratio {min(r_n)} to {max(r_n)}')
page.text('pairs kept, difference: smallest', f'{min(d_n):,}')
page.text('pairs kept, ratio: smallest', f'{min(r_n):,}')
# exact values for the thin events, by numerical integration
# E[X 1{|X - Y| < d}] = int x e^{-x} P(|x - Y| < d) dx,  P(|x - Y| < d) = e^{-max(x-d,0)} - e^{-(x+d)}
num = integrate(lambda t: t * np.exp(-t) * (np.exp(-np.maximum(t - DELTA, 0)) - np.exp(-(t + DELTA))), 0, 60, 2_000_000)
den = integrate(lambda t: np.exp(-t) * (np.exp(-np.maximum(t - DELTA, 0)) - np.exp(-(t + DELTA))), 0, 60, 2_000_000)
page.show('exact E[X | |X - Y| < 0.01]', num / den, 3)
# |X/Y - 1| < d  <=>  x/(1+d) < Y < x/(1-d)
num = integrate(lambda t: t * np.exp(-t) * (np.exp(-t / (1 + DELTA)) - np.exp(-t / (1 - DELTA))), 0, 60, 2_000_000)
den = integrate(lambda t: np.exp(-t) * (np.exp(-t / (1 + DELTA)) - np.exp(-t / (1 - DELTA))), 0, 60, 2_000_000)
page.show('exact E[X | |X/Y - 1| < 0.01]', num / den, 3)

# ------------------------------------------------------------------ 5. worked problems
print('\n=== 5. Worked problems ===')
# Problem 1: density 2 on the triangle 0 < y < x < 1 (checked by exact polynomial integrals and a grid)
EX, EX2 = Fr(2, 3), Fr(1, 2)             # int 2x * x, int 2x * x^2
VX = EX2 - EX ** 2
EY = EX / 2
VY = EX2 / 12 + VX / 4
assert (VX, EY, VY) == (Fr(1, 18), Fr(1, 3), Fr(1, 18))
EY_direct = 2 * (Fr(1, 2) - Fr(1, 3))    # int y * 2(1 - y)
EY2_direct = 2 * (Fr(1, 3) - Fr(1, 4))
assert EY_direct == EY and EY2_direct - EY_direct ** 2 == VY
EXY = EX2 / 2
COV = EXY - EX * EY
assert COV == Fr(1, 36) and COV ** 2 / (VX * VY) == Fr(1, 4)
assert VY * (1 - Fr(1, 4)) == EX2 / 12 == Fr(1, 24)
gx = (np.arange(2000) + 0.5) / 2000
X_, Y_ = np.meshgrid(gx, gx, indexing='ij')
w = np.where(Y_ < X_, 2.0, 0.0) / 2000 ** 2
assert abs(w.sum() - 1) < 2e-3 and abs((w * Y_).sum() - 1 / 3) < 2e-3 and abs((w * X_ * Y_).sum() - 0.25) < 2e-3
page.show('P1 Var(Y) = 1/18', Fr(1, 18), 4)
page.show('P1 1/24', Fr(1, 24), 4)
page.show('P1 1/72', Fr(1, 72), 4)
# Problem 4: random sum, exact
assert LAM * MEAN == 8 and LAM * (MEAN ** 2) + LAM * MEAN ** 2 == 32
page.show('P4 sd', math.sqrt(32), 2)
page.show('P4 Cov(S, N)', MEAN * LAM, 0)
page.show('P4 Corr(S, N)', MEAN * LAM / math.sqrt(32 * LAM), 4)
# Problem 5: X, Y independent exponential(1): E[X | X - Y = 0] = 1/2, E[X | X/Y = 1] = 1
assert abs(integrate(lambda t: t * 2 * np.exp(-2 * t), 0, 60) - 0.5) < 1e-6
assert abs(integrate(lambda t: t * 4 * t * np.exp(-2 * t), 0, 60) - 1.0) < 1e-6
assert abs(integrate(lambda t: 4 * t * np.exp(-2 * t), 0, 60) - 1.0) < 1e-6
# the density of R = X/Y is 1/(1 + r)^2 and f_{X,R}(x, 1) = x e^{-2x}: check P(R <= 1) = 1/2 and f_R(1) = 1/4
assert abs(integrate(lambda t: t * np.exp(-2 * t), 0, 60) - 0.25) < 1e-6

out['ages'] = ages
out['count'] = [cnt[x] for x in ages]
out['m'] = [m[x] for x in ages]
out['a'], out['b'], out['mu'] = a0, b, mu
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
with open(os.path.join(HERE, 'data', f'{SLUG}.json'), 'w', encoding='utf-8') as fh:
    json.dump(out, fh, indent=1)
print('wrote data/' + SLUG + '.json')
page.done()
