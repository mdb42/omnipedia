"""Numbers for the library article "Random Variables and Distribution Functions"
(app/content/library/random-variables-and-distribution-functions.md).

Populations (as on the course pages, treated as finite populations, no survey weights):
- the systolic blood pressure of the 5,247 NHANES 2017-2018 adults with a reading
  (statdata.nhanes_sbp(): each adult's mean of the available readings BPXSY1-3);
- high-sensitivity C-reactive protein of the adults with a result (HSCRP_J, LBXHSCRP, mg/L;
  LBDHRPLC = 1 marks a result below the lower limit of detection, stored as a fill value),
  loaded exactly as tools/experiments/applied-statistics/central-limit-theorem.py loads it.

Parts
1. The distribution function and the quantile function of the blood pressure population, exact
   (Fractions of counts): values, jumps, the equivalence Q(u) <= x  <=>  u <= F(x) checked for every
   value x and a grid of u, F(Q(u)) >= u, Q(F(x)) <= x.
2. C-reactive protein: the atom at the detection limit.
3. The probability integral transform: tenths of Phi((x - mu)/sigma) over the population; the
   distribution of F(X) for the population's own F: P(F(X) <= u) <= u with equality exactly at the
   values of F.
4. Seeded simulation (30 seeds, 10,000 draws each; numpy default_rng(seed)):
   (a) inverse transform: Q(U) for the blood pressure population, sup distance between the
       empirical distribution function of the draws and F;
   (b) U -> -ln(1 - U): sup distance from the exponential distribution function;
   (c) exponential draws from numpy's own generator pushed through F(x) = 1 - exp(-x): sup distance
       from the uniform distribution function.
   Medians and quartiles are exact Fractions where the statistic is a count ratio, otherwise floats.
5. Worked problems (exact arithmetic where possible; numerical integration checks of the densities).

Needs the system Python (pandas for the NHANES files, NumPy). About 20 seconds.
Run: python tools/experiments/statistics/random-variables-and-distribution-functions.py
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

SLUG = 'random-variables-and-distribution-functions'
SEEDS = range(30)
REPS = 10_000
page = Page(SLUG)
out = {}


def note(label, value, places):
    """Print a value that the article does not show (context only)."""
    print(f'  [not on the page] {label}: {float(value):.{places}f}')

sd.NHANES['HSCRP_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HSCRP_J.xpt',
    '19109fab0661ba23352bdf17dd9828bbd5dd8be34759888a2a64d9e33397bfe6')

# ------------------------------------------------------------------ 1. blood pressure
print('=== 1. Blood pressure population ===')
sbp, _ = sd.nhanes_sbp()
N = len(sbp)
page.text('N', f'{N:,}')
# each value is a mean of 1, 2 or 3 integer readings: 6 * value is an integer
six = np.rint(6 * sbp).astype(np.int64)
assert np.abs(6 * sbp - six).max() < 1e-9
vals6, counts = np.unique(six, return_counts=True)
cum = np.cumsum(counts)
assert cum[-1] == N
page.ctx('distinct values and range', f'have {len(vals6)} different systolic pressures between '
         f'{fmt(vals6[0] / 6, 2)} and {int(vals6[-1]) // 6} mm Hg')
assert vals6[-1] % 6 == 0
page.ctx('distinct values, again', f'all {len(vals6)} values $x$')
imax = int(counts.argmax())
page.ctx('largest atom', f'Its largest jump is at {fmt(vals6[imax] / 6, 2)}, the pressure of {int(counts[imax])} adults, '
         f'a probability of {fmt(Fr(int(counts[imax]), N), 4)}')
page.show('largest atom, value', vals6[imax] / 6, 2)
page.show('largest atom, share', Fr(int(counts[imax]), N), 4)
page.show('min', vals6[0] / 6, 2)


def F(x):
    """P(X <= x) as an exact Fraction, x a Fraction or number."""
    k = int(np.searchsorted(vals6, math.floor(Fr(x) * 6), side='right'))
    return Fr(int(cum[k - 1]), N) if k else Fr(0)


def Q(u):
    """inf{x : F(x) >= u} as an exact Fraction, 0 < u < 1."""
    need = math.ceil(Fr(u) * N)                     # smallest count c with c/N >= u
    k = int(np.searchsorted(cum, need, side='left'))
    return Fr(int(vals6[k]), 6)


for x in (120, 130, 140):
    page.show(f'F({x})', F(x), 4)
    (page.text if x < 140 else print)(f'count <= {x}', f'{int(F(x) * N):,}')
page.show('P(120 < X <= 130)', F(130) - F(120), 4)
page.show('P(X > 140)', 1 - F(140), 4)
# a jump: P(X = 120) = F(120) - F(120-)
k120 = int(np.searchsorted(vals6, 720))
assert vals6[k120] == 720
page.words('adults at exactly 120', int(counts[k120]), 'Sixty adults have a pressure of exactly 120')
page.ctx('P(X = 120) as a ratio', f'$P(X = 120) = {int(counts[k120])}/5{{,}}247 = {fmt(Fr(int(counts[k120]), N), 4)}$')
page.show('P(X = 120)', Fr(int(counts[k120]), N), 4)
page.show('F(120-)', F(120) - Fr(int(counts[k120]), N), 4)
# a flat stretch: no value strictly between 120 and the next value
nxt = Fr(int(vals6[k120 + 1]), 6)
page.show('next value after 120', nxt, 2)
for u, places in ((Fr(1, 4), 2), (Fr(1, 2), 2), (Fr(3, 4), 2), (Fr(95, 100), 2)):
    q = Q(u)
    page.show(f'Q({float(u)})', q, places)
    (page.show if u < Fr(9, 10) else note)(f'F(Q({float(u)}))', F(q), 4)
    assert F(q) >= u
med = Q(Fr(1, 2))
kmed = int(np.searchsorted(vals6, int(med * 6)))
page.words('adults at the median value', int(counts[kmed]), 'Seventy-nine adults have exactly that pressure')
page.show('F(median-)', F(med) - Fr(int(counts[kmed]), N), 4)
# the equivalence Q(u) <= x  <=>  u <= F(x), for every value and every u = j/1000 and every F value
grid = [Fr(j, 1000) for j in range(1, 1000)] + [Fr(int(c), N) for c in cum[:-1]]
qs = {u: Q(u) for u in grid}
Fx = [Fr(int(c), N) for c in cum]
xs = [Fr(int(v), 6) for v in vals6]
n_checked = 0
for u in grid:
    qu = qs[u]
    for x, fx in zip(xs, Fx):
        assert (qu <= x) == (u <= fx)
        n_checked += 1
print(f'  equivalence Q(u) <= x <=> u <= F(x) checked on {n_checked:,} pairs')
page.ctx('pairs checked', f'and {len(grid):,} levels $u$ (the thousandths and every value that $F$ takes), {n_checked:,} pairs')
for x, fx in zip(xs, Fx):
    if fx < 1:
        assert Q(fx) == x                       # Q(F(x)) = x at a value x (it is <= x in general)
assert F(Fr(241, 2)) == F(120) and Q(F(Fr(241, 2))) == 120        # a flat stretch: Q(F(120.5)) = 120 < 120.5
page.ctx('flat stretch', f'$F(120.5) = F(120) = {fmt(F(120), 4)}$')
page.ctx('flat stretch, quantile', 'take $x = 120.5$, between the values 120 and 120.67: $Q(F(120.5)) = 120$')
mu, sigma = float(sbp.mean()), float(sbp.std())
page.show('mu', mu, 2)
page.show('sigma', sigma, 2)

# ------------------------------------------------------------------ 2. CRP
print('\n=== 2. C-reactive protein ===')
demo = sd.read_xpt('DEMO_J.xpt')
crp_t = sd.read_xpt('HSCRP_J.xpt').merge(demo[['SEQN', 'RIDAGEYR']], on='SEQN')
crp_t = crp_t[(crp_t.RIDAGEYR >= 18) & crp_t.LBXHSCRP.notna()]
crp = crp_t.LBXHSCRP.to_numpy()
M = len(crp)
below = int((crp_t.LBDHRPLC == 1).sum())
fill = np.unique(crp[(crp_t.LBDHRPLC == 1).to_numpy()])
print('  fill values for results below the limit:', fill, ' smallest values:', np.unique(crp)[:4])
assert len(fill) == 1 and abs(fill[0] - 0.11) < 1e-9 and crp.min() == fill[0]
page.text('CRP adults', f'{M:,}')
page.words('CRP below limit', below, f'Twelve adults, {fmt(Fr(100 * below, M), 2)}% of the {M:,}, have it')
page.show('CRP share below limit, percent', Fr(100 * below, M), 2)
cv, cc = np.unique(crp, return_counts=True)
print('  [not on the page] CRP distinct values:', len(cv))
note('CRP median', float(np.sort(crp)[math.ceil(M / 2) - 1]), 2)       # Q(1/2) = order statistic ceil(M/2)

# ------------------------------------------------------------------ 3. probability integral transform
print('\n=== 3. Probability integral transform on the population ===')
Phi = np.vectorize(sd.N01.cdf)
t = Phi((sbp - mu) / sigma)
tenths = np.minimum((t * 10).astype(int), 9)
shares = np.bincount(tenths, minlength=10)
assert shares.sum() == N
for j, c in enumerate(shares):
    page.show(f'normal-model PIT, tenth {j + 1}', Fr(int(c), N), 3)
out['pit_normal_tenths'] = [int(c) for c in shares]
page.ctx('PIT table row', '| Share | ' + ' | '.join(fmt(Fr(int(c), N), 3) for c in shares) + ' |')
assert 1.8 < 0.1 / (shares[0] / N) < 2.0 and all(c / N > 0.1 for c in shares[1:5])
page.ctx('PIT, lowest tenth in words', 'The model expects nearly twice as many adults in its lowest tenth as there are, '
         'and too few in the next four')
page.ctx('PIT, lowest tenth in the closing', f'puts {fmt(Fr(100 * int(shares[0]), N), 1)}% of the adults in the lowest tenth where 10% belong')
# the population's own F: F(X) takes the value F(x_k) with probability p_k, so
# P(F(X) <= u) = max{F(x_k) : F(x_k) <= u} (0 if none): never above u, equal to u exactly at values of F
worst = Fr(0)
for k in range(len(Fx)):
    lo = Fx[k - 1] if k else Fr(0)
    worst = max(worst, Fx[k] - lo)            # sup over u of u - P(F(X) <= u) is the largest jump
page.show('largest gap u - P(F(X) <= u)', worst, 4)
assert worst == Fr(int(counts.max()), N)
for u in (Fr(1, 10), Fr(1, 2), Fr(9, 10)):
    below_u = [f for f in Fx if f <= u]
    p = below_u[-1] if below_u else Fr(0)
    page.show(f'P(F(X) <= {float(u)})', p, 4)
    assert p <= u

# ------------------------------------------------------------------ 4. simulation
print('\n=== 4. Simulation: 30 seeds, 10,000 draws each ===')
sorted_pop = np.sort(sbp)
Fvals = cum / N


def sup_dist_discrete(draws):
    """sup_x |F_n(x) - F(x)| for draws from the population's values."""
    d6 = np.rint(6 * draws).astype(np.int64)
    c = np.searchsorted(np.sort(d6), vals6, side='right') / len(d6)
    return float(np.abs(c - Fvals).max())


def sup_dist_continuous(draws, cdf):
    """Kolmogorov distance between the empirical distribution function of draws and a continuous cdf."""
    x = np.sort(draws)
    n = len(x)
    f = cdf(x)
    return float(max((np.arange(1, n + 1) / n - f).max(), (f - np.arange(0, n) / n).max()))


da, db, dc, share130 = [], [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    u = rng.random(REPS)
    # Q(u) = order statistic number ceil(uN) of the population (u > 0 with probability 1)
    idx = np.ceil(u * N).astype(int) - 1
    assert idx.min() >= 0
    draws = sorted_pop[idx]
    da.append(sup_dist_discrete(draws))
    share130.append(int((draws <= 130).sum()))
    db.append(sup_dist_continuous(-np.log1p(-u), lambda x: 1 - np.exp(-x)))
    e = rng.exponential(1.0, REPS)
    dc.append(sup_dist_continuous(1 - np.exp(-e), lambda x: x))
ROWS = {'(a) Q(U), blood pressure': "| $Q(U)$, blood pressure population | the population's $F$ | {} | {} to {} |",
        '(b) -ln(1-U), exponential': '| $-\\ln(1 - U)$ | exponential, $1 - e^{{-x}}$ | {} | {} to {} |',
        '(c) F(X), uniform': "| $1 - e^{{-X}}$, $X$ from NumPy's exponential generator | uniform | {} | {} to {} |"}
for label, d in (('(a) Q(U), blood pressure', da), ('(b) -ln(1-U), exponential', db), ('(c) F(X), uniform', dc)):
    med, q1, q3 = sd.median_iqr(d)
    page.ctx(f'{label}: table row', ROWS[label].format(fmt(med, 4), fmt(q1, 4), fmt(q3, 4)))
    page.show(f'{label}: median sup distance', med, 4)
    page.show(f'{label}: Q1', q1, 4)
    page.show(f'{label}: Q3', q3, 4)
s = sorted(share130)


def exact_q(c, qq):
    pos = Fr(len(c) - 1) * qq
    lo = math.floor(pos)
    hi = min(lo + 1, len(c) - 1)
    return (c[lo] + (pos - lo) * (c[hi] - c[lo])) / REPS


page.show('share of draws <= 130: median', exact_q(s, Fr(1, 2)), 4)
page.show('share of draws <= 130: Q1', exact_q(s, Fr(1, 4)), 4)
page.show('share of draws <= 130: Q3', exact_q(s, Fr(3, 4)), 4)
page.ctx('share of draws <= 130, sentence', f'had median {fmt(exact_q(s, Fr(1, 2)), 4)} (interquartile range '
         f'{fmt(exact_q(s, Fr(1, 4)), 4)} to {fmt(exact_q(s, Fr(3, 4)), 4)}), against $F(130) = {fmt(F(130), 4)}$')
page.ctx('simulation size', f'drew {REPS:,} uniform numbers for each of {len(SEEDS)} seeds')
page.ctx('scale of the distances', f'a little under $1/\\sqrt{{10{{,}}000}} = {fmt(1 / math.sqrt(REPS), 2)}$')
assert REPS == 10_000 and max(sd.median_iqr(d)[0] for d in (da, db, dc)) < 1 / math.sqrt(REPS)
# the size a sup distance should have: 1.36/sqrt(n) is the 95% point of Kolmogorov's limit law (not used on the page)
print(f'  for scale: 1/sqrt(REPS) = {1 / math.sqrt(REPS):.4f}')

# ------------------------------------------------------------------ 5. worked problems
print('\n=== 5. Worked problems ===')


def integrate(f, a, b, n=200_000):
    """Midpoint rule."""
    h = (b - a) / n
    x = a + h * (np.arange(n) + 0.5)
    return float(np.sum(f(x)) * h)


# Problem 1: R = max(Y, 1/2), Y exponential with mean 1
c = 0.5
atom = 1 - math.exp(-c)
page.show('P1 atom 1 - e^{-1/2}', atom, 4)
page.show('P1 F(1)', 1 - math.exp(-1), 4)
page.show('P1 P(1/2 < R <= 1)', math.exp(-c) - math.exp(-1), 4)
page.show('P1 P(R < 1)', 1 - math.exp(-1), 4)
page.show('P1 median ln 2', math.log(2), 4)
page.show('P1 e^{-1/2}', math.exp(-c), 4)
# F(R): atom of size 0.3935 at the value 0.3935, uniform on (0.3935, 1)
for u in (0.2, 0.3935, 0.5):
    p = 0.0 if u < atom else u
    print(f'  P1 P(F(R) <= {u}) = {p:.4f}')
rng = np.random.default_rng(0)
r = np.maximum(rng.exponential(1.0, 400_000), c)
FR = 1 - np.exp(-r)
assert abs((FR <= 0.5).mean() - 0.5) < 0.005 and (FR <= 0.2).mean() == 0.0
assert abs((r == c).mean() - atom) < 0.005

# Problem 2: the count K of the course page (2,778, 269, 268, 1,415 of 4,730)
cnt = [2778, 269, 268, 1415]
tot = sum(cnt)
assert tot == 4730
FK = [Fr(sum(cnt[:k + 1]), tot) for k in range(4)]
for k in range(4):
    if k < 3:
        page.show(f'P2 F({k})', FK[k], 4)
    page.show(f'P2 p({k})', Fr(cnt[k], tot), 4)


def QK(u):
    return next(k for k in range(4) if FK[k] >= u)


assert [QK(Fr(1, 2)), QK(Fr(6, 10)), QK(Fr(65, 100)), QK(Fr(7, 10)), QK(Fr(9, 10))] == [0, 1, 2, 2, 3]
assert QK(FK[0]) == 0 and QK(FK[0] + Fr(1, 10**9)) == 1
# P(F(K) <= u)
for u in (Fr(1, 2), Fr(6, 10), Fr(7, 10)):
    p = sum((Fr(cnt[k], tot) for k in range(4) if FK[k] <= u), Fr(0))
    if u == Fr(1, 2):
        assert p == 0
    else:
        page.show(f'P2 P(F(K) <= {float(u)})', p, 4)
    assert p <= u
# inverse transform by simulation
TOL = 0.005
u = np.random.default_rng(1).random(200_000)
kk = np.searchsorted(np.array([float(f) for f in FK]), u, side='left')
assert np.abs(np.bincount(kk, minlength=4) / len(u) - np.array(cnt) / tot).max() < TOL
page.ctx('P2 simulation', f'The script does this {len(u):,} times and recovers the four shares to within {TOL}')
page.ctx('P2 adults', f'for each of {tot:,} adults with three blood pressure readings')
page.ctx('quartiles as the course page prints them', f'the values {float(Q(Fr(1, 4))):.1f} and {fmt(Q(Fr(3, 4)), 2)} that')
page.ctx('P2 counts', f'{cnt[0]:,} adults have $K = 0$, {cnt[1]} have $K = 1$, {cnt[2]} have $K = 2$ and {cnt[3]:,} have $K = 3$')

# Problem 3: Cauchy from a uniform; Y = 1/X; W = X^2
cauchy = lambda x: 1 / (math.pi * (1 + x * x))          # noqa: E731
u = np.random.default_rng(2).random(400_000)
x = np.tan(math.pi * (u - 0.5))
page.show('P3 P(X <= 1) = 3/4', 0.5 + math.atan(1) / math.pi, 2)
assert abs((x <= 1).mean() - 0.75) < 0.005
page.ctx('P3 Q(0.975)', f'$Q(0.975) = \\tan(0.475\\pi) = {fmt(math.tan(0.475 * math.pi), 3)}$')
assert abs(0.975 - 0.5 - 0.475) < 1e-12
assert abs(integrate(cauchy, -1, 1) - 0.5) < 1e-8
y = 1 / x
for a in (-2.0, -0.3, 0.4, 1.5):
    assert abs((y <= a).mean() - (0.5 + math.atan(a) / math.pi)) < 0.005   # 1/X is Cauchy again
w = x * x
fw = lambda v: 1 / (math.pi * np.sqrt(v) * (1 + v))        # noqa: E731
for a in (0.5, 1.0, 3.0):
    exact = 2 * math.atan(math.sqrt(a)) / math.pi
    assert abs((w <= a).mean() - exact) < 0.005
    # the density integrates to the distribution function (substitute v = s^2 to remove the endpoint singularity)
    assert abs(integrate(lambda s: 2 * s * fw(s * s), 0, math.sqrt(a)) - exact) < 1e-8
page.show('P3 P(W <= 3) = 2/3', 2 * math.atan(math.sqrt(3)) / math.pi, 4)
assert abs(2 * math.atan(1.0) / math.pi - 0.5) < 1e-12

# Problem 4: sums, minima and maxima of independent exponentials with mean 1
page.show('P4 P(S <= 2) = 1 - 3e^{-2}', 1 - 3 * math.exp(-2), 4)
page.show('P4 P(min of 5 <= 0.2) = 1 - e^{-1}', 1 - math.exp(-1), 4)
page.show('P4 P(max of 5 <= 2)', (1 - math.exp(-2)) ** 5, 4)
page.show('P4 median of max of 5', -math.log(1 - 0.5 ** (1 / 5)), 4)
page.show('P4 median of one', math.log(2), 4)
assert 2.8 < -math.log(1 - 0.5 ** (1 / 5)) / math.log(2) < 3.2
page.ctx('P4 ratio of medians in words', 'the largest of five has a median about three times that')
e = np.random.default_rng(3).exponential(1.0, (400_000, 5))
assert abs(((e[:, 0] + e[:, 1]) <= 2).mean() - (1 - 3 * math.exp(-2))) < 0.005
assert abs((e.min(axis=1) <= 0.2).mean() - (1 - math.exp(-1))) < 0.005
assert abs((e.max(axis=1) <= 2).mean() - (1 - math.exp(-2)) ** 5) < 0.005
assert abs(integrate(lambda z: z * np.exp(-z), 0, 2) - (1 - 3 * math.exp(-2))) < 1e-8
# uniform + uniform: triangular density, P(X + Y <= 1/2) = 1/8, P(X + Y <= 3/2) = 7/8
uu = np.random.default_rng(4).random((400_000, 2)).sum(axis=1)
assert abs((uu <= 0.5).mean() - 1 / 8) < 0.005 and abs((uu <= 1.5).mean() - 7 / 8) < 0.005

# text examples: lognormal density integrates to its distribution function; chi-squared with 1 df
ln_pdf = lambda x, m=0.0, s=0.5: np.exp(-(np.log(x) - m) ** 2 / (2 * s * s)) / (x * s * math.sqrt(2 * math.pi))  # noqa: E731
assert abs(integrate(ln_pdf, 1e-9, 2.0) - sd.N01.cdf(math.log(2.0) / 0.5)) < 1e-6
chi1 = lambda v: np.exp(-v / 2) / np.sqrt(2 * math.pi * v)   # noqa: E731
assert abs(integrate(lambda s: 2 * s * chi1(s * s), 0, math.sqrt(3.841)) - (2 * sd.N01.cdf(math.sqrt(3.841)) - 1)) < 1e-8
page.show('chi-squared(1) P(Z^2 <= 3.841)', 2 * sd.N01.cdf(math.sqrt(3.841)) - 1, 3)

# data for the figure
out['values'] = [float(v) / 6 for v in vals6]
out['F'] = [float(f) for f in Fvals]
out['mu'], out['sigma'], out['N'] = mu, sigma, N
out['quartiles'] = [float(Q(Fr(1, 4))), float(Q(Fr(1, 2))), float(Q(Fr(3, 4)))]
import json  # noqa: E402
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
with open(os.path.join(HERE, 'data', f'{SLUG}.json'), 'w', encoding='utf-8') as fh:
    json.dump(out, fh, indent=1)
print('wrote data/' + SLUG + '.json')
page.done()
