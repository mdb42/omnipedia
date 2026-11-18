"""Numbers for the library article `correlation-coefficients` (Correlation: Pearson, Spearman and Kendall).

System Python (pandas for the NHANES loader through lmdata.py, NumPy, SciPy). About 1 to 2 minutes.

Sections
1. The twelve adults of lmdata.small_sample(): Pearson, Spearman and Kendall (tau-a, tau-b) for age and
   systolic pressure, by the definitions, the rank formula, and the cosine of the pair-sign vectors.
2. The 5,176 adults of lmdata.nhanes_lm() as a population: the three coefficients, what the bivariate
   normal would give, restriction of range.
3. Tests of zero correlation on the twelve: t statistic, Spearman and Kendall null variances
   (enumeration for small n), exact null distribution of S for n = 4.
4. Fisher's z: the exact density of r for a normal sample (Fisher 1915, as printed in Fisher 1921,
   section 3) integrated numerically: the variance of z against 1/(n - 3), exact coverage of the
   z interval. The limiting variance of r for the NHANES population against (1 - rho^2)^2.
5. Seeded simulation (30 seeds 21,100,000 + 1000 k + s, 10,000 samples each, drawn with replacement
   from the 5,176 adults): coverage of the 95% z interval for the population rho of age and pressure,
   n = 12, 50, 200. Median and IQR over the seeds.
6. Worked problems.
"""
import itertools
import math
import os
import sys
from fractions import Fraction

import numpy as np
from scipy import integrate, stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'applied-statistics'))
import lmdata  # noqa: E402
from pagecheck import Page  # noqa: E402
from statdata import median_iqr, share  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('correlation-coefficients', allow_missing=DRAFT)


def midranks(v):
    return stats.rankdata(v, method='average')


def pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    a = x - x.mean(); b = y - y.mean()
    return float(np.dot(a, b) / math.sqrt(np.dot(a, a) * np.dot(b, b)))


def pair_signs(v):
    v = np.asarray(v, float)
    i, j = np.triu_indices(len(v), 1)
    return np.sign(v[j] - v[i])


def kendall(x, y):
    sx, sy = pair_signs(x), pair_signs(y)
    C = int(np.sum(sx * sy > 0)); D = int(np.sum(sx * sy < 0))
    n0 = len(sx); tx = int(np.sum(sx == 0)); ty = int(np.sum(sy == 0))
    tau_a = Fraction(C - D, n0)
    tau_b = (C - D) / math.sqrt((n0 - tx) * (n0 - ty))
    cos = float(np.dot(sx, sy) / math.sqrt(np.dot(sx, sx) * np.dot(sy, sy)))
    return C, D, tx, ty, tau_a, tau_b, cos


# ---------------------------------------------------------------- 1. the twelve adults
pop = lmdata.nhanes_lm()
sm = lmdata.small_sample(pop)
x = sm.age.to_numpy(float); y = sm.sbp.to_numpy(float)
n = len(x)
print('1. twelve adults'); print(sm[['age', 'sbp']].round(2).to_string())
r12 = pearson(x, y)
page.show('r twelve', r12, 3, near='twelve adults')
rx, ry = midranks(x), midranks(y)
rs12 = pearson(rx, ry)
page.show('Spearman twelve', rs12, 3, near='Spearman')
d2 = Fraction(0)
for a, b in zip(rx, ry):
    d2 += (Fraction(a).limit_denominator(4) - Fraction(b).limit_denominator(4)) ** 2
rs_formula = 1 - 6 * d2 / (n * (n * n - 1))
page.show('sum d^2', d2, 1, near='d_i^2')
page.show('rank formula with ties', rs_formula, 4, near='formula')
page.show('Spearman twelve 4', rs12, 4, near='formula')
C, D, tx, ty, ta, tb, cosb = kendall(x, y)
assert abs(tb - cosb) < 1e-12
page.show('concordant', C, 0, near='concordant')
page.show('discordant', D, 0, near='discordant')
page.show('tied y pairs', ty, 0, near='tied')
page.show('tau_a', ta, 3, near='tau')
page.show('tau_b', tb, 3, near='tau')
assert abs(tb - stats.kendalltau(x, y).statistic) < 1e-12
# which pair is tied
tied_rows = [i for i in range(n) for j in range(i + 1, n) if y[i] == y[j]]
print('  tied sbp rows', tied_rows, y[tied_rows[0]])

# ---------------------------------------------------------------- 2. the population
print('2. population of', len(pop))
page.text('population size', '5,176')
X = pop.age.to_numpy(float); Y = pop.sbp.to_numpy(float); B = pop.bmi.to_numpy(float)
rho = pearson(X, Y)
page.show('rho age sbp', rho, 3, near='population')
rhoS = pearson(midranks(X), midranks(Y))
page.show('rho_S age sbp', rhoS, 3, near='rho_S')
tauP = stats.kendalltau(X, Y).statistic
page.show('tau_b age sbp pop', tauP, 3, near='Kendall')
tau_norm = 2 / math.pi * math.asin(rho)
rs_norm = 6 / math.pi * math.asin(rho / 2)
page.show('normal tau from rho', tau_norm, 3, near='arcsin')
page.show('normal rho_S from rho', rs_norm, 3, near='arcsin')
rhoB = pearson(B, Y); rhoBS = pearson(midranks(B), midranks(Y)); tauB = stats.kendalltau(B, Y).statistic
page.show('rho bmi sbp', rhoB, 3, near='body mass')
page.show('rho_S bmi sbp', rhoBS, 3, near='body mass')
page.show('tau bmi sbp', tauB, 3, near='body mass')
logB = np.log(B)
page.show('rho log bmi sbp', pearson(logB, Y), 3, near='logarithm')
for lo, hi in [(18, 39), (40, 59), (60, 80)]:
    m = (X >= lo) & (X <= hi)
    page.show(f'rho ages {lo}-{hi}', pearson(X[m], Y[m]), 3, near='aged')
    page.text(f'count {lo}-{hi}', f'{int(m.sum()):,}', near='aged')

# ---------------------------------------------------------------- 3. tests of zero correlation
print('3. tests')
t12 = r12 * math.sqrt(n - 2) / math.sqrt(1 - r12 ** 2)
p12 = 2 * stats.t.sf(abs(t12), n - 2)
page.show('t twelve', t12, 2, near='t =')
page.show('p twelve', p12, 3, near='p-value')
assert abs(p12 - stats.pearsonr(x, y).pvalue) < 1e-10
# Spearman null variance 1/(n-1): enumerate n = 5
for m in (4, 5):
    perms = list(itertools.permutations(range(1, m + 1)))
    vals = [pearson(range(1, m + 1), p) for p in perms]
    var = Fraction(round(np.mean(np.square(vals)) * (m - 1) * 10**9), 10**9)
    assert abs(float(var) - 1) < 1e-9, var
# Kendall null: exact distribution of S for n = 4, and Var(S) = n(n-1)(2n+5)/18
dist = {}
for p in itertools.permutations(range(4)):
    s = int(np.sum(pair_signs(p)))
    dist[s] = dist.get(s, 0) + 1
print('  S distribution n=4', sorted(dist.items()))
varS4 = Fraction(sum(c * s * s for s, c in dist.items()), 24)
assert varS4 == Fraction(4 * 3 * 13, 18), varS4
page.show('Var S n=4', varS4, 3, near='Var')
for m in (5, 6):
    acc = Fraction(0)
    for p in itertools.permutations(range(m)):
        acc += int(np.sum(pair_signs(p))) ** 2
    assert acc / math.factorial(m) == Fraction(m * (m - 1) * (2 * m + 5), 18)
varTau12 = Fraction(2 * (2 * n + 5), 9 * n * (n - 1))
zK = ta / math.sqrt(varTau12)
page.show('sd tau n=12', math.sqrt(varTau12), 3, near='standard deviation')
page.show('z Kendall', float(zK), 2, near='standard deviations')
zS = rs12 * math.sqrt(n - 1)
page.show('z Spearman', zS, 2, near='standard deviations')

# ---------------------------------------------------------------- 4. Fisher's z
print('4. Fisher z')


def r_density(r, rho_, n_):
    """Fisher (1915) density of r for a bivariate normal sample of size n_ (Fisher 1921, section 3)."""
    inner = integrate.quad(lambda t: (math.cosh(t) - rho_ * r) ** (-(n_ - 1)), 0, 40, limit=200)[0]
    return (n_ - 2) / math.pi * (1 - rho_ ** 2) ** ((n_ - 1) / 2) * (1 - r * r) ** ((n_ - 4) / 2) * inner


def r_moments_z(rho_, n_):
    f = lambda r: r_density(r, rho_, n_)  # noqa: E731
    tot = integrate.quad(f, -1, 1, limit=200)[0]
    m1 = integrate.quad(lambda r: math.atanh(r) * f(r), -1, 1, limit=200)[0]
    m2 = integrate.quad(lambda r: math.atanh(r) ** 2 * f(r), -1, 1, limit=200)[0]
    return tot, m1, m2 - m1 * m1


def z_coverage(rho_, n_, zc=1.959963984540054):
    zeta = math.atanh(rho_); h = zc / math.sqrt(n_ - 3)
    lo, hi = math.tanh(zeta - h), math.tanh(zeta + h)
    return integrate.quad(lambda r: r_density(r, rho_, n_), lo, hi, limit=200)[0]


# check the density against the t result at rho = 0
for rr in (0.1, 0.5):
    tt = rr * math.sqrt(10) / math.sqrt(1 - rr * rr)
    dens_t = stats.t.pdf(tt, 10) * math.sqrt(10) * (1 - rr * rr) ** -1.5
    assert abs(r_density(rr, 0.0, 12) - dens_t) < 1e-10
for rho_ in (0.0, 0.5, 0.9):
    tot, mz, vz = r_moments_z(rho_, 12)
    assert abs(tot - 1) < 1e-7
    page.show(f'var z n=12 rho={rho_}', vz, 4, near='Var')
    page.show(f'bias z n=12 rho={rho_}', mz - math.atanh(rho_), 4, near='E[z]')
    cov_ = z_coverage(rho_, 12)
    page.show(f'coverage n=12 rho={rho_}', cov_, 4, near='coverage')
    assert abs(cov_ - 0.95) < 0.0011            # 'within 0.0011 of 95% in every row'
    if rho_ != 0.5:
        assert abs(cov_ - 0.95) > 0.001             # so 'within 0.001' would be false
page.show('1/(n-3) n=12', Fraction(1, 9), 4, near='1/9')
mean_r = integrate.quad(lambda r: r * r_density(r, 0.9, 12), -1, 1, limit=200)[0]
page.show('E r rho .9 n12', mean_r, 3, near='mean of')
# Fisher's (1921, section 3) series for the second moment of z about zeta, n = 12, rho = 0.5
rh, m_ = 0.5, 11
ser = 1 / m_ * (1 + (8 - rh ** 2) / (4 * m_) + (88 - 9 * rh ** 2 - 9 * rh ** 4) / (24 * m_ ** 2))
page.show('Fisher series', ser, 4, near='series')
_, mz5, vz5 = r_moments_z(0.5, 12)
page.show('exact second moment about zeta', vz5 + (mz5 - math.atanh(0.5)) ** 2, 4, near='series')

# the twelve: z interval
z12 = math.atanh(r12); h12 = 1.959963984540054 / 3
page.show('z twelve', z12, 3, near='artanh')
page.show('z lo', math.tanh(z12 - h12), 3, near='interval')
page.show('z hi', math.tanh(z12 + h12), 3, near='interval')
page.show('half width z', h12, 3, section='Worked problems')
page.show('zeta hi', z12 + h12, 3, section='Worked problems')
page.show('zeta lo', z12 - h12, 3, section='Worked problems')

# limiting variance of r for the population (standardized age and pressure)
zx = (X - X.mean()) / X.std(); zy = (Y - Y.mean()) / Y.std()
w = zx * zy - rho / 2 * (zx ** 2 + zy ** 2)
avar = float(np.mean((w - w.mean()) ** 2))
page.show('avar r pop', avar, 3, near='limiting variance')
page.show('normal avar', (1 - rho ** 2) ** 2, 3, near='limiting variance')
ratio = avar / (1 - rho ** 2) ** 2
page.show('ratio', ratio, 3, near='ratio')
lim_cov = 2 * stats.norm.cdf(1.959963984540054 / math.sqrt(ratio)) - 1
page.show('limiting coverage', lim_cov, 3, near='limit')
m4 = {k: float(np.mean(v)) for k, v in {'x4': zx ** 4, 'y4': zy ** 4, 'x2y2': zx ** 2 * zy ** 2}.items()}
page.show('kurt age', m4['x4'], 2, near='fourth')
page.show('kurt sbp', m4['y4'], 2, near='fourth')
page.show('x2y2', m4['x2y2'], 2, near='fourth')
page.show('normal x2y2', 1 + 2 * rho ** 2, 2, near='fourth')
zb = (B - B.mean()) / B.std()
wb = zb * zy - rhoB / 2 * (zb ** 2 + zy ** 2)
ratioB = float(np.mean((wb - wb.mean()) ** 2)) / (1 - rhoB ** 2) ** 2
page.show('ratio bmi', ratioB, 3, near='body mass')
page.show('limiting coverage bmi', 2 * stats.norm.cdf(1.959963984540054 / math.sqrt(ratioB)) - 1, 3, near='body mass')
page.show('kurt bmi', float(np.mean(zb ** 4)), 2, near='fourth standardized')

# ---------------------------------------------------------------- 5. simulation
print('5. simulation (30 seeds x 10,000 samples per size)')
NREP = 10_000
results = {}
for k, m in enumerate((12, 50, 200)):
    covs = []
    for s in range(30):
        rng = np.random.default_rng(21_100_000 + 1000 * k + s)
        idx = rng.integers(0, len(X), size=(NREP, m))
        a = X[idx]; b = Y[idx]
        a = a - a.mean(axis=1, keepdims=True); b = b - b.mean(axis=1, keepdims=True)
        rr = np.einsum('ij,ij->i', a, b) / np.sqrt(np.einsum('ij,ij->i', a, a) * np.einsum('ij,ij->i', b, b))
        zz = np.arctanh(rr); hh = 1.959963984540054 / math.sqrt(m - 3)
        hit = np.abs(zz - math.atanh(rho)) <= hh
        covs.append(share(int(hit.sum()), NREP))
    med, q1, q3 = median_iqr(covs)
    results[m] = (med, q1, q3)
    page.show(f'cov n={m} median', med, 3, near='median')
    page.show(f'cov n={m} q1', q1, 3, near='median')
    page.show(f'cov n={m} q3', q3, 3, near='median')

# ---------------------------------------------------------------- 6. worked problems
print('6. worked problems')
# Problem 1: first six of the twelve
x6, y6 = x[:6], y[:6]
fx = [Fraction(int(a)) for a in x6]; fy = [Fraction(b).limit_denominator(3) for b in y6]
mx, my = sum(fx) / 6, sum(fy) / 6
Sxx = sum((a - mx) ** 2 for a in fx); Syy = sum((b - my) ** 2 for b in fy)
Sxy = sum((a - mx) * (b - my) for a, b in zip(fx, fy))
page.show('P1 mean x', mx, 3, section='Worked problems')
page.show('P1 mean y', my, 3, section='Worked problems')
page.show('P1 Sxx', Sxx, 2, section='Worked problems')
page.show('P1 Syy', Syy, 2, section='Worked problems')
page.show('P1 Sxy', Sxy, 2, section='Worked problems')
page.show('P1 r', pearson(x6, y6), 3, section='Worked problems')
page.show('P1 rs', pearson(midranks(x6), midranks(y6)), 3, section='Worked problems')
C6, D6, _, _, ta6, tb6, _ = kendall(x6, y6)
page.show('P1 C', C6, 0, section='Worked problems', near='concordant')
page.show('P1 D', D6, 0, section='Worked problems', near='discordant')
page.show('P1 tau', ta6, 3, section='Worked problems')
print('  six adults', list(zip(x6, np.round(y6, 2))), 'ranks', midranks(x6), midranks(y6))
# Problem 3: n = 12 Kendall exact P(S >= observed)? (n = 4 distribution shown in text)
# ---- review round: tau-a of the population, one-sided Kendall p for n = 4, pop correlation of the 5,247
def tau_a_pop(a, b, chunk=400):
    a = np.asarray(a, float); b = np.asarray(b, float); m = len(a); tot = 0
    for i0 in range(0, m, chunk):
        sa = np.sign(a[None, :] - a[i0:i0 + chunk, None]); sb = np.sign(b[None, :] - b[i0:i0 + chunk, None])
        tot += int(np.sum(sa * sb))
    return Fraction(tot, m * (m - 1))         # ordered pairs counted twice in both numerator and denominator


ta_pop = tau_a_pop(X, Y)
page.show('tau_a pop', ta_pop, 3, near='tau_b')
page.show('tau_b pop again', tauP, 3, near='tau_b')
assert dist[6] == 1
page.show('one-sided p n=4', Fraction(1, 24), 3, section='Worked problems')
import statdata as _sd  # noqa: E402
s_all, a_all = _sd.nhanes_sbp()
page.show('rho 5,247', np.corrcoef(a_all, s_all)[0, 1], 4, near='5,247')
page.text('n 5,247', '5,247', near='0.4866')
# the mixed fourth moment that the non-normal paragraph names
page.show('E[X*2Y*2] again', m4['x2y2'], 2, near='mixed')
page.done()
