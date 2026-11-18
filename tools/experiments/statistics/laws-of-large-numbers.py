"""Numbers for the library article laws-of-large-numbers (Statistics / Probability Theory).

Populations
- 'sbp': the systolic blood pressures of the 5,247 adults of NHANES 2017-2018
  (statdata.nhanes_sbp), sampled with replacement: a bounded population, mean 126.36.
- 'pareto': the Pareto distribution with density 1.5 x^(-2.5) on x >= 1 (mean 3, infinite
  variance), sampled as (1 - U)^(-2/3) with U uniform on [0, 1).
- 'cauchy': the standard Cauchy distribution (no mean), numpy's standard_cauchy.

Experiment (seeded: 30 seeds; for population number j = 0, 1, 2 and seed s the generator is
numpy.random.default_rng(7_000_000 + 1000 j + s); 1,000 sequences of 10,000 draws per seed)
- weak law: the share of sequences whose running mean misses the center by eps or more AT n,
  for n = 100, 1,000 and 10,000 (eps = 2 mm Hg, 0.5 and 1; the center is the mean, and 0 for
  the Cauchy);
- strong law: the share of sequences whose running mean misses by eps or more AT SOME m with
  n <= m <= 10,000, for n = 100 and 1,000.
Each share is a count out of 1,000; medians and quartiles over the 30 seeds are computed as exact
fractions (the linear interpolation of numpy.percentile) and rounded half-up.
Five running-mean paths per population (seed 0, the first five sequences) are saved for the figure.

Exact computations
- Chebyshev's bound for the blood pressures; the exact Cauchy probability 1 - (2/pi) arctan(eps);
- the bound of the fourth-moment proof, sum over m >= n of E[(S_m - m mu)^4]/(m eps)^4, for the
  blood pressures at eps = 5 mm Hg;
- worked problems: three age strata of the NHANES adults (share with pressure >= 140), the
  truncation bound for the Pareto population, the fourth-moment bound for a Bernoulli share
  (p = 2099/5107), and the independent indicators with P(X_n = 1) = 1/n.

Each number typed on the page is recomputed and asserted, and the script asserts that the page
shows it (chk). It writes data/laws-of-large-numbers.json for the figure script.

Needs the system Python (pandas, for the NHANES files). About 2 minutes. Run:
    python tools/experiments/statistics/laws-of-large-numbers.py
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import plain as pc_fmt  # noqa: E402  (half up from the exact value; a float as its repr)

SLUG = 'laws-of-large-numbers'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8')
fs = math.fsum
bad = []
SEEDS = range(30)
SEQS, LENGTH = 1000, 10_000
NS = (100, 1000, 10_000)


def half_up(value, places):
    """An exact non-negative Fraction rounded half-up to the given number of decimal places."""
    assert isinstance(value, Fr) and value >= 0
    k = math.floor(value * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{whole:,}.{part:0{places}d}' if places else f'{whole:,}'


def chk(value, shown, where=None):
    """Assert that value, rounded as the page rounds it, is the string shown, and that the page
    shows it. A Fraction is rounded half-up exactly; a float is formatted. Failures are collected."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(value, places) if isinstance(value, Fr) else pc_fmt(value, places)   # pagecheck's rule
    if got != shown:
        bad.append(f'value {got} != shown {shown}')
    hay = where if where is not None else text
    if shown not in hay and shown.replace(',', '{,}') not in hay:
        bad.append(f'{shown} is not on the page')


def exact_median_iqr(counts, reps=SEQS):
    """Median, first and third quartile of counts/reps as exact Fractions (numpy.percentile's rule)."""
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


sbp, age = sd.nhanes_sbp()
N = len(sbp)
assert N == 5247
mu = fs(sbp) / N
var = fs((sbp - mu) ** 2) / N
m4 = fs((sbp - mu) ** 4) / N
print(f'sbp: mean {mu:.4f} variance {var:.4f} m4 {m4:.1f} m4/var^2 {m4 / var ** 2:.4f}')

POPS = {'sbp': (0, mu, 2.0), 'pareto': (1, 3.0, 0.5), 'cauchy': (2, 0.0, 1.0)}


def draw(name, rng):
    if name == 'sbp':
        return sbp[rng.integers(0, N, size=(SEQS, LENGTH))]
    if name == 'pareto':
        return (1.0 - rng.random((SEQS, LENGTH))) ** (-2.0 / 3.0)
    return rng.standard_cauchy((SEQS, LENGTH))


print('-- experiment')
steps = np.arange(1, LENGTH + 1)
thin = np.unique(np.round(np.logspace(0, 4, 260)).astype(int)) - 1
res, paths, totals = {}, {}, {}
for name, (j, center, eps) in POPS.items():
    at = {n: [] for n in NS}
    after = {n: [] for n in NS[:2]}
    after5 = {n: [] for n in NS[:2]}
    for s in SEEDS:
        rng = np.random.default_rng(7_000_000 + 1000 * j + s)
        means = np.cumsum(draw(name, rng), axis=1) / steps
        miss = np.abs(means - center) >= eps
        for n in NS:
            at[n].append(int(miss[:, n - 1].sum()))
        for n in after:
            after[n].append(int(miss[:, n - 1:].any(axis=1).sum()))
        if name == 'sbp':
            miss5 = np.abs(means - center) >= 5.0
            for n in after5:
                after5[n].append(int(miss5[:, n - 1:].any(axis=1).sum()))
        if s == 0:
            paths[name] = means[:5, thin].tolist()
    res[name] = {'at': {n: exact_median_iqr(v) for n, v in at.items()},
                 'after': {n: exact_median_iqr(v) for n, v in after.items()}}
    totals[name] = {'at': {n: sum(v) for n, v in at.items()}, 'after5': {n: sum(v) for n, v in after5.items()}}
    for n in NS:
        med, q1, q3 = res[name]['at'][n]
        line = f'{name:7s} n={n:6d}  at n: {float(med):.4f} ({float(q1):.4f} to {float(q3):.4f})'
        if n in after:
            med, q1, q3 = res[name]['after'][n]
            line += f'   some m in [n, 10000]: {float(med):.4f} ({float(q1):.4f} to {float(q3):.4f})'
        print(line)
    if name == 'sbp':
        res[name]['after5'] = {n: exact_median_iqr(v) for n, v in after5.items()}
        for n, (med, q1, q3) in res[name]['after5'].items():
            print(f'sbp eps=5: some m in [{n}, 10000]: {float(med):.4f} ({float(q1):.4f} to {float(q3):.4f})')

print('-- exact')
for n in NS:
    print(f'Chebyshev sbp eps=2 n={n}: {var / (n * 4):.4f};  normal approx {2 * (1 - sd.N01.cdf(2 * math.sqrt(n / var))):.5f}')
print(f'Cauchy: 1 - (2/pi) arctan 1 = {1 - 2 / math.pi * math.atan(1):.4f}')
print('Pareto truncation bound 24/(eps^1.5 sqrt n) - 12/(n eps^2):',
      [round(24 / (0.5 ** 1.5 * math.sqrt(n)) - 12 / (n * 0.25), 4) for n in NS])


def fourth_bound(n, eps, m4_, var_):
    """The corollary's bound (3 var^2/(n - 1) + m4/(2 (n - 1)^2))/eps^4 on the sum over m >= n of
    E[(S_m - m mu)^4]/(m eps)^4, with E[(S_m - m mu)^4] = m m4 + 3 m (m - 1) var^2. Returned with a
    direct evaluation of the sum (2,000,000 terms and an integral estimate of the rest), which it must exceed."""
    bound = (3 * var_ ** 2 / (n - 1) + m4_ / (2 * (n - 1) ** 2)) / eps ** 4
    m = np.arange(n, n + 2_000_000, dtype=float)
    head = fs((m * m4_ + 3 * m * (m - 1) * var_ ** 2) / (m * eps) ** 4)
    M = float(m[-1])
    direct = head + (3 * var_ ** 2 / (M + 0.5) + (m4_ - 3 * var_ ** 2) / (2 * (M + 0.5) ** 2)) / eps ** 4
    assert direct <= bound
    return direct, bound


for n in (1000, 10_000, 100_000):
    lo, hi = fourth_bound(n, 5.0, m4, var)
    print(f'fourth-moment bound sbp eps=5 n={n}: direct sum {lo:.5f}, corollary {hi:.5f}')

print('-- strata')
adults = sd.nhanes_adults()
strata = [('18 to 39', adults.age < 40), ('40 to 59', (adults.age >= 40) & (adults.age < 60)), ('60 and over', adults.age >= 60)]
ps = []
for label, mask in strata:
    v = adults.sbp[mask]
    ps.append(Fr(int((v >= 140).sum()), int(len(v))))
    print(f'{label}: {len(v)} adults, {(v >= 140).sum()} with pressure >= 140, share {float(ps[-1]):.4f}')
pbar = sum(ps) / 3
avg_pq = sum(p * (1 - p) for p in ps) / 3
print(f'pbar {float(pbar):.4f}  avg pq {float(avg_pq):.4f}  pbar qbar {float(pbar * (1 - pbar)):.4f}  variance of the p_i {float(pbar * (1 - pbar) - avg_pq):.4f}')
for n in (300, 3000):
    print(f'n={n}: Chebyshev with eps=0.05: {float(avg_pq / (n * Fr(1, 400))):.4f}; with pbar qbar: {float(pbar * (1 - pbar) / (n * Fr(1, 400))):.4f}; crude 1/(4 n eps^2) = {1 / (4 * n * 0.0025):.4f}')

print('-- Pareto truncation')
eps = 0.5


def trunc_bound(n, K):
    return 12 * (math.sqrt(K) - 1) / (n * eps ** 2) + 12 / (eps * math.sqrt(K))


for n in (10_000, 1_000_000):
    print(n, 'K = n eps:', trunc_bound(n, n * eps))
n = 1
while trunc_bound(n, n * eps) > 0.1:
    n *= 2
lo, hi = n // 2, n
while hi - lo > 1:
    mid = (lo + hi) // 2
    if trunc_bound(mid, mid * eps) <= 0.1:
        hi = mid
    else:
        lo = mid
print('smallest n with bound <= 0.1 (K = n eps):', hi, trunc_bound(hi, hi * eps), 'K =', hi * eps)

print('-- Bernoulli fourth-moment bound')
p = Fr(2099, 5107)
q = 1 - p
b_m4 = float(p * q * (1 - 3 * p * q))
b_var = float(p * q)
print(f'pq {b_var:.4f}  m4 {b_m4:.4f}  3 (pq)^2 / eps^4 = {3 * b_var ** 2 / 0.05 ** 4:.1f}')
for n in (2000, 100_000, 562_000, 563_000, 600_000):
    lo_, hi_ = fourth_bound(n, 0.05, b_m4, b_var)
    print(n, round(lo_, 5), round(hi_, 5))
nb = 2
while fourth_bound(nb, 0.05, b_m4, b_var)[1] > 0.05:
    nb *= 2
lo_n, hi_n = nb // 2, nb
while hi_n - lo_n > 1:
    mid = (lo_n + hi_n) // 2
    if fourth_bound(mid, 0.05, b_m4, b_var)[1] <= 0.05:
        hi_n = mid
    else:
        lo_n = mid
print('smallest n with the corollary bound <= 0.05:', hi_n, fourth_bound(hi_n, 0.05, b_m4, b_var))
print('Chebyshev n for one n:', b_var / (0.05 * 0.0025))

print('-- indicators')
for n in (10, 100, 1000):
    prod = Fr(1)
    for m in range(n, 2 * n + 1):
        prod *= 1 - Fr(1, m)
    print(n, float(1 - prod), float(Fr(n - 1, 2 * n)))

# ---- checks against the page -------------------------------------------------------------------
print('-- checks')


def cell(t):
    med, q1, q3 = t
    return f'{half_up(med, 4)} ({half_up(q1, 4)} to {half_up(q3, 4)})'


for name in POPS:
    for n in NS:
        c = cell(res[name]['at'][n])
        if c not in text:
            bad.append(f'{name} at {n}: {c} is not on the page')
    for n in NS[:2]:
        c = cell(res[name]['after'][n])
        if c not in text:
            bad.append(f'{name} after {n}: {c} is not on the page')
for n in NS[:2]:
    c = cell(res['sbp']['after5'][n])
    if c not in text:
        bad.append(f'sbp eps=5 after {n}: {c} is not on the page')
assert totals['sbp']['at'][10_000] == 0 and 'in none of the 30,000 sequences' in text
assert totals['sbp']['after5'][1000] == 0 and 'no sequence at all left the band' in text
chk(mu, '126.36'); chk(var, '405.01')
for n, sh in zip(NS, ('1.0125', '0.1013', '0.0101')):
    chk(var / (n * 4), sh)
chk(2 * (1 - sd.N01.cdf(2 * math.sqrt(100 / var))), '0.3203'); chk(2 * (1 - sd.N01.cdf(2 * math.sqrt(1000 / var))), '0.0017')
a100, a1000, a10000 = (res['pareto']['at'][n][0] for n in NS)
chk(a100 / a1000, '4.9'); chk(a1000 / a10000, '3.7'); chk(100 * a10000, '2.65')
assert round(100 * float(res['sbp']['at'][100][0])) == 32 and 'about 32%' in text
assert float(res['sbp']['at'][1000][0]) == 0.002 and 'about 0.2%' in text
assert round(100 * float(res['cauchy']['after'][1000][0])) == 93 and '93% of sequences' in text
chk(var ** 2, '164,029'); chk(m4, '767,609')
chk(fourth_bound(10_000, 5.0, m4, var)[1], '0.0787'); chk(fourth_bound(1000, 5.0, m4, var)[1], '0.7887')
assert 1 - fourth_bound(10_000, 5.0, m4, var)[1] >= 0.92
# Cauchy
chk(1 - 2 / math.pi * math.atan(1), '0.5')
assert abs(1e6 * (1 - 2 / math.pi * math.atan(1e6)) - 2 / math.pi) < 1e-6
# Problem 1
for pv, sh in zip(ps, ('0.0355', '0.1894', '0.3911')):
    chk(pv, sh)
for pv, sh in zip(ps, ('0.0343', '0.1535', '0.2381')):
    chk(pv * (1 - pv), sh)
sizes = [int(mask.sum()) for _, mask in strata]
assert sizes == [1745, 1579, 1923] and all(f'{v:,}' in text for v in sizes)
chk(pbar, '0.2053'); chk(avg_pq, '0.1420'); chk(avg_pq / Fr(1, 400), '56.79'); chk(avg_pq / Fr(3, 4), '0.1893'); chk(avg_pq / Fr(30, 4), '0.0189')
chk(pbar * (1 - pbar), '0.1632'); chk(pbar * (1 - pbar) / Fr(1, 400), '65.26'); chk(pbar * (1 - pbar) / Fr(3, 4), '0.2175'); chk(pbar * (1 - pbar) / Fr(30, 4), '0.0218')
chk(pbar * (1 - pbar) - avg_pq, '0.0212')
assert pbar * (1 - pbar) - avg_pq == sum((pv - pbar) ** 2 for pv in ps) / 3
chk(Fr(int((adults.sbp >= 140).sum()), len(adults)), '0.2121')
# Problem 2
chk(24 / eps ** 1.5, '67.88'); chk(12 / eps ** 2, '48'); chk(hi, '459,840'); chk(hi * eps, '229,920')
chk(trunc_bound(hi, hi * eps), '0.1000'); chk(trunc_bound(10_000, 10_000 * eps), '0.6740')
assert trunc_bound(hi - 1, (hi - 1) * eps) > 0.1
assert abs(trunc_bound(10_000, 5000.0) - (24 / (eps ** 1.5 * 100) - 12 / (10_000 * eps ** 2))) < 1e-12
# the two integrals, numerically (substitution x = 1/u^2 for the tail)
K = 50.0
xs = np.linspace(1, K, 2_000_001)
second = float((np.sum(1.5 * xs ** -0.5) - 0.5 * 1.5 * (xs[0] ** -0.5 + xs[-1] ** -0.5)) * (xs[1] - xs[0]))
assert abs(second - 3 * (math.sqrt(K) - 1)) < 1e-6
# Problem 3
chk(b_var, '0.2421'); chk(b_m4, '0.0663')
n10 = 10
pm = [Fr(math.comb(n10, k)) * p ** k * q ** (n10 - k) for k in range(n10 + 1)]
t4 = sum(pk * (k - n10 * p) ** 4 for k, pk in enumerate(pm))
assert t4 == n10 * p * q * (1 - 3 * p * q) + 3 * n10 * (n10 - 1) * (p * q) ** 2
chk(n10 * p * q * (1 - 3 * p * q), '0.6627'); chk(3 * n10 * (n10 - 1) * (p * q) ** 2, '15.8227'); chk(t4, '16.4854')
chk(b_var / (0.05 * 0.0025), '1,936.6'); assert '1,937' in text
chk(3 * b_var ** 2 / 0.05 ** 4, '28,129.3'); chk(b_m4 / (2 * 0.05 ** 4), '5,301.8')
chk(hi_n, f'{hi_n:,}')
assert text.count(f'{hi_n:,}') >= 3 and fourth_bound(hi_n - 1, 0.05, b_m4, b_var)[1] > 0.05
assert round(hi_n / 1937, -1) == 290 and 'about 290 times' in text
# (d) Chernoff bound for each m, union bound over both tails and all m >= n
pf, qf = float(p), float(q)


def kl(th, pp):
    return th * math.log(th / pp) + (1 - th) * math.log((1 - th) / (1 - pp))


d_plus, d_minus = kl(pf + 0.05, pf), kl(pf - 0.05, pf)
assert abs(d_minus - kl(qf + 0.05, qf)) < 1e-15


def chern_future(n_):
    return math.exp(-n_ * d_plus) / (1 - math.exp(-d_plus)) + math.exp(-n_ * d_minus) / (1 - math.exp(-d_minus))


n_ch = 1
while chern_future(n_ch) > 0.05:
    n_ch += 1
print(f'Chernoff: D+ {d_plus:.6f} D- {d_minus:.6f}; smallest n {n_ch}, bound {chern_future(n_ch):.5f} (at n - 1: {chern_future(n_ch - 1):.5f})')
chk(pf + 0.05, '0.4610'); chk(d_plus, '0.005110'); chk(d_minus, '0.005237'); chk(n_ch, '1,733'); chk(chern_future(n_ch), '0.0499')
assert chern_future(n_ch - 1) > 0.05 and n_ch < 1937
# the geometric sum, and the single-m Chernoff bound against the exact binomial tails at m = 200
close_sum = math.fsum(math.exp(-m_ * d_plus) + math.exp(-m_ * d_minus) for m_ in range(n_ch, n_ch + 20_000))
assert abs(close_sum - chern_future(n_ch)) < 1e-9
m_ = 200
pm200 = [Fr(math.comb(m_, k)) * p ** k * q ** (m_ - k) for k in range(m_ + 1)]
up = sum(pk for k, pk in enumerate(pm200) if Fr(k, m_) >= p + Fr(1, 20))
dn = sum(pk for k, pk in enumerate(pm200) if Fr(k, m_) <= p - Fr(1, 20))
assert float(up) <= math.exp(-m_ * d_plus) and float(dn) <= math.exp(-m_ * d_minus)
assert 190 < 1 / (1 - math.exp(-d_minus)) < 1 / (1 - math.exp(-d_plus)) < 200
assert round(hi_n / n_ch) == 325 and 'about 325 times' in text
# (b) checked exactly: the binomial probability of a miss by 0.05 or more, in integer arithmetic
A_, B_, N_ = 2099, 3008, 5107


def exact_miss(n_):
    num = sum(math.comb(n_, k) * A_ ** k * B_ ** (n_ - k) for k in range(n_ + 1) if abs(Fr(k, n_) - p) >= Fr(1, 20))
    return Fr(num, N_ ** n_)


chk(exact_miss(380), '0.0475'); assert exact_miss(380) < Fr(1, 20)
assert f'{float(exact_miss(1937)) * 1e6:.1f}' == '8.3' and r'8.3 \times 10^{-6}' in text
# Problem 4
for n in (10, 100, 1000):
    prod = Fr(1)
    for m in range(n, 2 * n + 1):
        prod *= 1 - Fr(1, m)
    assert 1 - prod == Fr(n + 1, 2 * n)
    prod = Fr(1)
    for m in range(n, 7 * n + 1):
        prod *= 1 - Fr(1, m)
    assert prod == Fr(n - 1, 7 * n)
chk(Fr(11, 20), '0.55'); chk(Fr(101, 200), '0.505')

out = {'paths': paths, 'thin': (thin + 1).tolist(), 'mu': mu,
       'results': {name: {k: {str(n): [float(v) for v in t] for n, t in d.items()} for k, d in r.items()} for name, r in res.items()}}
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(out), encoding='utf-8')
print('wrote data/' + SLUG + '.json')

if bad:
    print('MISMATCHES:')
    for line in bad:
        print('  ' + line)
    raise SystemExit(1)
print('all checks passed')
