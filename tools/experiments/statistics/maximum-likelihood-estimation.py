"""Numbers for the library article maximum-likelihood-estimation (Statistics / Likelihood and Estimation).

Part 1  Closed forms: binomial (10 of 40), Poisson (Iowa cancer deaths, horse kicks), normal (ten sleep
        differences: divisor n against n - 1, exact bias), checked against a numerical maximizer.
Part 2  Invariance: odds, log odds, P(X = 0) for the horse kicks, a function that is not one-to-one.
Part 3  Maxima that calculus does not find: a zero count, the uniform model (exact mean of the maximum),
        an unbounded normal-mixture likelihood on the sleep data, the Neyman-Scott example (exact
        expectation, and a seeded simulation).
Part 4  Negative binomial for Iowa's all-cause weekly deaths: the score in k without special functions
        against the digamma form, Newton's method from two starts, the moments estimate, the large-k
        expansion of the score, one sign change of the score on a grid.
Part 5  Cranfield term counts: Poisson, negative binomial and the 2-Poisson fit of two-poisson-model.
Part 6  Sampling distribution of the maximum likelihood and moments estimates of k (30 seeds,
        8,200,000 + seed; 1,000 samples each; n = 313 and n = 26), median and interquartile range.
Worked problems: every number of the section.

Every value shown on the page is formatted here and asserted to appear on the page (ledata.Page).
Writes data/maximum-likelihood-estimation.json for tools/figures/maximum-likelihood-estimation.py.

Run (system Python; pandas and SciPy): python tools/experiments/statistics/maximum-likelihood-estimation.py
Runtime: about two minutes.
"""
import json
import math
from fractions import Fraction as Fr

import numpy as np
from scipy import optimize as so
from scipy import special as sp

import ledata as le
from ledata import sd

P = le.Page('maximum-likelihood-estimation')
show = P.show
out = {}
N01 = sd.N01

# ---- Part 1: closed forms -----------------------------------------------------------------------
print('Part 1: closed forms')
n, x = 40, 10
res = so.minimize_scalar(lambda p: -le.binom_loglik(p, n, x), bounds=(1e-6, 1 - 1e-6), method='bounded',
                         options={'xatol': 1e-12})
assert abs(res.x - 0.25) < 1e-6
for p in (0.20, 0.25, 0.30):
    print(f'  score at p = {p}: {show(x / p - (n - x) / (1 - p), 2)}')
cancer, allc = le.iowa_weekly()
nw = len(cancer)
lam_c = le.fsum(cancer) / nw
res = so.minimize_scalar(lambda v: -le.poisson_loglik(v, cancer), bounds=(50, 300), method='bounded',
                         options={'xatol': 1e-10})
assert abs(res.x - lam_c) < 1e-5
show(lam_c, 2, 'Poisson, Iowa cancer')
hk = le.horse_kicks()
show(le.fsum(hk) / len(hk), 2, 'Poisson, horse kicks')
d = le.sleep()
nd = len(d)
m = le.fsum(d) / nd
ss = le.fsum((d - m) ** 2)
v_n, v_n1 = ss / nd, ss / (nd - 1)
show(m, 2), show(ss, 3), show(v_n, 4, 'sigma-hat^2 (divisor n)'), show(v_n1, 4, 's^2 (divisor n - 1)')
show(math.sqrt(v_n), 4, 'sigma-hat'), show(math.sqrt(v_n1), 4, 's')
res = so.minimize(lambda t: -le.normal_loglik(t[0], math.exp(t[1]), d), [1.0, 0.0], method='Nelder-Mead',
                  options={'xatol': 1e-10, 'fatol': 1e-12})
assert abs(res.x[0] - m) < 1e-5 and abs(math.exp(res.x[1]) - v_n) < 1e-5
show(Fr(nd - 1, nd), 1, 'bias factor (n - 1)/n', near='For $n = 10$ the factor is', window=5)
show(le.normal_loglik(m, v_n, d), 3, 'l at the MLE')
show(le.normal_loglik(m, v_n1, d), 3, 'l at (x-bar, s^2)')

# ---- Part 2: invariance -------------------------------------------------------------------------
print('Part 2: invariance')
show(0.25 / 0.75, 4, 'odds'), show(math.log(0.25 / 0.75), 4, 'log odds')
show(math.exp(-0.61), 4, 'P(X = 0) at 0.61'), show(109 / 200, 3, 'observed share of zeros')
show(200 * math.exp(-0.61), 1, 'expected corps-years with no death')
show(0.25 * 0.75, 4, 'p(1 - p) at 0.25')
L = lambda p: math.comb(n, x) * p ** x * (1 - p) ** (n - x)  # noqa: E731
show(L(0.25), 4, 'L(0.25)'), show(le.sci(L(0.75)), 0, 'L(0.75)')
# induced likelihood of eta = p(1 - p): the larger of L at the two roots
for eta in (0.09, 0.16, 0.1875, 0.21, 0.24, 0.25):
    r = math.sqrt(1 - 4 * eta)
    lo, hi = (1 - r) / 2, (1 + r) / 2
    assert L(lo) >= L(hi)
    print(f'  eta = {eta}: roots {lo:.4f}, {hi:.4f}; induced likelihood {max(L(lo), L(hi)):.4f}')
assert all(max(L((1 - math.sqrt(1 - 4 * e)) / 2), L((1 + math.sqrt(1 - 4 * e)) / 2)) <= L(0.25) + 1e-15
           for e in np.linspace(0.001, 0.25, 500))

# ---- Part 3: maxima that calculus does not find -------------------------------------------------
print('Part 3: boundary, uniform, mixture, Neyman-Scott')
for p in (0.0, 0.01, 0.05, 0.10):
    print(f'  x = 0 of 40: L({p}) = {show((1 - p) ** 40, 4)}')
# uniform(0, theta): E[max] = n theta / (n + 1); numerical check by quadrature of t * n t^(n-1)/theta^n
from scipy import integrate  # noqa: E402
for nn in (3, 10, 40):
    val = integrate.quad(lambda t: t * nn * t ** (nn - 1), 0, 1)[0]
    assert abs(val - nn / (nn + 1)) < 1e-10
    print(f'  uniform, n = {nn}: E[max]/theta = {show(Fr(nn, nn + 1), 4)}')
# normal mixture on the sleep data: component 1 centred on the observation 4.6 with sd shrinking
others_mu, others_sd = m, math.sqrt(v_n)


def mix_loglik(mu1, s1, mu2, s2):
    tot = []
    for v in d:
        f1 = math.exp(-(v - mu1) ** 2 / (2 * s1 * s1)) / (s1 * math.sqrt(2 * math.pi))
        f2 = math.exp(-(v - mu2) ** 2 / (2 * s2 * s2)) / (s2 * math.sqrt(2 * math.pi))
        tot.append(math.log(0.5 * f1 + 0.5 * f2))
    return math.fsum(tot)


prev = -1e9
for s1 in (1.0, 0.1, 0.01, 0.001, 0.0001):
    val = mix_loglik(4.6, s1, others_mu, others_sd)
    print(f'  mixture, sd of the first component {s1}: l = {show(val, 2)}')
    if s1 < 1:
        assert val > prev
    prev = val
show(le.normal_loglik(m, v_n, d), 2, 'single normal maximum, for comparison')
# Neyman-Scott: pairs X_1j, X_2j ~ N(mu_j, sigma^2); MLE of sigma^2 = sum (x1 - x2)^2 / (4n), expectation sigma^2 / 2
meds = []
for seed in range(30):
    r = np.random.default_rng(8_100_000 + seed)
    mu = r.normal(0, 5, 2000)
    a = r.normal(mu, 2.0)
    b = r.normal(mu, 2.0)
    meds.append(float(np.sum((a - b) ** 2) / (4 * 2000)))
med, q1, q3 = le.median_iqr(meds)
print(f'  Neyman-Scott, sigma^2 = 4, 2,000 pairs: MLE median {show(med, 2)} (IQR {show(q1, 2)} to {show(q3, 2)})')
assert abs(med - 2.0) < 0.05

# ---- Part 4: negative binomial, Iowa all-cause --------------------------------------------------
print('Part 4: negative binomial, Iowa all-cause deaths')
a = allc
na = len(a)
ma = le.fsum(a) / na
va_n = le.fsum((a - ma) ** 2) / na
va_n1 = le.fsum((a - ma) ** 2) / (na - 1)
show(f'{int(a.sum()):,}', 0, 'total'), show(ma, 2, 'mean'), show(va_n, 2, 'variance, divisor n'), show(va_n1, 2, 'variance, divisor n - 1')


def score_elem(k, xs):
    """U(k) = sum_i sum_{j < x_i} 1/(k + j) + n ln(k/(k + x-bar)): no special functions."""
    xs = np.asarray(xs)
    mx = le.fsum(xs) / len(xs)
    top = int(xs.max())
    cnt = np.bincount(xs, minlength=top + 1)
    ge = len(xs) - np.cumsum(cnt)                  # ge[j] = number of observations > j
    j = np.arange(top)
    return le.fsum(ge[:top] / (k + j)) + len(xs) * math.log(k / (k + mx))


for k in (50.0, 200.0, 500.0):
    assert abs(score_elem(k, a) - le.negbin_profile_score(k, a)) < 1e-8
k_mom = ma * ma / (va_n1 - ma)
k_mom_n = ma * ma / (va_n - ma)
show(k_mom, 2, 'moments estimate of k (divisor n - 1)'), show(k_mom, 1)
print(f'  moments estimate with divisor n: {k_mom_n:.2f}')
lpois = le.poisson_loglik(ma, a)
show(lpois, 2, 'Poisson log-likelihood at the mean')
for start, tag in ((k_mom, 'moments'), (50.0, '50')):
    k = start
    rows = []
    for it in range(12):
        u, c = le.negbin_profile_score(k, a), le.negbin_profile_curv(k, a)
        rows.append((it, k, u, le.negbin_loglik(ma, k, a)))
        if abs(u) < 1e-10:
            break
        k = k - u / c
    for it, kk, u, ll in rows:
        print(f'  Newton from {tag}: step {it}: k = {show(kk, 2)}, U = {show(u, 4)}, l = {show(ll, 2)}')
    out[f'newton_{tag}'] = [(kk, ll) for _, kk, _, ll in rows]
    khat = k
khat2 = so.brentq(lambda k: le.negbin_profile_score(k, a), 1, 1e5, xtol=1e-12)
assert abs(khat - khat2) < 1e-6
lnb = le.negbin_loglik(ma, khat, a)
show(khat, 2, 'k-hat'), show(lnb, 2, 'NB log-likelihood'), show(lnb - lpois, 2, 'gain over Poisson')
show(ma + ma * ma / khat, 2, 'fitted variance'), show(1 / math.sqrt(khat), 4, 'fitted coefficient of variation of the rate')
show(1 / math.sqrt(k_mom), 4, 'the same from the moments estimate')
# mu-hat = x-bar for every k: the derivative in mu changes sign at x-bar
for k in (5.0, khat, 5000.0):
    dmu = lambda mu: k * (le.fsum(a) - na * mu) / (mu * (k + mu))  # noqa: E731
    assert dmu(ma - 1) > 0 > dmu(ma + 1) and abs(dmu(ma)) < 1e-9
    num = (le.negbin_loglik(ma + 1e-4, k, a) - le.negbin_loglik(ma - 1e-4, k, a)) / 2e-4
    assert abs(num) < 1e-4
# the Poisson limit of the pmf as k grows
for v in (400, 570, 700):
    nb_ = math.exp(sp.gammaln(v + 1e9) - sp.gammaln(1e9) - sp.gammaln(v + 1) + 1e9 * math.log(1e9 / (1e9 + ma)) + v * math.log(ma / (1e9 + ma)))
    po_ = math.exp(-ma + v * math.log(ma) - math.lgamma(v + 1))
    assert abs(nb_ / po_ - 1) < 1e-3
# joint maximum confirmed numerically
res = so.minimize(lambda t: -le.negbin_loglik(math.exp(t[0]), math.exp(t[1]), a), [math.log(500), math.log(100)],
                  method='Nelder-Mead', options={'xatol': 1e-10, 'fatol': 1e-12, 'maxiter': 5000})
assert abs(math.exp(res.x[0]) - ma) < 1e-3 and abs(math.exp(res.x[1]) - khat) < 1e-2
# large-k behaviour: k^2 U(k) -> -(n/2)(var_n - mean)
lim = -(na / 2) * (va_n - ma)
show(lim, 0, 'limit of k^2 U(k)')
for k in (1e3, 1e4, 1e5):
    print(f'  k = {k:g}: k^2 U(k) = {show(k * k * le.negbin_profile_score(k, a), 0)}')
assert abs(1e5 ** 2 * le.negbin_profile_score(1e5, a) / lim - 1) < 0.02
# both bounds of the page: lim - n xbar^3/(3k) <= k^2 U(k) <= lim + B/k, on the deaths and on a sample with variance < mean
B_iowa = le.fsum([(v - 1) * v * (2 * v - 1) / 6 for v in a])
under = np.array([3, 4, 4, 5, 5, 5, 6, 6, 7, 4, 5, 6])      # mean 5, variance (divisor n) 1.17
for xs_ in (a, under):
    n_, m_ = len(xs_), le.fsum(xs_) / len(xs_)
    v_ = le.fsum((xs_ - m_) ** 2) / n_
    B_ = le.fsum([(v - 1) * v * (2 * v - 1) / 6 for v in xs_])
    l_ = -(n_ / 2) * (v_ - m_)
    for k in (0.5, 5.0, 50.0, 1e3, 1e4, 1e5):
        val = k * k * le.negbin_profile_score(k, xs_)
        assert l_ - n_ * m_ ** 3 / (3 * k) - 1e-6 <= val <= l_ + B_ / k + 1e-6, (k, val)
    if v_ < m_:                                               # the proved part of the converse
        kb = 2 * m_ ** 3 / (3 * (m_ - v_))
        assert all(le.negbin_profile_score(kb * f, xs_) > 0 for f in (1.0001, 2, 10, 1e3))
# the bound of the existence proof: U(k) < 0 for k > 2 sum sum j^2 / (n (var - mean))
sumj2 = le.fsum([(v - 1) * v * (2 * v - 1) / 6 for v in a])
kbound = 2 * sumj2 / (na * (va_n - ma))
assert le.negbin_profile_score(kbound * 1.0001, a) < 0
show(le.sci(kbound), 0, 'bound beyond which the proof guarantees U < 0')
# one sign change on a grid
grid = np.exp(np.linspace(math.log(0.01), math.log(1e6), 2000))
u = np.array([le.negbin_profile_score(k, a) for k in grid])
assert int(np.sum(np.diff(np.sign(u)) != 0)) == 1
kg = np.exp(np.linspace(math.log(20), math.log(3000), 240))
out['kgrid'] = [round(float(k), 4) for k in kg]
out['profile'] = [round(le.negbin_loglik(ma, k, a), 4) for k in kg]
out['khat'], out['lnb'], out['lpois'], out['kmom'] = khat, lnb, lpois, k_mom

# ---- Part 5: Cranfield term counts --------------------------------------------------------------
print('Part 5: Cranfield term counts')
from scipy import stats as st  # noqa: E402
for term in ('flutter', 'shock'):
    xs, (pi, l1, l2) = le.cranfield_counts(term)
    mt = le.fsum(xs) / len(xs)
    vt = le.fsum((xs - mt) ** 2) / len(xs)
    kt = so.brentq(lambda k: le.negbin_profile_score(k, xs), 1e-6, 1e3, xtol=1e-14)
    uu = np.array([le.negbin_profile_score(k, xs) for k in np.exp(np.linspace(math.log(1e-5), math.log(1e5), 2000))])
    assert int(np.sum(np.diff(np.sign(uu)) != 0)) == 1
    lp, ln_ = le.poisson_loglik(mt, xs), le.negbin_loglik(mt, kt, xs)
    lm = le.fsum(np.log(pi * st.poisson.pmf(xs, l1) + (1 - pi) * st.poisson.pmf(xs, l2)))
    p0_nb = (kt / (kt + mt)) ** kt
    nbpmf = lambda v: math.exp(sp.gammaln(v + kt) - sp.gammaln(kt) - sp.gammaln(v + 1) + kt * math.log(kt / (kt + mt)) + v * math.log(mt / (kt + mt)))  # noqa: E731
    six_nb = 1400 * (1 - sum(nbpmf(v) for v in range(6)))
    six_po = 1400 * float(st.poisson.sf(5, mt))
    if term == 'flutter':
        show(mt, 4), show(vt, 4), show(six_po, 4)
    anchor = {'flutter': ('*flutter* occurs', '| Observed | | | 1,344 |'),
              'shock': ('For the term *shock* (', 'Six or more occurrences are found in')}[term]
    print(f'  {term}: total {show(int(xs.sum()), 0, near=anchor[0], window=5)}, mean {mt:.4f}, variance {vt:.4f}, '
          f'k-hat {show(kt, 4)}; l Poisson {show(lp, 2)}, NB {show(ln_, 2)}, 2-Poisson {show(lm, 2)}; '
          f'docs with zero: observed {show(int((xs == 0).sum()), 0)}, Poisson {show(1400 * math.exp(-mt), 1)}, '
          f'NB {show(1400 * p0_nb, 1)}; six or more: observed {show(int((xs >= 6).sum()), 0, near=anchor[1], window=5)}, '
          f'Poisson {six_po:.4f}, NB {show(six_nb, 1)}')

# ---- Part 6: sampling distributions of k-hat ----------------------------------------------------
print('Part 6: sampling distribution of the estimates of k')
REPS = 1000


def fit_k(xs):
    """(maximum likelihood, moments) estimates of k for one sample; inf when there is none."""
    mx = xs.mean()
    v = xs.var()
    if v <= mx:
        return math.inf, math.inf
    vals, cnts = np.unique(xs, return_counts=True)
    f = lambda k: float(np.sum(cnts * (sp.digamma(vals + k) - sp.digamma(k))) + len(xs) * math.log(k / (k + mx)))  # noqa: E731
    lo, hi = 1e-3, 1e3
    while f(lo) < 0 and lo > 1e-12:
        lo /= 10
    while f(hi) > 0 and hi < 1e12:
        hi *= 10
    kml = so.brentq(f, lo, hi, xtol=1e-12, rtol=1e-12) if f(hi) < 0 < f(lo) else math.inf
    vv = xs.var(ddof=1)
    kmm = mx * mx / (vv - mx) if vv > mx else math.inf
    return kml, kmm


sim = {}
xf, _ = le.cranfield_counts('flutter')
mf = le.fsum(xf) / len(xf)
kf = so.brentq(lambda k: le.negbin_profile_score(k, xf), 1e-6, 1e3, xtol=1e-14)
SETTINGS = {313: (ma, khat), 26: (ma, khat), 1400: (mf, kf)}      # sample size: (mean, shape)
for nn in (313, 26, 1400):
    mu_s, k_s = SETTINGS[nn]
    med_ml, med_mm, iqr_ml, iqr_mm, nomle, increasing = [], [], [], [], [], 0
    for seed in range(30):
        r = np.random.default_rng(8_200_000 + 1000 * nn + seed)
        xs = r.negative_binomial(k_s, k_s / (k_s + mu_s), (REPS, nn))
        fits = [fit_k(row) for row in xs]
        ml = np.array([f[0] for f in fits])
        mm = np.array([f[1] for f in fits])
        bad = ~np.isfinite(ml)
        nomle.append(int(bad.sum()))
        for row in xs[bad]:                                  # variance <= mean: the score stays positive
            assert row.var() < row.mean()                        # strictly, as the page says
            g = [le.negbin_profile_score(k, row) for k in np.exp(np.linspace(math.log(1e-2), math.log(1e7), 60))]
            assert min(g) > 0
            increasing += 1
        # medians and quartiles over all 1,000 samples, counting "no finite estimate" as +infinity
        med_ml.append(float(np.median(ml)))
        med_mm.append(float(np.median(mm)))
        iqr_ml.append(float(np.percentile(ml, 75) - np.percentile(ml, 25)))
        iqr_mm.append(float(np.percentile(mm, 75) - np.percentile(mm, 25)))
    a1, b1, c1 = le.median_iqr(med_ml)
    a2, b2, c2 = le.median_iqr(med_mm)
    a3, b3, c3 = le.median_iqr(iqr_ml)
    a4, b4, c4 = le.median_iqr(iqr_mm)
    e1, e2, e3 = le.exact_median_iqr(nomle, REPS)
    dp = 4 if nn == 1400 else 1
    print(f'  n = {nn}: median ML k-hat {show(a1, dp)} (IQR over seeds {show(b1, dp)} to {show(c1, dp)}); '
          f'median moments {show(a2, dp)} ({show(b2, dp)} to {show(c2, dp)});')
    print(f'          spread (IQR within a run) ML {show(a3, dp)} ({show(b3, dp)} to {show(c3, dp)}); '
          f'moments {show(a4, dp)} ({show(b4, dp)} to {show(c4, dp)});')
    print(f'          share with variance <= mean: median {show(e1, 4)} ({show(e2, 4)} to {show(e3, 4)}); '
          f'samples of that kind checked for an increasing likelihood: {increasing}')
    sim[nn] = (a1, a2, a3, a4, float(e1), increasing)
assert sim[313][5] == 0 and sim[26][5] == 2 and sim[1400][5] == 0      # the page: two such samples, both at n = 26
assert 1.09 < sim[1400][1] / kf < 1.14 and 1.6 < sim[1400][3] / sim[1400][2] < 1.8   # 'about 12% too high', '1.7 times'
assert sim[26][0] > sim[26][1] > khat and sim[26][2] > sim[26][3]
show(khat, 1, 'true k of the simulation'), show(kf, 4, 'true k, flutter setting'), show(mf, 4)

# ---- Worked problems ----------------------------------------------------------------------------
print('Worked problems')
# 1: zero in 40
show(1 - 8 ** (-1 / 40), 4, 'P1: upper end of the 1/8 interval'), show(1 - 0.05 ** (1 / 40), 4, 'P1: (1-p)^40 = 0.05')
show(3 / 40, 3, 'P1: rule of three'), show(8 ** (-1 / 40), 4)
show((0 + 0.5) / (40 + 1), 4, 'P1: add-a-half estimate')
# 2: Cauchy with two observations
for aa in (0.5, 2.0):
    Lc = lambda t: 1 / (math.pi ** 2 * (1 + (t - aa) ** 2) * (1 + (t + aa) ** 2))  # noqa: E731
    if aa > 1:
        r = math.sqrt(aa * aa - 1)
        show(r, 4, 'P2: location of the maxima')
        print(f'  P2: a = {aa}: L(0) = {show(Lc(0), 5)}, L(+-sqrt(3)) = {show(Lc(r), 5)}, ratio {show(Lc(r) / Lc(0), 4)}')
        g = np.linspace(-6, 6, 120001)
        vals = np.array([Lc(t) for t in g])
        assert abs(abs(g[int(np.argmax(vals))]) - r) < 1e-3
        assert Lc(r) == Lc(-r) or abs(Lc(r) - Lc(-r)) < 1e-18
        show(1 / (16 * math.pi ** 2), 5), show(1 / (25 * math.pi ** 2), 5)
    else:
        g = np.linspace(-6, 6, 120001)
        vals = np.array([Lc(t) for t in g])
        assert abs(g[int(np.argmax(vals))]) < 1e-3
        print(f'  P2: a = {aa}: L(0) = {show(Lc(0), 5)}')
# 3: uniform with the three observations
show(Fr(3, 4), 2, 'P3: E[max]/theta, n = 3'), show(2.4 * 4 / 3, 1, 'P3: corrected estimate', near='and its value here is', window=5)
show(Fr(3, 80), 4, 'P3: Var(max)/theta^2, n = 3')        # n/((n+1)^2 (n+2))
show(Fr(1, 15), 4, 'P3: Var(corrected)/theta^2')         # 1/(n(n+2))
show(Fr(1, 10), 4, 'P3: MSE(max)/theta^2')               # 2/((n+1)(n+2))
val = integrate.quad(lambda t: t * t * 3 * t ** 2, 0, 1)[0]
assert abs(val - 3 / 5) < 1e-12 and Fr(3, 5) - Fr(3, 4) ** 2 == Fr(3, 80)
assert Fr(3, 80) + Fr(1, 4) ** 2 == Fr(1, 10) and Fr(16, 9) * Fr(3, 80) == Fr(1, 15)
# 4: functions of the negative binomial estimates
show(ma + ma * ma / khat, 1, 'P4: fitted variance'), show(math.sqrt(ma + ma * ma / khat), 1, 'P4: fitted sd')
show(ma * ma / khat, 1, 'P4: variance of the rate'), show(ma / math.sqrt(khat), 1, 'P4: sd of the rate')
show(100 / math.sqrt(khat), 1, 'P4: cv of the rate, percent', near='0.0701$, or', window=5)
show(math.sqrt(va_n1), 1, 'P4: sample sd'), show(math.sqrt(ma), 1, 'P4: Poisson sd')
nb_sf = lambda c: float(st.nbinom.sf(c - 1, khat, khat / (khat + ma)))  # noqa: E731
show(nb_sf(650), 4, 'P4: P(X >= 650), NB'), show(float(st.poisson.sf(649, ma)), 4, 'P4: P(X >= 650), Poisson')
show(int((a >= 650).sum()), 0, 'P4: weeks with 650 or more', near='The data have', window=5), show(int((a >= 650).sum()) / na, 4)
show(na * nb_sf(650), 1, 'P4: expected weeks, NB')
assert 25 < 1 / (float(st.poisson.sf(649, ma)) * 52.18) < 40             # 'about one week in thirty years'

(le.HERE / 'data').mkdir(exist_ok=True)
(le.HERE / 'data' / 'maximum-likelihood-estimation.json').write_text(json.dumps(out))
P.done()
