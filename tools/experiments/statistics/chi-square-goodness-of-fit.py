"""Numbers for the library article 'The Chi-Square Goodness-of-Fit Test' (chi-square-goodness-of-fit).

System Python (pandas for the NHANES loaders, NumPy, SciPy). About two minutes.

1. The running sample: 200 adults aged 60 and over drawn from the NHANES 2017-2018 adults
   (seed 51003), self-rated health against the shares of all 5,242 adults: O, E, X^2, G^2,
   p-values, the contributions and the bounds G^2 between X^2/(1 + eps) and X^2/(1 - eps).
2. Two categories (fair or poor against the rest): X^2 = z^2.
3. The null distribution by simulation: multinomial samples of 200 with the null shares,
   30 seeds 5,100,000 + s, 10,000 samples each: rejection rates of X^2 and G^2 at 5%.
4. Exact sizes for small samples by enumerating every possible table (n = 10, 20, 40).
5. Power at the true shares of the older adults: the noncentral chi-squared approximation
   against simulation (30 seeds 5,200,000 + s, 10,000 samples), and the sample size for 80%.
6. Estimated parameters: Bortkiewicz's horse kicks grouped as 0, 1, 2, 3 or more; the grouped
   and the raw-data maximum likelihood estimates; simulated rejection rates with the parameter
   known, estimated from the cells, estimated from the raw counts (30 seeds 5,300,000 + s,
   10,000 samples); the same for a normal model with mean and variance estimated from the raw
   data (30 seeds 5,400,000 + s).
7. Worked problems.
"""
import sys
from fractions import Fraction
from math import comb, exp, factorial, lgamma, log, sqrt
from pathlib import Path

import numpy as np
from scipy import optimize, stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdadata as cd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('chi-square-goodness-of-fit', allow_missing='--draft' in sys.argv)
show = page.show

# ---- 1. the running sample ---------------------------------------------------------------
h, a = cd.health_age()
pop = cd.crosstab(h, a, 5, 3)
counts_all = pop.sum(1)
assert counts_all.tolist() == [603, 1376, 1959, 1095, 209]
N_all = int(counts_all.sum())
pi0 = counts_all / N_all
old_counts = pop[:, 2]
assert old_counts.tolist() == [141, 452, 733, 485, 112] and old_counts.sum() == 1923
pi_old = old_counts / old_counts.sum()

old = np.where(a == 2)[0]
n = 200
idx = old[cd.sample_rows(len(old), n, 51003)]
O = np.bincount(h[idx], minlength=5)
assert O.tolist() == [7, 46, 88, 50, 9]
E = n * pi0
X2 = cd.pearson(O, E)
G2 = cd.g2(O, E)
pX = stats.chi2.sf(X2, 4)
pG = stats.chi2.sf(G2, 4)
print('1. running sample')
for j in range(5):
    show(f'pi0 {cd.HEALTH[j]}', pi0[j], 4)
    show(f'E {cd.HEALTH[j]}', E[j], 2)
    show(f'contribution {cd.HEALTH[j]}', (O[j] - E[j]) ** 2 / E[j], 3)
    show(f'Pearson residual {cd.HEALTH[j]}', (O[j] - E[j]) / sqrt(E[j]), 2)
    show(f'pi_old {cd.HEALTH[j]}', pi_old[j], 4)
show('X2', X2, 3)
show('pX', pX, 4)
show('G2', G2, 3)
show('pG', pG, 4)
chi_crit = stats.chi2.ppf(0.95, 4)
show('chi2 4 0.95', chi_crit, 3)
eps = float(np.max(np.abs(O / E - 1)))
show('eps', eps, 3)
show('lower bound', X2 / (1 + eps), 2)
show('upper bound', X2 / (1 - eps), 2)
assert X2 / (1 + eps) <= G2 <= X2 / (1 - eps)
# divergence form of G2
phat = O / n
D = float(np.sum(phat * np.log(phat / pi0)))
assert abs(2 * n * D - G2) < 1e-9
show('D nats', D, 4)
show('share excellent, percent', 100 * pi0[0], 2)
assert (O[0] - E[0]) ** 2 / E[0] / X2 > 2 / 3          # "Two thirds of the statistic"
fpc = Fraction(1923 - 200, 1923 - 1)
assert Fraction(89, 100) < fpc < Fraction(9, 10)        # "a little under 0.9"
show('fpc numerator', 1723, 0, near='finite population correction')
show('fpc denominator', 1922, 0, near='finite population correction')
assert abs(max(abs(O / E - 1)) - abs(O[0] / E[0] - 1)) < 1e-15 and abs(O[0] / E[0] - 1) > 0.69  # "70% below"
# the exact identity E[X2] = k - 1 checked by enumeration at n = 10 (below, section 4)

assert round(O[2] - E[2]) == 13 and round(E[0] - O[0]) == 16 and abs(E[1] - O[1] - 6.5) < 0.01  # merge example

# ---- 2. two categories -------------------------------------------------------------------
print('2. two categories')
x2 = int(O[3] + O[4])
p02 = (counts_all[3] + counts_all[4]) / N_all
show('fair or poor count', x2, 0)
show('p0 fair/poor', p02, 4)
show('E fair/poor', n * p02, 2)
z = (x2 - n * p02) / sqrt(n * p02 * (1 - p02))
X2_2 = (x2 - n * p02) ** 2 / (n * p02) + ((n - x2) - n * (1 - p02)) ** 2 / (n * (1 - p02))
assert abs(z * z - X2_2) < 1e-12
show('z two', z, 3)
show('X2 two', X2_2, 3)
show('p two', stats.chi2.sf(X2_2, 1), 4)

# ---- 3. the null distribution by simulation ----------------------------------------------
print('3. null simulation (n = 200, null shares)')
reps = 10_000
rejX, rejG, meanX = [], [], []
for s in range(30):
    rng = np.random.default_rng(5_100_000 + s)
    sims = rng.multinomial(n, pi0, size=reps)
    Ex = n * pi0
    xs = ((sims - Ex) ** 2 / Ex).sum(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        gs = 2 * np.where(sims > 0, sims * np.log(sims / Ex), 0).sum(1)
    rejX.append(int((xs > chi_crit).sum()))
    rejG.append(int((gs > chi_crit).sum()))
    meanX.append(float(xs.mean()))
mX, qX1, qX3 = cd.median_iqr(rejX, reps)
mG, qG1, qG3 = cd.median_iqr(rejG, reps)
show('sim rej X2 median', mX, 4)
show('sim rej X2 q1', qX1, 4)
show('sim rej X2 q3', qX3, 4)
show('sim rej G2 median', mG, 4)
show('sim rej G2 q1', qG1, 4)
show('sim rej G2 q3', qG3, 4)
show('sim mean X2 median', float(np.median(meanX)), 3)

# ---- 4. exact sizes by enumeration -------------------------------------------------------
print('4. exact sizes')
exact = {}
for m in (10, 20, 40):
    C = cd.compositions(m, 5)
    lp = cd.multinomial_logpmf(C, pi0)
    pr = np.exp(lp)
    assert abs(pr.sum() - 1) < 1e-9
    Em = m * pi0
    xs = ((C - Em) ** 2 / Em).sum(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        gs = 2 * np.where(C > 0, C * np.log(C / Em), 0).sum(1)
    assert abs(float(pr @ xs) - 4) < 1e-9          # E[X2] = k - 1 exactly
    sx = float(pr[xs > chi_crit].sum())
    sg = float(pr[gs > chi_crit].sum())
    exact[m] = (sx, sg)
    show(f'tables n={m}', len(C), 0)
    show(f'exact size X2 n={m}', sx, 4)
    show(f'exact size G2 n={m}', sg, 4)
    show(f'smallest E n={m}', Em.min(), 2)

# ---- 5. power ----------------------------------------------------------------------------
print('5. power at the older adults shares')
w2 = float(np.sum((pi_old - pi0) ** 2 / pi0))
show('w2 (chi-square distance)', w2, 4)
lam = n * w2
show('lambda n=200', lam, 2)
pw_approx = stats.ncx2.sf(chi_crit, 4, lam)
show('power approx n=200', pw_approx, 3)
pw = []
for s in range(30):
    rng = np.random.default_rng(5_200_000 + s)
    sims = rng.multinomial(n, pi_old, size=reps)
    Ex = n * pi0
    xs = ((sims - Ex) ** 2 / Ex).sum(1)
    pw.append(int((xs > chi_crit).sum()))
mp, qp1, qp3 = cd.median_iqr(pw, reps)
show('power sim median', mp, 4)
show('power sim q1', qp1, 4)
show('power sim q3', qp3, 4)
lam80 = optimize.brentq(lambda L: stats.ncx2.sf(chi_crit, 4, L) - 0.8, 0.1, 100)
show('lambda for 80%', lam80, 2)
n80 = lam80 / w2
show('n for 80%', n80, 1)
n80i = int(np.ceil(n80))
show('n for 80% rounded', n80i, 0)
pw80 = []
for s in range(30):
    rng = np.random.default_rng(5_250_000 + s)
    sims = rng.multinomial(n80i, pi_old, size=reps)
    Ex = n80i * pi0
    xs = ((sims - Ex) ** 2 / Ex).sum(1)
    pw80.append(int((xs > chi_crit).sum()))
m80, q801, q803 = cd.median_iqr(pw80, reps)
show('power sim at n80 median', m80, 4)
# noncentrality from the sample, and the mean of the noncentral law
show('mean of chi2_4(lambda)', 4 + lam, 2)

# ---- 6. estimated parameters -------------------------------------------------------------
print('6. horse kicks')
kicks = np.array([109, 65, 22, 3, 1])
nk = int(kicks.sum())
tot = int((np.arange(5) * kicks).sum())
assert nk == 200 and tot == 122
Ok = np.array([109, 65, 22, 4])   # 0, 1, 2, 3 or more


def pois_cells(lmb):
    """Cell probabilities of 0, 1, 2, 3 or more under the Poisson; lmb a number or an array."""
    lmb = np.asarray(lmb, float)
    e = np.exp(-lmb)
    p0, p1, p2 = e, lmb * e, lmb ** 2 / 2 * e
    return np.stack([p0, p1, p2, 1 - p0 - p1 - p2], axis=-1)


lam_raw = tot / nk
lam_grp = optimize.minimize_scalar(lambda L: -np.sum(Ok * np.log(pois_cells(L))), bounds=(0.3, 1.2),
                                   method='bounded', options={'xatol': 1e-12}).x
show('lambda raw', lam_raw, 2)
show('lambda grouped', lam_grp, 4)
for name, L in (('raw', lam_raw), ('grouped', lam_grp)):
    Ek = nk * pois_cells(L)
    for j in range(4):
        if name == 'grouped':
            show(f'E kicks {name} {j}', Ek[j], 2)
    xk = cd.pearson(Ok, Ek)
    show(f'X2 kicks {name}', xk, 3)
    show(f'p kicks {name} df2', stats.chi2.sf(xk, 2), 3)
    print(f'  G2 kicks {name}: {cd.g2(Ok, Ek):.3f}')
# score equation check for the grouped estimate: sum O_j d/dl ln pi_j = 0
eps_ = 1e-6
dl = (np.log(pois_cells(lam_grp + eps_)) - np.log(pois_cells(lam_grp - eps_))) / (2 * eps_)
assert abs(np.sum(Ok * dl)) < 1e-4
# all fourteen corps
k14 = np.array([144, 91, 32, 11, 2])
n14 = int(k14.sum())
t14 = int((np.arange(5) * k14).sum())
assert n14 == 280 and t14 == 196
O14 = np.array([144, 91, 32, 13])
l14 = optimize.minimize_scalar(lambda L: -np.sum(O14 * np.log(pois_cells(L))), bounds=(0.3, 1.5),
                               method='bounded', options={'xatol': 1e-12}).x
E14 = n14 * pois_cells(l14)
x14 = cd.pearson(O14, E14)
show('lambda grouped 14', l14, 4)
for j in range(4):
    show(f'E14 {j}', E14[j], 2)
show('X2 14', x14, 3)
show('p 14', stats.chi2.sf(x14, 2), 3)

print('6b. simulation of the three ways to fill in lambda')
crit2 = stats.chi2.ppf(0.95, 2)
crit3 = stats.chi2.ppf(0.95, 3)
print(f'  chi2 2 0.95: {crit2:.3f}')
show('chi2 3 0.95', crit3, 3)
grid = np.linspace(0.3, 1.0, 1401)
cells_grid = pois_cells(grid)
logcells = np.log(cells_grid)


def grouped_mle(table):
    """Grouped-data MLE: a grid search refined by Newton steps on the score (vectorized)."""
    ll = table @ logcells.T
    L = grid[np.argmax(ll, axis=1)]
    for _ in range(30):
        e = 1e-6
        f = lambda x: (table * np.log(pois_cells(x))).sum(1)  # noqa: E731
        d1 = (f(L + e) - f(L - e)) / (2 * e)
        d2 = (f(L + e) - 2 * f(L) + f(L - e)) / (e * e)
        step = d1 / d2
        L = L - step
        if np.max(np.abs(step)) < 1e-10:
            break
    return L


sim_reps = 10_000
r_known, r_grp, r_raw, r_raw3 = [], [], [], []
for s in range(30):
    rng = np.random.default_rng(5_300_000 + s)
    x = rng.poisson(0.61, size=(sim_reps, 200))
    tab = np.stack([(x == 0).sum(1), (x == 1).sum(1), (x == 2).sum(1), (x >= 3).sum(1)], axis=1)
    Ekn = 200 * pois_cells(0.61)
    xk = ((tab - Ekn) ** 2 / Ekn).sum(1)
    Lr = x.mean(1)
    Er = 200 * pois_cells(Lr)
    xr = ((tab - Er) ** 2 / Er).sum(1)
    Lg = grouped_mle(tab)
    Eg = 200 * pois_cells(Lg)
    xg = ((tab - Eg) ** 2 / Eg).sum(1)
    r_known.append(int((xk > crit3).sum()))
    r_grp.append(int((xg > crit2).sum()))
    r_raw.append(int((xr > crit2).sum()))
    r_raw3.append(int((xr > crit3).sum()))
for name, rr in (('known df3', r_known), ('grouped df2', r_grp), ('raw df2', r_raw), ('raw df3', r_raw3)):
    m_, q1_, q3_ = cd.median_iqr(rr, sim_reps)
    show(f'poisson {name} median', m_, 4)
    show(f'poisson {name} q1', q1_, 4)
    show(f'poisson {name} q3', q3_, 4)

print('6c. normal model, mean and variance from the raw data')
cuts = stats.norm.ppf(np.arange(1, 8) / 8)      # 8 cells, equally likely at the true values
nn = 200
crit5 = stats.chi2.ppf(0.95, 5)
crit7 = stats.chi2.ppf(0.95, 7)
print(f'  chi2 5 0.95: {crit5:.3f}')
r_n5, r_n7 = [], []
for s in range(30):
    rng = np.random.default_rng(5_400_000 + s)
    x = rng.standard_normal((sim_reps, nn))
    cell = np.searchsorted(cuts, x)
    tab = (cell[..., None] == np.arange(8)).sum(1)
    mu = x.mean(1)
    sd = x.std(1)          # divisor n: the maximum likelihood estimate
    edges = np.concatenate([[-np.inf], cuts, [np.inf]])
    cdf = stats.norm.cdf((edges[None, :] - mu[:, None]) / sd[:, None])
    Ec = nn * np.diff(cdf, axis=1)
    xs = ((tab - Ec) ** 2 / Ec).sum(1)
    r_n5.append(int((xs > crit5).sum()))
    r_n7.append(int((xs > crit7).sum()))
for name, rr in (('normal raw df5', r_n5), ('normal raw df7', r_n7)):
    m_, q1_, q3_ = cd.median_iqr(rr, sim_reps)
    show(f'{name} median', m_, 4)
    show(f'{name} q1', q1_, 4)
    show(f'{name} q3', q3_, 4)

# ---- 7. worked problems ------------------------------------------------------------------
print('7. worked problems')
# Problem 2: exact multinomial test on a small sample of older adults (seed 51020, n = 20)
idx20 = old[cd.sample_rows(len(old), 20, 51020)]
O20 = np.bincount(h[idx20], minlength=5)
print('  O20 =', O20.tolist())
C = cd.compositions(20, 5)
pr = np.exp(cd.multinomial_logpmf(C, pi0))
p_obs = float(np.exp(cd.multinomial_logpmf(O20, pi0)))
E20 = 20 * pi0
x20 = cd.pearson(O20, E20)
xs = ((C - E20) ** 2 / E20).sum(1)
p_exact_prob = float(pr[pr <= p_obs * (1 + 1e-9)].sum())
p_exact_x2 = float(pr[xs >= x20 - 1e-9].sum())
show('P20 observed table', p_obs, 6)
show('X2 n=20', x20, 3)
show('p chi2 n=20', stats.chi2.sf(x20, 4), 4)
show('p exact by probability', p_exact_prob, 4)
show('p exact by X2', p_exact_x2, 4)
show('number of tables n=20', len(C), 0)
for j in range(5):
    show(f'E20 {j}', E20[j], 2)
O20_list = O20.tolist()

# Problem 3: Mendel-style fully specified 1:2:1 example is not used; instead the horse kicks with
# lambda known in advance (0.7, the all-corps mean) against the ten corps.
Ek07 = 200 * pois_cells(0.7)
x07 = cd.pearson(Ok, Ek07)
for j in range(4):
    show(f'P lambda 0.7 {j}', pois_cells(0.7)[j], 4)
for j in range(4):
    show(f'E lambda 0.7 {j}', Ek07[j], 2)
show('X2 lambda 0.7', x07, 3)
show('p lambda 0.7 df3', stats.chi2.sf(x07, 3), 3)
z07 = (122 - 200 * 0.7) / sqrt(200 * 0.7)
show('score z lambda 0.7', z07, 2, near='sqrt{140}')
show('score p lambda 0.7', 2 * stats.norm.sf(abs(z07)), 3, near='sqrt{140}')
assert 196 - 122 == 74 and abs(196 / 280 - 0.7) < 1e-15

# Problem 4: power of the two-category test at the true share of the older adults
p_true2 = (old_counts[3] + old_counts[4]) / old_counts.sum()
show('true fair/poor share older', p_true2, 4)
lam2 = n * (p_true2 - p02) ** 2 / (p02 * (1 - p02))
show('lambda two', lam2, 3)
crit1 = stats.chi2.ppf(0.95, 1)
show('power two approx', stats.ncx2.sf(crit1, 1, lam2), 3)
xs_ = np.arange(n + 1)
zs_ = (xs_ - n * p02) ** 2 / (n * p02 * (1 - p02))
exact_pw2 = float(stats.binom.pmf(xs_, n, p_true2)[zs_ > crit1].sum())
show('power two exact', exact_pw2, 3)

# Problem 1: covariance of the counts, checked by exact enumeration for n = 4, k = 3
C4 = cd.compositions(4, 3)
pp = np.array([0.5, 0.3, 0.2])
pr4 = np.exp(cd.multinomial_logpmf(C4, pp))
mean4 = pr4 @ C4
cov4 = (C4 - mean4).T @ ((C4 - mean4) * pr4[:, None])
assert np.allclose(mean4, 4 * pp)
assert np.allclose(cov4, 4 * (np.diag(pp) - np.outer(pp, pp)))
show('cov12 n=4', cov4[0, 1], 2)
show('tables n=4 k=3', len(C4), 0, near='possible tables of four observations')
v12 = cov4[0, 0] + cov4[1, 1] + 2 * cov4[0, 1]
assert abs(v12 - cov4[2, 2]) < 1e-12
show('Var(O1+O2)', v12, 2, near='Var}(4 - O_3)')
show('gap exact vs chi2 n=20', stats.chi2.sf(x20, 4) - p_exact_x2, 3, near='differs from it by')

page.done()
