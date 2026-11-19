"""Numbers for the library article conjugate-priors (Priors, Posteriors and Conjugate Families).

Needs the system Python (pandas for the NHANES and NCHS loaders, SciPy). No new downloads: the
data come from the loaders of tools/experiments/applied-statistics and ledata.py.

1. The hypertension sample (ledata.hypertension_sample: 10 of 40 young adults, population 389 of
   1,696): posteriors under Beta(1, 1), Beta(1/2, 1/2) and Beta(3, 17); weights, means, SDs, central
   95% intervals; P(p < 0.20), P(p > 0.2294); the beta-binomial predictive for 10 new adults.
2. Iowa's weekly cancer deaths (NCHS 3yf8-kanr via distdata.weekly_deaths): Gamma(50, 0.4) prior,
   the 53 weeks of 2014, posterior and negative binomial predictive; the 2015 weeks against it.
3. NHANES systolic pressure (statdata.nhanes_sbp, 5,247 adults): known sigma^2 = population
   variance (divisor N), a sample of 25 (numpy default_rng(1)), normal prior mean 120, SD 10.
4. Student's sleep differences: flat prior (t interval) and a normal-inverse-gamma prior
   (mu0 0, kappa0 1, nu0 1, sigma0^2 1), with a numerical check of the marginal t by quadrature.
5. The China class of naive-bayes: Dirichlet moments and Polya predictive, exactly.
6. A grid posterior with a normal prior on the log odds.
Worked problems 1 to 5. Every shown number is asserted against the page (pagecheck.Page).

Run: python tools/experiments/statistics/conjugate-priors.py
"""
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import integrate, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import distdata as dd  # noqa: E402
import ledata as le  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('conjugate-priors')
show, text = page.show, page.text

# ---- 1. hypertension -------------------------------------------------------------------------
print('== 1. hypertension')
seq, N, K = le.hypertension_sample()
x, n = sum(seq), len(seq)
assert (x, n, N, K) == (10, 40, 1696, 389)
P = F(K, N)
show('true p', P, 4, near='389 of the 1,696')


def beta_summary(a, b):
    A, B = a + x, b + n - x
    mean = F(A) / F(A + B) if isinstance(A, int) else A / (A + B)
    sdv = math.sqrt(float(A) * float(B) / ((float(A) + float(B)) ** 2 * (float(A) + float(B) + 1)))
    lo, hi = stats.beta.ppf([0.025, 0.975], float(A), float(B))
    return A, B, mean, sdv, lo, hi


A, B, m1, s1, lo1, hi1 = beta_summary(1, 1)
assert (A, B) == (11, 31)
show('uniform post mean', m1, 4, near='11/42')
show('uniform post sd', s1, 4, near='standard deviation is')
show('P(p<0.20)', stats.beta.cdf(0.20, 11, 31), 4, near='below 0.20 is')
show('lo', lo1, 4, near='central 95% of the posterior lies')
show('hi', hi1, 4, near='central 95% of the posterior lies')
show('P(p>true)', stats.beta.sf(float(P), 11, 31), 4, near='exceeds 0.2294')
assert round(100 * stats.beta.cdf(float(P), 11, 31)) == 33
text('percentile', '33rd percentile')
# marginal likelihood under the uniform prior is 1/(n + 1) for every count
for xx in (0, 10, 40):
    v = math.comb(n, xx) * math.exp(special.betaln(xx + 1, n - xx + 1))
    assert abs(v - 1 / 41) < 1e-12
text('41 counts', 'all 41 counts equally likely')

rows = {'uniform': (1, 1), 'jeffreys': (F(1, 2), F(1, 2)), 'informative': (3, 17)}
for name, (a, b) in rows.items():
    A_, B_ = a + x, b + n - x
    w = F(a + b) / F(a + b + n)
    mean = F(A_) / F(A_ + B_)
    sdv = math.sqrt(float(A_ * B_) / (float(A_ + B_) ** 2 * (float(A_ + B_) + 1)))
    lo, hi = stats.beta.ppf([0.025, 0.975], float(A_), float(B_))
    sec = 'The beta–binomial model'
    show(name + ' w', w, 4, section=sec)
    show(name + ' mean', mean, 4, section=sec)
    show(name + ' sd', sdv, 4, section=sec)
    show(name + ' lo', lo, 4, section=sec)
    show(name + ' hi', hi, 4, section=sec)
    # posterior mean = weighted average (Theorem 2 / eq. 2)
    assert mean == w * F(a) / F(a + b) + (1 - w) * F(x, n)
assert F(13, 60) == F(1, 3) * F(3, 20) + F(2, 3) * F(1, 4)
show('informative shift', F(11, 42) - F(13, 60), 3, near='moves the posterior mean down by')
show('bias of posterior mean', F(1, 3) * (F(3, 20) - P), 3, near='so its bias at')
assert (1 - F(1, 3)) ** 2 == F(4, 9)
text('variance ratio', '4/9', near='is $4/9$')
# the posterior variance formula E(1-E)/(a+b+n+1) against the beta variance
for a, b in ((1, 1), (3, 17)):
    A_, B_ = a + x, b + n - x
    E = F(A_, A_ + B_)
    assert E * (1 - E) / (A_ + B_ + 1) == F(A_ * B_, (A_ + B_) ** 2 * (A_ + B_ + 1))

# batches (Problem 1 uses them)
first, second = sum(seq[:20]), sum(seq[20:])
assert (first, second) == (7, 3)

# beta-binomial predictive for m = 10 new adults
m = 10
pm = [math.comb(m, y) * math.exp(special.betaln(11 + y, 31 + m - y) - special.betaln(11, 31)) for y in range(m + 1)]
assert abs(math.fsum(pm) - 1) < 1e-12
sec = 'The posterior predictive distribution'
for y in range(7):
    show(f'pred P({y})', pm[y], 4, section=sec)
show('pred P(>=5)', math.fsum(pm[5:]), 4, section=sec)
show('pred mean', F(10 * 11, 42), 3, section=sec)
vbb = F(m * 11 * 31 * (42 + m), 42 ** 2 * 43)
show('pred var', vbb, 3, section=sec)
show('binom var', m * F(11, 42) * F(31, 42), 3, section=sec)
show('plug-in', stats.binom.sf(4, 10, 0.25), 4, section=sec)
# Theorem 4's variance against the pmf
mu_ = math.fsum(y * q for y, q in enumerate(pm))
var_ = math.fsum((y - mu_) ** 2 * q for y, q in enumerate(pm))
assert abs(var_ - float(vbb)) < 1e-10

# ---- 2. Iowa ---------------------------------------------------------------------------------
print('== 2. Iowa weekly cancer deaths')
w = dd.weekly_deaths()
io = w[w.state == 'Iowa']
y14 = io[io.year == 2014].cancer.to_numpy().astype(int)
y15 = io[io.year == 2015].cancer.to_numpy().astype(int)
assert len(y14) == 53 and len(y15) == 52
a0, b0 = 50, F(2, 5)
sec = 'The gamma–Poisson model'
show('prior mean', a0 / b0, 0, section=sec, near='its mean is')
show('prior sd', math.sqrt(a0) / float(b0), 2, section=sec)
text('2014 total', f'{int(y14.sum()):,}', section=sec)
show('mle', F(int(y14.sum()), 53), 2, section=sec, near='maximum likelihood estimate of')
a1, b1 = a0 + int(y14.sum()), b0 + 53
text('post shape', f'{a1:,}', section=sec, near='53.4')
show('post rate', b1, 1, section=sec, near='Gamma}(6{,}585')
show('post mean', F(a1) / b1, 2, section=sec, near='53.4 = ')
show('post sd', math.sqrt(a1) / float(b1), 3, section=sec)
show('weight', b0 / b1, 4, section=sec, near='weight on the prior mean')
plo, phi = stats.gamma.ppf([0.025, 0.975], a1, scale=1 / float(b1))
show('post lo', plo, 2, section=sec)
show('post hi', phi, 2, section=sec)
nb = stats.nbinom(a1, float(b1 / (b1 + 1)))
assert abs(nb.mean() - float(F(a1) / b1)) < 1e-9
assert abs(nb.var() - float(F(a1) / b1 * (1 + 1 / b1))) < 1e-6
show('pred var', F(a1) / b1 * (1 + 1 / b1), 2, section=sec)
show('pred sd', nb.std(), 2, section=sec)
lo, hi = int(nb.ppf(0.025)), int(nb.ppf(0.975))
assert (lo, hi) == (102, 146)
show('pred lo', lo, 0, section=sec, near='is 102 to 146')
prob = nb.cdf(hi) - nb.cdf(lo - 1)
show('pred prob', prob, 4, section=sec)
show('extra variance %', 100 / b1, 1, section=sec, near='adds only')
po = stats.poisson(float(F(int(y14.sum()), 53)))
assert (po.ppf(0.025), po.ppf(0.975)) == (102, 146)
outside = int(((y15 < lo) | (y15 > hi)).sum())
show('2015 outside', outside, 0, section=sec, near='fell outside')
show('expected outside', 52 * (1 - prob), 1, section=sec, near='would be expected')
show('2015 min', int(y15.min()), 0, section=sec, near='ranged from')
show('2015 max', int(y15.max()), 0, section=sec, near='ranged from')
show('2015 var', np.var(y15, ddof=1), 1, section=sec)
show('2015 mean', y15.mean(), 2, section=sec)
show('P(4 or more outside)', stats.binom.sf(outside - 1, 52, 1 - prob), 2, section=sec, near='with probability')
ratio = np.var(y15, ddof=1) / y15.mean()
show('2015 ratio', ratio, 2, section=sec, near='a ratio of')
show('index of dispersion', 51 * ratio, 2, section=sec, near='index of dispersion')
show('P(chi2_51 >= index)', stats.chi2.sf(51 * ratio, 51), 2, section=sec, near='probability about')
# the six-year ratio quoted from overdispersion-in-count-data
allc, _ = le.iowa_weekly()
assert round(np.var(allc, ddof=1) / allc.mean(), 3) == 0.958
text('six-year ratio', '0.958', section=sec)

# ---- 3. normal, known variance ------------------------------------------------------------------
print('== 3. systolic pressure')
sbp, _ = sd.nhanes_sbp()
assert len(sbp) == 5247
sig2 = float(np.var(sbp))
sec = 'The normal model with known variance'
show('pop mean', sbp.mean(), 2, section=sec)
show('pop sd', math.sqrt(sig2), 2, section=sec, near='standard deviation (divisor')
show('sig2', sig2, 2, section=sec, near='as known')
s = np.random.default_rng(1).choice(sbp, 25, replace=False)
xb = float(s.mean())
show('xbar', xb, 2, section=sec, near='has mean')
prec = 1 / 100 + 25 / sig2
tn2 = 1 / prec
mun = (120 / 100 + 25 * xb / sig2) / prec
show('data precision', 25 / sig2, 4, section=sec)
show('total precision', prec, 4, section=sec)
show('prior n', sig2 / 100, 2, section=sec, near='counts as')
show('prior weight', 0.01 / prec, 3, section=sec, near='receives weight')
show('post mean', mun, 2, section=sec, near='posterior has mean')
show('post sd', math.sqrt(tn2), 3, section=sec)
z = float(stats.norm.ppf(0.975))
show('post lo', mun - z * math.sqrt(tn2), 2, section=sec)
show('post hi', mun + z * math.sqrt(tn2), 2, section=sec)
show('tn2', tn2, 2, section=sec, near='405.01 + ')
show('pred sd', math.sqrt(sig2 + tn2), 2, section=sec, near='standard deviation $\\sqrt')

# ---- 4. sleep: flat prior and normal-inverse-gamma ---------------------------------------------------
print('== 4. sleep')
sl = np.array(sd.sleep_differences(), dtype=float)
n = len(sl)
xb, s2 = float(sl.mean()), float(sl.var(ddof=1))
assert n == 10
sec = 'The normal model with unknown mean and variance'
assert abs(xb - 1.58) < 1e-12
show('xbar', xb, 2, section=sec, near='have $\\bar x =')
show('s2', s2, 4, section=sec, near='s^2 =')
se = math.sqrt(s2 / n)
tq = float(stats.t.ppf(0.975, n - 1))
show('se', se, 4, section=sec, near='scale 0.3890')
show('tq', tq, 4, section=sec)
show('flat lo', xb - tq * se, 3, section=sec)
show('flat hi', xb + tq * se, 3, section=sec)
k0, m0, v0, ss0 = 1, 0.0, 1, 1.0
kn, vn = k0 + n, v0 + n
mn = (k0 * m0 + n * xb) / kn
vnsn2 = v0 * ss0 + (n - 1) * s2 + k0 * n / kn * (xb - m0) ** 2
sn2 = vnsn2 / vn
scale = math.sqrt(sn2 / kn)
tq2 = float(stats.t.ppf(0.975, vn))
show('mn', mn, 4, section=sec)
show('term2', (n - 1) * s2, 3, section=sec, near='1 + 13.616')
show('term3', k0 * n / kn * (xb - m0) ** 2, 4, section=sec)
show('vnsn2', vnsn2, 3, section=sec, near='2.2695 = ')
show('sn2', sn2, 4, section=sec, near='so $\\sigma_n^2 =')
show('scale', scale, 4, section=sec, near='0.3736')
show('sigma_n^2 without disagreement', (v0 * ss0 + (n - 1) * s2) / vn, 4, section=sec, near='would lower')
show('tq2', tq2, 4, section=sec)
show('nig lo', mn - tq2 * scale, 3, section=sec)
show('nig hi', mn + tq2 * scale, 3, section=sec)
pf = stats.t.sf(-xb / se, n - 1)
pn = stats.t.sf(-mn / scale, vn)
assert round(pf, 4) == round(pn, 4)
show('P(mu>0)', pf, 4, section=sec, near='is 0.9986')
ps = math.sqrt(sn2 * (1 + 1 / kn))
show('pred scale', ps, 4, section=sec)
show('pred lo', mn - tq2 * ps, 2, section=sec)
show('pred hi', mn + tq2 * ps, 2, section=sec)


# check Theorem 7 by quadrature: the mu-marginal of the joint posterior against the t density
def joint(s2v, mu):
    return (s2v ** (-(vn / 2 + 1)) * s2v ** -0.5
            * math.exp(-(vnsn2 + kn * (mu - mn) ** 2) / (2 * s2v)))


def raw(s2v, mu):
    """prior x likelihood, unsimplified"""
    prior = s2v ** (-(v0 / 2 + 1)) * s2v ** -0.5 * math.exp(-(v0 * ss0 + k0 * (mu - m0) ** 2) / (2 * s2v))
    lik = s2v ** (-n / 2) * math.exp(-float(np.sum((sl - mu) ** 2)) / (2 * s2v))
    return prior * lik


for mu in (0.5, 1.4, 2.5):
    assert abs(raw(1.3, mu) / joint(1.3, mu) - raw(0.7, 0.2) / joint(0.7, 0.2)) < 1e-9
marg = [integrate.quad(lambda v: joint(v, mu), 0, np.inf)[0] for mu in (0.0, 1.0, 1.4364, 2.0, 3.0)]
tden = [stats.t.pdf((mu - mn) / scale, vn) for mu in (0.0, 1.0, 1.4364, 2.0, 3.0)]
r = [a / b for a, b in zip(marg, tden)]
assert max(r) / min(r) - 1 < 1e-7, r

# ---- 5. Dirichlet: the China class ------------------------------------------------------------------
print('== 5. Dirichlet')
a = [c + 1 for c in le.CHINA.values()]
assert a == [6, 2, 2, 2, 1, 1]
Aa = sum(a)
sec = 'The Dirichlet–multinomial model'
show('mean chinese', F(6, 14), 4, section=sec)
show('sd chinese', math.sqrt(F(a[0] * (Aa - a[0]), Aa * Aa * (Aa + 1))), 4, section=sec)
text('cov', '2{,}940', section=sec)
assert F(-a[0] * a[4], Aa * Aa * (Aa + 1)) == F(-6, 2940) == F(-1, 490)
assert F(a[0] * (a[0] + 1), Aa * (Aa + 1)) == F(1, 5)
show('two chinese plug-in', F(6, 14) ** 2, 4, section=sec)
show('two tokyo', F(2, 210), 4, section=sec)
show('two tokyo plug-in', F(1, 14) ** 2, 4, section=sec)


# Theorem 8 by simulation of the urn, exactly by enumeration of the two-step urn
def urn_prob(seq_, a_):
    a_ = list(a_)
    p = F(1)
    for k in seq_:
        p *= F(a_[k], sum(a_))
        a_[k] += 1
    return p


assert urn_prob([0, 0], a) == F(1, 5) and urn_prob([4, 4], a) == F(2, 210) and urn_prob([0, 4], a) == F(1, 35)
# Dirichlet moments by Monte Carlo (seed 0), loose check of the formulas
d = np.random.default_rng(0).dirichlet(a, 400_000)
assert abs(d[:, 0].var() - 4 / 245) < 4e-4 and abs(np.cov(d[:, 0], d[:, 4])[0, 1] + 1 / 490) < 3e-4

# the categorical row of the table: A = -ln p_K, Jacobian diag(p) - p p^T with determinant prod_k p_k
pfull = np.array([0.1, 0.25, 0.4, 0.25])
pp_ = pfull[:-1]
th_ = np.log(pp_ / pfull[-1])
assert abs(math.log1p(np.exp(th_).sum()) + math.log(pfull[-1])) < 1e-12
Jm = np.diag(pp_) - np.outer(pp_, pp_)
eps = 1e-6
for k in range(3):
    t2 = th_.copy()
    t2[k] += eps
    p2 = np.exp(t2) / (1 + np.exp(t2).sum())
    assert np.allclose((p2 - pp_) / eps, Jm[:, k], atol=1e-5)
assert abs(np.linalg.det(Jm) - np.prod(pfull)) < 1e-14

# ---- 6. grid posterior ----------------------------------------------------------------------------
print('== 6. grid')
sec = 'Beyond conjugacy'
loc = math.log(0.15 / 0.85)
show('logit 0.15', loc, 4, section=sec)
th = np.linspace(-12, 8, 200001)
pri = stats.norm.pdf(th, loc, 1.0)
p = 1 / (1 + np.exp(-th))
post = pri * np.exp(10 * np.log(p) + 30 * np.log1p(-p))
Z = np.trapezoid(post, th)
cdf = integrate.cumulative_trapezoid(post, th, initial=0) / Z
show('grid mean', np.trapezoid(post * p, th) / Z, 4, section=sec)
show('grid median', float(np.interp(0.5, cdf, p)), 4, section=sec)
show('grid lo', float(np.interp(0.025, cdf, p)), 4, section=sec)
show('grid hi', float(np.interp(0.975, cdf, p)), 4, section=sec)
show('prior mean p', np.trapezoid(pri * p, th), 4, section=sec)
# log odds of Beta(3, 17): variance psi'(3) + psi'(17), checked by quadrature
sd_lo = math.sqrt(special.polygamma(1, 3) + special.polygamma(1, 17))
mlo = integrate.quad(lambda q: math.log(q / (1 - q)) * stats.beta.pdf(q, 3, 17), 0, 1)[0]
vlo = integrate.quad(lambda q: (math.log(q / (1 - q)) - mlo) ** 2 * stats.beta.pdf(q, 3, 17), 0, 1)[0]
assert abs(math.sqrt(vlo) - sd_lo) < 1e-7
show('Beta(3,17) log-odds sd', sd_lo, 3, section=sec)
text('grid points', '200,001', section=sec)

# ---- worked problems -----------------------------------------------------------------------------
print('== worked problems')
sec = 'Worked problems'
show('P1 a', F(8, 22), 4, section=sec)
show('P1 b', F(4, 22), 4, section=sec)
show('P1 final', F(11, 42), 4, section=sec, near='and then $0.2619')
# Problem 2: horse kicks
hk = le.horse_kicks()
assert len(hk) == 200 and int(hk.sum()) == 122
aa, bb = 123, 201
show('P2 mean', F(aa, bb), 4, section=sec)
show('P2 sd', math.sqrt(aa) / bb, 4, section=sec)
hlo, hhi = stats.gamma.ppf([0.025, 0.975], aa, scale=1 / bb)
show('P2 lo', hlo, 4, section=sec)
show('P2 hi', hhi, 4, section=sec)
p0 = (bb / (bb + 1)) ** aa
p1 = aa * (bb / (bb + 1)) ** aa / (bb + 1)
assert abs(p0 - stats.nbinom(aa, bb / (bb + 1)).pmf(0)) < 1e-12 and abs(p1 - stats.nbinom(aa, bb / (bb + 1)).pmf(1)) < 1e-12
show('P2 p0', p0, 4, section=sec)
show('P2 p1', p1, 4, section=sec)
show('P2 obs0', F(109, 200), 3, section=sec, near='observed shares are')
show('P2 obs1', F(65, 200), 3, section=sec, near='observed shares are')
show('P2 pois0', math.exp(-0.61), 4, section=sec)
show('P2 pois1', 0.61 * math.exp(-0.61), 4, section=sec)
# Problem 3
show('P3 n', (F(1, 4) - F(1, 100)) * F(str(round(sig2, 2))), 1, section=sec, near='So $n \\ge')
assert math.ceil((0.25 - 0.01) * sig2) == 98 and math.ceil(sig2 / 4) == 102
show('P3 no prior', F(str(round(sig2, 2))) / 4, 2, section=sec)
# Problem 4
show('P4', F(1, 35), 4, section=sec)
show('P4 plug-in', F(6, 14) * F(1, 14), 4, section=sec)
assert F(6, 14) * F(1, 14) - F(1, 490) == F(1, 35)
# Problem 5
pv, v1, v0_ = F(9, 1100), F(18, 121 * 12), F(10, 121 * 12)
assert v1 == F(3, 242)
show('P5 prior var', pv, 5, section=sec)
show('P5 v1', v1, 5, section=sec)
show('P5 v0', v0_, 5, section=sec)
ev = F(9, 10) * v0_ + F(1, 10) * v1
assert ev == F(9, 1210)
show('P5 E', ev, 5, section=sec)
# law of total variance holds exactly
Ep1 = F(1, 10)
post_means = {1: F(2, 11), 0: F(1, 11)}
var_means = Ep1 * post_means[1] ** 2 + (1 - Ep1) * post_means[0] ** 2 - (Ep1 * post_means[1] + (1 - Ep1) * post_means[0]) ** 2
assert ev + var_means == pv

page.done()
