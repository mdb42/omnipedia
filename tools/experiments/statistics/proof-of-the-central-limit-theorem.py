"""Numbers for the library article proof-of-the-central-limit-theorem (Statistics / Probability Theory).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loader). About 1 minute.

What is computed
1. Student's t with 3 degrees of freedom, standardized: Y = X / sqrt(3), density 2 / (pi (1 + y^2)^2),
   characteristic function (1 + |s|) e^{-|s|}. The closed form is checked against numerical
   integration of cos(s y) f(y); the variance 1 and the divergence of E|Y|^3 are checked numerically.
2. The characteristic function of the standardized mean of n such draws, (1 + |t|/sqrt(n))^n e^{-|t| sqrt(n)},
   against e^{-t^2/2}; the remainder r(s) = varphi_Y(s) - 1 + s^2/2 and the bound
   b(s) = E[min(|sY|^3/6, (sY)^2)] of the article's lemma.
3. The exact distribution function of the standardized mean by Fourier inversion,
   F_n(z) = 1/2 + (1/pi) int_0^inf varphi_n(t) sin(tz)/t dt (Simpson's rule), checked at n = 1 against
   the t distribution function of statdata; the largest gap sup_z |F_n(z) - Phi(z)| on a grid of z;
   and a seeded simulation at n = 10 (30 seeds 11,000,000 + seed, 10,000 samples each; median and
   interquartile range of the share with |Z_n| > 1.96) against the inversion's value.
4. NHANES 2017-2018 systolic blood pressures (statdata.nhanes_sbp, 5,247 adults, treated as a population
   sampled with replacement): the characteristic function of the standardized population, its nth power
   at t/sqrt(n), and the proof's bound on the distance to e^{-t^2/2}.
5. Worked problems: (1 - x/n)^n; tail probabilities of Student's t; sample sizes for the mean of t_3 draws.

Every number typed on the page is recomputed here and asserted by chk, which also asserts that the
string appears on the page.

Run: python tools/experiments/statistics/proof-of-the-central-limit-theorem.py
"""
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import integrate

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import plain as pc_fmt  # noqa: E402  (half up from the exact value; a float as its repr)

SLUG = 'proof-of-the-central-limit-theorem'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing, shown_all = [], []
Phi = sd.N01.cdf


def half_up(value, places):
    assert isinstance(value, Fr) and value >= 0
    k = math.floor(value * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{whole:,}.{part:0{places}d}' if places else f'{whole:,}'


def chk(value, shown):
    """Assert that value, rounded as the page rounds it, is the string shown, and that the page shows it.
    A Fraction is rounded half-up exactly; a float is formatted."""
    plain = shown.replace(',', '')
    places = len(plain.split('.')[1]) if '.' in plain else 0
    got = half_up(value, places) if isinstance(value, Fr) else pc_fmt(value, places)   # pagecheck's rule
    if os.environ.get('DISCOVER') and got != shown:  # drafting aid: list the values instead of stopping
        print('   DIFFERS: computed', got, 'typed', shown)
        return
    assert got == shown, (got, shown)
    shown_all.append(shown)
    if shown not in text and shown.replace(',', '{,}') not in text:   # 1{,}000 inside math
        missing.append(shown)


def exact_median_iqr(counts, reps):
    """Median and quartiles of the shares counts/reps as exact Fractions (numpy.percentile's linear rule)."""
    c = sorted(int(v) for v in counts)

    def q(qq):
        pos = Fr(len(c) - 1) * qq
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return (Fr(c[lo]) + (pos - lo) * (c[hi] - c[lo])) / reps

    return q(Fr(1, 2)), q(Fr(1, 4)), q(Fr(3, 4))


# ---- 1. the standardized t_3 population -----------------------------------------------------
def f_y(y):
    return 2.0 / (math.pi * (1.0 + y * y) ** 2)


def cf_y(s):
    s = abs(s)
    return (1.0 + s) * math.exp(-s)


assert abs(integrate.quad(f_y, -np.inf, np.inf)[0] - 1) < 1e-10
assert abs(integrate.quad(lambda y: y * y * f_y(y), -np.inf, np.inf)[0] - 1) < 1e-8
# the density of t_3 at x is f_y(x / sqrt 3) / sqrt 3
for x in (0.0, 0.7, 2.5):
    assert abs(sd.t_pdf(x, 3) - f_y(x / math.sqrt(3)) / math.sqrt(3)) < 1e-14
for s in (0.25, 0.5, 1.0, 2.0, 5.0):
    num = 2 * integrate.quad(f_y, 0, np.inf, weight='cos', wvar=s)[0]
    assert abs(num - cf_y(s)) < 1e-7, (s, num, cf_y(s))
# E|Y|^3 diverges: the integral to A grows like (4/pi) ln A
i3 = [2 * integrate.quad(lambda y: y ** 3 * f_y(y), 0, A, limit=400)[0] for A in (1e2, 1e4, 1e6)]
print('E|Y|^3 truncated at 1e2, 1e4, 1e6:', [round(v, 3) for v in i3])
assert i3[1] - i3[0] > 5 and i3[2] - i3[1] > 5
chk(cf_y(1.0), '0.7358')

# ---- 2. the nth power and the remainder ------------------------------------------------------
def cf_zn(t, n):
    a = abs(t) / math.sqrt(n)
    return math.exp(n * math.log1p(a) - abs(t) * math.sqrt(n))


print('\ncharacteristic function of the standardized mean of n draws from t_3')
table = {1: ('0.7358', '0.4060'), 10: ('0.6606', '0.2408'), 100: ('0.6256', '0.1707'),
         1000: ('0.6128', '0.1467'), 10000: ('0.6085', '0.1389')}
for n, (s1, s2) in table.items():
    print(n, f'{cf_zn(1, n):.4f} {cf_zn(2, n):.4f}')
    chk(cf_zn(1, n), s1)
    chk(cf_zn(2, n), s2)
chk(math.exp(-0.5), '0.6065')
chk(math.exp(-2.0), '0.1353')


def r_y(s):
    return cf_y(s) - 1 + s * s / 2


def b_y(s):
    """E[min(|sY|^3/6, (sY)^2)] for the standardized t_3 variable."""
    s = abs(s)
    c = 6.0 / s  # |sy|^3/6 <= (sy)^2 exactly when |y| <= 6/|s|
    # antiderivatives: y^3/(1+y^2)^2 -> (ln(1+y^2) + 1/(1+y^2))/2;  y^2/(1+y^2)^2 -> (arctan y - y/(1+y^2))/2
    inner = (s ** 3 / 6) * (2 / math.pi) * (math.log1p(c * c) + 1 / (1 + c * c) - 1)
    outer = s * s * (2 / math.pi) * (math.pi / 2 - math.atan(c) + c / (1 + c * c))
    return inner + outer


print('\ns, r(s)/s^2, |s|/3, b(s)/s^2')
rem = {1.0: ('0.2358', '0.3333', '0.4883'), 0.1: ('0.0321', '0.0333', '0.0975'),
       0.01: ('0.0033', '0.0033', '0.0146'), 0.001: ('0.0003', '0.0003', '0.0020')}
for s, (a, b, c) in rem.items():
    print(s, f'{r_y(s) / s ** 2:.4f} {s / 3:.4f} {b_y(s) / s ** 2:.4f}')
    assert 0 <= r_y(s) <= b_y(s)
    chk(r_y(s) / s ** 2, a)
    chk(s / 3, b)
    chk(b_y(s) / s ** 2, c)

# ---- 3. the exact distribution of the standardized mean by inversion -------------------------
T_MAX, H = 80.0, 0.0005
tt = np.arange(1, int(T_MAX / H) + 1) * H           # t = H, 2H, ..., T_MAX (even count of steps)
w = np.ones(len(tt) + 1)
w[1:-1:2], w[2:-1:2] = 4.0, 2.0
w *= H / 3.0                                          # Simpson weights for t = 0, H, ..., T_MAX
ZGRID = np.round(np.arange(-6.0, 6.0001, 0.01), 2)


def cdf_zn(n, zs):
    """F_n(z) = 1/2 + (1/pi) int_0^inf varphi_n(t) sin(tz)/t dt for the standardized mean of n t_3 draws."""
    a = tt / math.sqrt(n)
    cf = np.exp(n * np.log1p(a) - tt * math.sqrt(n))
    out = []
    for z in np.atleast_1d(zs):
        integrand = cf * np.sin(tt * z) / tt
        # the integrand at t = 0 is z (limit of sin(tz)/t)
        out.append(0.5 + (w[0] * z + float(np.dot(w[1:], integrand))) / math.pi)
    return np.array(out)


f1 = cdf_zn(1, ZGRID)
exact1 = np.array([sd.t_cdf(math.sqrt(3) * z, 3) for z in ZGRID])
print('\ninversion against the exact t_3 distribution function, largest error:', float(np.abs(f1 - exact1).max()))
assert np.abs(f1 - exact1).max() < 1e-9
phi_grid = np.array([Phi(z) for z in ZGRID])
print('n, sup |F_n - Phi|, at z, P(|Z_n| > 1.96), sqrt(n) * sup')
gaps = {1: ('0.0869', '0.0426'), 2: ('0.0657', '0.0441'), 10: ('0.0323', '0.0462'), 30: ('0.0192', '0.0472'),
        100: ('0.0107', '0.0482'), 400: ('0.0054', '0.0490'), 1000: ('0.0035', '0.0493')}
gap_values = {}
for n, (g, tail) in gaps.items():
    fn = cdf_zn(n, ZGRID)
    d = np.abs(fn - phi_grid)
    two = 2 * (1 - float(cdf_zn(n, [1.96])[0]))
    gap_values[n] = float(d.max())
    print(n, f'{d.max():.4f}', ZGRID[int(d.argmax())], f'{two:.4f}', f'{d.max() * math.sqrt(n):.4f}')
    chk(d.max(), g)
    chk(two, tail)
assert all(gap_values[a] > gap_values[b] for a, b in zip(list(gaps), list(gaps)[1:]))
chk(2 * (1 - Phi(1.96)), '0.0500')
chk(gap_values[1000] * math.sqrt(1000), '0.109')
chk(gap_values[1] * math.sqrt(1), '0.087')

SEEDS, REPS = range(30), 10_000
counts = []
for seed in SEEDS:
    rng = np.random.default_rng(11_000_000 + seed)
    x = rng.standard_t(3, size=(REPS, 10))
    zn = x.mean(axis=1) * math.sqrt(10) / math.sqrt(3)
    counts.append(int((np.abs(zn) > 1.96).sum()))
med, q1, q3 = exact_median_iqr(counts, REPS)
print('simulation n = 10, share |Z_n| > 1.96: median', float(med), 'IQR', float(q1), float(q3))
chk(med, '0.0465')
chk(q1, '0.0452')
chk(q3, '0.0478')

# ---- 4. the blood pressure population ---------------------------------------------------------
sbp, _ = sd.nhanes_sbp()
assert len(sbp) == 5247
mu, sigma = float(sbp.mean()), float(sbp.std())
y = (sbp - mu) / sigma
chk(sigma ** 2, '405.01')
chk(float((y ** 3).mean()), '1.038')


def cf_pop(s):
    return complex(np.cos(s * y).mean(), np.sin(s * y).mean())


def b_pop(s):
    a = np.abs(s * y)
    return float(np.minimum(a ** 3 / 6, a ** 2).mean())


print('\nblood pressures: n, |varphi^n - e^{-t^2/2}| at t = 1, bound, at t = 2, bound')
bp = {10: ('0.0331', '0.1063', '0.0607', '0.8157'), 30: ('0.0191', '0.0594', '0.0345', '0.4639'),
      400: ('0.0052', '0.0158', '0.0094', '0.1252'), 10000: ('0.0010', '0.0031', '0.0019', '0.0249')}
for n, strs in bp.items():
    row = []
    for t in (1.0, 2.0):
        s = t / math.sqrt(n)
        actual = abs(cf_pop(s) ** n - math.exp(-t * t / 2))
        bound = n * b_pop(s) + abs((1 - t * t / (2 * n)) ** n - math.exp(-t * t / 2))
        assert t * t <= 2 * n and actual <= bound
        row += [actual, bound]
    print(n, ' '.join(f'{v:.4f}' for v in row))
    for v, sh in zip(row, strs):
        chk(v, sh)

# ---- 5. worked problems -------------------------------------------------------------------------
print('\nWorked problems')
# Problem 1 and the table of the modes: X_n = n^c on U < 1/n has E|X_n|^r = n^(cr - 1) (exact).
# It tends to 0 exactly when cr < 1: the text's example (c = 1) fails to converge in rth mean for r >= 1
# only, and c >= 1/r gives a sequence that fails for the given r.
def rth_moment(n, c, r):
    """E|X_n|^r = n^(cr - 1) for X_n = n^c on U < 1/n, 0 otherwise."""
    return float(n) ** (float(c) * float(r) - 1)


NS = (10 ** 2, 10 ** 4, 10 ** 6)
for r in (1, 2, 3):                                             # the text's example, c = 1: no convergence for r >= 1
    assert all(rth_moment(n, 1, r) >= 1 for n in NS)
for r in (Fr(1, 2), Fr(9, 10)):                                 # ... but convergence for r < 1
    vals = [rth_moment(n, 1, r) for n in NS]
    assert vals[0] > vals[1] > vals[2] and vals[2] < 0.3
for r in (Fr(1, 4), Fr(1, 2), Fr(9, 10), 1, 2):                 # c >= 1/r: no convergence in rth mean, for any r
    for c in (1 / Fr(r), 2 / Fr(r)):
        assert all(rth_moment(n, c, r) >= 1 - 1e-12 for n in NS)
assert all(abs(rth_moment(n, Fr(1, 2), 2) - 1) < 1e-12 for n in NS)       # c = 1/2: E[X_n^2] = 1
assert [rth_moment(n, Fr(1, 2), 1) for n in NS] == sorted([rth_moment(n, Fr(1, 2), 1) for n in NS], reverse=True)

# Problem 2: n (1 - max of n uniforms): P(n(1 - M_n) > x) = (1 - x/n)^n
for n, sh in {10: '0.3487', 100: '0.3660', 1000: '0.3677'}.items():
    chk((1 - 1 / n) ** n, sh)
chk(math.exp(-1), '0.3679')
chk(1 - math.exp(-1), '0.6321')
# Problem 3: Student's t tends to the normal
for nu, sh in {9: '0.0816', 29: '0.0597', 99: '0.0528', 399: '0.0507'}.items():
    tail = 2 * (1 - sd.t_cdf(1.96, nu))
    print('P(|t_nu| > 1.96), nu =', nu, f'{tail:.4f}')
    chk(tail, sh)
# Problem 4: the mean of t_3 draws within 0.25 of 0 with probability 0.95
n_cheb = Fr(3) / (Fr(5, 100) * Fr(1, 16))
assert n_cheb == 960
chk(n_cheb, '960')
n_norm = (1.96 * math.sqrt(3) / 0.25) ** 2
chk(n_norm, '184.40')
assert math.ceil(n_norm) == 185
k185 = 0.25 * math.sqrt(185) / math.sqrt(3)
chk(k185, '1.9632')
p185 = 2 * float(cdf_zn(185, [k185])[0]) - 1
p960 = 2 * float(cdf_zn(960, [0.25 * math.sqrt(960) / math.sqrt(3)])[0]) - 1
print('exact P(|mean| <= 0.25) at n = 185:', p185, ' at 960:', p960, ' normal at 185:', 2 * Phi(k185) - 1)
chk(p185, '0.9518')
chk(2 * Phi(k185) - 1, '0.9504')
chk(0.25 * math.sqrt(960) / math.sqrt(3), '4.472')
chk(1 - p960, '0.00024')
# smallest n with exact probability at least 0.95
ok = {n: 2 * float(cdf_zn(n, [0.25 * math.sqrt(n) / math.sqrt(3)])[0]) - 1 for n in range(170, 190)}
n_exact = min(n for n, p in ok.items() if p >= 0.95)
print('smallest n with exact probability >= 0.95:', n_exact, ok[n_exact - 1], ok[n_exact])
assert all(ok[n] < 0.95 for n in ok if n < n_exact) and all(ok[n] >= 0.95 for n in ok if n >= n_exact)
chk(n_exact, '182')
chk(ok[n_exact], '0.9501')
chk(ok[n_exact - 1], '0.9495')

print('\nchecked', len(shown_all), 'values')
if missing:
    print('NOT ON THE PAGE:', missing)
assert not missing, missing
print('all asserts passed')
