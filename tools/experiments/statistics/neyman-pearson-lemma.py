"""Numbers for the library article neyman-pearson-lemma (Statistics / Likelihood and Estimation).

Needs the system Python (pandas reads the NHANES files; NumPy; no SciPy). Data come from the
loaders of tools/experiments/applied-statistics/ (statdata.py, proportions.py, distdata.py), which
download the public NHANES 2017-2018 files to the system temporary folder and check their hashes.

Sections
1. The z test for older adults (statdata.nhanes_sbp): null mean = mean of all 5,247 adults,
   alternative = mean of the 1,923 adults aged 60 and over, sigma = their standard deviation,
   n = 25. The likelihood ratio and its cut-off, the power of the most powerful test, and the
   power of two other tests of the same size (the two-sided z test, and a randomized test on the
   number of observations above the null mean), all under the normal model.
2. The binomial test for young men (proportions.nhanes_bp_status): n = 60, p0 = 0.224,
   p1 = 261/822. Tail probabilities in exact fractions, the randomized most powerful test of size
   exactly 0.05 and its power, against the nonrandomized tests on either side.
3. All 2,048 nonrandomized tests for n = 10 (the figure and worked problem 1): none has more
   power than the randomized Neyman-Pearson test of the same size.
4. Monotone likelihood ratio and the power function: binomial and normal checks.
5. No uniformly most powerful two-sided test: the power of the upper-tailed, lower-tailed and
   two-sided z tests at both alternatives; the two-sided test is unbiased; the sample size at which
   it matches the one-sided test's power.
6. Worked problems: horse-kick deaths (distdata.HORSE_KICKS_BY_CORPS; Poisson, exact fractions
   where possible) and the normal against the Cauchy.
7. Experiment: samples of 25 drawn with replacement from the adults aged 60 and over (alternative)
   and from the same population shifted down to the null mean (null); 30 seeds 7,100,000 + s,
   10,000 samples each; rejection shares of the z test and the count test, median and
   interquartile range over the seeds, computed as exact fractions and rounded half up.

Every number shown on the page is recomputed here and asserted by chk(), which also asserts that
the shown string occurs in the article's Markdown.

Run: python tools/experiments/statistics/neyman-pearson-lemma.py   (about 10 seconds)
"""
import math
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction as Fr
from itertools import product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import distdata as dd  # noqa: E402
import proportions as pr  # noqa: E402
import statdata as sd  # noqa: E402

PAGE = ROOT / 'app' / 'content' / 'library' / 'neyman-pearson-lemma.md'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []
SEEDS = [7_100_000 + s for s in range(30)]
REPS = 10_000


def half_up(fr, places):
    """Round a Fraction half up to the given number of decimals, as a string."""
    scaled = fr * 10 ** places
    n = math.floor(scaled + Fr(1, 2))
    sign = '-' if n < 0 else ''
    n = abs(n)
    whole, part = divmod(n, 10 ** places)
    return f'{sign}{whole:,}.{part:0{places}d}' if places else f'{sign}{whole:,}'


def chk(value, shown, near=None, window=160):
    """Assert that value, rounded half up to the decimals of `shown` (a Fraction exactly, a float from its
    exact binary value), is the string shown, and that the page shows it as a whole number, not as part of
    a longer one. With `near`, the string must occur within `window` characters after an occurrence of the
    anchor text: used for short strings that occur in many places."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    if isinstance(value, Fr):
        got = half_up(value, places)
    else:
        d = Decimal(float(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        got = f'{d:,.{places}f}'
    assert got == shown, (got, shown)
    if not page:
        return
    pat = re.compile(r'(?<![0-9.,])' + re.escape(shown) + r'(?![0-9]|[.,][0-9])')
    if near is None:
        ok = pat.search(page) is not None
    else:
        starts = [m.end() for m in re.finditer(re.escape(near), page)]
        assert starts, f'anchor not on the page: {near}'
        ok = any(pat.search(page[a:a + window]) for a in starts)
    if not ok:
        missing.append(shown if near is None else f'{shown} after "{near}"')


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def binom_pmf_exact(n, p):
    """List of exact Fractions P(X = x), x = 0..n, for a Fraction p."""
    return [math.comb(n, x) * p ** x * (1 - p) ** (n - x) for x in range(n + 1)]


def np_binomial(n, p0, alpha):
    """Cut-off c and randomization gamma of the upper-tailed test of exact size alpha:
    reject when X > c, reject with probability gamma when X = c."""
    f0 = binom_pmf_exact(n, p0)
    tail = Fr(0)
    for c in range(n, -1, -1):
        if tail + f0[c] > alpha:
            return c, (alpha - tail) / f0[c]
        tail += f0[c]
    raise ValueError


def exact_median_iqr(counts, reps=REPS):
    c = sorted(int(v) for v in counts)

    def quantile(qq):
        pos = Fr(len(c) - 1) * qq
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return (c[lo] + (pos - lo) * (c[hi] - c[lo])) / reps

    out = quantile(Fr(1, 2)), quantile(Fr(1, 4)), quantile(Fr(3, 4))
    ref = sd.median_iqr([v / reps for v in c])
    assert all(abs(float(e) - f) < 1e-12 for e, f in zip(out, ref))
    return out


# ---- 1. the z test for older adults ------------------------------------------------------------
print('1. z test')
sbp, age = sd.nhanes_sbp()
old = sbp[age >= 60]
assert len(sbp) == 5247 and len(old) == 1923
mu0 = float(sbp.mean())
mu1 = float(old.mean())
sigma = float(old.std())
delta = mu1 - mu0
n = 25
se = sigma / math.sqrt(n)
lam = delta / se
z95, z975 = sd.z(0.95), sd.z(0.975)
cut = mu0 + z95 * se
print(f'  mu0 {mu0:.4f} mu1 {mu1:.4f} sigma {sigma:.4f} delta {delta:.4f} se {se:.4f} lambda {lam:.4f}')
print(f'  z95 {z95:.4f} cut-off for the mean {cut:.3f}')
# the likelihood ratio as a function of the sample mean: ln r = n delta (xbar - mu0)/sigma^2 - n delta^2/(2 sigma^2)
slope = n * delta / sigma ** 2
const = n * delta ** 2 / (2 * sigma ** 2)
ln_k = slope * (cut - mu0) - const
assert abs(ln_k - (lam * z95 - lam ** 2 / 2)) < 1e-12
print(f'  ln r = {slope:.4f} (xbar - mu0) - {const:.4f};  ln k {ln_k:.4f}  k {math.exp(ln_k):.4f}')
pow_one = Phi(lam - z95)
pow_two = Phi(lam - z975) + Phi(-lam - z975)
print(f'  power one-sided z {pow_one:.4f}; two-sided z {pow_two:.4f}')
# the count test: K = number of the 25 observations above mu0; Bin(25, 1/2) under the null
half = Fr(1, 2)
c_cnt, g_cnt = np_binomial(25, half, Fr(1, 20))
f0c = binom_pmf_exact(25, half)
print(f'  count test: reject K > {c_cnt}, with prob {float(g_cnt):.4f} at K = {c_cnt}; '
      f'P0(K >= 18) {float(sum(f0c[18:])):.4f} P0(K >= 17) {float(sum(f0c[17:])):.4f} P0(K = 17) {float(f0c[17]):.4f}')
q1 = Phi(delta / sigma)                       # P(an observation exceeds mu0) under the alternative
f1c = pr.binom_pmf(25, q1)
pow_cnt = float(f1c[c_cnt + 1:].sum() + float(g_cnt) * f1c[c_cnt])
print(f'  P1(obs > mu0) {q1:.4f}; power of the count test {pow_cnt:.4f}')
# a z test on the first 16 observations only, same size
pow_16 = Phi(delta / (sigma / 4) - z95)
print(f'  power of the z test on 16 of the 25 observations {pow_16:.4f}')

# ---- 2. the binomial test for young men ------------------------------------------------------------
print('2. binomial test')
d = pr.nhanes_bp_status()
men = d[(d.age >= 18) & (d.age <= 39) & (d.sex == 1)]
assert len(men) == 822 and int(men.htn.sum()) == 261
p0 = Fr(224, 1000)
p1 = Fr(261, 822)
N = 60
alpha = Fr(1, 20)
f0 = binom_pmf_exact(N, p0)
f1 = binom_pmf_exact(N, p1)
assert sum(f0) == 1 and sum(f1) == 1
for k in (19, 20, 21):
    print(f'  P0(X >= {k}) = {float(sum(f0[k:])):.6f}   P1(X >= {k}) = {float(sum(f1[k:])):.6f}')
print(f'  P0(X = 19) = {float(f0[19]):.5f}  P1(X = 19) = {float(f1[19]):.5f}')
c60, g60 = np_binomial(N, p0, alpha)
size60 = sum(f0[c60 + 1:]) + g60 * f0[c60]
pow60 = sum(f1[c60 + 1:]) + g60 * f1[c60]
assert size60 == alpha
print(f'  c = {c60}, gamma = {float(g60):.4f}, power {float(pow60):.4f}')
ratio = lambda x: (p1 / p0) ** x * ((1 - p1) / (1 - p0)) ** (N - x)  # noqa: E731
print(f'  r(19) = {float(ratio(19)):.4f}  r(20) = {float(ratio(20)):.4f}  r(15) = {float(ratio(15)):.4f}; '
      f'odds ratio factor {float((p1 / p0) / ((1 - p1) / (1 - p0))):.4f}')
# another test of size exactly 0.05 that is not of the Neyman-Pearson form: the equal-tailed two-sided
# randomized test, 0.025 in each tail
cu, gu = np_binomial(N, p0, alpha / 2)
tail = Fr(0)
for cl in range(N + 1):
    if tail + f0[cl] > alpha / 2:
        gl = (alpha / 2 - tail) / f0[cl]
        break
    tail += f0[cl]
size_alt = sum(f0[cu + 1:]) + gu * f0[cu] + sum(f0[:cl]) + gl * f0[cl]
pow_alt = sum(f1[cu + 1:]) + gu * f1[cu] + sum(f1[:cl]) + gl * f1[cl]
assert size_alt == alpha
print(f'  equal-tailed test: reject X > {cu} (gamma {float(gu):.4f} at {cu}) or X < {cl} (gamma {float(gl):.4f} at {cl}); power {float(pow_alt):.4f}')

# ---- 3. all nonrandomized tests for n = 10 ----------------------------------------------------------
print('3. n = 10')
n10 = 10
g0 = binom_pmf_exact(n10, p0)
g1 = binom_pmf_exact(n10, p1)
g0f = np.array([float(v) for v in g0])
g1f = np.array([float(v) for v in g1])
regions = np.array(list(product([0, 1], repeat=n10 + 1)), dtype=float)
sizes = regions @ g0f
powers = regions @ g1f
assert len(sizes) == 2048


def np_power(a):
    """Power of the randomized Neyman-Pearson test of size a (piecewise linear in a), n = 10."""
    tail0 = tail1 = 0.0
    for c in range(n10, -1, -1):
        if tail0 + g0f[c] >= a:
            return tail1 + (a - tail0) / g0f[c] * g1f[c]
        tail0 += g0f[c]
        tail1 += g1f[c]
    return 1.0


gap = np.array([np_power(a) - b for a, b in zip(sizes, powers)])
assert gap.min() > -1e-12
on_boundary = int((gap < 1e-12).sum())
print(f'  2048 tests; smallest (NP power - power) {gap.min():.2e}; tests on the boundary: {on_boundary}')
for k in (4, 5, 6, 7):
    print(f'  P0(X >= {k}) = {float(sum(g0[k:])):.5f}  P1(X >= {k}) = {float(sum(g1[k:])):.5f}  '
          f'P0(X = {k}) = {float(g0[k]):.5f} P1(X = {k}) = {float(g1[k]):.5f}')
c10, gam10 = np_binomial(n10, p0, alpha)
pow10 = sum(g1[c10 + 1:]) + gam10 * g1[c10]
print(f'  c = {c10}, gamma = {float(gam10):.4f}, power {float(pow10):.4f}')
# best nonrandomized test of size at most 0.05
ok = sizes <= 0.05 + 1e-15
best = int(np.argmax(np.where(ok, powers, -1)))
print(f'  best nonrandomized level-0.05 test: region {[x for x in range(11) if regions[best][x]]} '
      f'size {sizes[best]:.5f} power {powers[best]:.5f}')
print('  x  f0  f1 :', '; '.join(f'{x} {float(g0[x]):.4f} {float(g1[x]):.4f}' for x in range(11)))
r10 = [float((p1 / p0) ** x * ((1 - p1) / (1 - p0)) ** (n10 - x)) for x in range(11)]
print('  r(x), n = 10:', ' '.join(f'{v:.4f}' for v in r10))

# ---- 4. monotone likelihood ratio and the power function -------------------------------------------
print('4. power function of the randomized test, n = 60')
for p in (0.10, 0.15, 0.20, 0.224, 0.25, 0.30, 0.3175, 0.35, 0.40):
    f = pr.binom_pmf(N, p)
    print(f'  p = {p:.4f}: {float(f[c60 + 1:].sum() + float(g60) * f[c60]):.4f}')
grid = np.linspace(0.001, 0.999, 999)
vals = [float(pr.binom_pmf(N, p)[c60 + 1:].sum() + float(g60) * pr.binom_pmf(N, p)[c60]) for p in grid]
assert all(b >= a - 1e-12 for a, b in zip(vals, vals[1:])), 'power function decreases'
assert all(b > a for a, b in zip(vals, vals[1:]) if 1e-6 < a < 1 - 1e-6), 'power function not strictly increasing'

# ---- 5. no uniformly most powerful two-sided test ----------------------------------------------------
print('5. three z tests at the two alternatives')
up = lambda m: Phi((m - mu0) / se - z95)                                   # noqa: E731
lo = lambda m: Phi(-(m - mu0) / se - z95)                                  # noqa: E731
two = lambda m: Phi((m - mu0) / se - z975) + Phi(-(m - mu0) / se - z975)   # noqa: E731
for m in (mu0 - delta, mu0, mu0 + delta):
    print(f'  mean {m:.2f}: upper {up(m):.4f} lower {lo(m):.6f} two-sided {two(m):.4f}')
print(f'  upper-tailed test at mu0 - delta: {up(mu0 - delta):.2e}')
lams = np.linspace(-6, 6, 2401)
two_l = np.array([Phi(l - z975) + Phi(-l - z975) for l in lams])
assert abs(two_l.min() - 0.05) < 1e-12 and abs(lams[two_l.argmin()]) < 1e-12      # unbiased: least power at the null
n_two = next(m for m in range(25, 200) if Phi(delta / (sigma / math.sqrt(m)) - z975) + Phi(-delta / (sigma / math.sqrt(m)) - z975) >= pow_one)
two_at = lambda m: Phi(delta / (sigma / math.sqrt(m)) - z975) + Phi(-delta / (sigma / math.sqrt(m)) - z975)  # noqa: E731
z_pow = sd.z(pow_one)
n_formula = ((z975 + z_pow) * sigma / delta) ** 2
print(f'  two-sided test needs n = {n_two} to reach {pow_one:.4f}: power {two_at(n_two - 1):.4f} at {n_two - 1}, {two_at(n_two):.4f} at {n_two}; '
      f'formula {n_formula:.2f} with z_power {z_pow:.4f}')

# ---- 6. worked problems ------------------------------------------------------------------------------
print('6. worked problems')
# horse kicks: 20 years of one corps, total T ~ Poisson(20 lambda); null rate 0.61 = 122/200
years = sorted(dd.HORSE_KICKS_BY_CORPS)
table = np.array([dd.HORSE_KICKS_BY_CORPS[y] for y in years])
tot = dict(zip(dd.HORSE_KICK_CORPS, table.sum(axis=0)))
regular = [c for c in dd.HORSE_KICK_CORPS if c not in ('G', 'I', 'VI', 'XI')]
assert len(years) == 20 and sum(tot[c] for c in regular) == 122
print('  totals by corps:', {k: int(v) for k, v in tot.items()})
m0 = 12.2


def pois_pmf(k, m):
    return math.exp(-m + k * math.log(m) - math.lgamma(k + 1))


def pois_sf(k, m):          # P(T >= k)
    return 1.0 - math.fsum(pois_pmf(j, m) for j in range(k))


for k in (16, 17, 18, 19, 20, 25):
    print(f'  P(T >= {k} | 12.2) = {pois_sf(k, m0):.5f}   P(T = {k}) = {pois_pmf(k, m0):.5f}')
cp = next(k for k in range(100) if pois_sf(k + 1, m0) <= 0.05)
gp = (0.05 - pois_sf(cp + 1, m0)) / pois_pmf(cp, m0)
print(f'  Poisson: reject T > {cp}, gamma {gp:.4f} at T = {cp}')
for rate in (0.8, 1.0, 1.2):
    m = 20 * rate
    print(f'  power at rate {rate}: randomized {pois_sf(cp + 1, m) + gp * pois_pmf(cp, m):.4f}  nonrandomized {pois_sf(cp + 1, m):.4f}')
# normal against Cauchy, one observation
r_c = lambda x: (1 / (math.pi * (1 + x * x))) / (math.exp(-x * x / 2) / math.sqrt(2 * math.pi))  # noqa: E731
print(f'  Cauchy/normal ratio at 0: {r_c(0):.4f}; at 1: {r_c(1):.4f}; at 1.96: {r_c(z975):.4f}')
pow_cauchy = 1 - 2 / math.pi * math.atan(z975)
pow_cauchy_one = 0.5 - math.atan(z95) / math.pi
print(f'  power of |x| > 1.96 against the Cauchy: {pow_cauchy:.4f}; of x > 1.645: {pow_cauchy_one:.4f}')
# with k between r(1) and r(0): region |x| < a or |x| > b
kk = 0.75
fa = lambda x: r_c(x) - kk  # noqa: E731
a_ = sd._bisect(fa, 0.0, 1.0)
b_ = sd._bisect(fa, 1.0, 5.0)
size_k = (2 * Phi(a_) - 1) + 2 * (1 - Phi(b_))
pow_k = 2 / math.pi * math.atan(a_) + 1 - 2 / math.pi * math.atan(b_)
print(f'  k = 0.75: a {a_:.4f} b {b_:.4f} size {size_k:.4f} power {pow_k:.4f}')

# ---- 7. experiment on the NHANES populations ----------------------------------------------------------
print('7. experiment')
null_pop = old - delta                      # the older adults shifted to the null mean
assert abs(null_pop.mean() - mu0) < 1e-9
share_above_null = float((null_pop > mu0).mean())
share_above_alt = float((old > mu0).mean())
print(f'  share of the population above mu0: null {share_above_null:.4f}, alternative {share_above_alt:.4f}')
res = {'z0': [], 'z1': [], 'c0': [], 'c1': []}
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    for tag, pop in (('0', null_pop), ('1', old)):
        x = pop[rng.integers(0, len(pop), size=(REPS, n))]
        u = rng.random(REPS)
        res['z' + tag].append(int((x.mean(axis=1) >= cut).sum()))
        k = (x > mu0).sum(axis=1)
        res['c' + tag].append(int(((k > c_cnt) | ((k == c_cnt) & (u < float(g_cnt)))).sum()))
sim = {key: exact_median_iqr(v) for key, v in res.items()}
for key, (m, a, b) in sim.items():
    print(f'  {key}: median {float(m):.5f} IQR {float(a):.5f} to {float(b):.5f}')
# what the binomial model gives the count test in these two populations
cnt_null_exact = float(pr.binom_pmf(25, share_above_null)[c_cnt + 1:].sum() + float(g_cnt) * pr.binom_pmf(25, share_above_null)[c_cnt])
cnt_alt_exact = float(pr.binom_pmf(25, share_above_alt)[c_cnt + 1:].sum() + float(g_cnt) * pr.binom_pmf(25, share_above_alt)[c_cnt])
print(f'  count test, exact from the population shares: null {cnt_null_exact:.4f} alternative {cnt_alt_exact:.4f}')

# ---- checks against the page ---------------------------------------------------------------------------
# opening and the z test. sigma is the standard deviation (divisor N) of the adults aged 60 and over, not of all adults
chk(float(sbp.std()), '20.12'); chk(len(sbp), '5,247'); chk(len(old), '1,923'); chk(sim['z0'][0], '0.0550')
assert abs(sigma - 21.0240) < 5e-5 and abs(float(sbp.std()) - 20.1247) < 5e-5
chk(mu1, '136.85'); chk(delta, '10.49'); chk(mu0, '126.36'); chk(sigma, '21.02')
chk(pow_one, '0.8022'); chk(pow_two, '0.7035'); chk(pow_cnt, '0.6204'); chk(pow_16, '0.6371')
chk(Fr(sum(f0c[18:])), '0.0216'); chk(Fr(sum(f0c[17:])), '0.0539'); chk(Fr(f0c[17]), '0.0322'); chk(g_cnt, '0.8797')
chk(se, '4.2048'); chk(lam, '2.4944'); chk(slope, '0.5932'); chk(const, '3.1109'); chk(z95, '1.6449'); chk(z95, '1.645')
chk(cut, '133.28'); chk(ln_k, '0.9919'); chk(math.exp(ln_k), '2.6965', near='ratio reaches $k = '); chk(q1, '0.6911'); chk(z975, '1.960')
assert abs(Phi(lam - z95) - pow_one) < 1e-15
# the table for ten men
for x_, a_s, b_s, r_s in ((0, '0.07918', '0.02192', '0.277'), (1, '0.22856', '0.10200', '0.446'), (2, '0.29689', '0.21354', '0.719'),
                          (3, '0.22854', '0.26493', '1.159'), (4, '0.11545', '0.21570', '1.868'), (5, '0.03999', '0.12042', '3.011'),
                          (6, '0.00962', '0.04669', '4.853'), (7, '0.00159', '0.01241', '7.822'), (8, '0.00017', '0.00217', '12.607'),
                          (9, '0.00001', '0.00022', '20.320'), (10, '0.00000', '0.00001', '32.750')):
    chk(g0[x_], a_s); chk(g1[x_], b_s); chk(g1[x_] / g0[x_], r_s)
chk(sum(g0[6:]), '0.0114'); chk(g0[5], '0.0400'); chk(alpha - sum(g0[6:]), '0.0386'); chk(gam10, '0.9655')
chk(sum(g0[5:]), '0.0514'); chk(sum(g1[6:]), '0.0615'); chk(g1[5], '0.1204'); chk(pow10, '0.1778')
chk(sum(g0[5:]) - alpha, '0.0014'); chk(sum(g0[8:]), '0.00018'); chk(g1[6], '0.0467'); chk(g1[7], '0.0124')
assert [x_ for x_ in range(11) if regions[best][x_]] == [5, 6, 8, 9, 10]
chk(sizes[best], '0.0498'); chk(powers[best], '0.1695'); chk(np_power(sizes[best]), '0.1771')
assert sum(g0[6:]) / alpha < Fr(1, 4)
assert on_boundary == 12
tails_ok = sorted(int(round(sum(regions[i]))) for i in np.where(gap < 1e-12)[0])
assert tails_ok == list(range(12)) and all(
    list(regions[i]) == [0.0] * (11 - int(sum(regions[i]))) + [1.0] * int(sum(regions[i])) for i in np.where(gap < 1e-12)[0])
# sixty men
chk((p1 / p0) / ((1 - p1) / (1 - p0)), '1.6117'); chk(p1, '0.3175')
chk(sum(f0[21:]), '0.0177'); chk(sum(f1[21:]), '0.3389'); chk(sum(f0[20:]), '0.0344'); chk(sum(f1[20:]), '0.4439')
chk(sum(f0[19:]), '0.0626'); chk(sum(f1[19:]), '0.5541'); chk(ratio(19), '3.9111'); assert c60 == 19
chk(alpha - sum(f0[20:]), '0.0156'); chk(f0[19], '0.0282'); chk(g60, '0.5535'); chk(f1[19], '0.1102'); chk(pow60, '0.5049')
chk(Fr(156, 282), '0.553')
assert (cu, cl) == (20, 7); chk(pow_alt, '0.3848')
for p_, s_ in ((0.15, '0.0006'), (0.20, '0.0170'), (0.224, '0.0500'), (0.25, '0.1235'), (0.30, '0.3895'), (0.35, '0.7058'), (0.40, '0.9080')):
    f_ = pr.binom_pmf(N, p_)
    chk(float(f_[c60 + 1:].sum() + float(g60) * f_[c60]), s_)
# three z tests
chk(mu0 - delta, '115.87'); chk(up(mu0 - delta), '0.00002'); chk(lo(mu0 + delta), '0.00002'); chk(lo(mu0 - delta), '0.8022')
chk(two(mu0 - delta), '0.7035'); chk(two(mu0), '0.0500'); chk(up(mu0), '0.0500')
# experiment
chk(sim['z0'][0], '0.0550'); chk(sim['z0'][1], '0.0529'); chk(sim['z0'][2], '0.0560')
chk(sim['z1'][0], '0.8008'); chk(sim['z1'][1], '0.7982'); chk(sim['z1'][2], '0.8033')
chk(sim['c0'][0], '0.0131'); chk(sim['c0'][1], '0.0123'); chk(sim['c0'][2], '0.0139')
chk(sim['c1'][0], '0.5000'); chk(sim['c1'][1], '0.4976'); chk(sim['c1'][2], '0.5020')
chk(share_above_null, '0.4415'); chk(share_above_alt, '0.6625'); chk(cnt_null_exact, '0.0128'); chk(cnt_alt_exact, '0.4999')
# worked problems
chk(r10[5], '3.011')
assert tot['G'] == 16 and tot['XI'] == 25 and cp == 18
chk(pois_sf(18, m0), '0.0710'); chk(pois_sf(19, m0), '0.0428'); chk(pois_pmf(18, m0), '0.0282'); chk(gp, '0.2561')
chk(pois_sf(16, m0), '0.1704'); chk(pois_sf(25, m0), '0.0009')
for rate, s_ in ((0.8, '0.2789'), (1.0, '0.6402'), (1.2, '0.8823')):
    chk(pois_sf(cp + 1, 20 * rate) + gp * pois_pmf(cp, 20 * rate), s_)
chk(-lam - z95, '-4.139'); chk(-lam - z975, '-4.454'); chk(lam - z975, '0.534'); assert Phi(-lam - z975) < 0.00001
chk(z_pow, '0.8495'); chk(lam - z95, '0.8495'); chk(n_formula, '31.72', near='21.024}{10.4883}', window=30); chk(sigma, '21.024'); chk(delta, '10.4883')
assert abs(((1.9600 + 0.8495) * 21.024 / 10.4883) ** 2 - 31.72) < 0.005      # the display as printed; assert n_two == 32
chk(two_at(31), '0.7932'); chk(two_at(32), '0.8057'); chk(100 * (32 - 25) / 25, '28', near='seven more observations, ', window=6)
chk(100 * float(pois_sf(cp + 1, 16.0) + gp * pois_pmf(cp, 16.0)), '28', near='against 0.61 only ', window=6)
assert n_two - 25 == 7 and 'costs seven more observations' in page
chk(r_c(0), '0.7979'); chk(r_c(1), '0.6577'); chk(r_c(z975), '1.1249'); chk(pow_cauchy, '0.3003'); chk(pow_cauchy_one, '0.1739')
chk(a_, '0.3772'); chk(b_, '1.4855'); chk(size_k, '0.4314'); chk(pow_k, '0.6068')
# the ratio falls on (0, 1) and rises beyond it
xs_ = np.linspace(0, 6, 6001)
rv = np.array([r_c(v) for v in xs_])
assert np.all(np.diff(rv[xs_ <= 1.0]) < 0) and np.all(np.diff(rv[xs_ >= 1.0]) > 0)

assert not missing, f'not on the page: {missing}'
print('all checks passed' + ('' if page else ' (page not found: values only)'))
