"""Numbers for the library article bayes-factors (Statistics / Bayesian Inference).

Needs the system Python (NumPy, SciPy, pandas for the NHANES and Census loaders). About 20 s once the data
are cached.

Data (existing pinned loaders; nothing new is downloaded)
- NHANES 2017-2018 hypertension status of the 5,182 nonpregnant adults of
  ../applied-statistics/proportions.nhanes_bp_status() (2017 ACC/AHA definition), by sex within the age
  groups 40-59 and 60 and over; treated as two independent binomial samples (no survey weights).
- The course sample of confidence-intervals-for-a-proportion: 10 of 40 adults aged 18-39 with hypertension,
  against the share among all 1,696 such adults, 389/1,696 (ledata.hypertension_sample()).
- CDC WONDER deaths and populations of U.S. residents aged 45-54 in 2010 and 2011
  (../applied-statistics/ratedata.us_deaths_by_age(), checked by SHA-256). All counts used are in the
  hundreds of thousands, far above WONDER's suppression threshold.

What is computed
1. Exact marginal likelihoods and Bayes factors for equal against unequal proportions (uniform priors),
   with the Pearson z test, at 40-59 and at 60+; the candidate identity m = f pi / posterior checked.
2. The sequential (prequential) product for the 10-of-40 sample.
3. Lindley's paradox: the normal formula; the n at which z = 1.96 gives P(M0 | x) = 0.95; WONDER 45-54,
   2010 against 2011: exact conditional-binomial Bayes factor for normal priors on ln(psi) of several
   widths, and the normal-likelihood approximation.
4. Laplace and BIC approximations of ln B10 for the 40-59 comparison; their errors in a seeded simulation
   (30 seeds per size) and the predicted limit of the BIC error.
5. Prior sensitivity: Beta(k p0, k(1 - p0)) priors for the 10-of-40 test; uniform against Jeffreys priors in
   the two-proportion test, with Kass and Raftery's prior-ratio correction.
6. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/bayes-factors.py [--draft]
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import proportions as pr  # noqa: E402
import ratedata as rd  # noqa: E402
import ledata as le  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('bayes-factors', allow_missing='--draft' in sys.argv)
show = page.show
ln = math.log


def median_iqr(v):
    q = np.percentile(np.asarray(v, float), [25, 50, 75])
    return q[1], q[0], q[2]


def lbeta(a, b):
    return float(special.betaln(a, b))


def lchoose(n, k):
    return float(special.gammaln(n + 1) - special.gammaln(k + 1) - special.gammaln(n - k + 1))


# ---------------------------------------------------------------------------------------------
print('1. Two proportions: equal or not (NHANES hypertension by sex)')
bp = pr.nhanes_bp_status()
assert len(bp) == 5182


def counts(lo, hi):
    a = bp[(bp.age >= lo) & (bp.age <= hi)]
    m, f = a[a.sex == 1], a[a.sex == 2]
    return int(m.htn.sum()), len(m), int(f.htn.sum()), len(f)


def two_prop(x1, n1, x2, n2, a=1.0, b=1.0):
    """ln m0, ln m1 (binomial coefficients included), ln B10, with Beta(a, b) priors on the common p
    (M0) and on each of p1, p2 (M1)."""
    lc = lchoose(n1, x1) + lchoose(n2, x2)
    lm0 = lc + lbeta(a + x1 + x2, b + n1 + n2 - x1 - x2) - lbeta(a, b)
    lm1 = lc + lbeta(a + x1, b + n1 - x1) + lbeta(a + x2, b + n2 - x2) - 2 * lbeta(a, b)
    return lm0, lm1, lm1 - lm0


def pearson_z(x1, n1, x2, n2):
    p = (x1 + x2) / (n1 + n2)
    return (x1 / n1 - x2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))


def loglik2(x1, n1, x2, n2):
    """maximized log-likelihoods (with binomial coefficients) of M0 and M1."""
    def ll(x, n, p):
        return lchoose(n, x) + (x * ln(p) if x else 0) + ((n - x) * ln(1 - p) if n - x else 0)
    p = (x1 + x2) / (n1 + n2)
    return ll(x1, n1, p) + ll(x2, n2, p), ll(x1, n1, x1 / n1) + ll(x2, n2, x2 / n2)


x1, n1, x2, n2 = counts(40, 59)
assert (x1, n1, x2, n2) == (457, 743, 462, 831)
z40 = pearson_z(x1, n1, x2, n2)
p40 = 2 * stats.norm.sf(abs(z40))
lm0, lm1, lB = two_prop(x1, n1, x2, n2)
B10_40 = math.exp(lB)
post40 = B10_40 / (1 + B10_40)
print(f'  40-59: men {x1}/{n1} = {x1/n1:.4f}, women {x2}/{n2} = {x2/n2:.4f}; z {z40:.3f}, p {p40:.4f}')
print(f'  ln m0 {lm0:.3f}, ln m1 {lm1:.3f}, B10 {B10_40:.3f}, P(M1|x) {post40:.3f}')
show('men 40-59 x', x1, 0, near='men')
show('men 40-59 n', n1, 0, near='men')
show('women 40-59 x', x2, 0, near='women')
show('women 40-59 n', n2, 0, near='women')
show('men 40-59 share', 100 * Fr(x1, n1), 1, near='men')
show('women 40-59 share', 100 * Fr(x2, n2), 1, near='women')
show('z 40-59', z40, 2, near='z')
show('p 40-59', p40, 3, near='p')
show('ln m0 40-59', lm0, 2, near='m_0')
show('ln m1 40-59', lm1, 2, near='m_1')
show('B10 40-59', B10_40, 2, near='B_{10}')
show('P(M1|x) 40-59', post40, 2, near='probability')

y1, k1, y2, k2 = counts(60, 120)
assert (y1, k1, y2, k2) == (770, 976, 759, 936)
z60 = pearson_z(y1, k1, y2, k2)
p60 = 2 * stats.norm.sf(abs(z60))
_, _, lB60 = two_prop(y1, k1, y2, k2)
B01_60 = math.exp(-lB60)
post60 = B01_60 / (1 + B01_60)
print(f'  60+: men {y1}/{k1} = {y1/k1:.4f}, women {y2}/{k2} = {y2/k2:.4f}; z {z60:.3f}, p {p60:.3f}; '
      f'B01 {B01_60:.2f}, P(M0|x) {post60:.3f}')
show('men 60 x', y1, 0, near='men')
show('men 60 n', k1, 0, near='men')
show('women 60 x', y2, 0, near='women')
show('women 60 n', k2, 0, near='women')
show('men 60 share', 100 * Fr(y1, k1), 1, near='men')
show('women 60 share', 100 * Fr(y2, k2), 1, near='women')
show('z 60', abs(z60), 2, near='z')
show('p 60', p60, 2, near='p')
show('B01 60', B01_60, 1, near='B_{01}')
show('P(M0|x) 60', post60, 2, near='probability')

# candidate identity: m(x) = f(x | theta) pi(theta) / pi(theta | x) at any theta (here theta = 0.3)
for th in (0.3, 0.6):
    lf = lchoose(n1, x1) + x1 * ln(th) + (n1 - x1) * ln(1 - th)
    lpost = stats.beta.logpdf(th, 1 + x1, 1 + n1 - x1)
    lm_direct = lchoose(n1, x1) + lbeta(1 + x1, 1 + n1 - x1)
    assert abs(lf - lpost - lm_direct) < 1e-9
# beta-binomial with a uniform prior: m = 1/(n + 1) for the count (binomial coefficient included)
assert abs(math.exp(lchoose(n1, x1) + lbeta(1 + x1, 1 + n1 - x1)) - 1 / (n1 + 1)) < 1e-15

# ---------------------------------------------------------------------------------------------
print('\n2. The 10-of-40 sample: sequential predictions and the point null')
seq, N18, X18 = le.hypertension_sample()
seq = [int(v) for v in seq]
assert len(seq) == 40 and sum(seq) == 10 and (N18, X18) == (1696, 389)
p0 = Fr(389, 1696)
# prequential product under a uniform prior: P(x_i = 1 | past) = (s + 1)/(i + 2)
prod = Fr(1)
s = 0
for i, v in enumerate(seq):
    pr1 = Fr(s + 1, i + 2)
    prod *= pr1 if v else 1 - pr1
    s += v
assert prod == Fr(math.factorial(10) * math.factorial(30), math.factorial(41))
print(f'  product of 40 predictions = 10! 30!/41! = {float(prod):.4e}')
first3 = seq[:3]
print('  first three outcomes', first3)
# point null p = p0 against p ~ Beta(1, 1), for the sequence (no binomial coefficient needed)
lm0_s = 10 * ln(float(p0)) + 30 * ln(1 - float(p0))
lm1_s = ln(float(prod))
B10_s = math.exp(lm1_s - lm0_s)
print(f'  B10 (uniform) = {B10_s:.4f}, B01 = {1/B10_s:.3f}, P(M0|x) = {1/(1+B10_s):.3f}')

# ---------------------------------------------------------------------------------------------
print("\n3. Lindley's paradox")


def B01_normal(z, n, tau2_over_sigma2):
    r = n * tau2_over_sigma2
    return math.sqrt(1 + r) * math.exp(-0.5 * z * z * r / (1 + r))


# n at which z = 1.96 gives B01 = 19 (P(M0|x) = 0.95 with equal prior probabilities), tau = sigma
nstar = optimize.brentq(lambda n: B01_normal(1.96, n, 1.0) - 19, 10, 1e7)
print(f'  z = 1.96, tau = sigma: B01 = 19 at n = {nstar:.1f}; B01 = 1 at n = '
      f'{optimize.brentq(lambda n: B01_normal(1.96, n, 1.0) - 1, 1, 1e6):.2f}')
assert round(nstar) == 16818 or abs(nstar - 16818) < 1.5
nstar_int = math.ceil(nstar)
lind_table = []
for n in (10, 100, 1000, 10_000, 100_000, 1_000_000):
    b = B01_normal(1.96, n, 1.0)
    lind_table.append((n, b, b / (1 + b)))
    print(f'    n {n:>9,}: B01 {b:10.3f}  P(M0|x) {b/(1+b):.3f}')

# how the WONDER comparison was chosen: all adjacent-year comparisons, 1999-2019, 11 age groups
UA = rd.us_deaths_by_age(range(1999, 2020))
pairs = []
for jj in range(11):
    for y in range(1999, 2019):
        da, na_, _ = UA[y]
        db, nb_, _ = UA[y + 1]
        DD = da[jj] + db[jj]
        pp0 = nb_[jj] / (na_[jj] + nb_[jj])
        zz = (db[jj] - DD * pp0) / math.sqrt(DD * pp0 * (1 - pp0))
        pairs.append((rd.AGES[jj], y, zz))
near2 = [q for q in pairs if 1.9 <= abs(q[2]) <= 2.1]
pos = [q for q in near2 if q[2] > 0]
print(f'  {len(pairs)} adjacent-year comparisons; {len(near2)} with |z| in [1.9, 2.1]: '
      f'{[(a_, y_, round(z_, 2)) for a_, y_, z_ in near2]}')
assert len(pairs) == 220 and len(near2) == 5 and len(pos) == 1 and pos[0][:2] == ('45-54', 2010)
show('pairs', len(pairs), 0, near='adjacent years')
assert len(near2) == 5
page.text('near-2 count', 'five', near='1.9 and 2.1')
U = rd.us_deaths_by_age(range(2010, 2012))
j = rd.AGES.index('45-54')
d1, n1w = U[2010][0][j], U[2010][1][j]
d2, n2w = U[2011][0][j], U[2011][1][j]
d1, d2, n1w, n2w = int(d1), int(d2), int(n1w), int(n2w)
assert (d1, d2) == (183207, 183247)
D = d1 + d2
pi0 = n2w / (n1w + n2w)
zW = (d2 - D * pi0) / math.sqrt(D * pi0 * (1 - pi0))
pW = 2 * stats.norm.sf(abs(zW))
psi_hat = (d2 / n2w) / (d1 / n1w)
v = 1 / d1 + 1 / d2
zlog = math.log(psi_hat) / math.sqrt(v)
print(f'  45-54: 2010 {d1:,} deaths in {n1w:,}; 2011 {d2:,} in {n2w:,}; rates {d1/n1w*1e5:.1f}, {d2/n2w*1e5:.1f}')
print(f'  psi-hat {psi_hat:.5f}, score z {zW:.3f}, p {pW:.4f}, Wald z on log scale {zlog:.3f}, se {math.sqrt(v):.5f}')


def lbin(x, n, p):
    return lchoose(n, x) + x * math.log(p) + (n - x) * math.log1p(-p)


l0W = lbin(d2, D, pi0)


def B10_exact(s):
    """exact conditional-binomial Bayes factor, ln psi ~ normal(0, s) under M1."""
    def integrand(u):
        p = n2w * math.exp(u) / (n1w + n2w * math.exp(u))
        return math.exp(lbin(d2, D, p) - l0W) * stats.norm.pdf(u, 0, s)
    c = math.log(psi_hat)
    w = 12 * math.sqrt(v)
    pts = sorted({c - w, c, c + w})
    lo, hi = -12 * s, 12 * s
    tot = 0.0
    edges = sorted({lo, hi, *[q for q in pts if lo < q < hi]})
    for a, b in zip(edges[:-1], edges[1:]):
        tot += integrate.quad(integrand, a, b, limit=400, epsabs=0, epsrel=1e-11)[0]
    return tot


def B10_approx(s):
    return 1 / math.sqrt((v + s * s) / v) * math.exp(0.5 * zlog ** 2 * s * s / (v + s * s))


SW = [0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.1, 0.5]
wonder_rows = []
for sw in SW:
    be, ba = B10_exact(sw), B10_approx(sw)
    wonder_rows.append((sw, be, ba))
    print(f'    s {sw:<6}: B10 exact {be:.4f}, normal approx {ba:.4f}, B01 {1/be:8.2f}, P(M0|x) {1/(1+be):.3f}')
    assert abs(be / ba - 1) < 0.01
smax = optimize.minimize_scalar(lambda q: -B10_exact(math.exp(q)), bounds=(math.log(1e-4), math.log(0.5)),
                                method='bounded').x
smax = math.exp(smax)
bmax = B10_exact(smax)
# largest B10 over all normal priors centered at 0: at s^2 = v (z^2 - 1); closed form exp(z^2/2)/(|z| sqrt(e)) approx
s_opt = math.sqrt(v * (zlog ** 2 - 1))
b_opt = abs(zlog) * math.exp(-0.5 * (zlog ** 2 - 1)) ** -1 / math.sqrt(math.e) if False else \
    math.exp(0.5 * (zlog ** 2 - 1)) / abs(zlog)
print(f'  max over s of exact B10: s {smax:.5f}, B10 {bmax:.4f}; normal formula s* {s_opt:.5f}, B10 {b_opt:.4f}')
assert abs(smax / s_opt - 1) < 0.02 and abs(bmax / b_opt - 1) < 0.01

# ---------------------------------------------------------------------------------------------
print('\n4. Laplace and BIC')


def laplace_two(x1, n1, x2, n2):
    """Laplace approximations of ln m0 and ln m1 with uniform priors (posterior mode = MLE),
    using the observed information; binomial coefficients included."""
    l0, l1 = loglik2(x1, n1, x2, n2)
    p = (x1 + x2) / (n1 + n2)
    J0 = (n1 + n2) / (p * (1 - p))
    q1, q2 = x1 / n1, x2 / n2
    J1 = (n1 / (q1 * (1 - q1))) * (n2 / (q2 * (1 - q2)))
    a0 = l0 + 0.5 * ln(2 * math.pi) - 0.5 * ln(J0)
    a1 = l1 + ln(2 * math.pi) - 0.5 * ln(J1)
    return a0, a1


def bic_lnB(x1, n1, x2, n2):
    l0, l1 = loglik2(x1, n1, x2, n2)
    return (l1 - l0) - 0.5 * ln(n1 + n2)


l0, l1 = loglik2(457, 743, 462, 831)
LR = 2 * (l1 - l0)
a0, a1 = laplace_two(457, 743, 462, 831)
lap = a1 - a0
bic = bic_lnB(457, 743, 462, 831)
print(f'  exact ln B10 {lB:.4f}; Laplace {lap:.4f}; BIC {bic:.4f}; LR statistic {LR:.3f}; ln n {ln(1574):.3f}')
print(f'  ln m0: exact {lm0:.4f} Laplace {a0:.4f}; ln m1: exact {lm1:.4f} Laplace {a1:.4f}')


def bic_limit(p1, p2, w1=0.5):
    """limit of (exact ln B10 - BIC ln B10) as the sample grows with shares w1, 1 - w1 and true p1, p2,
    uniform priors: [ln 2pi - 1/2 ln det i1] - [1/2 ln 2pi - 1/2 ln i0]."""
    w2 = 1 - w1
    pb = w1 * p1 + w2 * p2
    i1 = (w1 / (p1 * (1 - p1))) * (w2 / (p2 * (1 - p2)))
    i0 = 1 / (pb * (1 - pb))
    return (ln(2 * math.pi) - 0.5 * ln(i1)) - (0.5 * ln(2 * math.pi) - 0.5 * ln(i0))


TRUE = (0.615, 0.556)
SIZES = [50, 200, 800, 3200, 12800]
sim = {}
for m_each in SIZES:
    eL, eB = [], []
    for seed in range(1, 31):
        rng = np.random.default_rng(seed)
        xa = int(rng.binomial(m_each, TRUE[0]))
        xb = int(rng.binomial(m_each, TRUE[1]))
        ex = two_prop(xa, m_each, xb, m_each)[2]
        b0, b1 = laplace_two(xa, m_each, xb, m_each)
        eL.append((b1 - b0) - ex)
        eB.append(bic_lnB(xa, m_each, xb, m_each) - ex)
    sim[m_each] = (median_iqr(eL), median_iqr(eB))
    (mL, qL1, qL3), (mB, qB1, qB3) = sim[m_each]
    print(f'    {m_each:>6} per group: Laplace error median {mL:+.4f} ({qL1:+.4f}, {qL3:+.4f}); '
          f'BIC error {mB:+.3f} ({qB1:+.3f}, {qB3:+.3f})')
lim = -bic_limit(*TRUE)
print(f'  predicted limit of the BIC error (BIC - exact): {lim:+.3f}')
# Laplace error shrinks roughly like 1/n: median times n from 800 on stays bounded
assert abs(sim[12800][0][0]) < abs(sim[800][0][0]) < abs(sim[50][0][0])
assert abs(sim[12800][1][0] - lim) < 0.02

# ---------------------------------------------------------------------------------------------
print('\n5. Prior sensitivity')
sens = []
for k in (0.01, 0.1, 1, 2, 10, 100, 1000, 10_000):
    a, b = k * float(p0), k * (1 - float(p0))
    lm1k = lbeta(a + 10, b + 30) - lbeta(a, b)
    B10k = math.exp(lm1k - lm0_s)
    sens.append((k, B10k))
    print(f'    k {k:>7}: Beta({a:.4f}, {b:.4f}) prior; B10 {B10k:.4f}; B01 {1/B10k:.3f}')
# Jeffreys Beta(1/2, 1/2) priors in the 40-59 comparison
_, _, lBJ = two_prop(457, 743, 462, 831, 0.5, 0.5)
BJ = math.exp(lBJ)
q1, q2, pb = 457 / 743, 462 / 831, 919 / 1574
jd = lambda t: stats.beta.pdf(t, 0.5, 0.5)  # noqa: E731
corr = (jd(q1) * jd(q2)) / jd(pb)
print(f'  Jeffreys priors: B10 {BJ:.4f} (uniform {B10_40:.4f}); prior-ratio prediction {B10_40 * corr:.4f} '
      f'(ratio of prior densities {corr:.4f})')

# ---------------------------------------------------------------------------------------------
print('\n6. Worked problems')
# Problem 1: point null p = p0 vs uniform, for the count (coefficients cancel)
# done in section 2: B10_s.
# Problem 2: n for z = 1.96 and P(M0 | x) = 0.95 when M0 is ten times as probable a priori: B01 = 1.9
n10 = optimize.brentq(lambda n: B01_normal(1.96, n, 1.0) - 1.9, 1, 1e7)
print(f'  prior odds 10:1 for M0: P(M0|x) = 0.95 needs B01 = 1.9, at n = {n10:.1f}')
# Problem 3: BIC by hand for 60+
l0b, l1b = loglik2(770, 976, 759, 936)
bic60 = (l1b - l0b) - 0.5 * ln(976 + 936)
print(f'  60+: l0 {l0b:.3f}, l1 {l1b:.3f}, LR {2*(l1b-l0b):.4f}, ln n {ln(1912):.4f}, BIC ln B10 {bic60:.4f}, '
      f'exact {lB60:.4f}, B01 BIC {math.exp(-bic60):.2f}')

# ---------------------------------------------------------------------------------------------
print('\nPage checks')
show('adults', len(bp), 0, near='nonpregnant')
show('young n', 40, 0, near='young')
show('young x', 10, 0, near='young')
show('young N', N18, 0, near='1,696')
show('young X', X18, 0, near='389')
show('young share %', 100 * p0, 2, near='%')
show('p0', p0, 4, near='M_0')
# section 1
show('P(M1|x) 40-59 in Theorem 1', post40, 2, near='posterior probability of')
show('P(M0|x) 40-59', 1 - post40, 2, near='posterior probability of equal')
assert round(100 * (x1 / n1 - x2 / n2)) == 6
assert (1 - Fr(1, 5)) ** 2 == Fr(64, 100)   # P(|p1 - p2| > 0.2) for independent uniforms
show('P diff > 0.2', 100 * (1 - Fr(1, 5)) ** 2, 0, near='above 20 points')
assert first3 == [0, 0, 0]
page.text('product 40 forecasts', f'{float(prod):.2e}'.split('e')[0], near='10^{-11}')
assert f'{float(prod):.2e}'.endswith('e-11')
show('B01 60 again', B01_60, 1, near='ten times')
# Lindley
for n, b, pp in lind_table:
    page.text(f'Lindley row n={n}', f'{n:,}', near='B_{01}')
    show(f'Lindley B01 n={n}', b, 3, near='B_{01}')
    show(f'Lindley P n={n}', pp, 3, near='P(M_0')
show('n* (Robert)', nstar_int, 0, near='16{,}818')
show('n* decimal', nstar, 1, near='numerically')
show('z^2/2', Fr(196, 100) ** 2 / 2, 4, near='1.96^2/2')
show('turning point', Fr(196, 100) ** 2 - 1, 2, near='increases')
bound196 = math.exp((1.96 ** 2 - 1) / 2) / 1.96
show('bound at 1.96', bound196, 2, near='bound is')
show('WONDER d1', d1, 0, near='2010')
show('WONDER n1', n1w, 0, near='2010')
show('WONDER d2', d2, 0, near='2011')
show('WONDER n2', n2w, 0, near='2011')
show('WONDER rate1', d1 / n1w * 1e5, 1, near='100,000')
show('WONDER rate2', d2 / n2w * 1e5, 1, near='100,000')
show('psi hat', psi_hat, 4, near='psi')
show('D', D, 0, near='deaths')
show('score z', zW, 2, near='z =')
show('p WONDER', pW, 3, near='p =')
show('log z', zlog, 2, near='z = 2.01')
show('se log psi', math.sqrt(v), 5, near='standard error')
for sw, be, ba in wonder_rows:
    show(f'B10 s={sw}', be, 3, near='B_{10}')
    show(f'P(M0) s={sw}', 1 / (1 + be), 3, near='P(M_0')
    assert abs(be / ba - 1) < 1e-4
show('max B10', bmax, 2, near='largest Bayes factor')
show('argmax s', smax, 4, near='largest Bayes factor')
assert round(1 / wonder_rows[5][1]) == 2 and round(1 / wonder_rows[6][1]) == 4
# Laplace
show('exact ln m0 4dp', lm0, 4, near='Laplace')
show('Laplace ln m0', a0, 4, near='Laplace')
show('exact ln m1 4dp', lm1, 4, near='Laplace')
show('Laplace ln m1', a1, 4, near='Laplace')
show('exact ln B10', lB, 4, near='exact')
show('Laplace ln B10', lap, 4, near='Laplace')
show('LR', LR, 3, near='likelihood ratio statistic')
show('ln 1574', ln(1574), 3, near='ln n')
show('n 40-59', 1574, 0, near='ln')
show('S', bic, 3, near='S =')
show('e^-S', math.exp(-bic), 2, near='to 1')
show('gap', lB - bic, 2, near='gap')
show('p1 sim', Fr(615, 1000), 3, near='p_1 =')
show('p2 sim', Fr(556, 1000), 3, near='p_2 =')
show('predicted limit', lim, 3, near='predicted')
for m_each in SIZES:
    (mL, qL1, qL3), (mB, qB1, qB3) = sim[m_each]
    page.text(f'size {m_each}', f'{m_each:,}', near='|')
    for lab, val in (('L med', mL), ('L q1', qL1), ('L q3', qL3)):
        show(f'{m_each} {lab}', val, 4, near='|')
    for lab, val in (('B med', mB), ('B q1', qB1), ('B q3', qB3)):
        show(f'{m_each} {lab}', val, 3, near='|')
show('factor e^0.9', math.exp(-lim), 1, near='factor of')
# sensitivity
show('B10 Jeffreys', BJ, 3, near='Jeffreys')
show('prior ratio', corr, 3, near='ratio of prior densities')
show('predicted Jeffreys', B10_40 * corr, 4, near='predicts')
show('exact Jeffreys 4dp', BJ, 4, near='predicts')
for k, B10k in sens:
    page.text(f'k={k}', f'{k:,}' if k >= 1000 else f'{k:g}', near='k')
    show(f'B01 k={k}', 1 / B10k, 3, near='B_{01}')
# worked problems
show('P1 B10', B10_s, 3, near='B_{10} =')
show('P1 B01', 1 / B10_s, 2, near='B_{01} =')
show('P1 1+B01', 1 + 1 / B10_s, 2, near='P(M_0')
show('P1 P(M0)', 1 / (1 + B10_s), 3, near='P(M_0')
show('P2 n10', n10, 1, near='n =')
show('P2 n10 int', math.ceil(n10), 0, near='n =')
show('P3 l0', l0b, 3, near='ell_0')
show('P3 l1', l1b, 3, near='ell_1')
page.text('P3 pooled', '1{,}529/1{,}912', near='pooled')
assert 770 + 759 == 1529 and 976 + 936 == 1912
show('P3 LR', 2 * (l1b - l0b), 3, near='likelihood ratio statistic')
show('P3 ln n', ln(1912), 3, near='ln n')
show('P3 S', bic60, 3, near='S =')
show('P3 e^-S', math.exp(-bic60), 1, near='BIC gives')
show('P3 exact lnB', lB60, 3, near='exact')
show('P3 diff', lB60 - bic60, 2, near='difference')
show('closing bound', bmax, 1, near='at most')
page.done()
