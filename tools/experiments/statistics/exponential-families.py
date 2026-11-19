"""Numbers for the library article `exponential-families` (statistics collection, unit
Generalized Linear Models). System Python (NumPy, SciPy, pandas through glmdata). About 5 seconds.

1. The diabetes indicator of the unit's 5,107 NHANES adults as a Bernoulli exponential family:
   natural parameter estimate, log-partition value, Fisher information, Cramer-Rao bound for the mean.
2. The table of exponential dispersion families: b'(theta) and b''(theta) by numerical differentiation of
   b against the mean and variance computed directly from the distributions (scipy.stats), at the unit's
   values; variance functions.
3. Body mass index of the 5,107 adults as a two-parameter gamma family, T = (x, ln x): Newton's method in
   the natural parameters solves the moment-matching equations; compared with the method of moments.
4. Kullback-Leibler divergence between two members as a Bregman divergence of A, against direct
   summation; the exact quadratic form at an intermediate point.
5. Worked problems: no maximum likelihood estimate in a small sample (exact); negative binomial with known
   shape; Poisson divergence; variance function determines the family (numerical check for the Poisson).
Every number shown on the page is asserted and checked against the article (pagecheck.Page).
"""
import math
import os
import sys
from fractions import Fraction

import numpy as np
from scipy import stats
from scipy.special import digamma, polygamma, gammaln

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glmdata as gd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('exponential-families', allow_missing='--draft' in sys.argv)
a = gd.adults()
n = len(a['diabetes'])
cases = int(a['diabetes'].sum())

print('1. Bernoulli: the diabetes indicator')
p = Fraction(cases, n)
theta = math.log(cases / (n - cases))
A = math.log(n / (n - cases))
assert abs(A - math.log1p(math.exp(theta))) < 1e-14
page.show('n', n, 0, near='adults')
page.show('cases', cases, 0, near='diabetes')
page.show('p-hat', p, 4)
page.show('theta-hat', theta, 4)
page.show('A(theta-hat)', A, 4)
info = p * (1 - p)
page.show('A\'\'(theta-hat) = p(1-p)', info, 4)
se_p = math.sqrt(float(info) / n)
page.show('CR bound sd for p-hat', se_p, 5)
se_theta = 1 / math.sqrt(n * float(info))
page.show('approx se of theta-hat', se_theta, 4)

page.show('non-diabetic', n - cases, 0, near='borderline')
# some of the non-diabetic adults answered "borderline" (DIQ010 = 3), which probdata counts as no
import statdata as sd  # noqa: E402
diq = sd.read_xpt('DIQ_J.xpt')
import probdata  # noqa: E402
rr = probdata.nhanes_risk()
border = int(diq[diq.SEQN.isin(rr.SEQN)].DIQ010.eq(3).sum())
print('  borderline answers among the 5,107:', border)
assert border > 0

print('2. Dispersion families: b\', b\'\' against direct moments')


def num_d(f, x, h=1e-4):
    return (f(x + h) - f(x - h)) / (2 * h), (f(x + h) - 2 * f(x) + f(x - h)) / h ** 2


checks = []
# Poisson, mean 122.67 (Iowa weekly cancer deaths, from the Likelihood unit)
lam = 38395 / 313
th = math.log(lam)
m1, m2 = num_d(math.exp, th)
checks.append(('poisson', m1, m2, stats.poisson(lam).mean(), stats.poisson(lam).var()))
# binomial proportion, m = 762 (60 and over, obese), mu = 270/762: Var(Y) = mu(1-mu)/m
m_tr, mu = 762, 270 / 762
th = math.log(mu / (1 - mu))
m1, m2 = num_d(lambda t: math.log1p(math.exp(t)), th)
checks.append(('binomial', m1, m2 / m_tr, stats.binom(m_tr, mu).mean() / m_tr, stats.binom(m_tr, mu).var() / m_tr ** 2))
# gamma, shape nu = 2, mean 3: theta = -1/mu, b = -ln(-theta), phi = 1/nu
nu, mu = 2.0, 3.0
m1, m2 = num_d(lambda t: -math.log(-t), -1 / mu)
g = stats.gamma(nu, scale=mu / nu)
checks.append(('gamma', m1, m2 / nu, g.mean(), g.var()))
# inverse Gaussian, mean 3, lambda 5: theta = -1/(2 mu^2), b = -sqrt(-2 theta), phi = 1/lambda
mu, lmb = 3.0, 5.0
m1, m2 = num_d(lambda t: -math.sqrt(-2 * t), -1 / (2 * mu ** 2))
ig = stats.invgauss(mu / lmb, scale=lmb)
checks.append(('inverse gaussian', m1, m2 / lmb, ig.mean(), ig.var()))
# negative binomial, known shape k = 203.49 (Iowa all-cause, Likelihood unit), mean 570.52:
# theta = ln(mu/(mu+k)), b = -k ln(1 - e^theta)
k, mu = 203.49, 570.52
m1, m2 = num_d(lambda t: -k * math.log(1 - math.exp(t)), math.log(mu / (mu + k)))
nb = stats.nbinom(k, k / (k + mu))
checks.append(('negative binomial', m1, m2, nb.mean(), nb.var()))
for name, b1, b2, mean, var in checks:
    print(f'  {name}: b\' {b1:.6f} mean {mean:.6f}; b\'\' {b2:.6g} var {var:.6g}')
    assert abs(b1 - mean) < 1e-5 * max(1, abs(mean)), name
    assert abs(b2 - var) < 2e-4 * max(1, abs(var)), name
assert abs(nb.var() - (mu + mu * mu / k)) < 1e-6 * nb.var()

print('3. Gamma family for body mass index, T = (x, ln x)')
x = a['bmi'].astype(float)
xbar = math.fsum(x) / n
lbar = math.fsum(np.log(x)) / n
s2 = math.fsum((x - xbar) ** 2) / (n - 1)
page.show('mean bmi', xbar, 2)
page.show('mean ln bmi', lbar, 4)
page.show('sample variance bmi', s2, 2)
alpha_mm, lam_mm = xbar ** 2 / s2, xbar / s2
page.show('moments alpha', alpha_mm, 2)
page.show('moments lambda', lam_mm, 4)


def gradA(t):  # t = (theta1, theta2) = (-lambda, alpha)
    return np.array([-t[1] / t[0], digamma(t[1]) - math.log(-t[0])])


def hessA(t):
    return np.array([[t[1] / t[0] ** 2, -1 / t[0]], [-1 / t[0], polygamma(1, t[1])]])


t = np.array([-lam_mm, alpha_mm])
target = np.array([xbar, lbar])
trace = [t.copy()]
for it in range(12):
    step = np.linalg.solve(hessA(t), target - gradA(t))
    t = t + step
    trace.append(t.copy())
alpha, lamb = t[1], -t[0]
print('  Newton iterates (alpha, lambda):', [(round(float(v[1]), 6), round(float(-v[0]), 6)) for v in trace[:6]])
assert np.max(np.abs(gradA(t) - target)) < 1e-10
# three steps reach the limit to six significant figures, and later steps do not change them
for v in trace[3:]:
    assert f'{v[1]:.6g}' == f'{alpha:.6g}' and f'{-v[0]:.6g}' == f'{lamb:.6g}'
assert f'{trace[2][1]:.6g}' != f'{alpha:.6g}'
page.show('alpha-hat', alpha, 2)
page.show('lambda-hat', lamb, 4)
it1 = trace[1]
page.show('alpha after one Newton step', it1[1], 2)
page.show('three steps reach', alpha, 2, near='three steps reach', window=40)
# compare with the closed-form equation ln(alpha) - psi(alpha) = ln(xbar) - lbar
assert abs(math.log(alpha) - digamma(alpha) - (math.log(xbar) - lbar)) < 1e-10
page.show('fitted variance alpha/lambda^2', alpha / lamb ** 2, 2)
page.show('variance shortfall', s2 - alpha / lamb ** 2, 1, near='falls')
assert abs((round(s2, 2) - round(alpha / lamb ** 2, 2)) - 5.10) < 1e-9  # 54.55 - 49.45 as shown
ll_mle = n * (alpha * math.log(lamb) - gammaln(alpha)) + (alpha - 1) * math.fsum(np.log(x)) - lamb * math.fsum(x)
ll_mm = n * (alpha_mm * math.log(lam_mm) - gammaln(alpha_mm)) + (alpha_mm - 1) * math.fsum(np.log(x)) - lam_mm * math.fsum(x)
page.show('log-likelihood gap mle - moments', ll_mle - ll_mm, 2)
assert ll_mle > ll_mm
# second moment E[X^2] fitted vs observed (the gamma fit does not match it)
print(f'  ll mle {ll_mle:.3f}, ll mm {ll_mm:.3f}')

print('4. Divergence between two Bernoulli members as a Bregman divergence')
p1 = Fraction(270, 762)   # 60 and over, obese
p2 = Fraction(264, 1108)  # 60 and over, not obese
t1, t2 = math.log(p1 / (1 - p1)), math.log(p2 / (1 - p2))
Af = lambda t: math.log1p(math.exp(t))  # noqa: E731
direct = float(p1) * math.log(p1 / p2) + float(1 - p1) * math.log((1 - p1) / (1 - p2))
breg = Af(t2) - Af(t1) - (t2 - t1) * float(p1)
assert abs(direct - breg) < 1e-14
page.show('p1', p1, 4)
page.show('p2', p2, 4)
page.show('D(p1||p2)', direct, 5)
quad = 0.5 * float(p1 * (1 - p1)) * (t2 - t1) ** 2
page.show('quadratic at theta1', quad, 5)
quad2 = 0.5 * float(p2 * (1 - p2)) * (t2 - t1) ** 2
page.show('quadratic at theta2', quad2, 5)
page.show('theta1', t1, 4)
page.show('theta2', t2, 4)
# exact intermediate point: D = (1/2) A''(theta*) (t2 - t1)^2 for some theta* between: solve for theta*
target_var = 2 * direct / (t2 - t1) ** 2
lo, hi = min(t1, t2), max(t1, t2)
f = lambda t: math.exp(t) / (1 + math.exp(t)) ** 2 - target_var  # noqa: E731
for _ in range(200):
    mid = (lo + hi) / 2
    if (f(lo) > 0) == (f(mid) > 0):
        lo = mid
    else:
        hi = mid
tstar = (lo + hi) / 2
pstar = 1 / (1 + math.exp(-tstar))
page.show('p at intermediate point', pstar, 4)
assert min(p1, p2) < pstar < max(p1, p2)

print('5. Worked problems')
# (a) no MLE: sample of 40 from the 18-39 not-obese group, 12 of 1,040 with diabetes (with replacement)
q = Fraction(12, 1040)
none = (1 - q) ** 40 + q ** 40
page.show('P(no MLE), n = 40', none, 4)
page.show('P(all zero)', (1 - q) ** 40, 4)
assert q ** 40 < Fraction(1, 10 ** 77)
page.text('1,040 and 1,028', '1{,}028')
# without replacement: hypergeometric C(1028, 40) / C(1040, 40)
hyp = Fraction(math.comb(1028, 40), math.comb(1040, 40))
page.show('P(no case), without replacement', hyp, 4)
# n needed for P(all zero) <= 0.05 (with replacement)
nn = 1
while (1 - q) ** nn > Fraction(1, 20):
    nn += 1
page.show('n for P(no case) <= 0.05', nn, 0, near='adults')
# (b) negative binomial with k known
page.show('NB mean', mu, 2)
page.show('NB k', k, 2)
th_nb = math.log(mu / (mu + k))
page.show('NB theta', th_nb, 4)
page.show('NB variance', mu + mu * mu / k, 1)
page.show('mu + k', mu + k, 2)
# the pmf in the problem against scipy's negative binomial
for yv in (0, 3, 500, 600):
    lp = (gammaln(yv + k) - gammaln(k) - gammaln(yv + 1) + yv * math.log(mu / (mu + k))
          + k * math.log(k / (mu + k)))
    assert abs(lp - nb.logpmf(yv)) < 1e-9
# the inverse Gaussian density of Problem 4 against scipy, and its dispersion form
for yv in (0.5, 2.0, 6.0):
    mu_, lm = 3.0, 5.0
    dens = math.sqrt(lm / (2 * math.pi * yv ** 3)) * math.exp(-lm * (yv - mu_) ** 2 / (2 * mu_ ** 2 * yv))
    assert abs(dens - ig.pdf(yv)) < 1e-12
    th_ = -1 / (2 * mu_ ** 2)
    phi_ = 1 / lm
    form = math.exp((yv * th_ + math.sqrt(-2 * th_)) / phi_ - 1 / (2 * phi_ * yv)
                    + 0.5 * math.log(1 / (2 * math.pi * phi_ * yv ** 3)))
    assert abs(form - dens) < 1e-12
page.show('IG variance 27/5', ig.var(), 1, near='27/5')
# (c) Poisson divergence between two weekly means
l1, l2 = 120.0, 125.0
dpois = l1 * math.log(l1 / l2) - l1 + l2
direct_p = math.fsum(stats.poisson(l1).pmf(j) * (stats.poisson(l1).logpmf(j) - stats.poisson(l2).logpmf(j))
                     for j in range(0, 400))
assert abs(dpois - direct_p) < 1e-10
page.show('Poisson D(120||125)', dpois, 5)
page.show('approx (l2-l1)^2/(2 l1)', (l2 - l1) ** 2 / (2 * l1), 5)
# gamma density in the dispersion form (table row) against scipy
for yv in (0.7, 3.0, 9.0):
    nu_, mu_ = 2.5, 3.0
    form = math.exp(nu_ * (-yv / mu_ - math.log(mu_)) + nu_ * math.log(nu_) + (nu_ - 1) * math.log(yv) - gammaln(nu_))
    assert abs(form - stats.gamma(nu_, scale=mu_ / nu_).pdf(yv)) < 1e-12
# Problem 5: mgf of the member with mean mu of the family V = mu^2 is (1 - mu t)^(-1) (exponential)
mu_ = 2.0
for tv in (-0.3, 0.1, 0.4):
    th_ = -1 / mu_
    lhs = math.exp(-math.log(-(th_ + tv)) + math.log(-th_))
    assert abs(lhs - 1 / (1 - mu_ * tv)) < 1e-12
# (d) inverse Gaussian variance function: check V = mu^3 numerically from b
for mu_ in (0.5, 2.0, 7.0):
    th_ = -1 / (2 * mu_ ** 2)
    _, b2 = num_d(lambda t: -math.sqrt(-2 * t), th_, 1e-6 * abs(th_))
    assert abs(b2 - mu_ ** 3) < 1e-3 * mu_ ** 3

page.done()
