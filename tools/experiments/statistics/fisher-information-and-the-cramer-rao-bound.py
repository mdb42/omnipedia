"""Numbers for the library article fisher-information-and-the-cramer-rao-bound
(Statistics / Likelihood and Estimation).

Data
- NHANES 2017-2018: 1,696 adults aged 18 to 39 with blood pressure readings, 389 with hypertension
  (tools/experiments/applied-statistics/proportions.nhanes_bp_status; the population of the course
  article confidence-intervals-for-a-proportion), and that article's sample of 40 with 10 cases.
- Iowa weekly cancer deaths, 2014 to 2019: 313 weeks, 38,395 deaths
  (tools/experiments/applied-statistics/distdata.weekly_deaths).
- Bortkiewicz's ten comparable Prussian corps, 1875 to 1894: 200 corps-years with 109, 65, 22, 3, 1
  years at 0 to 4 deaths (distdata.HORSE_KICKS_10; the course article poisson-distribution).
The two downloaded tables need pandas (the system Python). Without pandas the script uses the
constants below, which the system Python asserts against the loaders.

What is computed
 1. The score of the 40 adults, its mean 0 and variance n I(p) under the binomial distribution, in
    exact fractions; both forms of the information.
 2. The information of the standard families, each checked by numerical integration or summation of
    the squared score and of minus the second derivative (Bernoulli, Poisson, normal mean, normal
    standard deviation, exponential, Cauchy location).
 3. Reparametrization: the log odds and the arcsine scale.
 4. The bound and the variance of the usual estimator for the hypertension and cancer data.
 5. Estimators that do not attain the bound: the sample variance of a normal sample; estimators of
    exp(-lambda) for the horse-kick data, with the unbiasedness and variance of (1 - 1/n)^S checked
    by summing over the Poisson distribution of S.
 6. The uniform distribution on (0, theta): the mean of the score, and the variance of
    (n + 1)/n max X against theta^2/n, in exact fractions and by simulation.
 7. The information matrix of the normal distribution in (mu, sigma), by numerical integration.
 8. Kullback-Leibler divergence against (1/2) I (p - p0)^2 for Bernoulli distributions.
 9. Experiment: Cauchy samples of size 41, 30 seeds (5,150,000 + seed), 20,000 samples each:
    n times the variance of the sample median against the bound 2; median and interquartile range.

Run: python tools/experiments/statistics/fisher-information-and-the-cramer-rao-bound.py
(either Python; about 5 seconds).
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
from pagecheck import Page  # noqa: E402

page = Page('fisher-information-and-the-cramer-rao-bound')
S = page.show

YOUNG_N, YOUNG_X = 1696, 389
IOWA_WEEKS, IOWA_CANCER = 313, 38395
KICKS = [109, 65, 22, 3, 1]
try:
    import pandas  # noqa: F401
    import distdata as dd
    import proportions as pr
    d = pr.nhanes_bp_status()
    y = d[(d.age >= 18) & (d.age <= 39)]
    assert (len(y), int(y.htn.sum())) == (YOUNG_N, YOUNG_X)
    w = dd.weekly_deaths()
    iowa = w[w.state == 'Iowa']
    assert (len(iowa), int(iowa.cancer.sum())) == (IOWA_WEEKS, IOWA_CANCER)
    assert dd.HORSE_KICKS_10['counts'] == KICKS
    print('data: constants agree with the loaders')
except ImportError:
    print('data: pandas not available, using the recorded constants')


def integrate(f, a, b, m=200_001):
    """Composite Simpson rule on [a, b] with m (odd) points."""
    x = np.linspace(a, b, m)
    fx = f(x)
    h = (b - a) / (m - 1)
    return float(h / 3 * (fx[0] + fx[-1] + 4 * np.dot(fx[1:-1:2], np.ones((m - 1) // 2)) + 2 * np.dot(fx[2:-1:2], np.ones((m - 3) // 2))))


# ---- 1. the score of the 40 adults --------------------------------------------------------------
print('1. The score of the sample of 40')
p = Fr(YOUNG_X, YOUNG_N)
q = 1 - p
n, x = 40, 10
S('p', p, 4)
U = Fr(x) / p - Fr(n - x) / q
S('score at the true p for x = 10', U, 2)
S('score at p = 0.25', Fr(10) / Fr(1, 4) - Fr(30) / Fr(3, 4), 0, near='at $p = 0.25$', window=40)
S('score at p = 0.20', Fr(10) / Fr(1, 5) - Fr(30) / Fr(4, 5), 1, near='at $p = 0.20$', window=40)
S('score at p = 0.30', Fr(10) / Fr(3, 10) - Fr(30) / Fr(7, 10), 2)
info1 = 1 / (p * q)
S('information of one observation', info1, 3)
S('information of 40', n * info1, 1)
S('standard deviation of the score', math.sqrt(n * info1), 2)
S('score in standard deviations', float(U) / math.sqrt(n * info1), 2)
pmf = [Fr(math.comb(n, k)) * p ** k * q ** (n - k) for k in range(n + 1)]
score = [Fr(k) / p - Fr(n - k) / q for k in range(n + 1)]
assert sum(pmf) == 1
assert sum(f * s for f, s in zip(pmf, score)) == 0                       # mean zero, exactly
assert sum(f * s * s for f, s in zip(pmf, score)) == n * info1            # variance = n I(p), exactly
second = [-(Fr(k) / p ** 2 + Fr(n - k) / q ** 2) for k in range(n + 1)]
assert -sum(f * s for f, s in zip(pmf, second)) == n * info1              # second-derivative form
obs_at_hat = Fr(10) / Fr(1, 4) ** 2 + Fr(30) / Fr(3, 4) ** 2
S('observed information at p-hat', obs_at_hat, 1)
assert obs_at_hat == n / (Fr(1, 4) * Fr(3, 4))
S('curvature of the sample of 400 at p-hat', 400 / (Fr(1, 4) * Fr(3, 4)), 1)
# the unbiased estimator and the bound
bound = p * q / n
S('bound for n = 40', bound, 5)
S('root of the bound', math.sqrt(bound), 4)
var_phat = sum(f * (Fr(k, n) - p) ** 2 for k, f in enumerate(pmf))
assert var_phat == bound
# a biased estimator with smaller mean squared error: (X + 1)/(n + 2)
mse_shrunk = sum(f * (Fr(k + 1, n + 2) - p) ** 2 for k, f in enumerate(pmf))
assert mse_shrunk == (n * p * q + (1 - 2 * p) ** 2) / (n + 2) ** 2 and mse_shrunk < bound
S('mean squared error of (X + 1)/(n + 2)', mse_shrunk, 5)
S('information at p = 0.01', 1 / (Fr(1, 100) * Fr(99, 100)), 0, near='0.01 \\times 0.99', window=40)
# covariance of p-hat with the score equals 1 = tau'(p)
assert sum(f * Fr(k, n) * s for k, (f, s) in enumerate(zip(pmf, score))) == 1

# ---- 2. the standard families --------------------------------------------------------------------
print('2. Information of the standard families (numerical checks)')
# Poisson, lambda = 3: sums over k
lam = 3.0
k = np.arange(0, 200)
pk = np.exp(-lam + k * math.log(lam) - np.vectorize(math.lgamma)(k + 1.0))
assert abs(float(np.dot(pk, (k / lam - 1) ** 2)) - 1 / lam) < 1e-12
assert abs(float(np.dot(pk, k / lam ** 2)) - 1 / lam) < 1e-12
# normal, mu = 1, sigma = 0.5
mu, sg = 1.0, 0.5


def npdf(t):
    return np.exp(-(t - mu) ** 2 / (2 * sg ** 2)) / (sg * math.sqrt(2 * math.pi))


def u_mu(t):
    return (t - mu) / sg ** 2


def u_sg(t):
    return -1 / sg + (t - mu) ** 2 / sg ** 3


a_, b_ = mu - 12 * sg, mu + 12 * sg
i_mm = integrate(lambda t: npdf(t) * u_mu(t) ** 2, a_, b_)
i_ss = integrate(lambda t: npdf(t) * u_sg(t) ** 2, a_, b_)
i_ms = integrate(lambda t: npdf(t) * u_mu(t) * u_sg(t), a_, b_)
assert abs(i_mm - 1 / sg ** 2) < 1e-8 and abs(i_ss - 2 / sg ** 2) < 1e-8 and abs(i_ms) < 1e-8
# second-derivative forms
assert abs(integrate(lambda t: npdf(t) * (1 / sg ** 2 + 0 * t), a_, b_) - 1 / sg ** 2) < 1e-8
assert abs(integrate(lambda t: npdf(t) * (-1 / sg ** 2 + 3 * (t - mu) ** 2 / sg ** 4), a_, b_) - 2 / sg ** 2) < 1e-8
assert abs(integrate(lambda t: npdf(t) * (2 * (t - mu) / sg ** 3), a_, b_)) < 1e-8
S('normal, sigma = 0.5: information for the mean', i_mm, 0, near='the entries are', window=30)
S('normal, sigma = 0.5: information for sigma', i_ss, 0, near='the entries are', window=30)
# normal variance v = sigma^2: 1/(2 v^2)
v = sg ** 2
assert abs(integrate(lambda t: npdf(t) * (-1 / (2 * v) + (t - mu) ** 2 / (2 * v ** 2)) ** 2, a_, b_) - 1 / (2 * v ** 2)) < 1e-7
# exponential with mean theta = 2: 1/theta^2
th = 2.0
assert abs(integrate(lambda t: np.exp(-t / th) / th * (-1 / th + t / th ** 2) ** 2, 0, 200) - 1 / th ** 2) < 1e-9
# Cauchy location: 1/2, by the substitution x = tan(t) (the integrand becomes (4/pi) sin^2 cos^2)
cauchy = integrate(lambda t: 4 / math.pi * np.sin(t) ** 2 * np.cos(t) ** 2, -math.pi / 2, math.pi / 2)
assert abs(cauchy - 0.5) < 1e-12
assert abs(integrate(lambda t: np.sin(t) ** 2 * np.cos(t) ** 2, -math.pi / 2, math.pi / 2) - math.pi / 8) < 1e-12
# and directly, on a wide interval
direct = integrate(lambda t: (2 * t / (1 + t * t)) ** 2 / (math.pi * (1 + t * t)), -2000, 2000, 4_000_001)
assert abs(direct - 0.5) < 1e-6

# ---- 3. reparametrization -------------------------------------------------------------------------
print('3. Reparametrization')
pf = float(p)
S('information on the log-odds scale', p * q, 4)

# numerical check: Bernoulli in eta = ln(p/(1-p)): score x - p, information p(1-p); psi = asin(sqrt(p)): 4
eta = math.log(pf / (1 - pf))
assert abs((pf * (1 - pf) ** 2 + (1 - pf) * pf ** 2) - pf * (1 - pf)) < 1e-15
dp_dpsi = 2 * math.sqrt(pf * (1 - pf))
assert abs(float(info1) * dp_dpsi ** 2 - 4) < 1e-12


# ---- 4. the bound for the running data ------------------------------------------------------------
print('4. The bound on the running data')
lam_hat = Fr(IOWA_CANCER, IOWA_WEEKS)
S('Iowa mean', lam_hat, 2)
page.text('Iowa deaths', f'{IOWA_CANCER:,}')
S('Iowa information per week at the estimate', 1 / lam_hat, 5)
S('Iowa bound at the estimate', lam_hat / IOWA_WEEKS, 4)
S('Iowa root of the bound', math.sqrt(lam_hat / IOWA_WEEKS), 3)

# ---- 5. estimators that do not attain the bound ----------------------------------------------------
print('5. Not attained')
for m in (10, 25):
    S(f'normal variance, n = {m}: ratio of Var(S^2) to the bound', Fr(m, m - 1), 3)
kn = sum(KICKS)
ks_total = sum(i * c for i, c in enumerate(KICKS))
assert (kn, ks_total) == (200, 122)
lam_k = Fr(ks_total, kn)
S('horse kicks: mean', lam_k, 2, near='122/200', window=30)
S('horse kicks: observed share of zero years', Fr(KICKS[0], kn), 4)
S('horse kicks: exp(-mean)', math.exp(-float(lam_k)), 4)
umvu = (1 - Fr(1, kn)) ** ks_total
S('horse kicks: (1 - 1/n)^S', umvu, 4)
lk = float(lam_k)
b_k = lk * math.exp(-2 * lk) / kn
v_umvu = math.exp(-2 * lk) * (math.exp(lk / kn) - 1)
v_frac = math.exp(-lk) * (1 - math.exp(-lk)) / kn
S('horse kicks: bound', b_k * 1e4, 3)
S('horse kicks: root of the bound', math.sqrt(b_k), 4)
S('horse kicks: variance of (1 - 1/n)^S over the bound', v_umvu / b_k, 4)
S('horse kicks: variance of the share over the bound', v_frac / b_k, 3)
S('horse kicks: standard error of the share', math.sqrt(v_frac), 4)
assert abs(v_frac / b_k - (math.exp(lk) - 1) / lk) < 1e-12
# check E[(1 - 1/n)^S] = exp(-lambda) and the variance by summing over S ~ Poisson(n lambda)
s = np.arange(0, 1200)
ps = np.exp(-kn * lk + s * math.log(kn * lk) - np.vectorize(math.lgamma)(s + 1.0))
a = 1 - 1 / kn
m1 = float(np.dot(ps, a ** s))
m2 = float(np.dot(ps, a ** (2 * s)))
assert abs(m1 - math.exp(-lk)) < 1e-12 and abs((m2 - m1 * m1) - v_umvu) < 1e-12
# one corps over 20 years: the ratio is larger
S('n = 20: variance of (1 - 1/n)^S over the bound', (math.exp(lk / 20) - 1) / (lk / 20), 4)

# ---- 6. the uniform distribution -------------------------------------------------------------------
print('6. Uniform on (0, theta)')
for m in (1, 5, 40):
    var_unb = Fr(1, m * (m + 2))            # in units of theta^2
    formal = Fr(1, m)
    assert formal / var_unb == m + 2          # 3, 7 and 42: "a seventh", "a forty-second" in the article
# moments of the maximum of n uniforms on (0, 1): E = n/(n+1), E[M^2] = n/(n+2)
m = 5
e1, e2 = Fr(m, m + 1), Fr(m, m + 2)
assert Fr(m + 1, m) * e1 == 1
assert Fr(m + 1, m) ** 2 * (e2 - e1 ** 2) == Fr(1, m * (m + 2))
assert abs(integrate(lambda t: m * t ** (m - 1) * t, 0, 1) - float(e1)) < 1e-10
assert abs(integrate(lambda t: m * t ** (m - 1) * t * t, 0, 1) - float(e2)) < 1e-10
rng = np.random.default_rng(5_149_999)
sim = (m + 1) / m * rng.random((400_000, m)).max(axis=1)
assert abs(sim.mean() - 1) < 2e-3 and abs(sim.var() - 1 / 35) < 5e-4
S('n = 5: simulated variance of the unbiased estimator', float(sim.var()), 3)
S('n = 5: exact variance', Fr(1, 35), 4)

# ---- 7. the normal information matrix: done in section 2 -------------------------------------------
# ---- 8. Kullback-Leibler divergence -----------------------------------------------------------------
print('8. Divergence against the quadratic')


def kl(p0, p1):
    return p0 * math.log(p0 / p1) + (1 - p0) * math.log((1 - p0) / (1 - p1))


for p1 in (0.25, 0.30, 0.40):
    exact = kl(pf, p1)
    quad = 0.5 * float(info1) * (p1 - pf) ** 2
    S(f'D(p0 || {p1})', exact, 5)
    S(f'quadratic at {p1}', quad, 5)

# ---- 9. experiment: the Cauchy median ---------------------------------------------------------------
print('9. Experiment: the median of 41 Cauchy observations')
N_C, REPS = 41, 20_000
vals = []
for seed in range(30):
    rng = np.random.default_rng(5_150_000 + seed)
    xs = np.tan(math.pi * (rng.random((REPS, N_C)) - 0.5))
    med = np.sort(xs, axis=1)[:, N_C // 2]
    vals.append(N_C * float(np.mean(med ** 2)))            # the location is 0, the median is unbiased by symmetry
vals.sort()
q1, q2, q3 = (float(np.percentile(vals, t)) for t in (25, 50, 75))
S('n Var(median): median over seeds', q2, 2, near='The median over the seeds is', window=40)
S('n Var(median): first quartile', q1, 2, near='The median over the seeds is', window=80)
S('n Var(median): third quartile', q3, 2, near='The median over the seeds is', window=80)
# the exact value: the median of 41 standard Cauchy observations is tan(pi (B - 1/2)), B ~ Beta(21, 21)
logc = math.lgamma(42) - 2 * math.lgamma(21)


def beta_tan2(b):
    return np.exp(logc + 20 * np.log(b) + 20 * np.log1p(-b)) * np.tan(math.pi * (b - 0.5)) ** 2


exact_med = N_C * integrate(beta_tan2, 1e-9, 1 - 1e-9, 2_000_001)
assert abs(integrate(lambda b: np.exp(logc + 20 * np.log(b) + 20 * np.log1p(-b)), 1e-9, 1 - 1e-9, 2_000_001) - 1) < 1e-9
assert q1 < exact_med < q3
S('n Var(median): exact', exact_med, 3)
assert min(vals) > 2.0


page.done()
