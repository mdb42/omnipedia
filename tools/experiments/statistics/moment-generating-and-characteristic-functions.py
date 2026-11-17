"""Numbers for the library article moment-generating-and-characteristic-functions
(Statistics / Probability Theory).

Nothing here is simulated; there is no seed.

Body of the article
- NHANES 2017-2018 systolic blood pressures (statdata.nhanes_sbp, 5,247 adults, one adult drawn
  uniformly): skewness and excess kurtosis from the central moments, and again by numerical
  differentiation of K(t) = ln M(t) for the standardized values; the skewness and excess kurtosis
  of the sum of two independent draws from the exact distribution of the sum (all pairs of distinct
  values with their probabilities), against gamma/sqrt(2) and (kappa - 3)/2, with kappa the kurtosis m4/sigma^4;
  the values for n = 30.
- The two tables: every closed form for M(t) and for the characteristic function is compared with a
  direct sum or a numerical integral at test points (not shown on the page; asserted here).
- The moment formulas for the gamma and the normal, the first four cumulants against central
  moments (exponential), the remainder lemma for e^{ix} on a grid.
- Heyde's densities f_a(x) = f_0(x)(1 + a sin(2 pi ln x)): moments of order 0..4 and three
  probabilities for a = 0 and a = 1, by the trapezoid rule in u = ln x.

Worked problems
1. cumulants of the gamma; the mean of 30 exponentials (shape 30, rate 30) by numerical integration.
2. P(S > 7.5) and P(S > 10) for S gamma with shape 5 and rate 1 (closed form, against
   statdata.gammainc_lower), the normal approximations, the Chernoff bound.
3. W = 2X - Y + 1 for independent normals.
4. the characteristic function of the triangular density at t = 1; P(U1 + U2 <= 0.5).
5. Cauchy tail probabilities; log10 of 2(1 - Phi(100)).

Each number typed on the page is recomputed and asserted, and the script asserts that the page
shows it (chk). It writes data/moment-generating-and-characteristic-functions.json for the figure.

Needs the system Python (pandas, for the NHANES files). Run:
    python tools/experiments/statistics/moment-generating-and-characteristic-functions.py
"""
import cmath
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402

SLUG = 'moment-generating-and-characteristic-functions'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8')
fs = math.fsum
Phi = sd.N01.cdf
bad = []


def chk(value, shown, where=None):
    """Assert that value, formatted to the precision of the string shown, is that string, and that
    the page shows it. Failures are collected and reported at the end."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = f'{float(value):,.{places}f}'
    if got != shown:
        bad.append(f'value {got} != shown {shown}')
    hay = where if where is not None else text
    if shown not in hay and shown.replace(',', '{,}') not in hay:
        bad.append(f'{shown} is not on the page')


def trap(y, dx):
    """Trapezoid rule on an evenly spaced grid (fixed order of summation)."""
    return float((np.sum(y) - 0.5 * (y[0] + y[-1])) * dx)


def csum(terms):
    """Sum of complex numbers with math.fsum on the real and imaginary parts (no built-in sum on floats)."""
    terms = list(terms)
    return complex(fs(z.real for z in terms), fs(z.imag for z in terms))


def close(a, b, tol=1e-9):
    assert abs(a - b) <= tol * max(1.0, abs(a), abs(b)), (a, b)


# ---- blood pressures ----------------------------------------------------------------------
print('-- blood pressures: cumulants')
sbp, _ = sd.nhanes_sbp()
x = np.sort(sbp)
N = len(x)
assert N == 5247
mu = fs(x) / N
c = x - mu
m2, m3, m4 = fs(c ** 2) / N, fs(c ** 3) / N, fs(c ** 4) / N
skew, exk = m3 / m2 ** 1.5, m4 / m2 ** 2 - 3
print(f'skewness {skew:.5f}  excess kurtosis {exk:.5f}')
chk(N, '5,247'); chk(skew, '1.038'); chk(skew, '1.0378'); chk(exk, '1.680'); chk(exk + 3, '4.680'); chk(3 + exk / 30, '3.056')
chk(skew / math.sqrt(30), '0.189'); chk(exk / 30, '0.056')
z = c / math.sqrt(m2)
K = lambda t: math.log(fs(np.exp(t * z)) / N)  # noqa: E731
h = 0.01
k1 = (K(h) - K(-h)) / (2 * h)
k2 = (K(h) - 2 * K(0) + K(-h)) / h ** 2
k3 = (K(2 * h) - 2 * K(h) + 2 * K(-h) - K(-2 * h)) / (2 * h ** 3)
k4 = (K(2 * h) - 4 * K(h) + 6 * K(0) - 4 * K(-h) + K(-2 * h)) / h ** 4
print(f'numerical derivatives of K for the standardized pressures: {k1:.6f} {k2:.6f} {k3:.5f} {k4:.5f}')
assert abs(k1) < 1e-4 and abs(k2 - 1) < 1e-3
chk(k3, '1.038'); chk(k4, '1.680')
vals, cnt = np.unique(x, return_counts=True)
p = cnt / N
S = (vals[:, None] + vals[None, :]).ravel()
W = (p[:, None] * p[None, :]).ravel()
close(fs(W), 1.0)
ms = fs(S * W)
d = S - ms
v2, v3, v4 = fs(d ** 2 * W), fs(d ** 3 * W), fs(d ** 4 * W)
close(ms, 2 * mu); close(v2, 2 * m2)
chk(v3 / v2 ** 1.5, '0.7338'); chk(v4 / v2 ** 2 - 3, '0.8399')
close(v3 / v2 ** 1.5, skew / math.sqrt(2), 1e-9); close(v4 / v2 ** 2 - 3, exk / 2, 1e-9)
# the population's moment generating function is the moment series (20 terms at t = 0.01 on centered values)
t = 0.01
series = fs(fs(c ** k) / N * t ** k / math.factorial(k) for k in range(40))
close(series, fs(np.exp(t * c)) / N, 1e-12)

# ---- the tables -----------------------------------------------------------------------------
print('-- tables: closed forms against direct sums and integrals')
pp, lam, al = 0.3, 2.0, 2.5
qq = 1 - pp
ks = np.arange(0, 400)
for t in (-0.7, 0.2):
    close(qq + pp * math.exp(t), fs([qq, pp * math.exp(t)]))
    n = 7
    close((qq + pp * math.exp(t)) ** n, fs(math.comb(n, k) * pp ** k * qq ** (n - k) * math.exp(t * k) for k in range(n + 1)))
    assert t < -math.log(qq)
    close(pp * math.exp(t) / (1 - qq * math.exp(t)), fs(math.exp(t * k) * qq ** (k - 1) * pp for k in range(1, 3000)))
    close(math.exp(lam * (math.exp(t) - 1)), fs(math.exp(t * k - lam + k * math.log(lam) - math.lgamma(k + 1)) for k in ks))
    a, b = -1.0, 3.0
    u = np.linspace(a, b, 400_001)
    close((math.exp(t * b) - math.exp(t * a)) / (t * (b - a)), trap(np.exp(t * u), u[1] - u[0]) / (b - a), 1e-9)
    g = np.linspace(0, 80, 4_000_001)[1:]
    dens = np.exp(al * math.log(lam) + (al - 1) * np.log(g) - lam * g - math.lgamma(al))
    close((lam / (lam - t)) ** al, trap(np.exp(t * g) * dens, g[1] - g[0]), 2e-6)
    g0 = np.linspace(0, 80, 4_000_001)
    close(lam / (lam - t), trap(np.exp(t * g0) * lam * np.exp(-lam * g0), g0[1] - g0[0]), 1e-6)
    nu = 5
    gd = np.exp((nu / 2 - 1) * np.log(g) - g / 2 - (nu / 2) * math.log(2) - math.lgamma(nu / 2))
    close((1 - 2 * t) ** (-nu / 2), trap(np.exp(t * g) * gd, g[1] - g[0]), 2e-6)
    m, s = 1.5, 0.8
    zz = np.linspace(-40, 40, 800_001)
    nd = np.exp(-(zz - m) ** 2 / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
    close(math.exp(m * t + s * s * t * t / 2), trap(np.exp(t * zz) * nd, zz[1] - zz[0]), 1e-9)
    # characteristic functions
    e = cmath.exp(1j * t)
    close(abs((qq + pp * e) ** n - csum(math.comb(n, k) * pp ** k * qq ** (n - k) * cmath.exp(1j * t * k) for k in range(n + 1))), 0)
    close(abs(cmath.exp(lam * (e - 1)) - csum(cmath.exp(1j * t * k) * math.exp(-lam + k * math.log(lam) - math.lgamma(k + 1)) for k in range(200))), 0)
    ch_u = trap(np.exp(1j * t * u).real, u[1] - u[0]) / (b - a) + 1j * trap(np.exp(1j * t * u).imag, u[1] - u[0]) / (b - a)
    close(abs((cmath.exp(1j * t * b) - cmath.exp(1j * t * a)) / (1j * t * (b - a)) - ch_u), 0)
    cc = 1.7
    uu = np.linspace(-cc, cc, 400_001)
    close(math.sin(cc * t) / (cc * t), trap(np.cos(t * uu), uu[1] - uu[0]) / (2 * cc))
    ch_g = trap(np.cos(t * g) * dens, g[1] - g[0]) + 1j * trap(np.sin(t * g) * dens, g[1] - g[0])
    L = 0.5 * math.log(1 + t * t / lam ** 2) - 1j * math.atan(t / lam)
    close(abs(cmath.exp(-al * L) - ch_g), 0, 2e-6)
    close(abs(cmath.exp(L) - (1 - 1j * t / lam)), 0)
    ch_n = trap(np.cos(t * zz) * nd, zz[1] - zz[0]) + 1j * trap(np.sin(t * zz) * nd, zz[1] - zz[0])
    close(abs(cmath.exp(1j * m * t - s * s * t * t / 2) - ch_n), 0)
    lz = np.linspace(-60, 60, 1_200_001)
    close(1 / (1 + t * t), trap(np.cos(t * lz) * 0.5 * np.exp(-np.abs(lz)), lz[1] - lz[0]), 1e-8)
# Cauchy: the inversion integral of 1/(1 + t^2) is the Laplace density; then e^{-|t|} is the Cauchy's
T = np.linspace(-2_000, 2_000, 4_000_001)
for y in (0.0, 0.7, 2.0):
    inv = trap(np.cos(T * y) / (1 + T * T), T[1] - T[0]) / (2 * math.pi)
    assert abs(inv - 0.5 * math.exp(-abs(y))) < 2e-4, (y, inv)   # truncation at |t| = 2,000 leaves at most 1/(2,000 pi)
del T
print('tables agree')

# moments
for k in range(1, 6):
    want = math.prod(al + j for j in range(k)) / lam ** k
    close(want, trap(g ** k * dens, g[1] - g[0]), 1e-6)
for j, want in ((1, 1), (2, 3), (3, 15)):
    assert math.factorial(2 * j) // (2 ** j * math.factorial(j)) == want
    zs = np.linspace(-40, 40, 800_001)
    close(want, trap(zs ** (2 * j) * np.exp(-zs * zs / 2) / math.sqrt(2 * math.pi), zs[1] - zs[0]), 1e-9)
# kurtosis of a mean without a generating function: (n m4 + 3 n (n - 1) s^4)/(n s^2)^2 = 3 + (kappa - 3)/n
for nn in (2, 30):
    close((nn * m4 + 3 * nn * (nn - 1) * m2 ** 2) / (nn * m2) ** 2, 3 + exk / nn, 1e-12)
close(v4 / v2 ** 2, 3 + exk / 2, 1e-9)
# first four cumulants: exponential(1) has cumulants (k-1)! and central moments 1, 2, 9 (kurtosis 9)
assert (1, 2, 9 - 3 * 1) == (1, 2, 6)
close(trap((g0 - 1) ** 4 * np.exp(-g0), g0[1] - g0[0]), 9.0, 1e-6)
# remainder lemma
xs = np.linspace(-30, 30, 6001)
for n in range(0, 7):
    R = np.exp(1j * xs) - np.sum(np.array([(1j * xs) ** k / math.factorial(k) for k in range(n + 1)]), axis=0)
    bound = np.minimum(np.abs(xs) ** (n + 1) / math.factorial(n + 1), 2 * np.abs(xs) ** n / math.factorial(n))
    assert np.all(np.abs(R) <= bound + 1e-9 * (1 + bound)), n
print('moment formulas, cumulants and the remainder lemma agree')

# ---- Heyde ----------------------------------------------------------------------------------
print('-- Heyde')
u = np.linspace(-14, 18, 3_200_001)
du = u[1] - u[0]
ph = np.exp(-u * u / 2) / math.sqrt(2 * math.pi)
H = {}
for a in (0, 1):
    w = ph * (1 + a * np.sin(2 * math.pi * u))
    assert w.min() >= 0
    mom = [trap(np.exp(k * u) * w, du) for k in range(5)]
    pr = [trap(w[u <= 0], du), trap(w[(u >= 0) & (u <= 0.5)], du)]
    H[a] = (mom, pr)
    print(a, [round(v, 5) for v in mom], [round(v, 5) for v in pr])
    for k in range(5):
        close(mom[k], math.exp(k * k / 2), 1e-7)
for k, s in zip(range(5), ('1.0000', '1.6487', '7.3891', '90.0171', '2,980.96')):
    chk(H[1][0][k], s); chk(math.exp(k * k / 2), s)
chk(H[0][1][0], '0.5000'); chk(H[1][1][0], '0.4348'); chk(H[0][1][1], '0.1915'); chk(H[1][1][1], '0.3139')
close(H[0][1][1], Phi(0.5) - 0.5, 1e-5)   # the grid's end points are within one step of 0 and 0.5

# ---- worked problems ------------------------------------------------------------------------
print('-- Problem 1')
chk(1 / 30, '0.0333'); chk(2 / math.sqrt(30), '0.3651'); chk(6 / 30, '0.2')
gg = np.linspace(0, 6, 3_000_001)[1:]
d30 = np.exp(30 * math.log(30) + 29 * np.log(gg) - 30 * gg - math.lgamma(30))
dg = gg[1] - gg[0]
mean30 = trap(gg * d30, dg)
cm = [trap((gg - mean30) ** k * d30, dg) for k in (2, 3, 4)]
close(mean30, 1, 1e-8); close(cm[0], 1 / 30, 1e-8); close(cm[1] / cm[0] ** 1.5, 2 / math.sqrt(30), 1e-7)
close(cm[2] / cm[0] ** 2 - 3, 0.2, 1e-6)

print('-- Problem 2')


def erlang_tail(n, xx):
    return math.exp(-xx) * fs(xx ** k / math.factorial(k) for k in range(n))


t75 = erlang_tail(5, 7.5)
close(t75, 1 - sd.gammainc_lower(5, 7.5), 1e-10)
chk(math.exp(-7.5), '0.000553'); chk(fs(7.5 ** k / math.factorial(k) for k in range(5)), '238.77'); chk(t75, '0.1321')
chk(1 / math.sqrt(5), '0.4472'); chk(0.5 * math.sqrt(5), '1.118'); chk(1 - Phi(0.5 * math.sqrt(5)), '0.1318')
chk(2 / math.sqrt(5), '0.894')
chk(erlang_tail(5, 10), '0.0293'); chk(1 - Phi(math.sqrt(5)), '0.0127')
assert erlang_tail(5, 10) > 2 * (1 - Phi(math.sqrt(5)))
chern = math.exp(-2.5) * (2 / 3) ** -5
chk(math.exp(-2.5), '0.0821'); chk((2 / 3) ** -5, '7.594'); chk(chern, '0.6233')
assert all(chern <= math.exp(-7.5 * tt) * (1 - tt) ** -5 + 1e-12 for tt in np.linspace(0.001, 0.999, 999))

print('-- Problem 3')
mean_w, var_w = 2 * 10 - 4 + 1, 4 * 9 + 16
assert (mean_w, var_w) == (17, 52)
chk(math.sqrt(52), '7.211'); chk(8 / math.sqrt(52), '1.109'); chk(1 - Phi(8 / math.sqrt(52)), '0.1336')
for t in (-0.3, 0.2):
    lhs = math.exp(10 * 2 * t + 9 * (2 * t) ** 2 / 2) * math.exp(t) * math.exp(4 * (-t) + 16 * t * t / 2)
    close(lhs, math.exp(17 * t + 52 * t * t / 2))

print('-- Problem 4')
chk(2 * (1 - math.cos(1)), '0.9194')
close(2 * (1 - math.cos(1)), (math.sin(0.5) / 0.5) ** 2)
tx = np.linspace(-1, 1, 2_000_001)
close(trap((1 - np.abs(tx)) * np.cos(tx), tx[1] - tx[0]), 2 * (1 - math.cos(1)), 1e-9)
chk(1 - 0.5 ** 2 / 2, '0.875')
close(trap((1 - np.abs(tx))[tx <= 0.5], tx[1] - tx[0]), 0.875, 1e-6)

print('-- Problem 5')
chk(1 - 2 / math.pi * math.atan(10), '0.0635')
close(1 - 2 / math.pi * math.atan(1), 0.5)
# log10 of 2(1 - Phi(x)) at x = 100 from the asymptotic series phi(x)/x (1 - 1/x^2 + 3/x^4)
xx = 100.0
log10p = (-xx * xx / 2 - 0.5 * math.log(2 * math.pi) - math.log(xx) + math.log(2) + math.log(1 - 1 / xx ** 2 + 3 / xx ** 4)) / math.log(10)
print(f'log10 of the normal probability: {log10p:.3f}')
assert f'{-log10p:.1f}' == '2173.6' and '10^{-2173.6}' in text
assert log10p < -2000

sel = slice(None, None, 1000)
out = {'u': u[sel].tolist(), 'f0': ph[sel].tolist(),
       'f1': (ph * (1 + np.sin(2 * math.pi * u)))[sel].tolist()}
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(out), encoding='utf-8')
print('wrote data/' + SLUG + '.json')

if bad:
    print('\nMISMATCHES:')
    for line in bad:
        print('  ' + line)
    raise SystemExit(1)
print('all checks passed')
