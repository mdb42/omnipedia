"""Numbers for the worked problems of the MTH 645 article moment-generating-functions-and-slutskys-theorem.

The numbers of the article's body are computed by central-limit-theorem.py (its section on the
moment generating function and the checks under "Reference pass"). This script checks the
"Worked problems" section:

Problem 1: the moment generating function of a Bernoulli variable and of X ~ Bin(10, p), with
  p = 2,099/5,107 (the obese adults of binomial-distribution.py): the closed form against the
  sum over the pmf, its derivatives against finite differences, and the mean, second moment and
  variance in exact fractions.
Problem 2: the standardized binomial count Z_n: M_{Z_n}(t) = [q e^{-at/sqrt(n)} + p e^{bt/sqrt(n)}]^n
  at t = 0.5 and t = 1 for n = 1, 10, 100, 1,000, computed from the closed form (and, for n up to
  1,000, also directly from the binomial pmf), against e^{t^2/2}.
Problem 3: NHANES 2017-2018 systolic blood pressures (statdata.nhanes_sbp, 5,247 adults, sampled
  with replacement): the sample size at which Chebyshev's bound guarantees P(|mean - mu| >= 2)
  <= 0.05, the sample size from the normal approximation, and a simulation at the latter
  (30 seeds, 6,000,000 + seed; 10,000 samples each; median and interquartile range).
Problem 4: exponential population with mean 1: share of samples in which the interval
  mean +- 1.96 s/sqrt(n) contains 1, for n = 10, 30, 100, 1,000 (30 seeds,
  9,000,000 + 10 n + seed; 10,000 samples each; median and interquartile range over the seeds).

Every number typed in the section is recomputed here and asserted, and the script also reads the
article's Markdown and asserts that each checked value appears in the section as printed.

Rounding of simulated values. A share is a count out of 10,000, so a median over 30 seeds is a
multiple of 0.00005 and a quartile a multiple of 0.000025: exact half-way values occur, and float
formatting rounds them up or down by accident of binary representation. The medians and quartiles
are therefore computed as exact fractions from the integer counts (exact_median_iqr, the same
linear interpolation as numpy.percentile) and rounded half-up (chk does this for every Fraction).

Run: python tools/experiments/applied-statistics/moment-generating-functions-and-slutskys-theorem.py
"""
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'moment-generating-functions-and-slutskys-theorem'
SEEDS = range(30)
REPS = 10_000
N01 = sd.N01
PAGE = Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8')
assert text.count('\n## Worked problems') == 1
section = text.split('\n## Worked problems', 1)[1].split('\n## ', 1)[0]
missing = []


def half_up(value, places):
    """An exact Fraction rounded half up (away from zero) to the given number of decimal places, as a string."""
    assert isinstance(value, Fr)
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    sign = '-' if value < 0 and k else ''
    return f'{sign}{whole:,}.{part:0{places}d}' if places else f'{sign}{whole:,}'


def chk(value, shown):
    """Assert that value, rounded as the page rounds it, is the string shown, and that the page shows it.
    A Fraction (every simulated median and quartile) is rounded half-up exactly; a float stands for the
    decimal of its shortest repr, which is rounded half up exactly (the rule of statistics/pagecheck.py)."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(value if isinstance(value, Fr) else Fr(repr(float(value))), places)
    assert got == shown, (got, shown)
    if shown not in section:
        missing.append(shown)


def exact_median_iqr(counts, reps=REPS):
    """Median, first and third quartile of the shares counts/reps as exact Fractions, by the linear
    interpolation of numpy.percentile; checked against statdata.median_iqr on the float shares."""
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


print('-- Worked problems')
# ------------------------------------------------------------------ Problem 1
n = 10
p = Fr(2099, 5107)
q = 1 - p
pf, qf = float(p), float(q)
chk(p, '0.4110'); chk(q, '0.5890')
pmf = [math.comb(n, x) * p ** x * q ** (n - x) for x in range(n + 1)]
assert sum(pmf) == 1
EX = sum(x * f for x, f in enumerate(pmf))
EX2 = sum(x * x * f for x, f in enumerate(pmf))
assert EX == n * p                                          # M'(0) = np
assert EX2 == n * p + n * (n - 1) * p ** 2                  # M''(0) = np + n(n-1)p^2
assert EX2 - EX ** 2 == n * p * q                           # variance
# Bernoulli: M(t) = q + p e^t, M'(0) = M''(0) = p, variance p - p^2 = pq.
assert p - p ** 2 == p * q
M1 = lambda t: qf + pf * math.exp(t)                        # noqa: E731
M = lambda t: M1(t) ** n                                    # noqa: E731
dM = lambda t: n * pf * math.exp(t) * M1(t) ** (n - 1)      # noqa: E731
d2M = lambda t: (n * pf * math.exp(t) * M1(t) ** (n - 1)                                    # noqa: E731
                 + n * (n - 1) * pf ** 2 * math.exp(2 * t) * M1(t) ** (n - 2))
for t in (-1.0, -0.5, 0.0, 0.3, 0.5, 1.0):
    direct = sum(float(f) * math.exp(t * x) for x, f in enumerate(pmf))
    assert abs(direct - M(t)) < 1e-12 * max(1, direct)      # the product rule's result is the binomial's MGF
    h = 1e-5
    assert abs((M(t + h) - M(t - h)) / (2 * h) - dM(t)) < 1e-6 * max(1, dM(t))
    assert abs((dM(t + h) - dM(t - h)) / (2 * h) - d2M(t)) < 1e-6 * max(1, d2M(t))
    # termwise derivative of the finite sum: M'(t) = sum x e^{tx} p(x)
    assert abs(sum(x * float(f) * math.exp(t * x) for x, f in enumerate(pmf)) - dM(t)) < 1e-10 * max(1, dM(t))
assert abs(dM(0) - float(EX)) < 1e-12 and abs(d2M(0) - float(EX2)) < 1e-12
print(f'P1: p = {pf:.4f}; p^2 = {pf ** 2:.4f}; M\'(0) = np = {float(EX):.4f}; n(n-1)p^2 = {float(n * (n - 1) * p ** 2):.4f}; '
      f'M\'\'(0) = {float(EX2):.4f}; (np)^2 = {float(EX ** 2):.4f}; variance {float(n * p * q):.4f}; '
      f'SD {math.sqrt(n * p * q):.4f}; Bernoulli variance {float(p * q):.4f}')
chk(EX, '4.1100'); chk(n * (n - 1) * p ** 2, '15.2032'); chk(EX2, '19.3133'); chk(EX ** 2, '16.8925')
chk(n * p * q, '2.4208'); chk(p * q, '0.2421'); chk(p ** 2, '0.1689')

# ------------------------------------------------------------------ Problem 2
u, v = math.sqrt(pf / qf), math.sqrt(qf / pf)              # Y is -u with probability q and v with probability p
gam = (qf - pf) / math.sqrt(pf * qf)
assert abs(-u * qf + v * pf) < 1e-15 and abs(u * u * qf + v * v * pf - 1) < 1e-15           # E[Y] = 0, E[Y^2] = 1
assert abs(-u ** 3 * qf + v ** 3 * pf - gam) < 1e-14                                        # E[Y^3] = (q - p)/sqrt(pq)
assert abs(u - pf / math.sqrt(pf * qf)) < 1e-15 and abs(v - qf / math.sqrt(pf * qf)) < 1e-15
print(f'P2: u = {u:.4f}; v = {v:.4f}; E[Y^3] = {gam:.4f}; gamma/6 = {gam / 6:.4f}')
chk(u, '0.8353'); chk(v, '1.1971'); chk(gam, '0.3618'); chk(gam / 6, '0.0603')
assert r'u = \sqrt{p/q}' in section and r'v = \sqrt{q/p}' in section


def MY(s):
    return qf * math.exp(-u * s) + pf * math.exp(v * s)


def MZ(t, nn):
    return MY(t / math.sqrt(nn)) ** nn


def MZ_direct(t, nn):
    """E[exp(t Z_n)] summed over the Bin(nn, p) pmf, Z_n = (X - nn p)/sqrt(nn p q), in logarithms."""
    sdev = math.sqrt(nn * pf * qf)
    tot = 0.0
    for x in range(nn + 1):
        logf = (math.lgamma(nn + 1) - math.lgamma(x + 1) - math.lgamma(nn - x + 1)
                + x * math.log(pf) + (nn - x) * math.log(qf))
        tot += math.exp(logf + t * (x - nn * pf) / sdev)
    return tot


# columns of the page's table: n a_n, n r(1/sqrt(n)), gamma/(6 sqrt(n)), M_Zn(1), M_Zn(0.5)
shown = {1: ('0.6161', '0.1161', '0.0603', '1.6161', '1.1357'),
         10: ('0.5240', '0.0240', '0.0191', '1.6665', '1.1353'),
         100: ('0.5065', '0.0065', '0.0060', '1.6574', '1.1339'),
         1000: ('0.5020', '0.0020', '0.0019', '1.6517', '1.1334')}
gaps = {}
for nn in (1, 10, 100, 1000):
    an = MY(1 / math.sqrt(nn)) - 1                          # a_n at t = 1
    nr = nn * an - 0.5                                      # n r(1/sqrt(n)), since a_n = 1/(2n) + r(1/sqrt(n))
    lead = gam / (6 * math.sqrt(nn))                        # first term of n r: E[Y^3] t^3/(6 sqrt(n)) at t = 1
    m1, m05 = MZ(1.0, nn), MZ(0.5, nn)
    assert abs(m1 - (1 + an) ** nn) < 1e-12
    for t in (0.5, 1.0):
        assert abs(MZ_direct(t, nn) - MZ(t, nn)) < 1e-9 * MZ(t, nn)
    gaps[nn] = (m1 - math.exp(0.5), m05 - math.exp(0.125))
    print(f'P2: n = {nn:4d}: n a_n = {nn * an:.4f}; n r = {nr:.4f}; gamma/(6 sqrt(n)) = {lead:.4f}; '
          f'M_Zn(1) = {m1:.4f}; M_Zn(0.5) = {m05:.4f}; gaps {gaps[nn][0]:.4f}, {gaps[nn][1]:.4f}')
    for val, sh in zip((nn * an, nr, lead, m1, m05), shown[nn]):
        chk(val, sh)
print(f'P2: limits e^0.5 = {math.exp(0.5):.4f}; e^0.125 = {math.exp(0.125):.4f}')
chk(math.exp(0.5), '1.6487'); chk(math.exp(0.125), '1.1331')
chk(gaps[1][0], '-0.0326'); chk(gaps[10][0], '0.0178'); chk(gaps[100][0], '0.0086'); chk(gaps[1000][0], '0.0030')
chk(gaps[1000][1], '0.0003')
# The page's statements about the sequence in n, checked for every n from 1 to N_MONO (not only the
# tabulated n): at t = 1 the value is below the limit at n = 1 and above it from n = 2 on, rises to its
# largest value at n = 8 and falls from there on; at t = 0.5 it is above the limit throughout, rises
# from n = 1 to n = 2 and falls from there on.
N_MONO = 10_000
assert gaps[1][0] < 0 < gaps[1000][0] < gaps[100][0] < gaps[10][0]
for t, peak, peak_shown in ((1.0, 8, '1.6667'), (0.5, 2, '1.1362')):
    seq = [MZ(t, k) for k in range(1, N_MONO + 1)]            # seq[k - 1] is the value at n = k
    limit = math.exp(t * t / 2)
    assert all(seq[i] < seq[i + 1] for i in range(peak - 1))                 # rises up to n = peak
    assert all(seq[i] > seq[i + 1] for i in range(peak - 1, N_MONO - 1))     # falls from n = peak on
    assert all(x_ > limit for x_ in seq[1:]) and (seq[0] > limit) == (t == 0.5)
    chk(seq[peak - 1], peak_shown)
    print(f'P2: t = {t}: largest value {seq[peak - 1]:.4f} at n = {peak}; rises before, falls after, up to n = {N_MONO}')
assert '$n = 8$' in section and '$n = 2$' in section and '10,000' in section
# n r(1/sqrt(n)) -> 0 and is ever closer to its first term; the limit itself, far out.
nrs = [k * (MY(1 / math.sqrt(k)) - 1) - 0.5 for k in (1, 10, 100, 1000)]
assert nrs[0] > nrs[1] > nrs[2] > nrs[3] > 0
assert all(abs(x_ / (gam / (6 * math.sqrt(k))) - 1) < w for x_, k, w in zip(nrs, (1, 10, 100, 1000), (1, 0.3, 0.1, 0.03)))
assert abs(MZ(1.0, 10 ** 8) - math.exp(0.5)) < 1e-4 and abs(MZ(0.5, 10 ** 8) - math.exp(0.125)) < 1e-4
# the series M_Y(s) = sum E[Y^k] s^k / k!, from the two exponential series
for s_ in (0.1, 0.5, 1.0):
    ser = sum((qf * (-u) ** k + pf * v ** k) * s_ ** k / math.factorial(k) for k in range(40))
    assert abs(ser - MY(s_)) < 1e-13

# ------------------------------------------------------------------ Problem 3
sbp, _ = sd.nhanes_sbp()
mu, var_, sig = sbp.mean(), sbp.var(), sbp.std()
eps, alpha = 2.0, 0.05
assert len(sbp) == 5247
chk(var_, '405.01'); chk(var_, '405.0051'); chk(sig, '20.125')
need_c = var_ / (alpha * eps ** 2)
n_c = math.ceil(need_c)
assert var_ / (n_c * eps ** 2) <= alpha < var_ / ((n_c - 1) * eps ** 2)
need_n = (1.96 * sig / eps) ** 2
n_n = math.ceil(need_n)
assert eps / (sig / math.sqrt(n_n)) >= 1.96 > eps / (sig / math.sqrt(n_n - 1))
z_c = eps / (sig / math.sqrt(n_c))
miss_c = 2 * (1 - N01.cdf(z_c))
z_n = eps / (sig / math.sqrt(n_n))
miss_n = 2 * (1 - N01.cdf(z_n))
cheb_at_nn = var_ / (n_n * eps ** 2)
misses = []
for seed in SEEDS:
    r = np.random.default_rng(6_000_000 + seed)
    m = r.choice(sbp, (REPS, n_n)).mean(axis=1)
    misses.append(int((np.abs(m - mu) >= eps).sum()))       # a count out of REPS
med, q1, q3 = exact_median_iqr(misses)
print(f'P3: sigma^2 = {var_:.4f}; sigma^2/(0.05 x 4) = {need_c:.2f}; n = {n_c}; bound there {var_ / (n_c * 4):.5f}; '
      f'(1.96 sigma/2)^2 = {need_n:.2f}; n = {n_n}; 1.96^2 = {1.96 ** 2:.4f}; ratio {n_c / n_n:.2f}; '
      f'1/(0.05 x 1.96^2) = {1 / (alpha * 1.96 ** 2):.3f}; sqrt(20) = {math.sqrt(20):.3f}; '
      f'(sqrt(20)/1.96)^2 = {20 / 1.96 ** 2:.3f}')
print(f'P3: at n = {n_n}: SE {sig / math.sqrt(n_n):.4f}; z = {z_n:.4f}; normal miss {miss_n:.4f}; Chebyshev bound {cheb_at_nn:.4f}; '
      f'simulated miss median {float(med):.6f} (IQR {float(q1):.6f} to {float(q3):.6f}); at n = {n_c}: SE {sig / math.sqrt(n_c):.4f}; '
      f'z = {z_c:.3f}; normal miss {miss_c:.2e}')
assert n_c == 2026 and n_n == 389
if '2,026' not in section or '389' not in section:
    missing.append('2,026 or 389')
assert f'{need_c:.2f}' == '2025.03' and '2{,}025.03' in section
chk(need_n, '388.97'); chk(1.96 ** 2, '3.8416'); chk(n_c / n_n, '5.21')
chk(20 / 1.96 ** 2, '5.206'); chk(math.sqrt(20), '4.472'); chk(z_c, '4.473'); chk(cheb_at_nn, '0.2603')
chk(sig / math.sqrt(n_n), '1.0204'); chk(sig / math.sqrt(n_c), '0.4471'); chk(miss_n, '0.0500')
chk(z_n, '1.9601')
chk(med, '0.0498'); chk(q1, '0.0494'); chk(q3, '0.0514')
assert abs(need_c - 405.0051 / 0.2) < 0.005 and abs(need_n - 3.8416 * 405.0051 / 4) < 0.005   # the page's arithmetic
assert f'{miss_c:.1e}' == '7.7e-06' and r'7.7 \times 10^{-6}' in section
assert med < cheb_at_nn                                     # the guarantee holds, with room to spare

# ------------------------------------------------------------------ Problem 4
lim = N01.cdf(1.96) - N01.cdf(-1.96)
chk(lim, '0.9500')
shown4 = {10: ('0.8689', '0.8669', '0.8727', '0.1216', '0.0094'),
          30: ('0.9175', '0.9158', '0.9194', '0.0729', '0.0098'),
          100: ('0.9383', '0.9371', '0.9400', '0.0478', '0.0135'),
          1000: ('0.9483', '0.9474', '0.9497', '0.0310', '0.0203')}
cover_med = {}
for nn in (10, 30, 100, 1000):
    cov, low, high = [], [], []
    for seed in SEEDS:
        r = np.random.default_rng(9_000_000 + 10 * nn + seed)
        x = r.exponential(1.0, (REPS, nn))
        mean, s = x.mean(axis=1), x.std(axis=1, ddof=1)
        assert (s > 0).all()
        tstat = (mean - 1.0) / (s / math.sqrt(nn))
        cov.append(int((np.abs(tstat) <= 1.96).sum()))      # counts out of REPS
        low.append(int((tstat < -1.96).sum()))              # the whole interval lies below mu = 1
        high.append(int((tstat > 1.96).sum()))              # the whole interval lies above mu = 1
        assert cov[-1] + low[-1] + high[-1] == REPS
    c, lo_, hi_ = exact_median_iqr(cov), exact_median_iqr(low)[0], exact_median_iqr(high)[0]
    cover_med[nn] = c[0]
    print(f'P4: n = {nn:4d}: coverage median {float(c[0]):.6f} (IQR {float(c[1]):.6f} to {float(c[2]):.6f}); '
          f'interval below mu {float(lo_):.6f}; above mu {float(hi_):.6f} (unrounded; the page rounds half-up)')
    for val, sh in zip((c[0], c[1], c[2], lo_, hi_), shown4[nn]):
        chk(val, sh)
assert cover_med[10] < cover_med[30] < cover_med[100] < cover_med[1000] < lim
assert lim - cover_med[1000] < 0.002
assert cover_med[1000] < c[2] < Fr(95, 100)                 # at n = 1,000 the IQR still ends below 0.95

# The closing section repeats four of these values.
closing = text.split('\n## What we have learned', 1)[1].split('\n## ', 1)[0]
for s in ('2,026', '389', shown4[10][0], shown4[1000][0]):
    assert s in closing, s
# Every simulated value of this section that the page repeats elsewhere (closing only) is covered above.

assert not missing, f'values checked here but not found in the Worked problems section: {missing}'
print('worked problems checks passed')
