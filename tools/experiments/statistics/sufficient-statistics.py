"""Numbers for the library article sufficient-statistics (Statistics / Likelihood and Estimation).

Part 1  Bernoulli trials: the conditional probability of a sequence given its number of successes is
        1/C(n, t) for every p (the 40 young adults; all 8 sequences of three trials, exact fractions).
Part 2  Poisson counts: given the total, the counts are multinomial with equal cell probabilities,
        whatever lambda is (three counts, exact; the horse-kick table and its index of dispersion).
Part 3  Two samples with the same sufficient statistic have the same likelihood function (normal model),
        and a statistic that is sufficient but not minimal (two halves of the hypertension sample).
Part 4  Rao-Blackwell for P(X = 0) = exp(-lambda) on the horse kicks: the indicator of one corps-year, the
        share of zeros, the improved estimator ((n-1)/n)^T and the maximum likelihood estimate: exact
        means and variances from the Poisson generating function, checked by summing over the
        distribution of T; a seeded simulation (30 seeds, 9,300,000 + seed; 20,000 samples of 200).
Part 5  Rao-Blackwell for p(1 - p) on the 40 young adults: exact means and variances by enumeration.
Part 6  Completeness of the binomial family checked on small n by linear algebra (exact fractions): the
        only g with E_p[g(T)] = 0 at n + 1 distinct p is g = 0; no unbiased estimator of the odds.
Part 7  Text models: orderings with the same counts, two strings with the same bigram counts.
Worked problems: every number of the section.

Every value shown on the page is formatted here and asserted to appear on the page (ledata.Page).
Writes data/sufficient-statistics.json for tools/figures/sufficient-statistics.py.

Run (system Python; pandas and SciPy): python tools/experiments/statistics/sufficient-statistics.py
Runtime: about half a minute.
"""
import itertools
import json
import math
from collections import Counter
from fractions import Fraction as Fr

import numpy as np

import ledata as le

P = le.Page('sufficient-statistics')
show = P.show
out = {}

# ---- Part 1: Bernoulli --------------------------------------------------------------------------
print('Part 1: Bernoulli trials')
seq, NPOP, KPOP = le.hypertension_sample()
n, t = len(seq), sum(seq)
show('847,660,528')
show(le.sci(1 / math.comb(n, t)), 0, 'conditional probability of the observed sequence')
for p in (Fr(1, 10), Fr(1, 4), Fr(2, 5)):
    pseq = p ** t * (1 - p) ** (n - t)
    pt = math.comb(n, t) * pseq
    assert pseq / pt == Fr(1, math.comb(n, t))                      # the same for every p, exactly
    print(f'  p = {float(p)}: P(sequence) = {show(le.sci(float(pseq)), 0)}, P(T = 10) = {show(float(pt), 4)}')
show(Fr(t, n), 2, 'P(first adult hypertensive | T = 10)')
# all sequences of three trials
for p in (Fr(1, 4), Fr(3, 5)):
    for s in itertools.product((0, 1), repeat=3):
        tt = sum(s)
        cond = (p ** tt * (1 - p) ** (3 - tt)) / (math.comb(3, tt) * p ** tt * (1 - p) ** (3 - tt))
        assert cond == Fr(1, math.comb(3, tt))
show(Fr(1, 3), 4, '1/3')
# a statistic that is not sufficient: the first trial. P(X2 = 1 | X1 = 1) = p depends on p (trivially)

# ---- Part 2: Poisson ----------------------------------------------------------------------------
print('Part 2: Poisson counts')


def pois(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k)


for lam in (0.61, 2.0):
    joint = pois(2, lam) * pois(0, lam) * pois(1, lam)
    tot = pois(3, 3 * lam)
    assert abs(joint / tot - 1 / 9) < 1e-12
    print(f'  lambda = {lam}: P(2, 0, 1) = {show(joint, 5)}, P(T = 3) = {show(tot, 5)}, ratio {show(joint / tot, 4)}')
show(Fr(3, 27), 4, '3!/(2! 0! 1!) (1/3)^3')
hk = le.horse_kicks()
import distdata as dd  # noqa: E402
stat, df, pup, _ = dd.dispersion_test(hk)
show(stat, 2, 'index of dispersion, horse kicks'), show(df, 0, near='199.31 on', window=5)
show(pup, 2, 'upper-tail p', near='199.31 on', window=60)

# ---- Part 3: same statistic, same likelihood; not minimal -----------------------------------------
print('Part 3: same statistic, same likelihood')
a = [Fr(1), Fr(2), Fr(3)]
b = [Fr(6, 7), Fr(17, 7), Fr(19, 7)]
assert sum(a) == sum(b) == 6 and sum(v * v for v in a) == sum(v * v for v in b) == 14
for v in b:
    show(float(v), 4)
for mu, var in ((2.0, 1.0), (0.0, 4.0), (3.5, 0.5)):
    la = le.normal_loglik(mu, var, [float(v) for v in a])
    lb = le.normal_loglik(mu, var, [float(v) for v in b])
    assert abs(la - lb) < 1e-12
    print(f'  (mu, sigma^2) = ({mu}, {var}): log-likelihood of both samples {show(la, 4)}')
first, second = sum(seq[:20]), sum(seq[20:])
show(first, 0, 'hypertensive among the first 20', near='among the first 20 adults only, here', window=5)
show(second, 0, 'among the last 20', near='ones among its last 20', window=5)
P.show(f'({first}, {second})', 0, 'the pair of half-counts')
show(le.sci(1 / (math.comb(20, first) * math.comb(20, second))), 0, 'conditional probability given both halves')
show(f'{math.comb(20, first) * math.comb(20, second):,}', 0, 'sequences with those two counts')
show(f'{math.comb(20, first):,}', 0), show(f'{math.comb(20, second):,}', 0)

# ---- Part 4: Rao-Blackwell, P(X = 0) ------------------------------------------------------------
print('Part 4: Rao-Blackwell for exp(-lambda), horse kicks')
N, T = 200, 122
lam = T / N
tau = math.exp(-lam)
show(tau, 4, 'exp(-0.61)')
rb = (1 - 1 / N) ** T
show(rb, 4, 'improved estimate (199/200)^122'), show(109 / 200, 3, 'share of zeros'), show(tau, 4, 'MLE')


def moments(n_, lam_):
    """Exact (mean, variance) of the four estimators of exp(-lambda) under Poisson(lambda), sample size n_."""
    p0 = math.exp(-lam_)
    ind = (p0, p0 * (1 - p0))
    share = (p0, p0 * (1 - p0) / n_)
    rbv = (p0, math.exp(-2 * lam_) * math.expm1(lam_ / n_))
    m1 = math.exp(n_ * lam_ * math.expm1(-1 / n_))                  # E[exp(-T/n)]
    m2 = math.exp(n_ * lam_ * math.expm1(-2 / n_))                  # E[exp(-2T/n)]
    return ind, share, rbv, (m1, m2 - m1 * m1)


ind, share, rbv, mlev = moments(N, lam)
# check against a direct sum over the Poisson(n lambda) distribution of T
tt = np.arange(0, 600)
pt = np.exp(-N * lam + tt * math.log(N * lam) - np.array([math.lgamma(v + 1) for v in tt]))
assert abs(pt.sum() - 1) < 1e-12
erb = float((pt * (1 - 1 / N) ** tt).sum())
vrb = float((pt * (1 - 1 / N) ** (2 * tt)).sum()) - erb ** 2
assert abs(erb - tau) < 1e-12 and abs(vrb - rbv[1]) < 1e-12
em = float((pt * np.exp(-tt / N)).sum())
vm = float((pt * np.exp(-2 * tt / N)).sum()) - em ** 2
assert abs(em - mlev[0]) < 1e-12 and abs(vm - mlev[1]) < 1e-12
show(ind[1], 4, 'variance, indicator of one corps-year')
show(share[1], 6, 'variance, share of zeros'), show(rbv[1], 6, 'variance, improved estimator')
show(mlev[1], 6, 'variance, MLE'), show(mlev[0] - tau, 6, 'bias, MLE')
show(mlev[1] + (mlev[0] - tau) ** 2, 6, 'mean squared error, MLE')
show(share[1] / rbv[1], 3, 'variance ratio, share of zeros to improved')
show(rbv[1] / share[1], 3, 'efficiency of the share of zeros')
show(ind[1] / rbv[1], 0, 'variance ratio, indicator to improved', near='crude estimator by a factor of', window=5)
show(lam * math.exp(-2 * lam) / N, 6, 'lambda exp(-2 lambda)/n')
show(lam / math.expm1(lam), 3, 'large-n efficiency lambda/(e^lambda - 1) at 0.61')
for l_ in (0.1, 1.0, 2.0, 5.0):
    print(f'  lambda = {l_}: large-n efficiency of the share of zeros {show(l_ / math.expm1(l_), 3)}')
grid = np.linspace(0.01, 8, 400)
out['lam'] = grid.tolist()
out['eff200'] = [moments(200, v)[2][1] / moments(200, v)[1][1] for v in grid]
out['eff_limit'] = [v / math.expm1(v) for v in grid]
out['at'] = [lam, rbv[1] / share[1]]
assert max(abs(a_ - b_) for a_, b_ in zip(out['eff200'], out['eff_limit'])) < 0.01
REPS = 20_000
v_share, v_rb, v_mle, b_mle = [], [], [], []
for seed in range(30):
    r = np.random.default_rng(9_300_000 + seed)
    xs = r.poisson(lam, (REPS, N))
    tot = xs.sum(axis=1)
    e1 = (xs == 0).mean(axis=1)
    e2 = (1 - 1 / N) ** tot
    e3 = np.exp(-tot / N)
    v_share.append(float(e1.var())), v_rb.append(float(e2.var())), v_mle.append(float(e3.var()))
    b_mle.append(float(e3.mean() - tau))
for name, v in (('share of zeros', v_share), ('improved', v_rb), ('MLE', v_mle)):
    m_, q1, q3 = le.median_iqr(v)
    print(f'  simulated variance, {name}: median {show(m_, 6)} (IQR {show(q1, 6)} to {show(q3, 6)})')
assert abs(le.median_iqr(v_share)[0] / share[1] - 1) < 0.02 and abs(le.median_iqr(v_rb)[0] / rbv[1] - 1) < 0.02

# ---- Part 5: Rao-Blackwell, p(1 - p) ------------------------------------------------------------
print('Part 5: Rao-Blackwell for p(1 - p), 40 young adults')
p0 = Fr(KPOP, NPOP)
show(Fr(t * (n - t), n * (n - 1)), 4, 'improved estimate 10 * 30/(40 * 39)'), show(Fr(t, n) * (1 - Fr(t, n)), 4, 'MLE')
show(int(seq[0] * (1 - seq[1])), 0, 'crude estimate X1 (1 - X2) on the sample', near='For the sample, $W =', window=5)
pm = [math.comb(n, k) * p0 ** k * (1 - p0) ** (n - k) for k in range(n + 1)]
phi = [Fr(k * (n - k), n * (n - 1)) for k in range(n + 1)]
mean_phi = sum(a_ * b_ for a_, b_ in zip(pm, phi))
assert mean_phi == p0 * (1 - p0)                                    # exactly unbiased
var_phi = sum(a_ * b_ * b_ for a_, b_ in zip(pm, phi)) - mean_phi ** 2
theta = p0 * (1 - p0)
var_crude = theta * (1 - theta)
show(float(theta), 4, 'p0 (1 - p0)'), show(float(var_crude), 4, 'variance of X1 (1 - X2)')
show(float(var_phi), 5, 'variance of the improved estimator'), show(float(var_crude / var_phi), 0, 'ratio', near='0.00133, smaller by a factor of', window=5)
mle_f = [Fr(k, n) * (1 - Fr(k, n)) for k in range(n + 1)]
mean_mle = sum(a_ * b_ for a_, b_ in zip(pm, mle_f))
assert mean_mle == Fr(n - 1, n) * theta
show(float(mean_mle), 4, 'mean of the MLE of p(1 - p)')

# ---- Part 6: completeness -----------------------------------------------------------------------
print('Part 6: completeness of the binomial family, small n')
for nn in (2, 3, 5):
    ps = [Fr(i + 1, nn + 2) for i in range(nn + 1)]                 # n + 1 distinct values of p
    M = [[Fr(math.comb(nn, k)) * p ** k * (1 - p) ** (nn - k) for k in range(nn + 1)] for p in ps]
    # exact determinant by fraction Gaussian elimination: nonzero means only g = 0 solves M g = 0
    A = [row[:] for row in M]
    det = Fr(1)
    for c in range(nn + 1):
        piv = next(r for r in range(c, nn + 1) if A[r][c] != 0)
        if piv != c:
            A[c], A[piv] = A[piv], A[c]
            det = -det
        det *= A[c][c]
        for r in range(c + 1, nn + 1):
            f = A[r][c] / A[c][c]
            A[r] = [x_ - f * y_ for x_, y_ in zip(A[r], A[c])]
    assert det != 0
    print(f'  n = {nn}: determinant of the {nn + 1} x {nn + 1} system is nonzero')
# n = 2 worked: g(0)(1-p)^2 + 2 g(1) p(1-p) + g(2) p^2 = 0 for all p forces g = 0
# no unbiased estimator of the odds: E_p[g(T)] is a polynomial in p, bounded on [0, 1); the odds are not
show(float(Fr(1, 4) / Fr(3, 4)), 4, 'odds at 0.25')

# ---- Part 7: text models ------------------------------------------------------------------------
print('Part 7: text models')
T8 = le.china_tokens()
orderings = math.factorial(8) // math.prod(math.factorial(c) for c in T8.values())
show(orderings, 0, 'orderings of the eight tokens', near='1!) =', window=5), show(Fr(1, orderings), 4, 'conditional probability of one ordering')


def bigrams(s):
    return Counter(zip(s, s[1:]))


s1, s2 = 'aabab', 'abaab'
assert s1[0] == s2[0] and bigrams(s1) == bigrams(s2) and s1 != s2
print('  bigram counts of', s1, 'and', s2, dict(bigrams(s1)))
P1 = {('a', 'a'): 0.3, ('a', 'b'): 0.7, ('b', 'a'): 0.6, ('b', 'b'): 0.4}
pr1 = 0.5 * math.prod(P1[g] for g in zip(s1, s1[1:]))
pr2 = 0.5 * math.prod(P1[g] for g in zip(s2, s2[1:]))
assert abs(pr1 - pr2) < 1e-15
show(pr1, 4, 'probability of either string under one bigram model')

# ---- Worked problems ----------------------------------------------------------------------------
print('Worked problems')
# 1: Iowa cancer deaths: total, and the conditional distribution of week 1 given the total
cancer, _ = le.iowa_weekly()
tot = int(cancer.sum())
show(f'{tot:,}', 0, 'P1: total'), show(int(cancer[0]), 0, 'P1: first week', near='The observed', window=5)
show(tot / 313, 2, 'P1: conditional mean of one week'), show(tot * (1 / 313) * (312 / 313), 2, 'P1: conditional variance')
show(math.sqrt(tot * (1 / 313) * (312 / 313)), 2, 'P1: conditional sd')
show((int(cancer[0]) - tot / 313) / math.sqrt(tot * (1 / 313) * (312 / 313)), 2, 'P1: standardized first week')
stat, df, pup, _ = dd.dispersion_test(cancer)
show(stat, 1, 'P1: index of dispersion'), show(df, 0, near='298.8 on', window=5)
show(pup, 2, 'P1: p', near='298.8 on', window=60)
# 2: uniform: max is sufficient; unbiased improvement of 2 X-bar
u = [1.2, 2.4, 1.3]
show(2 * sum(u) / 3, 2, 'P2: twice the mean'), show(4 / 3 * max(u), 1, 'P2: (n+1)/n times the maximum', near=r'\times 2.4 =', window=5)
show(Fr(1, 9), 4, 'P2: Var(2 X-bar)/theta^2, n = 3'), show(Fr(1, 15), 4, 'P2: Var((4/3) max)/theta^2')
show(Fr(1, 9) / Fr(1, 15), 2, 'P2: ratio')
# E[2 Xbar | max = m] = ((n+1)/n) m: check by simulation-free quadrature for n = 3
# given max = m, the other two are iid uniform(0, m): E[sum | max = m] = m + 2 (m/2) = 2m; 2/3 * 2m = 4m/3
assert Fr(2, 3) * 2 == Fr(4, 3)
# the band probabilities of the page at h = 1e-6, n = 3, m = 2.4, against their limits (n-1)x/(nm) and 1/n
n3, m3, h3 = 3, 2.4, 1e-6
den = (m3 + h3) ** n3 - m3 ** n3
for xv in (0.5, 1.2, 2.4):
    below = xv * ((m3 + h3) ** (n3 - 1) - m3 ** (n3 - 1)) / den
    assert abs(below - (n3 - 1) * xv / (n3 * m3)) < 1e-6
assert abs(h3 * (m3 + h3) ** (n3 - 1) / den - 1 / n3) < 1e-6
# and by simulation: among samples whose maximum falls in a band near 0.8 (theta = 1), X1 is the maximum 1/3 of the time
rr = np.random.default_rng(9_310_000)
uu = rr.random((2_000_000, 3))
mx = uu.max(axis=1)
band = (mx > 0.8) & (mx <= 0.81)
assert abs((uu[band, 0] == mx[band]).mean() - 1 / 3) < 0.01
assert abs(uu[band, 0].mean() - 4 * 0.805 / 6) < 0.005                          # (n+1)m/(2n)
assert all(Fr(1, nn * (nn + 2)) <= Fr(1, 3 * nn) for nn in range(1, 50))
# 3: exponential family: gamma? no: normal with known variance, and the geometric (inverse sampling)
show(Fr(9, 39), 4, 'P3: (r - 1)/(N - 1) for r = 10, N = 40'), show(Fr(10, 40), 2, 'P3: MLE r/N')
# unbiasedness of (r-1)/(N-1) under negative binomial sampling, checked numerically at p0
p_ = float(p0)
tot_p, mean_est, mean_mle2 = 0.0, 0.0, 0.0
for Nn in range(10, 4000):
    pr_ = math.exp(math.lgamma(Nn) - math.lgamma(10) - math.lgamma(Nn - 9) + 10 * math.log(p_) + (Nn - 10) * math.log(1 - p_))
    tot_p += pr_
    mean_est += pr_ * 9 / (Nn - 1)
    mean_mle2 += pr_ * 10 / Nn
assert abs(tot_p - 1) < 1e-9 and abs(mean_est - p_) < 1e-9
show(mean_mle2, 4, 'P3: mean of r/N at p0'), show(p_, 4, 'P3: p0')
# 4: Rao-Blackwell on lambda^2? Poisson: unbiased estimator of lambda^2 is T(T-1)/n^2
show(Fr(T * (T - 1), N * N), 4, 'P4: T(T-1)/n^2'), show(Fr(T, N) ** 2, 4, 'P4: (T/n)^2'), show(Fr(T, N * N), 5, 'P4: T/n^2')
m1 = float((pt * tt * (tt - 1)).sum()) / N ** 2
assert abs(m1 - lam ** 2) < 1e-10

(le.HERE / 'data').mkdir(exist_ok=True)
(le.HERE / 'data' / 'sufficient-statistics.json').write_text(json.dumps(out))
P.done()
