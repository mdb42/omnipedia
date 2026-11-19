"""Numbers for the library article variational-inference (Bayesian Inference unit, statistics collection).

System Python (NumPy, SciPy; pandas for the NHANES loaders). About 1 minute. Every number the article shows is
recomputed here and checked against the page (pagecheck.Page). Seeds: numpy default_rng(s), s = 1..30, for the
Gibbs comparison in section 2; the 25 NHANES adults are the sample of conjugate-priors and markov-chain-monte-carlo
(mcmc_vi_core.sbp_sample(), default_rng(1)).

Sections
1. Mean-field coordinate ascent (CAVI) for the normal model with unknown mean and precision, normal-gamma prior,
   on the 25 adults: the trace of the bound from a poor start, the closed-form fixed point, the exact
   Kullback-Leibler divergence from the approximation to the posterior (closed form, checked by quadrature),
   the variance ratios (a_n - 1)/a_n and a_n/(a_n + 1/2), and how the divergence shrinks with n.
2. The same posterior by Gibbs sampling (30 seeds), for comparison.
3. A mean-field approximation to a correlated normal: the Laplace approximation of the logistic regression
   posterior of markov-chain-monte-carlo; standard deviations, divergences, the probability the mean-field
   interval holds.
4. Mode seeking: an equal mixture of two unit normals centred at -3 and 3 (the shape of a label-switching
   posterior), fitted by a normal in both directions of the divergence.
5. Worked problems: the beta-binomial bound (hypertension, 10 of 40), the bivariate normal with correlation 0.9,
   CAVI on a bivariate normal.
"""
import math
import os
import sys
import time

import numpy as np
from scipy import integrate, optimize, stats
from scipy.special import digamma, gammaln, betaln

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcmc_vi_core as mc  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

T0 = time.time()
DRAFT = '--draft' in sys.argv
page = Page('variational-inference', allow_missing=DRAFT)
SEEDS = range(1, 31)

# =============================================================== 1. CAVI on the normal-gamma model
print('1. CAVI, normal model with unknown mean and precision')
x = mc.sbp_sample()
post = mc.normal_gamma_posterior(x)
ex = mc.ng_exact_summaries(post)
n, xbar, S = post['n'], post['xbar'], post['S']
kn, mun, an, bn, logev = post['kn'], post['mun'], post['an'], post['bn'], post['logev']
MU0, K0, A0, B0 = mc.MU0, mc.KAPPA0, mc.A0, mc.B0
LOG2PI = math.log(2 * math.pi)


def elbo(m, lam, al, be):
    elt = digamma(al) - math.log(be)
    et = al / be
    e_lik = 0.5 * n * elt - 0.5 * n * LOG2PI - 0.5 * et * (S + n * ((xbar - m) ** 2 + 1 / lam))
    e_pmu = 0.5 * math.log(K0) + 0.5 * elt - 0.5 * LOG2PI - 0.5 * K0 * et * ((m - MU0) ** 2 + 1 / lam)
    e_ptau = A0 * math.log(B0) - gammaln(A0) + (A0 - 1) * elt - B0 * et
    e_qmu = 0.5 * math.log(lam) - 0.5 * LOG2PI - 0.5
    e_qtau = al * math.log(be) - gammaln(al) + (al - 1) * elt - al
    return e_lik + e_pmu + e_ptau - e_qmu - e_qtau


def kl_closed(a):
    """Minimum KL(q || p) of the mean-field approximation, a function of a_n alone."""
    al = a + 0.5
    k_mu = 0.5 * (math.log(al) - digamma(al))
    k_tau = (al - a) * digamma(al) - gammaln(al) + gammaln(a) + a * math.log(al / a) + a - al
    return k_mu + k_tau, k_mu, k_tau


alpha = A0 + (n + 1) / 2
assert alpha == an + 0.5
# poor start: E_q[tau] = 1 (sigma of 1 mm Hg)
beta = alpha / 1.0
m, lam = None, None
trace = []
prev = -math.inf
for it in range(1, 9):
    m = mun
    lam = kn * alpha / beta
    e1 = elbo(m, lam, alpha, beta)
    beta = B0 + 0.5 * (S + n * ((xbar - m) ** 2 + 1 / lam) + K0 * ((m - MU0) ** 2 + 1 / lam))
    e2 = elbo(m, lam, alpha, beta)
    assert e1 >= prev - 1e-9 and e2 >= e1 - 1e-9
    prev = e2
    trace.append((it, 1000 * alpha / beta, 1 / math.sqrt(lam), e1, e2))
beta_star = bn * alpha / an
lam_star = kn * an / bn
assert abs(beta - beta_star) / beta_star < 1e-9
for it, et1000, sdm, e1, e2 in trace[:4]:
    row = f'| {it} | {fmt(sdm, 3)} | {fmt(et1000, 4)} | {fmt(e1, 2)} | {fmt(e2, 2)} |'
    page.text(f'trace row {it}', row, section='Coordinate ascent on the blood pressures')
page.show('start bound', trace[0][3], 0, section='Coordinate ascent on the blood pressures')
page.show('rate 1/(2 alpha)', 1 / (2 * alpha), 3, section='Coordinate ascent on the blood pressures')
assert alpha == 15
# the data and the exact posterior (conjugate-priors, Theorem 7)
page.show('xbar', xbar, 2)
page.show('S', S, 1)
page.show('s', math.sqrt(S / (n - 1)), 2)
page.show('mu_n', mun, 2)
page.show('b_n', bn, 1)
assert kn == 26 and an == 14.5
# (5) in its simplified form
d5 = gammaln(an) - gammaln(an + 0.5) + (an + 0.5) * math.log(an + 0.5) - an * math.log(an) - 0.5
assert abs(d5 - kl_closed(an)[0]) < 1e-12
page.show('beta*', beta_star, 1)
page.show('lambda* x 1000', lam_star * 1000, 2)
sd_q = 1 / math.sqrt(lam_star)
page.show('sd q mu', sd_q, 2)
page.show('sd exact mu', ex['sd_mu'], 2)
page.show('sd ratio mu', sd_q / ex['sd_mu'], 4)
assert abs(sd_q / ex['sd_mu'] - math.sqrt((an - 1) / an)) < 1e-12
sd_q_tau = math.sqrt(alpha) / beta_star
assert abs(sd_q_tau / ex['sd_tau'] - math.sqrt(an / (an + 0.5))) < 1e-12
page.show('sd ratio tau', sd_q_tau / ex['sd_tau'], 4)
page.show('E tau x 1000', ex['e_tau'] * 1000, 3)
z = stats.norm.ppf(0.975)
qlo, qhi = mun - z * sd_q, mun + z * sd_q
page.show('q interval lo', qlo, 2)
page.show('q interval hi', qhi, 2)
page.show('exact interval lo', ex['q025_mu'], 2)
page.show('exact interval hi', ex['q975_mu'], 2)
tpost = stats.t(df=2 * an, loc=mun, scale=math.sqrt(bn / (an * kn)))
cover = tpost.cdf(qhi) - tpost.cdf(qlo)
page.show('exact prob of q interval', cover, 3)
# q(tau) interval for sigma vs exact
q_sig = (1 / math.sqrt(stats.gamma(alpha, scale=1 / beta_star).ppf(0.975)),
         1 / math.sqrt(stats.gamma(alpha, scale=1 / beta_star).ppf(0.025)))
e_sig = (1 / math.sqrt(stats.gamma(an, scale=1 / bn).ppf(0.975)), 1 / math.sqrt(stats.gamma(an, scale=1 / bn).ppf(0.025)))
page.show('q sigma lo', q_sig[0], 2)
page.show('q sigma hi', q_sig[1], 2)
page.show('exact sigma lo', e_sig[0], 2)
page.show('exact sigma hi', e_sig[1], 2)
L_star = elbo(mun, lam_star, alpha, beta_star)
kl, k_mu, k_tau = kl_closed(an)
assert abs((logev - L_star) - kl) < 1e-9
page.show('log evidence', logev, 2)
page.show('ELBO*', L_star, 2)
page.show('KL', kl, 4)
page.show('KL mu part', k_mu, 4)
page.show('KL tau part', k_tau, 4)


# quadrature check of the divergence
def logq(mu_, tau_):
    return (stats.norm.logpdf(mu_, mun, sd_q) + stats.gamma.logpdf(tau_, alpha, scale=1 / beta_star))


def logp(mu_, tau_):
    return mc.ng_log_joint(mu_, tau_, x) - logev


tq = stats.gamma(alpha, scale=1 / beta_star)
kl_quad, _err = integrate.dblquad(lambda mu_, tau_: math.exp(logq(mu_, tau_)) * (logq(mu_, tau_) - logp(mu_, tau_)),
                                  tq.ppf(1e-12), tq.ppf(1 - 1e-12),
                                  lambda t: mun - 12 * sd_q, lambda t: mun + 12 * sd_q, epsabs=1e-11)
assert abs(kl_quad - kl) < 1e-7, (kl_quad, kl)
# how the divergence shrinks with n
for nn in (5, 25, 100, 400):
    a = A0 + nn / 2
    k = kl_closed(a)[0]
    page.show(f'KL n={nn}', k, 4, section='How good is the approximation?')
    page.show(f'sd ratio n={nn}', math.sqrt((a - 1) / a), 3, section='How good is the approximation?')

k_mu_asym = 1 / (4 * (an + 0.5))
page.show('1/(4 alpha)', k_mu_asym, 4, section='How good is the approximation?')

# =============================================================== 2. Gibbs on the same model
print('2. Gibbs comparison')
sds, means = [], []
for s in SEEDS:
    rng = np.random.default_rng(s)
    m_, t_ = mc.gibbs_normal_gamma(x, 2000, 4, rng, np.array([80.0, 100.0, 160.0, 200.0]))
    d = m_[1000:].ravel()
    sds.append(d.std(ddof=1))
med, q1, q3 = mc.median_iqr(sds)
page.show('gibbs sd median', med, 2, section='The same posterior by sampling')
page.show('gibbs sd q1', q1, 2, section='The same posterior by sampling')
page.show('gibbs sd q3', q3, 2, section='The same posterior by sampling')
page.show('gibbs sd min', min(sds), 2, section='The same posterior by sampling')
page.show('gibbs sd max', max(sds), 2, section='The same posterior by sampling')
below = sum(v <= sd_q for v in sds)
assert below == 0
page.text('no Gibbs run below the variational sd', 'None of the 30 runs came as low as the variational 3.72',
          section='The same posterior by sampling')
assert fmt(sd_q, 2) == '3.72'

# =============================================================== 3. mean-field normal on the Laplace posterior
print('3. Mean-field approximation of a correlated normal')
X, y = mc.logistic_data()
bhat, cov = mc.map_and_laplace(X, y)
Lam = np.linalg.inv(cov)
sd_marg = np.sqrt(np.diag(cov))
sd_mf = 1 / np.sqrt(np.diag(Lam))
names = ['intercept', 'age', 'obese']
for j in range(3):
    page.show(f'sd marg {names[j]}', sd_marg[j], 5 if j == 1 else 4, section='A correlated posterior')
    page.show(f'sd mf {names[j]}', sd_mf[j], 5 if j == 1 else 4, section='A correlated posterior')
    page.show(f'ratio {names[j]}', sd_mf[j] / sd_marg[j], 3, section='A correlated posterior')
    p_in = 2 * stats.norm.cdf(1.959963984540054 * sd_mf[j] / sd_marg[j]) - 1
    page.show(f'prob of mf 95% interval {names[j]}', p_in, 3, section='A correlated posterior')
kl_rev = 0.5 * (np.sum(np.log(np.diag(Lam))) - np.linalg.slogdet(Lam)[1])
kl_fwd = 0.5 * (np.sum(np.log(np.diag(cov))) - np.linalg.slogdet(cov)[1])
Rm = cov / np.outer(sd_marg, sd_marg)
assert abs(kl_fwd + 0.5 * np.linalg.slogdet(Rm)[1]) < 1e-9   # forward: -1/2 ln det R
page.show('KL reverse mean-field', kl_rev, 3, section='A correlated posterior')
page.show('KL forward mean-field', kl_fwd, 3, section='A correlated posterior')
page.show('det R', np.linalg.det(Rm), 4, section='A correlated posterior')
# 2x2 sub-case: intercept and age
r01 = Rm[0, 1]
page.show('rho01', r01, 3, section='A correlated posterior')
# with age centred at its mean the intercept and slope correlation nearly vanishes
Xc = X.copy()
Xc[:, 1] = X[:, 1] - X[:, 1].mean()
_bc, covc = mc.map_and_laplace(Xc, y)
rc = covc[0, 1] / math.sqrt(covc[0, 0] * covc[1, 1])
Rc = covc / np.outer(np.sqrt(np.diag(covc)), np.sqrt(np.diag(covc)))
ratios_c = (1 / np.sqrt(np.diag(np.linalg.inv(covc)))) / np.sqrt(np.diag(covc))
page.show('rho01 centred', rc, 3, section='A correlated posterior')
page.show('min ratio centred', ratios_c.min(), 2, section='A correlated posterior')
print('   centred ratios', ratios_c)

# =============================================================== 4. mode seeking: two modes
print('4. Mode seeking')
SEP = 3.0      # p(t) = 1/2 normal(-3, 1) + 1/2 normal(3, 1), the shape of a label-switching posterior
grid = np.linspace(-30, 30, 600001)
dg = grid[1] - grid[0]


def log_target(t):
    return np.logaddexp(stats.norm.logpdf(t, -SEP, 1.0), stats.norm.logpdf(t, SEP, 1.0)) - math.log(2)


logpt = log_target(grid)
pt = np.exp(logpt)
assert abs(pt.sum() * dg - 1) < 1e-9
page.show('density at 3', float(np.exp(log_target(SEP))), 3, section='Which way the divergence points')
page.show('density at 0', float(np.exp(log_target(0.0))), 4, section='Which way the divergence points')
s_f = math.sqrt(1 + SEP ** 2)   # forward fit: the mean 0 and variance 1 + 9 of the mixture
page.show('forward sd', s_f, 2, section='Which way the divergence points')


def kl_rev_normal(params):
    m_, ls = params
    s_ = math.exp(ls)
    q = stats.norm.pdf(grid, m_, s_)
    lq = stats.norm.logpdf(grid, m_, s_)
    return float((q * (lq - logpt)).sum() * dg)


def kl_fwd_normal(m_, s_):
    return float((pt * (logpt - stats.norm.logpdf(grid, m_, s_))).sum() * dg)


fits = []
for m_start in (-4.0, -1.0, 1.0, 4.0):
    r = optimize.minimize(kl_rev_normal, [m_start, 0.0], method='Nelder-Mead',
                          options=dict(xatol=1e-9, fatol=1e-13, maxiter=4000))
    fits.append((m_start, r.x[0], math.exp(r.x[1]), r.fun))
right = [f for f in fits if f[1] > 0]
assert len(right) == 2 and all(abs(f[1] - right[0][1]) < 1e-5 for f in right)
m_r, s_r, kl_r = right[0][1], right[0][2], right[0][3]
assert all(abs(abs(f[1]) - m_r) < 1e-5 for f in fits) and all(f[1] < 0 for f in fits if f[0] < 0)
page.show('reverse m', m_r, 3, section='Which way the divergence points')
page.show('reverse s', s_r, 3, section='Which way the divergence points')
page.show('reverse KL', kl_r, 3, section='Which way the divergence points')
page.show('ln 2', math.log(2), 3, section='Which way the divergence points')
# the symmetric candidate m = 0: best s, and the curvature in m there
r0 = optimize.minimize_scalar(lambda ls: kl_rev_normal([0.0, ls]), bounds=(-3, 3), method='bounded',
                              options=dict(xatol=1e-10))
s0, kl0 = math.exp(r0.x), r0.fun
page.show('centered s', s0, 2, section='Which way the divergence points')
page.show('centered KL', kl0, 3, section='Which way the divergence points')
h = 1e-3
d2 = (kl_rev_normal([h, r0.x]) - 2 * kl0 + kl_rev_normal([-h, r0.x])) / h ** 2
assert d2 > 0   # m = 0 with this s is a third local minimum, worse than the two at the modes
print('   curvature in m at the centred fit', d2)
mask = np.abs(grid - m_r) <= 1.959963984540054 * s_r
page.show('p mass in reverse 95% interval', float(pt[mask].sum() * dg), 3, section='Which way the divergence points')
kl_f = kl_fwd_normal(0.0, s_f)
page.show('forward KL', kl_f, 3, section='Which way the divergence points')
page.show('forward density at 0 ratio', stats.norm.pdf(0, 0, s_f) / float(np.exp(log_target(0.0))), 1,
          section='Which way the divergence points')
page.show('KL(q_fwd || p)', kl_rev_normal([0.0, math.log(s_f)]), 3, section='Which way the divergence points')
page.show('KL(p || q_rev)', kl_fwd_normal(m_r, s_r), 2, section='Which way the divergence points')

# =============================================================== 5. worked problems
print('5. Worked problems')
# (1) beta-binomial: 10 of 40, uniform prior
k_, n_ = 10, 40
logev_bb = math.log(math.comb(n_, k_)) + betaln(k_ + 1, n_ - k_ + 1) - betaln(1, 1)
page.show('bb log evidence', logev_bb, 4, section='Worked problems')
page.show('bb evidence 1/41', 1 / 41, 4, section='Worked problems')
assert abs(math.exp(logev_bb) - 1 / 41) < 1e-12


def elbo_beta(a, b):
    ela = digamma(a) - digamma(a + b)
    elb = digamma(b) - digamma(a + b)
    return (math.log(math.comb(n_, k_)) + k_ * ela + (n_ - k_) * elb
            - ((a - 1) * ela + (b - 1) * elb - betaln(a, b)))


assert abs(elbo_beta(11, 31) - logev_bb) < 1e-12
gap = logev_bb - elbo_beta(10, 30)
page.show('bb gap Beta(10,30)', gap, 4, section='Worked problems')
gap2 = logev_bb - elbo_beta(22, 62)
page.show('bb gap Beta(22,62)', gap2, 4, section='Worked problems')
# (2) bivariate normal with rho = 0.9
rho = 0.9
page.show('1 - rho^2', 1 - rho ** 2, 2, section='Worked problems')
page.show('sd ratio sqrt(1-rho^2)', math.sqrt(1 - rho ** 2), 3, section='Worked problems')
page.show('KL -1/2 ln(1-rho^2)', -0.5 * math.log(1 - rho ** 2), 3, section='Worked problems')
# (3) CAVI on a bivariate normal: error multiplied by rho^2 per sweep
m1, m2 = 1.0, 1.0   # start one unit off in both means (true means 0, unit variances)
errs = []
for sweep in range(3):
    m1 = rho * m2
    m2 = rho * m1
    errs.append((m1, m2))
assert abs(errs[0][1] - 0.81) < 1e-12 and abs(errs[1][1] - 0.81 ** 2) < 1e-12
page.show('after sweep 1 m2', errs[0][1], 2, section='Worked problems')
page.show('after sweep 2 m2', errs[1][1], 4, section='Worked problems')
page.show('after sweep 1 m1', errs[0][0], 1, section='Worked problems')

page.done()
print(f'done in {time.time() - T0:.0f} s')
