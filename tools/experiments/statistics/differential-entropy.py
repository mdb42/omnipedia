"""Numbers for the library article `differential-entropy` (Information Theory unit).

Data: systolic blood pressure of the 5,247 adults of NHANES 2017-2018 that the course pages use
(../applied-statistics/statdata.py: nhanes_adults(); downloaded once to the system temporary
directory and checked by SHA-256 there). Each adult's value is the mean of the available readings;
the pairs of first and second readings are used for the mutual information example. The adults are
treated as a finite population, as on the course pages; survey weights are ignored.

Sections
  1. Closed forms against numerical integration: uniform, exponential, normal, Laplace
  2. The blood pressures quantized: entropy of the binned values, the Gaussian bound, units
  3. The limit of quantized entropy: a standard normal (exact bin probabilities), an exponential
     (the binned variable is geometric), a uniform
  4. Change of variables: scale, and the logarithm of a normal variable
  5. Divergence between normal densities: closed form, quantized versions, invariance
  6. The Gaussian maximizes entropy at a given variance: the gap as a divergence
  7. Mutual information: the bivariate normal, the two blood pressure readings (with a bootstrap
     estimate of the plug-in bias, 30 seeds 16,000,000 + s, median and IQR), the Gaussian channel
  8. Worked problems

Nothing is random except that bootstrap. Integrals are composite Simpson sums accumulated with math.fsum; each closed form
on the page is asserted against its integral. Every number shown on the page is formatted from the
computed value (half up) and searched for on the page (pagecheck.Page).

Needs the system Python (3.13: NumPy and pandas, which statdata uses). About 10 seconds.
    python tools/experiments/statistics/differential-entropy.py
Writes data/differential-entropy.json (read by tools/figures/differential-entropy.py).
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('differential-entropy')
show, shown = page.show, page.text
LN2 = math.log(2)
TWO_PI_E = 2 * math.pi * math.e
out = {}


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol


def simpson(f, a, b, n=20000):
    """Composite Simpson rule with n (even) intervals."""
    h = (b - a) / n
    return h / 3 * math.fsum((1 if i in (0, n) else 4 if i % 2 else 2) * f(a + i * h) for i in range(n + 1))


def xlogx(t):
    return t * math.log(t) if t > 0 else 0.0


def h_num(f, a, b, n=20000):
    return -simpson(lambda x: xlogx(f(x)), a, b, n)


def phi(x, mu=0.0, s=1.0):
    return math.exp(-0.5 * ((x - mu) / s) ** 2) / (s * math.sqrt(2 * math.pi))


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def entropy_counts(c, base=2.0):
    t = sum(c.values())
    return -math.fsum(v / t * math.log(v / t) for _, v in sorted(c.items())) / math.log(base)


def entropy_probs(ps, base=2.0):
    return -math.fsum(xlogx(p) for p in ps) / math.log(base)


# ------------------------------------------------------------------ 1. closed forms
print('== 1. Closed forms')
h_norm = 0.5 * math.log(TWO_PI_E)
show('h normal sd 1, nats', h_norm, 4)
show('h normal sd 1, bits', h_norm / LN2, 4)
assert close(h_num(phi, -12, 12), h_norm)
assert close(h_num(lambda x: 1.0, 0, 1), 0.0)
assert close(h_num(lambda x: 2.0, 0, 0.5), -LN2)
show('ln 2', LN2, 4)
assert close(h_num(lambda x: math.exp(-x), 0, 50, 100000), 1.0, 1e-6)
for lam in (0.5, 2.0):                        # exponential with rate lam: 1 - ln lam
    assert close(h_num(lambda x: lam * math.exp(-lam * x), 0, 60 / lam, 100000), 1 - math.log(lam), 1e-6)
for sdv in (0.1, 3.0):
    assert close(h_num(lambda x: phi(x, 0, sdv), -12 * sdv, 12 * sdv), 0.5 * math.log(TWO_PI_E * sdv ** 2))
# the standard deviation below which a normal has negative differential entropy
s0 = 1 / math.sqrt(TWO_PI_E)
show('sd with h = 0', s0, 4)
show('h normal sd 0.1, nats (abs)', abs(0.5 * math.log(TWO_PI_E * 0.01)), 4)

# ------------------------------------------------------------------ 2. blood pressures
print('== 2. Blood pressures')
adults = sd.nhanes_adults()
x = adults.sbp.to_numpy()
n = len(x)
assert n == 5247
shown('adults', f'{n:,}')
x3 = np.rint(3 * x).astype(np.int64)          # every value is a multiple of 1/3 mm Hg
assert np.abs(3 * x - x3).max() < 1e-9
mean = math.fsum(x.tolist()) / n
var = math.fsum(((v - mean) ** 2 for v in x.tolist())) / n
sdev = math.sqrt(var)
show('mean', mean, 2)
show('variance', var, 2)
show('sd', sdev, 2)
skew = math.fsum(((v - mean) ** 3 for v in x.tolist())) / n / sdev ** 3
show('skewness', skew, 2)
hG = 0.5 * math.log2(TWO_PI_E * var)
show('Gaussian bound bits', hG, 3)
show('Gaussian bound bits 2dp', hG, 2)
rows = []
for d in (32, 16, 8, 4, 2, 1):
    c = Counter((x3 // (3 * d)).tolist())
    H = entropy_counts(c)
    # the same bins under the normal density with the data's mean and variance
    lo, hi = min(c), max(c)
    ps = [Phi(((i + 1) * d - mean) / sdev) - Phi((i * d - mean) / sdev) for i in range(lo - 400 // d - 2, hi + 400 // d + 3)]
    assert abs(math.fsum(ps) - 1) < 1e-12
    Hn = entropy_probs(ps)
    rows.append({'delta': d, 'bins': len(c), 'H': H, 'sum': H + math.log2(d), 'Hnormal': Hn, 'sumnormal': Hn + math.log2(d)})
    shown(f'delta {d} bins', str(len(c)))
    show(f'delta {d} H', H, 2)
    show(f'delta {d} H + log2 delta', H + math.log2(d), 2)
    show(f'delta {d} normal H + log2 delta', Hn + math.log2(d), 2)
out['sbp'] = rows
out['sbp_gauss'] = hG
c0 = Counter(x3.tolist())
shown('distinct values', str(len(c0)))
H0 = entropy_counts(c0)
show('entropy of the distinct values', H0, 2)
show('log2 n', math.log2(n), 2)
assert H0 <= math.log2(n)
plateau = [r['sum'] for r in rows if r['delta'] in (8, 4, 2)]
show('plateau low', min(plateau), 2)
show('plateau high', max(plateau), 2)
show('gap to Gaussian at delta 4', hG - rows[3]['sum'], 2)
gaps_model = [r['sumnormal'] - r['sum'] for r in rows if r['delta'] in (16, 8, 4, 2)]
show('least gap to the binned normal', min(gaps_model), 2)
show('greatest gap to the binned normal', max(gaps_model), 2)
assert rows[3]['delta'] == 4
show('sqrt(2 pi e)', math.sqrt(TWO_PI_E), 4)
show('effective width of the normal model', 2 ** hG, 1)
show('effective width of the data at delta 4', 2 ** rows[3]['sum'], 1)
# units: centimetres of mercury
show('log2 10', math.log2(10), 3)
show('Gaussian bound in cm Hg, bits', hG - math.log2(10), 3)
assert close(0.5 * math.log2(TWO_PI_E * var / 100), hG - math.log2(10))
# bits to record a reading to the nearest 2 mm Hg under the normal model
show('normal model bits at 2 mm Hg', hG - 1, 2)

# ------------------------------------------------------------------ 3. the limit of quantized entropy
print('== 3. Quantized entropy')
qrows = []
for k in range(-1, 7):                        # delta = 2, 1, 1/2, ..., 1/64
    d = 2.0 ** -k
    m = int(round(14 / d))
    ps = [Phi((i + 1) * d) - Phi(i * d) for i in range(-m, m)]
    assert abs(math.fsum(ps) - 1) < 1e-12
    H = entropy_probs(ps)
    qrows.append({'delta': d, 'H': H, 'sum': H + math.log2(d)})
    if k in (-1, 0, 1, 2, 4, 6):
        show(f'normal delta {d} H bits', H, 4)
        show(f'normal delta {d} H + log2 delta', H + math.log2(d), 4)
out['normal_quantized'] = qrows
assert abs(qrows[-1]['sum'] - h_norm / LN2) < 2e-5
assert all(a['sum'] >= b['sum'] for a, b in zip(qrows, qrows[1:]))        # decreasing toward h here
# exponential with mean 1: floor(X / delta) is geometric with success probability 1 - exp(-delta)
erows = []
for d in (1.0, 0.5, 0.1, 0.01):
    th = 1 - math.exp(-d)
    Hgeo = (-th * math.log(th) - (1 - th) * math.log(1 - th)) / th          # nats
    closed = -math.log(1 - math.exp(-d)) + d * math.exp(-d) / (1 - math.exp(-d))
    assert close(Hgeo, closed, 1e-10)
    direct = entropy_probs([math.exp(-i * d) - math.exp(-(i + 1) * d) for i in range(int(60 / d))], math.e)
    assert close(Hgeo, direct, 1e-9)
    erows.append((d, Hgeo, Hgeo + math.log(d)))
    if d in (1.0, 0.01):
        show(f'exponential delta {d} H nats', Hgeo, 4)
    show(f'exponential delta {d} H + ln delta', Hgeo + math.log(d), 4)
assert abs(erows[-1][2] - 1) < 0.006
# uniform on [0, 1] with delta = 1/m: exactly ln m - ln m = 0
for m in (1, 2, 7, 100):
    assert close(entropy_probs([1 / m] * m, math.e) + math.log(1 / m), 0.0, 1e-12)

# ------------------------------------------------------------------ 4. change of variables
print('== 4. Change of variables')
# scale: h(aX) = h(X) + ln|a|
for a in (0.1, 3.0, -2.0):
    s = abs(a)
    assert close(h_num(lambda y: phi(y, 0, s), -12 * s, 12 * s), h_norm + math.log(s))
# Y = exp(X), X normal(mu, s): h(Y) = h(X) + E[X] = mu + (1/2) ln(2 pi e s^2)
mu_, s_ = 0.5, 0.4


def lognorm(y):
    return phi(math.log(y), mu_, s_) / y


hY = h_num(lognorm, 1e-9, 40, 200000)
assert close(hY, mu_ + 0.5 * math.log(TWO_PI_E * s_ ** 2), 1e-6)
show('lognormal h', hY, 4)
show('normal h for the log', 0.5 * math.log(TWO_PI_E * s_ ** 2), 4)

# ------------------------------------------------------------------ 5. divergence between normals
print('== 5. Divergence')


def kl_normal(m1, s1, m2, s2):
    return math.log(s2 / s1) + (s1 ** 2 + (m1 - m2) ** 2) / (2 * s2 ** 2) - 0.5


def kl_num(f, g, a, b, n=40000):
    return simpson(lambda t: f(t) * math.log(f(t) / g(t)) if f(t) > 0 else 0.0, a, b, n)


assert close(kl_num(lambda t: phi(t, 0, 1), lambda t: phi(t, 1, 2), -12, 12), kl_normal(0, 1, 1, 2))
assert close(kl_normal(1, 2, 3, 2), (1 - 3) ** 2 / (2 * 4))      # equal spreads: the linked article's case
men = adults.sbp[adults.sex == 1].to_numpy()
women = adults.sbp[adults.sex == 2].to_numpy()


def mean_sd(v):
    m = math.fsum(v.tolist()) / len(v)
    return m, math.sqrt(math.fsum(((t - m) ** 2 for t in v.tolist())) / len(v))


(mm, sm), (mw, sw) = mean_sd(men), mean_sd(women)
shown('men', f'{len(men):,}')
shown('women', f'{len(women):,}')
show('men mean', mm, 2)
show('men sd', sm, 2)
show('women mean', mw, 2)
show('women sd', sw, 2)
Dmw = kl_normal(mm, sm, mw, sw) / LN2
Dwm = kl_normal(mw, sw, mm, sm) / LN2
show('D men || women bits', Dmw, 4)
show('D women || men bits', Dwm, 4)
assert close(kl_num(lambda t: phi(t, mm, sm), lambda t: phi(t, mw, sw), 0, 330) / LN2, Dmw)
# terms of the closed form for D(men || women), in nats
show('ln ratio of sds', math.log(sw / sm), 4)
show('quadratic term', (sm ** 2 + (mm - mw) ** 2) / (2 * sw ** 2), 4)
show('D men || women nats', kl_normal(mm, sm, mw, sw), 4)
# quantized versions never exceed it and approach it
drows = []
for d in (64, 32, 16, 8, 4, 2):
    idx = range(-400 // d, 800 // d)
    P = [Phi(((i + 1) * d - mm) / sm) - Phi((i * d - mm) / sm) for i in idx]
    Q = [Phi(((i + 1) * d - mw) / sw) - Phi((i * d - mw) / sw) for i in idx]
    Dq = math.fsum(p * math.log2(p / q) for p, q in zip(P, Q) if p > 0)
    drows.append((d, Dq))
    show(f'quantized D delta {d}', Dq, 4)
    assert Dq <= Dmw + 1e-12
assert all(a[1] <= b[1] + 1e-12 for a, b in zip(drows, drows[1:]))
assert abs(drows[-1][1] - Dmw) < 1e-4
# invariance: the same divergence in centimetres of mercury, and for the logarithms of lognormals
assert close(kl_normal(mm / 10, sm / 10, mw / 10, sw / 10), kl_normal(mm, sm, mw, sw))
# densities of exp(X) under the two normals, integrated over y = exp(u)
fY = lambda y: phi(math.log(y), 0, 1) / y  # noqa: E731
gY = lambda y: phi(math.log(y), 1, 2) / y  # noqa: E731
Dlog = simpson(lambda u: fY(math.exp(u)) * math.log(fY(math.exp(u)) / gY(math.exp(u))) * math.exp(u), -12, 12, 40000)
assert close(Dlog, kl_normal(0, 1, 1, 2)), Dlog

# an improper but finite divergence: f = 1, g = 2x on [0, 1] gives 1 - ln 2 (midpoint rule; g(0) = 0)
_n = 2000000
assert abs(math.fsum(-math.log(2 * (i + 0.5) / _n) for i in range(_n)) / _n - (1 - LN2)) < 1e-5
# the bound used in the equality case of Gibbs' inequality: (t - 1 - ln t) / t >= 0.15 for t >= 2
assert (1 - LN2) / 2 > 0.15 and all((t_ - 1 - math.log(t_)) / t_ >= (1 - LN2) / 2 for t_ in (2, 2.5, 4, 10, 1e3, 1e9))
show('rounded-input ln ratio', math.log(21.60 / 18.37), 4)
show('rounded-input quadratic term', (18.37 ** 2 + (127.41 - 125.37) ** 2) / (2 * 21.60 ** 2), 4)
# ------------------------------------------------------------------ 6. the Gaussian maximizes entropy
print('== 6. Maximum entropy at a given variance')
# three densities with variance 1; gap = h(normal) - h(f) = D(f || normal with the same mean and variance)
w = math.sqrt(12)                                  # uniform of width sqrt(12)
gap_u = h_norm - math.log(w)
assert close(gap_u, 0.5 * math.log(math.pi * math.e / 6))
assert close(kl_num(lambda t: 1 / w, lambda t: phi(t), -w / 2, w / 2), gap_u)
b = 1 / math.sqrt(2)                               # Laplace with scale b
h_lap = 1 + math.log(2 * b)
assert close(h_num(lambda t: math.exp(-abs(t) / b) / (2 * b), -40, 40, 200000), h_lap, 1e-6)
gap_l = h_norm - h_lap
assert close(gap_l, 0.5 * math.log(math.pi / math.e))
assert close(kl_num(lambda t: math.exp(-abs(t) / b) / (2 * b), lambda t: phi(t), -30, 30, 200000), gap_l, 1e-6)
gap_e = h_norm - 1.0                               # exponential with mean 1 (variance 1)
assert close(gap_e, 0.5 * math.log(2 * math.pi / math.e))
assert close(kl_num(lambda t: math.exp(-t), lambda t: phi(t, 1, 1), 0, 30, 60000), gap_e, 1e-6)
show('h uniform variance 1', math.log(w), 4)
show('h Laplace variance 1', h_lap, 4)
show('h exponential variance 1', 1.0, 4)
show('gap uniform', gap_u, 4)
show('gap Laplace', gap_l, 4)
show('gap exponential', gap_e, 4)
show('gap uniform bits', gap_u / LN2, 3)
show('gap Laplace bits', gap_l / LN2, 3)
show('gap exponential bits', gap_e / LN2, 3)

# ------------------------------------------------------------------ 7. mutual information
print('== 7. Mutual information')
both = adults[adults.sbp1.notna() & adults.sbp2.notna()]
x1 = both.sbp1.to_numpy()
x2 = both.sbp2.to_numpy()
nb = len(both)
shown('adults with two readings', f'{nb:,}')
m1, s1 = mean_sd(x1)
m2, s2 = mean_sd(x2)
rho = math.fsum(((a - m1) * (b_ - m2) for a, b_ in zip(x1.tolist(), x2.tolist()))) / nb / (s1 * s2)
show('rho', rho, 4)
Ig = -0.5 * math.log2(1 - rho ** 2)
show('Gaussian MI bits', Ig, 2)
show('1 - rho^2', 1 - rho ** 2, 4)
show('conditional sd', s2 * math.sqrt(1 - rho ** 2), 2)
show('sd second reading', s2, 2)
assert np.all(x1 % 2 == 0) and np.all(x2 % 2 == 0)        # readings are even whole numbers
mrows = []
for d in (32, 16, 8, 4, 2):
    a_ = (x1 // d).astype(int).tolist()
    b_ = (x2 // d).astype(int).tolist()
    Ip = entropy_counts(Counter(a_)) + entropy_counts(Counter(b_)) - entropy_counts(Counter(zip(a_, b_)))
    cells = len(set(zip(a_, b_)))
    mrows.append({'delta': d, 'cells': cells, 'I': Ip})
    shown(f'MI delta {d} cells', str(cells))
    show(f'MI delta {d}', Ip, 2)
out['mi'] = mrows
# bias of the plug-in value at bins of 2 mm Hg (the readings themselves): bootstrap, 30 seeds
# (16,000,000 + s). Each run resamples the 4,811 pairs with replacement and recomputes the plug-in
# value; the excess over the original value estimates the bias of the original. Median and IQR.


def plugin_mi(a_, b_):
    return entropy_counts(Counter(a_)) + entropy_counts(Counter(b_)) - entropy_counts(Counter(zip(a_, b_)))


a2 = (x1 // 2).astype(int)
b2 = (x2 // 2).astype(int)
I2 = plugin_mi(a2.tolist(), b2.tolist())
assert close(I2, mrows[-1]['I']) and mrows[-1]['delta'] == 2
boot = []
for s_ in range(30):
    idx = np.random.default_rng(16_000_000 + s_).integers(0, nb, nb)
    boot.append(plugin_mi(a2[idx].tolist(), b2[idx].tolist()) - I2)
bq1, bmed, bq3 = (float(v) for v in np.percentile(boot, [25, 50, 75]))
assert min(boot) > 0                                   # every resample is above the original
show('bootstrap bias median', bmed, 2)
show('bootstrap bias q1', bq1, 3)
show('bootstrap bias q3', bq3, 3)
show('bias-corrected MI', I2 - bmed, 2)
rows_occ, cols_occ = len(set(a2.tolist())), len(set(b2.tolist()))
mm_bias = (mrows[-1]['cells'] - rows_occ - cols_occ + 1) / (2 * nb) / LN2
shown('occupied first-reading bins', str(rows_occ))
shown('occupied second-reading bins', str(cols_occ))
show('Miller-Madow bias bits', mm_bias, 3)
out['mi_gauss'] = Ig
# bivariate normal by construction: Y = rho X + sqrt(1 - rho^2) Z; I = h(Y) - h(Y | X)
for r in (0.0, 0.5, 0.9):
    hYgX = 0.5 * math.log(TWO_PI_E * (1 - r * r))
    assert close(h_norm - hYgX, -0.5 * math.log(1 - r * r))
show('MI rho 0.5 bits', -0.5 * math.log2(1 - 0.25), 4)
show('MI rho 0.9 bits', -0.5 * math.log2(1 - 0.81), 4)
# the Gaussian channel Y = X + Z, Z normal with variance N, E[X^2] <= P


def channel_mi(fy, noise_sd, a, b, n=40000):
    return (h_num(fy, a, b, n) - 0.5 * math.log(TWO_PI_E * noise_sd ** 2)) / LN2


for snr, lab in ((1.0, '1'), (15.0, '15')):
    cap = 0.5 * math.log2(1 + snr)
    show(f'capacity bound P/N = {lab}', cap, 4)
    rr = snr / (1 + snr)                               # squared correlation of X and Y for a normal input
    assert close(-0.5 * math.log2(1 - rr), cap)
    A = math.sqrt(snr)                                 # noise sd 1, power snr
    # normal input: Y is normal with variance P + N
    assert close(channel_mi(lambda y: phi(y, 0, math.sqrt(1 + snr)), 1.0, -60, 60), cap, 1e-6)
    # two-point input at +-sqrt(P)
    I2 = channel_mi(lambda y: 0.5 * (phi(y, A) + phi(y, -A)), 1.0, -40, 40)
    # uniform input on [-sqrt(3P), sqrt(3P)]
    c_ = math.sqrt(3 * snr)
    Iu = channel_mi(lambda y: (Phi(y + c_) - Phi(y - c_)) / (2 * c_), 1.0, -50, 50)
    show(f'two-point input P/N = {lab}', I2, 4)
    show(f'uniform input P/N = {lab}', Iu, 4)
    assert I2 < cap and Iu < cap and I2 <= 1.0 + 1e-9

# ------------------------------------------------------------------ 8. worked problems
print('== 8. Worked problems')
# Problem 1: triangular density on [0, 2] with peak at 1: h = 1/2 nat
tri = lambda t: t if t <= 1 else 2 - t  # noqa: E731
assert close(h_num(tri, 0, 2, 200000), 0.5, 1e-6)
assert close(simpson(lambda t: (t - 1) ** 2 * tri(t), 0, 2), 1 / 6)
show('triangular gap', 0.5 * math.log(TWO_PI_E / 6) - 0.5, 4)
show('normal h variance 1/6', 0.5 * math.log(TWO_PI_E / 6), 4)
# Problem 2: quantized uniform on [0, 3/4] with delta = 1/2: bins [0, 1/2) and [1/2, 3/4]
Hq = entropy_probs([2 / 3, 1 / 3], math.e)
show('two-bin entropy nats', Hq, 4)
show('two-bin entropy + ln delta (abs)', abs(Hq + math.log(0.5)), 4)
show('h uniform 3/4 (abs)', abs(math.log(0.75)), 4)
# Problem 3: temperature conversion F = 1.8 C + 32
show('ln 1.8', math.log(1.8), 4)
show('log2 1.8', math.log2(1.8), 3)
# Problem 4 uses section 7's numbers; the entropy of the second reading given the first
show('h second reading bits', 0.5 * math.log2(TWO_PI_E * s2 ** 2), 2)
show('h second given first bits', 0.5 * math.log2(TWO_PI_E * s2 ** 2 * (1 - rho ** 2)), 2)
assert close(0.5 * math.log2(TWO_PI_E * s2 ** 2) - 0.5 * math.log2(TWO_PI_E * s2 ** 2 * (1 - rho ** 2)), Ig)
show('effective width second reading', math.sqrt(TWO_PI_E) * s2, 0)
show('effective width second given first', math.sqrt(TWO_PI_E) * s2 * math.sqrt(1 - rho ** 2), 0)
show('narrowing factor', 1 / math.sqrt(1 - rho ** 2), 1)
assert close(2 ** Ig, 1 / math.sqrt(1 - rho ** 2))

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'differential-entropy.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n', encoding='utf-8')
page.done()
