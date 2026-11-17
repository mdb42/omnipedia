"""Numbers for the library article likelihood-function (Statistics / Likelihood and Estimation).

Part 1  Binomial likelihood of the hypertension sample (10 of 40 young adults, ledata.hypertension_sample):
        values of L(p), relative likelihoods, log-likelihood differences, the three sampling stories
        (count, ordered sequence, inverse sampling) and their common ratios, the area under L in p and in
        the log odds (exact fractions), likelihood intervals at 1/8 and at exp(-1.92), the same for 100 of 400.
Part 2  Poisson likelihood of Iowa's weekly cancer deaths (313 weeks): the log-likelihood, its size in
        powers of ten (underflow), differences, the 1/8 interval.
Part 3  Normal likelihood of Student's ten sleep differences: maximum, profile likelihood in mu and its
        identity with the t statistic, and density against interval probabilities for data rounded to 0.1.
Part 4  Expected log-likelihood of one Bernoulli trial under p0 = 389/1,696, maximized at p0; a seeded
        check (30 seeds, 10,000 samples of 40 with replacement; median and interquartile range).
Part 5  Multinomial likelihood of the eight tokens of class China (naive-bayes): maximum likelihood and
        add-one estimates, average negative log-likelihood per token.
Worked problems: every number of the section.

Every value shown on the page is formatted here and asserted to appear on the page (ledata.Page).
Writes data/likelihood-function.json for tools/figures/likelihood-function.py.

Run (system Python; pandas and SciPy): python tools/experiments/statistics/likelihood-function.py
Runtime: under a minute.
"""
import json
import math
from fractions import Fraction as Fr

import numpy as np
from scipy import optimize as so

import ledata as le
from ledata import sd

P = le.Page('likelihood-function')
show = P.show
out = {}
N01 = sd.N01

# ---- Part 1: binomial ---------------------------------------------------------------------------
print('Part 1: hypertension sample')
seq, NPOP, KPOP = le.hypertension_sample()
n, x = len(seq), sum(seq)
assert (n, x) == (40, 10)
assert ''.join(map(str, seq)) == '0000010100' '1110110000' '0001001000' '0001000000'
p0 = Fr(KPOP, NPOP)
show(float(p0), 4, 'population proportion')
ph = Fr(x, n)


def L(p):
    return math.comb(n, x) * p ** x * (1 - p) ** (n - x)


def dl(p, nn=n, xx=x):
    """log relative likelihood l(p) - l(p-hat)."""
    h = xx / nn
    return xx * math.log(p / h) + (nn - xx) * math.log((1 - p) / (1 - h))


rows = []
for p in (0.05, 0.10, 0.15, 0.20, float(p0), 0.25, 0.30, 0.35, 0.40, 0.50):
    rows.append((p, L(p), L(p) / L(0.25), dl(p)))
    print(f'  p = {p:.4f}: L = {show(L(p), 4)}, relative {show(L(p) / L(0.25), 4)}, '
          f'log difference {show(dl(p), 3)}')
assert max(r[1] for r in rows) == L(0.25)
show(math.log(L(0.25)), 4, 'l(0.25) with the coefficient')
show(le.binom_loglik(0.25, n, x, coef=False), 4, 'l(0.25) without the coefficient')
show(math.log(math.comb(40, 10)), 4, 'ln C(40,10)')
assert f'{math.comb(40, 10):,}' == '847,660,528' and f'{math.comb(39, 9):,}' == '211,915,132'
show('847,660,528'), show('211,915,132')
seqlik = 0.25 ** 10 * 0.75 ** 30
show(le.sci(seqlik), 0, 'probability of the ordered sequence at 0.25')
show(math.comb(39, 9) * seqlik, 4, 'inverse-sampling likelihood at 0.25')
# the three stories give the same ratio L(0.40)/L(0.25)
r1 = L(0.40) / L(0.25)
r2 = (0.4 ** 10 * 0.6 ** 30) / seqlik
r3 = (math.comb(39, 9) * 0.4 ** 10 * 0.6 ** 30) / (math.comb(39, 9) * seqlik)
assert abs(r1 - r2) < 1e-12 and abs(r1 - r3) < 1e-12
show(r1, 4, 'ratio L(0.40)/L(0.25), all three stories')
show(1 / r1, 2, 'its reciprocal')
# areas: integral of C(n,x) p^x (1-p)^(n-x) dp = 1/(n+1); in the log odds = n/(x(n-x))
area_p = Fr(1, n + 1)
area_logit = Fr(n, x * (n - x))
from scipy import integrate  # noqa: E402
assert abs(integrate.quad(L, 0, 1)[0] - float(area_p)) < 1e-10
f_logit = lambda t: L(1 / (1 + math.exp(-t)))  # noqa: E731
assert abs(integrate.quad(f_logit, -30, 30)[0] - float(area_logit)) < 1e-9
show(area_p, 4, 'area under L in p (1/41)')
show(area_logit, 4, 'area under L in the log odds (2/15)')


def interval(cut, nn, xx):
    h = xx / nn
    f = lambda p: dl(p, nn, xx) - math.log(cut)  # noqa: E731
    return so.brentq(f, 1e-12, h, xtol=1e-14), so.brentq(f, h, 1 - 1e-12, xtol=1e-14)


cut2 = math.exp(-N01.inv_cdf(0.975) ** 2 / 2)
assert abs(sd.chi2_cdf(N01.inv_cdf(0.975) ** 2, 1) - 0.95) < 1e-9     # 1.96^2 is the 95th percentile of chi-squared(1)
show(N01.inv_cdf(0.975), 6, 'normal quantile')
show(N01.inv_cdf(0.975) ** 2, 4, 'z squared')
show(N01.inv_cdf(0.975) ** 2 / 2, 4, 'half of it')
assert f'{1.959964 ** 2:.4f}' == '3.8415' and f'{math.exp(-3.8415 / 2):.4f}' == f'{math.exp(-1.9207):.4f}' == '0.1465'
assert 'e^{-1.92}' not in P.text and f'{math.exp(-1.92):.4f}' == '0.1466'      # the rounded exponent gives 0.1466
show(cut2, 4, 'cutoff exp(-z^2/2)')
for nn, xx in ((40, 10), (400, 100)):
    a, b = interval(1 / 8, nn, xx)
    c, d = interval(cut2, nn, xx)
    print(f'  n = {nn}: 1/8 interval ({show(a, 3)}, {show(b, 3)}); cutoff {cut2:.4f} interval '
          f'({show(c, 3)}, {show(d, 3)})')
    out[f'int{nn}'] = [a, b, c, d]
show(math.log(8), 3, 'ln 8')
w40, w400 = out['int40'][1] - out['int40'][0], out['int400'][1] - out['int400'][0]
show(w40 / w400, 1, 'ratio of the widths of the 1/8 intervals', near='The width fell by a factor of about')
assert abs(w40 / w400 - math.sqrt(10)) < 0.1
import proportions as pr  # noqa: E402
# the p-value depends on the sampling plan, the likelihood ratio does not (H0: p = 0.40 against smaller p)
pv_binom = pr.binom_cdf(10, 40, 0.4)                      # P(X <= 10) in 40 draws
pv_inverse = pr.binom_cdf(9, 39, 0.4)                     # P(40 or more draws needed) = P(at most 9 in 39)
show(pv_binom, 4, 'p-value, fixed 40 draws'), show(pv_inverse, 4, 'p-value, draw until the tenth success')
wa, wb = pr.wald(10, 40)
wc, wd = pr.wilson(10, 40)
print(f'  Wald ({show(wa, 3)}, {show(wb, 3)}), Wilson ({show(wc, 3)}, {show(wd, 3)})')
# curvature: -l''(p-hat) = n / (p-hat (1 - p-hat))
show(n / (0.25 * 0.75), 1, 'curvature at the maximum, n = 40')
show(400 / (0.25 * 0.75), 1, 'curvature at the maximum, n = 400')
grid = np.linspace(0.005, 0.7, 400)
out['grid'] = [round(float(p), 6) for p in grid]
out['rel40'] = [round(math.exp(dl(p)), 6) for p in grid]
out['rel400'] = [round(math.exp(dl(p, 400, 100)), 6) for p in grid]
out['cut2'] = cut2

# ---- Part 2: Poisson ----------------------------------------------------------------------------
print('Part 2: Iowa weekly cancer deaths')
cancer, _ = le.iowa_weekly()
nw, tot = len(cancer), int(cancer.sum())
lam = tot / nw
show(f'{tot:,}', 0, 'total deaths')
show(lam, 2, 'mean')
lmax = le.poisson_loglik(lam, cancer)
show(lmax, 2, 'maximum log-likelihood')
show(lmax / math.log(10), 1, 'log10 of the likelihood')
assert math.exp(lmax) == 0.0                      # the likelihood itself underflows
import distdata as dd  # noqa: E402
assert float(np.prod(dd.poisson_pmf(cancer, lam))) == 0.0   # and so does the product of the 313 probabilities
for v in (120, 122, 123, 124, 125):
    d = le.poisson_loglik(v, cancer) - lmax
    closed = tot * math.log(v / lam) - nw * (v - lam)
    assert abs(d - closed) < 1e-8
    print(f'  lambda = {v}: l - l(max) = {show(d, 2)}, relative likelihood {show(math.exp(d), 4)}')
f = lambda v: tot * math.log(v / lam) - nw * (v - lam) - math.log(1 / 8)  # noqa: E731
a, b = so.brentq(f, 100, lam), so.brentq(f, lam, 150)
print(f'  1/8 interval ({show(a, 2)}, {show(b, 2)})')
show(int(cancer.min()), 0, 'smallest week', near='The counts range from', window=30)
show(int(cancer.max()), 0, 'largest week', near='The counts range from', window=30)

# ---- Part 3: normal -----------------------------------------------------------------------------
print('Part 3: ten sleep differences')
d = le.sleep()
nd = len(d)
m = le.fsum(d) / nd
ss = le.fsum((d - m) ** 2)
v0 = ss / nd
show(m, 2, 'mean'), show(ss, 3, 'sum of squares about the mean'), show(v0, 4, 'variance, divisor n')
show(math.sqrt(v0), 4, 'sd, divisor n')
lmaxn = le.normal_loglik(m, v0, d)
show(lmaxn, 3, 'maximum log-likelihood')
assert abs(lmaxn - (-nd / 2 * (math.log(2 * math.pi * v0) + 1))) < 1e-12
for mu, var in ((1.0, 1.44), (0.0, 1.44), (1.58, 4.0)):
    dd_ = le.normal_loglik(mu, var, d) - lmaxn
    print(f'  (mu, sigma^2) = ({mu}, {var}): l - l(max) = {show(dd_, 3)}, relative {show(math.exp(dd_), 4)}')


def profile(mu):
    """Relative profile likelihood of mu: sigma^2 replaced by its maximizing value at that mu."""
    return (le.fsum((d - mu) ** 2) / ss) ** (-nd / 2)


s1 = math.sqrt(ss / (nd - 1))
t0 = m / (s1 / math.sqrt(nd))
show(s1, 4, 's, divisor n - 1'), show(t0, 3, 't statistic for mu = 0')
assert abs(profile(0.0) - (1 + t0 ** 2 / (nd - 1)) ** (-nd / 2)) < 1e-12
assert abs(math.log(profile(0.0)) - (le.normal_loglik(0, le.fsum(d ** 2) / nd, d) - lmaxn)) < 1e-10
show(profile(0.0), 4, 'relative profile likelihood at mu = 0')
show(1 + t0 ** 2 / (nd - 1), 4, '1 + t^2/(n-1)')
show(le.fsum(d ** 2) / nd, 4, 'sigma^2 maximizing at mu = 0')
# density against interval probabilities: each value was recorded to 0.1 hour
half = 0.05


def loglik_interval(mu, sig):
    return math.fsum(math.log(N01.cdf((v + half - mu) / sig) - N01.cdf((v - half - mu) / sig)) for v in d)


sig0 = math.sqrt(v0)
a_ = loglik_interval(1.0, 1.2) - loglik_interval(m, sig0)
b_ = le.normal_loglik(1.0, 1.44, d) - lmaxn
print(f'  log relative likelihood of (1, 1.2): interval probabilities {show(a_, 4)}, densities {show(b_, 4)}')
assert abs(a_ - b_) < 1e-3
mus = np.linspace(-0.5, 3.7, 85)
sds = np.linspace(0.6, 3.5, 88)
out['mus'], out['sds'] = [round(float(v), 5) for v in mus], [round(float(v), 5) for v in sds]
out['surface'] = [[round(le.normal_loglik(a1, b1 * b1, d) - lmaxn, 4) for a1 in mus] for b1 in sds]
out['ridge'] = [round(math.sqrt(le.fsum((d - a1) ** 2) / nd), 5) for a1 in mus]
out['mle'] = [m, sig0]

# ---- Part 4: expected log-likelihood ------------------------------------------------------------
print('Part 4: expected log-likelihood of one trial')
q0 = float(p0)


def elog(p):
    return q0 * math.log(p) + (1 - q0) * math.log(1 - p)


for p in (0.10, 0.20, q0, 0.25, 0.30, 0.40):
    print(f'  p = {p:.4f}: E[ln f(X; p)] = {show(elog(p), 4)}')
show(40 * (elog(q0) - elog(0.25)), 2, 'expected log-likelihood advantage of p0 over 0.25 in a sample of 40',
     near='(0.5397 - 0.5385) =', window=10)
g = np.linspace(0.001, 0.999, 9981)
assert abs(g[int(np.argmax([elog(p) for p in g]))] - q0) < 1e-3
# seeded check: the average log-likelihood per trial of samples of 40, at p0 and at 0.25
REPS = 10_000
share = []
for seed in range(30):
    r = np.random.default_rng(7_100_000 + seed)
    xs = r.binomial(40, q0, REPS)
    share.append(int(np.sum(xs * math.log(q0 / 0.25) + (40 - xs) * math.log((1 - q0) / 0.75) > 0)))
med, q1, q3 = le.exact_median_iqr(share, REPS)
print(f'  share of samples whose likelihood is higher at p0 than at 0.25: median {show(med, 4)} '
      f'(IQR {show(q1, 4)} to {show(q3, 4)})')
# exact value of that share
pm = pr.binom_pmf(40, q0)
exact = float(sum(pm[k] for k in range(41)
                  if k * math.log(q0 / 0.25) + (40 - k) * math.log((1 - q0) / 0.75) > 0))
show(exact, 4, 'exact share')
kk = [k for k in range(41) if k * math.log(q0 / 0.25) + (40 - k) * math.log((1 - q0) / 0.75) > 0]
assert kk == list(range(0, max(kk) + 1))
show(max(kk), 0, 'largest count for which p0 has the higher likelihood', near='exactly when the count is', window=5)

# the general inequality E_0[ln f(X; theta)] <= E_0[ln f(X; theta_0)], on a countable and on a continuous model
for lam0 in (0.61, 122.67):                                  # Poisson: the gap is lam0 ln(lam/lam0) - (lam - lam0)
    for lam_ in np.linspace(0.05 * lam0, 4 * lam0, 400):
        gap = lam0 * math.log(lam_ / lam0) - (lam_ - lam0)
        assert gap <= 1e-12 and (abs(lam_ - lam0) < 1e-9 or gap < 0)
ks = np.arange(0, 60)
pk = np.array([math.exp(-0.61 + k * math.log(0.61) - math.lgamma(k + 1)) for k in ks])
for lam_ in (0.3, 1.0):                                      # the closed form against a direct sum
    direct = float(np.sum(pk * ((ks * math.log(lam_) - lam_) - (ks * math.log(0.61) - 0.61))))
    assert abs(direct - (0.61 * math.log(lam_ / 0.61) - (lam_ - 0.61))) < 1e-10
from scipy import integrate as _it  # noqa: E402
for mu_, sd_ in ((0.5, 1.0), (0.0, 2.0), (1.0, 0.5)):        # normal: truth mean 0, sd 1; gap by quadrature
    f0 = lambda v: math.exp(-v * v / 2) / math.sqrt(2 * math.pi)  # noqa: E731
    lnr = lambda v: -math.log(sd_) - (v - mu_) ** 2 / (2 * sd_ ** 2) + v * v / 2  # noqa: E731
    gap = _it.quad(lambda v: f0(v) * lnr(v), -12, 12)[0]
    assert gap < 0 and abs(gap - (-math.log(sd_) - (1 + mu_ ** 2) / (2 * sd_ ** 2) + 0.5)) < 1e-8

# ---- Part 5: multinomial ------------------------------------------------------------------------
print('Part 5: eight tokens of class China')
T = le.china_tokens()
tot8 = sum(T.values())
mle = {t: Fr(c, tot8) for t, c in T.items()}
add1 = {t: Fr(c + 1, tot8 + len(T)) for t, c in T.items()}
lik_mle = math.prod(float(mle[t]) ** c for t, c in T.items())
lik_add = math.prod(float(add1[t]) ** c for t, c in T.items())
show(le.sci(lik_mle), 0, 'likelihood at the relative frequencies')
show(le.sci(lik_add), 0, 'likelihood at the add-one estimates')
show(lik_mle / lik_add, 2, 'ratio')
show(-math.log(lik_mle) / tot8, 4, 'average negative log-likelihood per token, MLE')
show(-math.log(lik_add) / tot8, 4, 'average negative log-likelihood per token, add-one')
show(math.exp(-math.log(lik_mle) / tot8), 3, 'perplexity, MLE')

# ---- Worked problems ----------------------------------------------------------------------------
print('Worked problems')
# 1: horse kicks, Poisson likelihood ratio of lambda = 0.61 against 0.5 and 0.75
hk = le.horse_kicks()
for v in (0.5, 0.75):
    dlt = 122 * math.log(v / 0.61) - 200 * (v - 0.61)
    assert abs(dlt - (le.poisson_loglik(v, hk) - le.poisson_loglik(0.61, hk))) < 1e-9
    print(f'  P1: lambda = {v}: log difference {show(dlt, 3)}, relative likelihood {show(math.exp(dlt), 4)}')
show(122 * math.log(0.5 / 0.61), 3), show(200 * (0.61 - 0.5), 1, near='-200(0.5 - 0.61) =', window=5), show(122 * math.log(0.75 / 0.61), 3)
show(200 * (0.75 - 0.61), 1, near='-200(0.75 - 0.61) =', window=5)
f = lambda v: 122 * math.log(v / 0.61) - 200 * (v - 0.61) + math.log(8)  # noqa: E731
print(f'  P1: 1/8 interval ({show(so.brentq(f, 0.3, 0.61), 3)}, {show(so.brentq(f, 0.61, 1.0), 3)})')
# 2: two samples combined: 10 of 40 and a second sample of 60 with 13
x2, n2 = 13, 60
# (the second sample is posed, not drawn)
comb_hat = Fr(x + x2, n + n2)
show(comb_hat, 2, 'combined estimate', near='23/100 =', window=5)
for p in (0.20, 0.25, 0.30):
    one = dl(p)
    two = x2 * math.log(p / (x2 / n2)) + (n2 - x2) * math.log((1 - p) / (1 - x2 / n2))
    both = dl(p, n + n2, x + x2)
    l1 = le.binom_loglik(p, n, x, coef=False)
    l2 = le.binom_loglik(p, n2, x2, coef=False)
    l12 = le.binom_loglik(p, n + n2, x + x2, coef=False)
    assert abs(l1 + l2 - l12) < 1e-12
    print(f'  P2: p = {p}: l1 = {show(l1, 3)}, l2 = {show(l2, 3)}, sum = {show(l12, 3)}; '
          f'relative to the combined maximum {show(math.exp(both), 4)}')
show(le.binom_loglik(float(comb_hat), n + n2, x + x2, coef=False), 3, 'P2: maximum of the sum')
a, b = interval(1 / 8, 100, 23)
print(f'  P2: 1/8 interval for the combined sample ({show(a, 3)}, {show(b, 3)})')
# 3: reparametrization: odds
odds = lambda p: p / (1 - p)  # noqa: E731
show(odds(0.25), 4, 'P3: odds at 0.25'), show(odds(0.40), 4, 'P3: odds at 0.40')
a, b = interval(1 / 8, 40, 10)
print(f'  P3: 1/8 interval in the odds ({show(odds(a), 3)}, {show(odds(b), 3)})')
area_odds = integrate.quad(lambda w: L(w / (1 + w)), 0, np.inf)[0]
# integral over the odds w: dp = dw/(1+w)^2, so the area is C(n,x) B(x+1, n-x-1) = (n-x)... exact below
exact_odds = Fr(math.comb(n, x)) * Fr(math.factorial(x) * math.factorial(n - x - 2), math.factorial(n - 1))
assert abs(area_odds - float(exact_odds)) < 1e-9
show(exact_odds, 4, 'P3: area under L in the odds')
assert exact_odds == Fr(n, (n - x) * (n - x - 1))
# 4: uniform(0, theta) likelihood for the three values 1.2, 2.4, 1.3 (first three sleep differences)
u = [1.2, 2.4, 1.3]
for th in (2.0, 2.4, 3.0, 4.0):
    val = 0.0 if th < max(u) else th ** -3
    print(f'  P4: theta = {th}: L = {show(val, 4)}')
show((2.4 / 3.0) ** 3, 3, 'P4: relative likelihood of theta = 3')
show(2.4 * 8 ** (1 / 3), 1, 'P4: upper end of the 1/8 interval', near='so the 1/8 interval is $[2.4,', window=10)

(le.HERE / 'data').mkdir(exist_ok=True)
(le.HERE / 'data' / 'likelihood-function.json').write_text(json.dumps(out))
P.done()
