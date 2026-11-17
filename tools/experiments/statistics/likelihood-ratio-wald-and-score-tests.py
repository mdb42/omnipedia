"""Numbers for the library article likelihood-ratio-wald-and-score-tests (Statistics / Likelihood and Estimation).

Needs the system Python (pandas reads the NHANES files; NumPy; no SciPy). Data come from the
loaders of tools/experiments/applied-statistics/ (statdata.py, proportions.py, distdata.py).
Everything is exact binomial or Poisson arithmetic; there is no simulation and no random seed.

Sections
1. The three statistics for 15 hypertensive among 60 young men against p0 = 0.224
   (the sample of the course page tests-and-sample-size-for-a-proportion), with p-values.
2. The three 95% intervals for 10 of 40 young adults (the sample of
   confidence-intervals-for-a-proportion): Wald, Wilson (score) and likelihood ratio, the
   statistics at the limits, and the Wald interval computed on the log-odds scale.
3. Invariance: the three statistics for the same hypothesis on the log-odds scale.
4. Exact coverage of the intervals: at p = 389/1,696 and n = 40; over n = 10..200 at that p;
   over the 2,000-point grid of p at n = 40 (the designs of the course page, whose Wald and
   Wilson figures are reproduced and asserted).
5. Exact Type I error rates of the three tests of p0 = 0.224: at n = 60 with the rejection
   regions, and over n = 10..200.
6. Wilks's theorem seen exactly: P(W_LR >= chi-squared quantile) under the null for growing n,
   and the probability that two of the statistics differ by more than 0.1.
7. The quadratic case: for a normal mean with known sigma the three statistics are equal
   (checked on the first 25 older adults of the NHANES file).
8. Worked problems: Poisson (horse-kick deaths), no events among 40, the 2 x 2 table of
   comparing-two-proportions (with the exact null rejection rates of the three statistics at 80 per
   group), the NIST wafers, and the uniform model in which the statistic is exactly chi-squared
   with 2 degrees of freedom.

Every number shown on the page is recomputed here and asserted by chk(), which also asserts that
the shown string occurs in the article's Markdown.

Run: python tools/experiments/statistics/likelihood-ratio-wald-and-score-tests.py   (about 40 seconds)
"""
import math
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import distdata as dd  # noqa: E402
import proportions as pr  # noqa: E402
import statdata as sd  # noqa: E402

PAGE = ROOT / 'app' / 'content' / 'library' / 'likelihood-ratio-wald-and-score-tests.md'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []


def chk(value, shown, near=None, window=160):
    """Assert that value, rounded half up from its exact binary value to the decimals of `shown`, is the
    string shown, and that the page shows it as a whole number (not as part of a longer one). With `near`,
    the string must occur within `window` characters after an occurrence of the anchor text `near`: use it
    for short strings that occur in many places."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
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


def chi2_sf(x):
    """P(chi-squared with 1 degree of freedom >= x) = P(|Z| >= sqrt(x))."""
    return math.erfc(math.sqrt(x / 2.0))


Q95 = sd.z(0.975) ** 2            # 3.8415, the 0.95 quantile of chi-squared with 1 df
Q90 = sd.z(0.95) ** 2             # 2.7055
Q99 = sd.z(0.995) ** 2            # 6.6349
assert abs(sd.chi2_cdf(Q95, 1) - 0.95) < 1e-9 and abs(chi2_sf(Q95) - 0.05) < 1e-12


def xlogy(a, b):
    return 0.0 if a == 0 else a * math.log(b)


def loglik(x, n, p):
    return xlogy(x, p) + xlogy(n - x, 1 - p)


def w_lr(x, n, p0):
    ph = x / n
    return 2.0 * (loglik(x, n, ph) - loglik(x, n, p0))


def w_score(x, n, p0):
    return n * (x / n - p0) ** 2 / (p0 * (1 - p0))


def w_wald(x, n, p0):
    ph = x / n
    if x == 0 or x == n:
        return math.inf
    return n * (ph - p0) ** 2 / (ph * (1 - ph))


def w_wald_logit(x, n, p0):
    """Wald statistic for the log-odds eta = ln(p/(1-p)): information n p (1-p) per unit of eta."""
    if x == 0 or x == n:
        return 0.0          # the estimate is infinite and the information at it is zero: see the page
    ph = x / n
    return (math.log(ph / (1 - ph)) - math.log(p0 / (1 - p0))) ** 2 * n * ph * (1 - ph)


def lr_limits(x, n, q=Q95):
    """The set of p with W_LR <= q, an interval around x/n, by bisection."""
    ph = x / n
    f = lambda p: w_lr(x, n, p) - q  # noqa: E731
    lo = 0.0 if x == 0 else sd._bisect(f, 1e-300, ph, tol=1e-14)
    hi = 1.0 if x == n else sd._bisect(f, ph, 1 - 1e-16, tol=1e-14)
    return lo, hi


def lr_limit_arrays(n, q=Q95):
    lims = [lr_limits(x, n, q) for x in range(n + 1)]
    return np.array([a for a, _ in lims]), np.array([b for _, b in lims])


def logit_wald_limits(n):
    k = sd.z(0.975)
    lo, hi = np.zeros(n + 1), np.ones(n + 1)
    for x in range(1, n):
        ph = x / n
        eta = math.log(ph / (1 - ph))
        h = k / math.sqrt(n * ph * (1 - ph))
        lo[x], hi[x] = 1 / (1 + math.exp(-(eta - h))), 1 / (1 + math.exp(-(eta + h)))
    return lo, hi           # x = 0 and x = n: the whole of [0, 1]


# ---- data ------------------------------------------------------------------------------------------
d = pr.nhanes_bp_status()
young = d[(d.age >= 18) & (d.age <= 39)]
men = young[young.sex == 1]
assert (len(young), int(young.htn.sum()), len(men), int(men.htn.sum())) == (1696, 389, 822, 261)
p_young = 389 / 1696
p0 = 0.224

# ---- 1. three statistics, 15 of 60 against 0.224 ----------------------------------------------------
print('1. 15 of 60 against 0.224')
x, n = 15, 60
ph = x / n
U0 = x / p0 - (n - x) / (1 - p0)
In0 = n / (p0 * (1 - p0))
Inh = n / (ph * (1 - ph))
print(f'  l(phat) {loglik(x, n, ph):.4f}  l(p0) {loglik(x, n, p0):.4f}  U(p0) {U0:.4f}  I_n(p0) {In0:.3f}  I_n(phat) {Inh:.3f}')
assert abs(U0 - n * (ph - p0) / (p0 * (1 - p0))) < 1e-9
S, W, G = w_score(x, n, p0), w_wald(x, n, p0), w_lr(x, n, p0)
assert abs(S - U0 ** 2 / In0) < 1e-12 and abs(W - (ph - p0) ** 2 * Inh) < 1e-12
print(f'  score {S:.4f} (z {math.sqrt(S):.4f}, p {chi2_sf(S):.4f});  Wald {W:.4f} (z {math.sqrt(W):.4f}, p {chi2_sf(W):.4f});  '
      f'LR {G:.4f} (root {math.sqrt(G):.4f}, p {chi2_sf(G):.4f})')
print(f'  SE0 {math.sqrt(p0 * (1 - p0) / n):.5f}  SEhat {math.sqrt(ph * (1 - ph) / n):.5f}')
# a null value further away: the true proportion of all young adults is not the point; take p0 = 0.10 and 0.40
for q in (0.10, 0.15, 0.40, 0.45):
    print(f'  p0 = {q}: score {w_score(x, n, q):.3f}  Wald {w_wald(x, n, q):.3f}  LR {w_lr(x, n, q):.3f}')

# ---- 2. three intervals, 10 of 40 ---------------------------------------------------------------------
print('2. 10 of 40')
x2, n2 = 10, 40
wl, wu = (float(v) for v in pr.wald(x2, n2))
sl, su = (float(v) for v in pr.wilson(x2, n2))
ll, lu = lr_limits(x2, n2)
print(f'  Wald ({wl:.4f}, {wu:.4f}) width {wu - wl:.4f};  Wilson ({sl:.4f}, {su:.4f}) width {su - sl:.4f};  LR ({ll:.4f}, {lu:.4f}) width {lu - ll:.4f}')
for name, f, (a, b) in (('Wald', w_wald, (wl, wu)), ('score', w_score, (sl, su)), ('LR', w_lr, (ll, lu))):
    print(f'  {name} statistic at its own limits: {f(x2, n2, a):.4f} {f(x2, n2, b):.4f}')
print(f'  l(phat) {loglik(x2, n2, 0.25):.4f}; drop allowed {Q95 / 2:.4f}; l at LR limits {loglik(x2, n2, ll):.4f} {loglik(x2, n2, lu):.4f}')
print(f'  at the Wald limits: LR {w_lr(x2, n2, wl):.3f} {w_lr(x2, n2, wu):.3f}; score {w_score(x2, n2, wl):.3f} {w_score(x2, n2, wu):.3f}')
gl, gu = logit_wald_limits(n2)
eta = math.log(0.25 / 0.75)
se_eta = 1 / math.sqrt(n2 * 0.25 * 0.75)
print(f'  log-odds {eta:.4f}, SE {se_eta:.4f}, limits {eta - 1.959964 * se_eta:.4f} {eta + 1.959964 * se_eta:.4f}; back on p: ({gl[x2]:.4f}, {gu[x2]:.4f})')

# ---- 3. invariance --------------------------------------------------------------------------------------
print('3. the same hypothesis on the log-odds scale (15 of 60, p0 = 0.224)')
eta_h, eta_0 = math.log(ph / (1 - ph)), math.log(p0 / (1 - p0))
U_eta = n * (ph - p0)                       # d l / d eta = x - n p
I_eta0 = n * p0 * (1 - p0)
print(f'  eta_hat {eta_h:.4f} eta_0 {eta_0:.4f}; score {U_eta ** 2 / I_eta0:.4f}; Wald {w_wald_logit(x, n, p0):.4f}; LR {G:.4f}')
assert abs(U_eta ** 2 / I_eta0 - S) < 1e-12
# Wald on p and on eta as the null value moves away (Hauck and Donner's observation, in this model)
for xx in (30, 45, 55, 58, 59):
    print(f'  x = {xx} of 60 against p0 = 0.224: Wald(p) {w_wald(xx, 60, p0):9.2f}  Wald(log-odds) {w_wald_logit(xx, 60, p0):7.3f}  '
          f'score {w_score(xx, 60, p0):8.2f}  LR {w_lr(xx, 60, p0):7.2f}')

# ---- 4. coverage ------------------------------------------------------------------------------------------
print('4. coverage')
methods = {
    'Wald': lambda m: pr.limits('Wald', m),
    'Wilson': lambda m: pr.limits('Wilson', m),
    'LR': lr_limit_arrays,
    'Wald log-odds': logit_wald_limits,
}
cov40 = {}
for name, lim in methods.items():
    lo, hi = lim(40)
    cov40[name] = pr.coverage(lo, hi, 40, p_young)
    print(f'  n = 40, p = {p_young:.4f}: {name:14s} coverage {cov40[name]:.4f}  expected length {pr.expected_length(lo, hi, 40, p_young):.4f}')
assert f'{cov40["Wald"]:.4f}' == '0.9109' and f'{cov40["Wilson"]:.4f}' == '0.9628'     # the course page's values
ns = range(10, 201)
byn = {}
for name, lim in methods.items():
    c = np.array([pr.coverage(*lim(m), m, p_young) for m in ns])
    byn[name] = c
    print(f'  n = 10..200: {name:14s} lowest {c.min():.4f} (n = {10 + int(c.argmin())}) mean {c.mean():.4f} highest {c.max():.4f} share below 0.93 {100 * (c < 0.93).mean():.1f}%')
assert f'{byn["Wald"].min():.4f}' == '0.8202' and f'{byn["Wald"].mean():.4f}' == '0.9374'
assert f'{byn["Wilson"].min():.4f}' == '0.9107' and f'{byn["Wilson"].mean():.4f}' == '0.9505'
grid = (np.arange(2000) + 0.5) / 2000
byp = {}
for name, lim in methods.items():
    lo, hi = lim(40)
    c = np.array([pr.coverage(lo, hi, 40, pp) for pp in grid])
    L = np.array([pr.expected_length(lo, hi, 40, pp) for pp in grid])
    byp[name] = c
    mid = (grid >= 0.1) & (grid <= 0.9)
    print(f'  n = 40, 2,000 p: {name:14s} mean {c.mean():.4f} lowest {c.min():.4f} (p = {grid[c.argmin()]:.5f}) '
          f'lowest in [0.1, 0.9] {c[mid].min():.4f} share below 0.93 {100 * (c < 0.93).mean():.1f}% mean length {L.mean():.4f}')
assert f'{byp["Wald"].mean():.4f}' == '0.8907' and f'{byp["Wilson"].mean():.4f}' == '0.9520'

# ---- 5. Type I error rates ---------------------------------------------------------------------------------
print('5. Type I error rates at p0 = 0.224')
tests = {'score': w_score, 'Wald': w_wald, 'LR': w_lr}


def region(f, m, q=Q95):
    return np.array([f(k, m, p0) >= q for k in range(m + 1)])


for name, f in tests.items():
    r = region(f, 60)
    rej = [k for k in range(61) if r[k]]
    lowmax = max(k for k in rej if k < 60 * p0)
    upmin = min(k for k in rej if k > 60 * p0)
    assert rej == list(range(lowmax + 1)) + list(range(upmin, 61))
    print(f'  n = 60: {name:5s} rejects x <= {lowmax} or x >= {upmin}; size {float(pr.binom_pmf(60, p0)[r].sum()):.4f}')
sizes = {}
for name, f in tests.items():
    s = np.array([float(pr.binom_pmf(m, p0)[region(f, m)].sum()) for m in ns])
    sizes[name] = s
    print(f'  n = 10..200: {name:5s} lowest {s.min():.4f} (n = {10 + int(s.argmin())}) highest {s.max():.4f} (n = {10 + int(s.argmax())}) '
          f'mean {s.mean():.4f} share above 0.05 {100 * (s > 0.05).mean():.1f}%')
assert f'{sizes["score"].mean():.4f}' == '0.0492' and f'{sizes["Wald"].mean():.4f}' == '0.0634'

# ---- 6. Wilks's theorem, exactly ------------------------------------------------------------------------------
print('6. the null distribution of the statistics as n grows (p0 = 0.224)')
wilks = {}
for m in (20, 60, 200, 1000, 5000, 20000):
    pmf = pr.binom_pmf(m, p0)
    lr = np.array([w_lr(k, m, p0) for k in range(m + 1)])
    sc = np.array([w_score(k, m, p0) for k in range(m + 1)])
    wa = np.array([w_wald(k, m, p0) for k in range(m + 1)])
    tails = [float(pmf[lr >= q].sum()) for q in (Q90, Q95, Q99)]
    d_ls = float(pmf[np.abs(lr - sc) > 0.1].sum())
    with np.errstate(invalid='ignore'):
        d_lw = float(pmf[~(np.abs(lr - wa) <= 0.1)].sum())
    wilks[m] = tails + [d_ls, d_lw]
    print(f'  n = {m:5d}: P(LR >= q90, q95, q99) = {tails[0]:.4f} {tails[1]:.4f} {tails[2]:.4f};  '
          f'P(|LR - score| > 0.1) {d_ls:.4f}  P(|LR - Wald| > 0.1) {d_lw:.4f}')

# ---- 7. the quadratic case ------------------------------------------------------------------------------------
print('7. normal mean, known sigma')
sbp, age = sd.nhanes_sbp()
old = sbp[age >= 60]
mu0, sigma = float(sbp.mean()), float(old.std())
xs = old[:25]
xbar = float(xs.mean())
ell = lambda m: -float(((xs - m) ** 2).sum()) / (2 * sigma ** 2)  # noqa: E731
lrn = 2 * (ell(xbar) - ell(mu0))
scn = (25 * (xbar - mu0) / sigma ** 2) ** 2 / (25 / sigma ** 2)
wan = (xbar - mu0) ** 2 * 25 / sigma ** 2
zz = (xbar - mu0) / (sigma / 5)
print(f'  first 25 older adults: mean {xbar:.3f}, z {zz:.4f}; LR {lrn:.6f} score {scn:.6f} Wald {wan:.6f} z^2 {zz * zz:.6f}')
assert max(abs(lrn - zz * zz), abs(scn - zz * zz), abs(wan - zz * zz)) < 1e-9

# ---- 8. worked problems ------------------------------------------------------------------------------------------
print('8. worked problems')
years = sorted(dd.HORSE_KICKS_BY_CORPS)
table = np.array([dd.HORSE_KICKS_BY_CORPS[y] for y in years])
tot = dict(zip(dd.HORSE_KICK_CORPS, (int(v) for v in table.sum(axis=0))))
lam0, yrs = 0.61, 20
for corps in ('G', 'XI'):
    T = tot[corps]
    lh = T / yrs
    Up = T / lam0 - yrs
    s_ = Up ** 2 / (yrs / lam0)
    w_ = (lh - lam0) ** 2 * yrs / lh
    g_ = 2 * (T * math.log(lh / lam0) - yrs * (lh - lam0))
    assert abs(s_ - (T - yrs * lam0) ** 2 / (yrs * lam0)) < 1e-12
    print(f'  corps {corps}: T {T} rate {lh:.3f} U {Up:.4f} I_n(lam0) {yrs / lam0:.4f} I_n(hat) {yrs / lh:.4f}; score {s_:.4f} (p {chi2_sf(s_):.4f}) '
          f'Wald {w_:.4f} (p {chi2_sf(w_):.4f}) LR {g_:.4f} (p {chi2_sf(g_):.4f}); ln ratio {math.log(lh / lam0):.4f}')
    # 95% intervals for the rate
    wlo, whi = lh - 1.959964 * math.sqrt(lh / yrs), lh + 1.959964 * math.sqrt(lh / yrs)
    a_, b_, c_ = 1.0, -(2 * lh + Q95 / yrs), lh * lh
    slo, shi = (-b_ - math.sqrt(b_ * b_ - 4 * a_ * c_)) / 2, (-b_ + math.sqrt(b_ * b_ - 4 * a_ * c_)) / 2
    f = lambda l: 2 * (T * math.log(lh / l) - yrs * (lh - l)) - Q95  # noqa: E731
    llo, lhi = sd._bisect(f, 1e-9, lh), sd._bisect(f, lh, 10.0)
    print(f'     intervals: Wald ({wlo:.4f}, {whi:.4f}) score ({slo:.4f}, {shi:.4f}) LR ({llo:.4f}, {lhi:.4f})')
# no events among 40
n0 = 40
print(f'  x = 0, n = 40: LR upper limit {1 - math.exp(-Q95 / (2 * n0)):.4f}; Wilson upper {Q95 / (n0 + Q95):.4f}; '
      f'Clopper-Pearson upper {1 - 0.025 ** (1 / n0):.4f}; exact one-sided {1 - 0.05 ** (1 / n0):.4f}; '
      f'P(X = 0) at the LR limit {math.exp(-Q95 / 2):.4f}; one-sided LR {1 - math.exp(-Q90 / (2 * n0)):.4f}, P(X=0) there {math.exp(-Q90 / 2):.4f}')
# 2 x 2 table: 26 of 80 men, 9 of 80 women
a, n1, b, n2_ = 26, 80, 9, 80
p1h, p2h, pp = a / n1, b / n2_, (a + b) / (n1 + n2_)
z_pooled = (p1h - p2h) / math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2_))
z_unpooled = (p1h - p2h) / math.sqrt(p1h * (1 - p1h) / n1 + p2h * (1 - p2h) / n2_)
obs = [a, n1 - a, b, n2_ - b]
exp_ = [n1 * pp, n1 * (1 - pp), n2_ * pp, n2_ * (1 - pp)]
g2 = 2 * math.fsum(o * math.log(o / e) for o, e in zip(obs, exp_))
x2_ = math.fsum((o - e) ** 2 / e for o, e in zip(obs, exp_))
score2 = n1 * (p1h - pp) ** 2 / (pp * (1 - pp)) + n2_ * (p2h - pp) ** 2 / (pp * (1 - pp))
assert abs(x2_ - z_pooled ** 2) < 1e-10 and abs(score2 - x2_) < 1e-10
lr_direct = 2 * (loglik(a, n1, p1h) + loglik(b, n2_, p2h) - loglik(a + b, n1 + n2_, pp))
assert abs(lr_direct - g2) < 1e-10
print(f'  2 x 2: pooled p {pp:.5f}; score = X^2 = z^2 {x2_:.4f} (z {z_pooled:.4f}, p {chi2_sf(x2_):.5f}); '
      f'Wald {z_unpooled ** 2:.4f} (z {z_unpooled:.4f}, p {chi2_sf(z_unpooled ** 2):.5f}); LR G^2 {g2:.4f} (p {chi2_sf(g2):.5f})')
print(f'     expected counts {[round(e, 2) for e in exp_]}; unrestricted loglik {loglik(a, n1, p1h) + loglik(b, n2_, p2h):.4f} restricted {loglik(a + b, n1 + n2_, pp):.4f}')
# exact null distribution of the three 2 x 2 statistics at the pooled true proportion, n = 80 per group
pt = 389 / 1696
f80 = pr.binom_pmf(80, pt)
joint = np.outer(f80, f80)


def stats22(i, j):
    q = (i + j) / 160
    if q in (0.0, 1.0):
        return 0.0, 0.0, 0.0
    s = 80 * ((i / 80 - q) ** 2 + (j / 80 - q) ** 2) / (q * (1 - q))
    v = i / 80 * (1 - i / 80) / 80 + j / 80 * (1 - j / 80) / 80
    w = (i / 80 - j / 80) ** 2 / v if v > 0 else (0.0 if i == j else math.inf)
    g = 2 * (loglik(i, 80, i / 80) + loglik(j, 80, j / 80) - loglik(i + j, 160, q))
    return s, w, g


rej = np.zeros(3)
for i in range(81):
    for j in range(81):
        st = stats22(i, j)
        for t in range(3):
            if st[t] >= Q95:
                rej[t] += joint[i, j]
print(f'  2 x 2 exact sizes at p = {pt:.4f}, 80 per group: score {rej[0]:.4f} Wald {rej[1]:.4f} LR {rej[2]:.4f}')
# NIST wafers: 26 of 200 against 0.10
print(f'  wafers: score {w_score(26, 200, 0.10):.4f} Wald {w_wald(26, 200, 0.10):.4f} LR {w_lr(26, 200, 0.10):.4f}')

# uniform on (0, theta): W_LR = -2 ln(Lambda) with Lambda uniform, so P(W > w) = exp(-w/2) = chi-squared(2) tail
for w_ in (0.5, 2.0, Q95, 9.0):
    assert abs(math.exp(-w_ / 2) - (1 - sd.chi2_cdf(w_, 2))) < 1e-9
size_uniform = math.exp(-Q95 / 2)
cut_uniform = -2 * math.log(0.05)
assert abs((1 - sd.chi2_cdf(cut_uniform, 2)) - 0.05) < 1e-9
# and by direct enumeration for n = 3 on a grid of the maximum: P(max <= t) = t^3 on (0, 1)
tt = math.exp(-Q95 / (2 * 3))                 # W > Q95  <=>  max < theta0 exp(-Q95 / (2n))
assert abs(tt ** 3 - size_uniform) < 1e-12
print(f'  uniform model: size with the chi-squared(1) cut-off {size_uniform:.4f}; correct cut-off {cut_uniform:.4f}')

# ---- checks against the page ---------------------------------------------------------------------------------------
# opening and the proportion table
chk(math.sqrt(S), '0.483'); chk(math.sqrt(W), '0.465'); chk(math.sqrt(G), '0.477')
chk(chi2_sf(S), '0.629'); chk(chi2_sf(W), '0.642'); chk(chi2_sf(G), '0.634')
chk(Q95, '3.8415')
chk(sd.z(0.975), '1.959964', near='which is $', window=10); chk(1.959964 ** 2, '3.8415'); chk(sd.z(0.975), '1.960'); chk(Q95 / 2, '1.9207'); chk(Q90, '2.7055'); chk(Q99, '6.6349')
chk(loglik(x, n, ph), '-33.7401'); chk(loglik(x, n, p0), '-33.8538'); chk(U0, '8.9746'); chk(In0, '345.177'); chk(Inh, '320.000')
chk(S, '0.2333'); chk(math.sqrt(S), '0.4831'); chk(chi2_sf(S), '0.6291')
chk(W, '0.2163'); chk(math.sqrt(W), '0.4651'); chk(chi2_sf(W), '0.6419')
chk(G, '0.2273'); chk(math.sqrt(G), '0.4768'); chk(chi2_sf(G), '0.6335')
chk(ph - p0, '0.026', near='| Wald | $')
for q, s_, w_, g_ in ((0.10, '15.000', '7.200', '11.080'), (0.15, '4.706', '3.200', '4.060'), (0.224, '0.233', '0.216', '0.227'),
                      (0.40, '5.625', '7.200', '5.983'), (0.45, '9.697', '12.800', '10.280')):
    chk(w_score(x, n, q), s_); chk(w_wald(x, n, q), w_); chk(w_lr(x, n, q), g_)
    lo3, hi3 = sorted((w_score(x, n, q), w_wald(x, n, q)))
    assert lo3 <= w_lr(x, n, q) <= hi3
# the three parabolas (figure): twice the drops
q_w = 0.5 * Inh * (ph - 0.40) ** 2
U40, I40 = n * (ph - 0.40) / (0.40 * 0.60), n / (0.40 * 0.60)
assert abs(2 * q_w - w_wald(x, n, 0.40)) < 1e-12 and abs(2 * U40 ** 2 / (2 * I40) - w_score(x, n, 0.40)) < 1e-12
assert abs(w_score(26, 200, 0.10) - 2) < 1e-12 and abs(0.03 / math.sqrt(0.1 * 0.9 / 200) - math.sqrt(2)) < 1e-12
chk(math.sqrt(2), '1.414', near=r'= \sqrt{2} = ', window=6); assert 'statistic is $z^2 = 2$ exactly' in page
chk(w_wald(26, 200, 0.10), '1.5915'); chk(w_lr(26, 200, 0.10), '1.8452')
# normal mean
chk(xbar, '135.507'); chk(zz, '2.1753'); chk(zz * zz, '4.7321'); chk(mu0, '126.36'); chk(sigma, '21.02')
# intervals
chk(loglik(x2, n2, 0.25), '-22.4934'); chk(loglik(x2, n2, ll), '-24.4141')
chk(wl, '0.1158'); chk(wu, '0.3842'); chk(wu - wl, '0.2684'); chk(sl, '0.1419'); chk(su, '0.4019'); chk(su - sl, '0.2601')
chk(ll, '0.1340'); chk(lu, '0.3970'); chk(lu - ll, '0.2630')
chk(w_lr(x2, n2, wl), '5.514'); chk(w_score(x2, n2, wl), '7.034'); chk(w_lr(x2, n2, wu), '3.235'); chk(w_score(x2, n2, wu), '3.044')
chk(p_young, '0.2294')
chk(cov40['Wald'], '0.9109'); chk(cov40['Wilson'], '0.9628'); chk(cov40['LR'], '0.9414')
for v_, s_ in ((cov40['Wilson'], '96.3'), (cov40['Wald'], '91.1'), (cov40['LR'], '94.1')):
    chk(100 * v_, s_, near='cover the true proportion')
chk(byn['Wald'].min(), '0.8202'); chk(byn['Wilson'].min(), '0.9107'); chk(byn['LR'].min(), '0.9059')
assert 10 + int(byn['Wald'].argmin()) == 13 and 10 + int(byn['Wilson'].argmin()) == 13 and 10 + int(byn['LR'].argmin()) == 18
chk(byn['Wald'].mean(), '0.9374'); chk(byn['Wilson'].mean(), '0.9505'); chk(byn['LR'].mean(), '0.9479')
chk(100 * (byn['Wald'] < 0.93).mean(), '18.3', near='| Wald | 0.9109', window=60)
chk(100 * (byn['Wilson'] < 0.93).mean(), '1.0', near='| Wilson (score) | 0.9628', window=60)
chk(100 * (byn['LR'] < 0.93).mean(), '2.6', near='| Likelihood ratio | 0.9414', window=60)
chk(byp['Wald'].mean(), '0.8907'); chk(byp['Wilson'].mean(), '0.9520'); chk(byp['LR'].mean(), '0.9476')
mid = (grid >= 0.1) & (grid <= 0.9)
chk(byp['Wald'][mid].min(), '0.8599'); chk(byp['Wilson'][mid].min(), '0.9278'); chk(byp['LR'][mid].min(), '0.9128')
for name, s_ in (('Wald', '0.2341'), ('Wilson', '0.2367'), ('LR', '0.2350')):
    lo_, hi_ = methods[name](40)
    chk(float(np.mean([pr.expected_length(lo_, hi_, 40, pp) for pp in grid])), s_)
chk(byp['LR'].min(), '0.8450'); chk(grid[byp['LR'].argmin()], '0.04725')
# sizes
for name, lo_s, hi_s, m_s, sh_s, s60 in (('score', '0.0203', '0.0705', '0.0492', '45.5', '0.0612'), ('Wald', '0.0439', '0.1892', '0.0634', '85.9', '0.0749'),
                                         ('LR', '0.0313', '0.0958', '0.0519', '53.9', '0.0446')):
    s = sizes[name]
    chk(s.min(), lo_s); chk(s.max(), hi_s); chk(s.mean(), m_s); chk(100 * (s > 0.05).mean(), sh_s)
    chk(float(pr.binom_pmf(60, p0)[region(tests[name], 60)].sum()), s60)
assert [k for k in range(61) if region(w_score, 60)[k]] == list(range(8)) + list(range(20, 61))
assert [k for k in range(61) if region(w_wald, 60)[k]] == list(range(9)) + list(range(21, 61))
assert [k for k in range(61) if region(w_lr, 60)[k]] == list(range(8)) + list(range(21, 61))
# log-odds
chk(eta_0, '-1.2425'); chk(eta_h, '-1.0986'); chk(w_wald_logit(x, n, p0), '0.2329'); chk(U_eta ** 2 / I_eta0, '0.2333')
chk(se_eta, '0.3651'); chk(eta - sd.z(0.975) * se_eta, '-1.8143'); chk(eta + sd.z(0.975) * se_eta, '-0.3829')
chk(gl[x2], '0.1401'); chk(gu[x2], '0.4054'); chk(cov40['Wald log-odds'], '0.9628'); chk(byn['Wald log-odds'].min(), '0.9387')
for xx, w_s, s_s, g_s in ((30, '23.157', '26.29', '21.81'), (45, '61.659', '95.50', '74.78'), (55, '60.741', '165.61', '132.69'),
                          (58, '41.084', '190.38', '157.03'), (59, '27.831', '199.02', '166.88')):
    chk(w_wald_logit(xx, 60, p0), w_s); chk(w_score(xx, 60, p0), s_s); chk(w_lr(xx, 60, p0), g_s)
wl_all = [w_wald_logit(k, 60, p0) for k in range(14, 60)]
kmax = 14 + int(np.argmax(wl_all))
assert all(b > a for a, b in zip(wl_all[:kmax - 14], wl_all[1:kmax - 13])) and all(b < a for a, b in zip(wl_all[kmax - 14:], wl_all[kmax - 13:]))
print(f'  Wald on the log-odds is largest at x = {kmax}: {max(wl_all):.3f}')
assert kmax == 51
chk(max(wl_all), '67.803')
assert all(w_score(k + 1, 60, p0) > w_score(k, 60, p0) and w_lr(k + 1, 60, p0) > w_lr(k, 60, p0) for k in range(14, 60))
chk(2.145 ** 2, '4.60', near='(-2.145)^2 =', window=12)
# Wilks table
for m, row in ((20, ('0.1014', '0.0633', '0.0125', '0.2818', '0.4537')), (60, ('0.1198', '0.0446', '0.0077', '0.2146', '0.3532')),
               (200, ('0.1068', '0.0506', '0.0108', '0.1493', '0.2395')), (1000, ('0.1028', '0.0486', '0.0099', '0.0580', '0.1210')),
               (5000, ('0.0999', '0.0491', '0.0099', '0.0115', '0.0456')), (20000, ('0.0999', '0.0501', '0.0099', '0.0015', '0.0118'))):
    vals = wilks[m]
    for v, s_ in zip(vals, row):
        chk(v, s_)
# worked problems
for corps, vals in (('G', ('1.1836', '0.9025', '1.0769', '0.2766', '0.3421', '0.2994', '0.2712')),
                    ('XI', ('13.4295', '6.5536', '10.2720', '0.0002', '0.0105', '0.0014', '0.7174'))):
    T = tot[corps]
    lh = T / yrs
    s_ = (T - yrs * lam0) ** 2 / (yrs * lam0)
    w_ = (lh - lam0) ** 2 * yrs / lh
    g_ = 2 * (T * math.log(lh / lam0) - yrs * (lh - lam0))
    for v, sh in zip((s_, w_, g_, chi2_sf(s_), chi2_sf(w_), chi2_sf(g_), math.log(lh / lam0)), vals):
        chk(v, sh)
    if corps == 'XI':
        assert 35 < chi2_sf(w_) / chi2_sf(s_) < 50
        chk(s_, '13.43'); chk(w_, '6.55'); chk(g_, '10.27')
assert tot['G'] == 16 and tot['XI'] == 25
chk(0.80 - sd.z(0.975) * 0.2, '0.4080'); chk(0.80 + sd.z(0.975) * 0.2, '1.1920')
lhG = 0.8
bq = 2 * lhG + Q95 / 20
chk(Q95 / 20, '0.1921'); chk(bq, '1.7921')
chk((bq - math.sqrt(bq * bq - 4 * lhG * lhG)) / 2, '0.4925'); chk((bq + math.sqrt(bq * bq - 4 * lhG * lhG)) / 2, '1.2996')
fG = lambda l: 2 * (16 * math.log(lhG / l) - 20 * (lhG - l)) - Q95  # noqa: E731
chk(sd._bisect(fG, 1e-9, lhG), '0.4692'); chk(sd._bisect(fG, lhG, 10.0), '1.2585')
chk(1 - math.exp(-Q95 / 80), '0.0469'); chk(Q95 / (40 + Q95), '0.0876'); chk(1 - 0.025 ** (1 / 40), '0.0881')
chk(1 - 0.05 ** (1 / 40), '0.0722'); chk(math.exp(-Q95 / 2), '0.1465')
chk(p1h, '0.3250'); chk(p2h, '0.1125'); chk(pp, '0.21875'); chk(p1h - p2h, '0.2125')
chk(x2_, '10.5691'); chk(z_pooled, '3.2510', near='the square of its $z = '); chk(x2_, '10.569')
chk(z_unpooled, '3.3640', near='unpooled standard error ('); chk(z_unpooled ** 2, '11.3167')
# displays whose rounded inputs do not reproduce the last digit are marked on the page; check the remarks
chk((1.7921 - math.sqrt(1.7921 ** 2 - 4 * 0.64)) / 2, '0.4924', near='with 1.7921 as shown')
# no events among 40 and among 400 at p = 0.04725: exact coverage of the likelihood ratio interval
lo400, hi400 = lr_limit_arrays(400)
chk(pr.coverage(lo400, hi400, 400, 0.04725), '0.9404', near='at $p = 0.04725$ is ')
lo40, hi40 = lr_limit_arrays(40)
chk(pr.coverage(lo40, hi40, 40, 0.04725), '0.8450', near='0.9404, against ')
# the calibrated test quoted from the course page
od = (ROOT / 'app' / 'content' / 'wiki' / 'overdispersion-in-count-data.md').read_text(encoding='utf-8')
assert '1,201 on 312 degrees of freedom, rules out the Poisson model' in od and '| All-cause deaths | 570.52 |' in od
assert '1,201 on 312 degrees of freedom' in page and '313 weeks' in page
# two groups of n: P(some variance estimate is zero) <= 2 (p^n + q^n)
assert 2 * (pt ** 80 + (1 - pt) ** 80) < 1e-8
chk(g2, '10.9362'); chk(loglik(a, n1, p1h) + loglik(b, n2_, p2h), '-78.5833'); chk(loglik(a + b, n1 + n2_, pp), '-84.0514')
chk(loglik(a, n1, p1h) + loglik(b, n2_, p2h) - loglik(a + b, n1 + n2_, pp), '5.4681')
chk(chi2_sf(x2_), '0.00115'); chk(chi2_sf(z_unpooled ** 2), '0.00077'); chk(chi2_sf(g2), '0.00094')
assert exp_ == [17.5, 62.5, 17.5, 62.5] and obs == [26, 54, 9, 71]
chk(rej[0], '0.0513'); chk(rej[1], '0.0517'); chk(rej[2], '0.0517')
chk(size_uniform, '0.1465'); chk(cut_uniform, '5.9915')
# the negative binomial against the Poisson (numbers of the page maximum-likelihood-estimation, checked there)
mle_page = (ROOT / 'app' / 'content' / 'library' / 'maximum-likelihood-estimation.md')
if mle_page.exists():
    assert 'a gain of 231.43' in mle_page.read_text(encoding='utf-8')
chk(2 * 231.43, '462.86'); q999 = sd.z(0.9995) ** 2; assert abs(chi2_sf(q999) - 0.001) < 1e-12
chk(q999, '10.83', near='0.999 point of'); assert 2 * 231.43 / q999 > 40
# no events among 40 at the worst grid point: a small-sample effect, the true p is interior
p_w = float(grid[byp['LR'].argmin()])
chk(40 * p_w, '1.89', near='expected number of events is only'); chk((1 - p_w) ** 40, '0.1443', near='^{40} =')
assert 6.5 < 1 / (1 - p_w) ** 40 < 7.5 and (1 - p_w) ** 400 < 1e-8 and (1 - p_w) ** 40 < math.exp(-Q95 / 2)
chk(math.exp(-Q95 / 2), '0.1465')

assert not missing, f'not on the page: {missing}'
print('all checks passed' + ('' if page else ' (page not found: values only)'))
