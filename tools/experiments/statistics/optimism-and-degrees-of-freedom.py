"""Numbers for the library article `optimism-and-degrees-of-freedom` (Optimism and Effective Degrees
of Freedom), statistics collection, unit Prediction Error and Model Choice.

System Python (NumPy, SciPy, pandas through ../applied-statistics/descdata.py, scikit-learn only to
load the diabetes data). About 5 to 10 seconds. Run from the repository root:

    python tools/experiments/statistics/optimism-and-degrees-of-freedom.py [--draft]

Sections:
1. The population: the 5,176 NHANES 2017-2018 adults of lmdata.nhanes_lm() (systolic pressure
   and age). Within each of the 63 ages (18 to 80, 80 top-coded) the population mean f(a) and
   variance sigma^2(a) (divisor N_a) define a fixed-X model: a fresh response at age a is drawn
   at random from the adults of that age.
2. Polynomial fits by age, n = 50, degrees 0 to 6 (p = 1 to 7 coefficients). For each of 30 seeds
   (23,000,000 + s, s = 1..30) a sample of 50 adults fixes the ages; 4,000 response vectors are
   drawn from the age strata; the simulated optimism (mean of Err_in - err) is compared with the
   exact (2/n) sum h_ii sigma_i^2 (Theorem 2) and with 2 p sigmabar^2 / n; Cp with sigma-hat^2
   from the degree-6 fit is compared with Err_in.
3. The first seed's sample with its own measured pressures: err and Cp by degree.
4. Ridge regression on the diabetes data (inputs standardized with divisor n, kappa = lambda/n as
   in ridge-and-lasso-regression): df(kappa) = 1 + sum d_j^2/(d_j^2 + lambda), Cp(kappa) with
   sigma-hat^2 = RSS_10/431, its minimizer against leave-one-out and GCV; a covariance check of
   df at the Cp choice (30 seeds 24,000,000 + s, 1,000 responses each, truth = least-squares fit,
   sigma = s).
5. Soft and hard thresholding of one normal observation: exact degrees of freedom (Stein's lemma
   and the jump term) and a simulation check (30 seeds 25,000,000 + s, 200,000 draws each).
6. Selection: the best one of m pure-noise inputs (orthonormal design), exact df of the chosen fit.
7. Worked problems.
"""
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy import stats, optimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data-science'))
import lmdata  # noqa: E402
import dsdata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('optimism-and-degrees-of-freedom', allow_missing=('--draft' in sys.argv))


def med_iqr(a):
    a = np.asarray(a, dtype=float)
    return float(np.median(a)), float(np.percentile(a, 25)), float(np.percentile(a, 75))


def show3(label, a, places, near=None, section=None):
    m, lo, hi = med_iqr(a)
    page.show(label + ' median', m, places, near=near, section=section)
    page.show(label + ' q1', lo, places, near=near, section=section)
    page.show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


# ---------------------------------------------------------------- 1. population
pop = lmdata.nhanes_lm()
AGE = pop.age.to_numpy(dtype=int)
SBP = pop.sbp.to_numpy(dtype=float)
N = len(pop)
assert N == 5176
ages = np.unique(AGE)
assert len(ages) == 63 and ages[0] == 18 and ages[-1] == 80
strata = {a: SBP[AGE == a] for a in ages}
fmean = {a: float(np.mean(v)) for a, v in strata.items()}
fvar = {a: float(np.mean((v - np.mean(v)) ** 2)) for a, v in strata.items()}
within = math.fsum((SBP[i] - fmean[AGE[i]]) ** 2 for i in range(N)) / N
page.show('population N', N, 0, near='adults')
page.show('within-age variance', within, 2, near='within')
page.show('var at 18', fvar[18], 0, near='18')
page.show('var at 80', fvar[80], 0, near='80')
page.show('sd at 18', math.sqrt(fvar[18]), 1, near='18')
page.show('sd at 80', math.sqrt(fvar[80]), 1, near='80')
page.show('mean at 18', fmean[18], 1, near='18')
page.show('mean at 80', fmean[80], 1, near='80')

AC, AS = 49.0, 18.0          # centring and scaling of age for the polynomial columns


def poly_design(a, deg):
    z = (np.asarray(a, dtype=float) - AC) / AS
    return np.vander(z, deg + 1, increasing=True)


def hat(X):
    Q, _ = np.linalg.qr(X)
    return Q @ Q.T


# ---------------------------------------------------------------- 2. simulation
NS, R, DEGS = 50, 4000, list(range(0, 7))
SEEDS = [23_000_000 + s for s in range(1, 31)]
sim = {d: [] for d in DEGS}
exa = {d: [] for d in DEGS}
hom = {d: [] for d in DEGS}
ratio = {d: [] for d in DEGS}
zsc = {d: [] for d in DEGS}
cpbias = {d: [] for d in DEGS}
errin_mean = {d: [] for d in DEGS}
err_mean = {d: [] for d in DEGS}
first_sample = None
s2mean, sbar2s = [], []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    idx = rng.choice(N, size=NS, replace=False)
    a = AGE[idx]
    if first_sample is None:
        first_sample = idx
    fi = np.array([fmean[x] for x in a])
    vi = np.array([fvar[x] for x in a])
    Y = np.empty((R, NS))
    for i, x in enumerate(a):
        v = strata[x]
        Y[:, i] = v[rng.integers(0, len(v), size=R)]
    Hfull = hat(poly_design(a, 6))
    s2 = np.sum((Y - Y @ Hfull) ** 2, axis=1) / (NS - 7)       # sigma-hat^2 from degree 6
    sbar2 = float(np.mean(vi))
    s2mean.append(float(np.mean(s2)))
    sbar2s.append(sbar2)
    for d in DEGS:
        H = hat(poly_design(a, d))
        p = d + 1
        Yh = Y @ H
        err = np.mean((Y - Yh) ** 2, axis=1)
        errin = np.mean(vi + (fi - Yh) ** 2, axis=1)
        o = errin - err
        ex = 2.0 / NS * float(np.diag(H) @ vi)
        sim[d].append(float(np.mean(o)))
        exa[d].append(ex)
        hom[d].append(2.0 * p * sbar2 / NS)
        ratio[d].append(float(np.mean(o)) / ex)
        zsc[d].append((float(np.mean(o)) - ex) / (float(np.std(o, ddof=1)) / math.sqrt(R)))
        cp = err + 2.0 * p * s2 / NS
        cpbias[d].append(float(np.mean(cp - errin)))
        errin_mean[d].append(float(np.mean(errin)))
        err_mean[d].append(float(np.mean(err)))

print('== simulation (median over 30 seeds)')
for d in DEGS:
    print(d, [round(x, 2) for x in med_iqr(sim[d])], [round(x, 2) for x in med_iqr(exa[d])],
          [round(x, 2) for x in med_iqr(hom[d])], round(float(np.median(ratio[d])), 3),
          round(float(np.median(cpbias[d])), 2), round(float(np.median(zsc[d])), 2))
SEC = 'Polynomial fits to blood pressure by age'
for d in DEGS:
    lab = f'degree {d} |'
    page.show(f'sim opt d{d}', float(np.median(sim[d])), 2, near=lab, window=120)
    page.show(f'exact opt d{d}', float(np.median(exa[d])), 2, near=lab, window=120)
    page.show(f'hom opt d{d}', float(np.median(hom[d])), 2, near=lab, window=120)
    page.show(f'cp bias d{d}', float(np.median(cpbias[d])), 2, near=lab, window=120)
show3('sim opt d6', sim[6], 2, near='degree 6')
show3('exact opt d6', exa[6], 2, near='degree 6')
allz = np.concatenate([np.asarray(zsc[d]) for d in DEGS])
n_within2 = int(np.sum(np.abs(allz) <= 2))
page.show('z within 2', n_within2, 0, near='within two')
page.show('z total', len(allz), 0, near='within two')
r6 = med_iqr(np.asarray(exa[6]) / np.asarray(hom[6]))
page.show('exact/hom d6 median', r6[0], 2, near='ratio')
page.show('exact/hom d6 q1', r6[1], 2, near='ratio')
page.show('exact/hom d6 q3', r6[2], 2, near='ratio')
page.show('R', R, 0, near='response vectors')
gap = med_iqr(np.asarray(s2mean) - np.asarray(sbar2s))
print('E sigma-hat^2 - sigmabar^2', gap)
page.show('s2 gap median', gap[0], 1, near='exceeded')
page.show('sbar2 median', float(np.median(sbar2s)), 1, near='bar')

# ---------------------------------------------------------------- 3. one real sample
a1 = AGE[first_sample]
y1 = SBP[first_sample]
page.show('first sample min age', int(a1.min()), 0, near='youngest')
page.show('first sample max age', int(a1.max()), 0, near='oldest')
H6 = hat(poly_design(a1, 6))
s2_1 = float(np.sum((y1 - H6 @ y1) ** 2)) / (NS - 7)
page.show('sigma-hat^2 sample', s2_1, 1, near='sigma')
print('== one sample')
cps = {}
for d in DEGS:
    H = hat(poly_design(a1, d))
    e = float(np.mean((y1 - H @ y1) ** 2))
    cps[d] = e + 2 * (d + 1) * s2_1 / NS
    print(d, round(e, 1), round(cps[d], 1))
    page.show(f'sample err d{d}', e, 1, near=f'| {d} |', window=80)
    page.show(f'sample Cp d{d}', cps[d], 1, near=f'| {d} |', window=80)
best = min(cps, key=cps.get)
assert best == 1, best
errs = {d: float(np.mean((y1 - hat(poly_design(a1, d)) @ y1) ** 2)) for d in DEGS}
page.show('cost per coefficient', 2 * s2_1 / NS, 2, near='costs')
page.show('drop line to d6', errs[1] - errs[6], 1, near='falls by')
page.show('cost of five', 5 * 2 * s2_1 / NS, 1, near='five more')
page.show('drop line to d6 (sim section)', errs[1] - errs[6], 1, near='opening')
d61 = float(np.median(np.asarray(exa[6]) - np.asarray(exa[1])))
incs = [float(np.median(exa[d + 1])) - float(np.median(exa[d])) for d in range(6)]
print('per-column increments of median exact optimism', [round(x, 2) for x in incs])
page.show('min increment', min(incs), 2, near='per added column')
page.show('max increment', max(incs), 2, near='per added column')
page.show('min increment (summary)', min(incs), 2, near='per coefficient')
page.show('max increment (summary)', max(incs), 2, near='per coefficient')
vi1 = np.array([fvar[x] for x in a1])
rise1 = 2.0 / NS * float((np.diag(hat(poly_design(a1, 6))) - np.diag(hat(poly_design(a1, 1)))) @ vi1)
page.show('exact optimism rise, opening sample', rise1, 2, near='rises by')
share = float(np.median(cpbias[6])) / float(np.median(exa[6]))
page.show('cp bias share d6', 100 * share, 1, near='exact optimism')

# ---------------------------------------------------------------- 4. ridge on the diabetes data
Xraw, yraw, _ = dsdata.diabetes()
n, P = Xraw.shape
assert (n, P) == (442, 10)
Xs = (Xraw - Xraw.mean(0)) / Xraw.std(0)
yc = yraw - yraw.mean()
U, dsv, Vt = np.linalg.svd(Xs, full_matrices=False)
d2 = dsv ** 2
A10 = np.column_stack([np.ones(n), Xraw])
b10 = np.linalg.lstsq(A10, yraw, rcond=None)[0]
rss10 = float(np.sum((yraw - A10 @ b10) ** 2))
s2d = rss10 / (n - 11)
page.show('rss10', rss10, 0, near='431')
page.show('sigma2 diabetes', s2d, 1, near='431')
uy = U.T @ yc


def ridge_parts(kappa):
    lam = kappa * n
    f = d2 / (d2 + lam)
    fit = U @ (f * uy)
    rss = float(np.sum((yc - fit) ** 2))
    df = 1.0 + float(np.sum(f))
    Sdiag = 1.0 / n + np.sum((U ** 2) * f, axis=1)
    return rss, df, Sdiag, fit


def cp(kappa):
    rss, df, _, _ = ridge_parts(kappa)
    return rss / n + 2 * df * s2d / n


def loo(kappa):
    rss, df, Sd, fit = ridge_parts(kappa)
    r = (yc - fit) / (1 - Sd)
    return float(np.mean(r ** 2))


def gcv(kappa):
    rss, df, _, _ = ridge_parts(kappa)
    return rss / n / (1 - df / n) ** 2


def argmin(fun):
    grid = np.exp(np.linspace(math.log(1e-5), math.log(10), 141))
    vals = [fun(k) for k in grid]
    j = int(np.argmin(vals))
    lo, hi = grid[max(j - 1, 0)], grid[min(j + 1, len(grid) - 1)]
    res = optimize.minimize_scalar(lambda t: fun(math.exp(t)), bounds=(math.log(lo), math.log(hi)),
                                   method='bounded', options={'xatol': 1e-10})
    return math.exp(res.x)


k_cp, k_loo, k_gcv = argmin(cp), argmin(loo), argmin(gcv)
print('== ridge', k_cp, k_loo, k_gcv, ridge_parts(k_cp)[1], cp(k_cp), cp(0.0), loo(k_loo), gcv(k_gcv))
page.show('kappa Cp', k_cp, 4, near='kappa')
page.show('kappa loo', k_loo, 4, near='leave-one-out')
page.show('kappa gcv', k_gcv, 4, near='generalized')
page.show('df at kappa Cp', ridge_parts(k_cp)[1], 2, near='degrees of freedom')
page.show('Cp min', cp(k_cp), 1, near='C_p')
page.show('Cp LS', cp(0.0), 1, near='least squares')
for kap in [0.01, 0.1, 1.0, 10.0]:
    rss, df, _, _ = ridge_parts(kap)
    page.show(f'df kappa {kap}', df, 2, near=f'| {kap:g} |', window=60)
    page.show(f'Cp kappa {kap}', cp(kap), 1, near=f'| {kap:g} |', window=60)
    page.show(f'err kappa {kap}', rss / n, 1, near=f'| {kap:g} |', window=60)
rss0, df0, _, _ = ridge_parts(0.0)
assert abs(df0 - 11) < 1e-9
page.show('err kappa 0', rss0 / n, 1, near='| 0 |', window=60)
page.show('Cp kappa 0', cp(0.0), 1, near='| 0 |', window=60)
assert abs(cp(0.0) - (rss10 / n + 22 * s2d / n)) < 1e-6

# covariance check of df at the Cp choice
mu_true = A10 @ b10
sig = math.sqrt(s2d)
lamc = k_cp * n
fc = d2 / (d2 + lamc)
df_cov = []
for s in range(1, 31):
    rng = np.random.default_rng(24_000_000 + s)
    E = rng.standard_normal((1000, n)) * sig
    Ys = mu_true + E
    Yc = Ys - Ys.mean(1, keepdims=True)
    fits = (Yc @ U) * fc @ U.T + Ys.mean(1, keepdims=True)
    # sum_i Cov(yhat_i, y_i) / sigma^2 estimated by sum_i mean((yhat_i - mean)(y_i - mu_i))
    cov = np.sum(np.mean((fits - fits.mean(0)) * E, axis=0)) / s2d
    df_cov.append(float(cov))
show3('df cov', df_cov, 2, near='covariance')

# ---------------------------------------------------------------- 5. thresholding
LAM = 2.0
phi = stats.norm.pdf
Phi = stats.norm.cdf


def df_soft(mu, lam=LAM):
    return Phi(-lam - mu) + 1 - Phi(lam - mu)


def df_hard(mu, lam=LAM):
    return df_soft(mu, lam) + lam * (phi(lam - mu) + phi(lam + mu))


print('== thresholding')
for mu in [0.0, 1.0, 2.0, 3.0, 5.0]:
    print(mu, round(df_soft(mu), 4), round(df_hard(mu), 4))
    page.show(f'soft df mu {mu}', df_soft(mu), 3, near=f'| {mu:g} |', window=60)
    page.show(f'hard df mu {mu}', df_hard(mu), 3, near=f'| {mu:g} |', window=60)
ratio0 = df_hard(0.0) / df_soft(0.0)
page.show('hard/soft at 0', ratio0, 1, near='times')
page.show('phi(2)', phi(2.0), 4, near='phi')
hs_soft, hs_hard = [], []
for s in range(1, 31):
    rng = np.random.default_rng(25_000_000 + s)
    z = rng.standard_normal(200_000)
    ys = np.sign(z) * np.maximum(np.abs(z) - LAM, 0.0)
    yh = z * (np.abs(z) > LAM)
    hs_soft.append(float(np.mean(z * (ys - ys.mean()))))
    hs_hard.append(float(np.mean(z * (yh - yh.mean()))))
show3('sim soft df', hs_soft, 3, near='soft')
show3('sim hard df', hs_hard, 3, near='hard')

# ---------------------------------------------------------------- 6. selection of the best of m noise inputs
# orthonormal design, all coefficients zero, sigma = 1: z_j ~ N(0,1) independent, keep the largest |z_j|
# fitted coordinate yhat_j = z_j 1{j = argmax}; df = sum_j E[z_j yhat_j] = E[max z_j^2].
def emax_sq(m):
    # E[max of m chi^2_1] = int_0^inf (1 - F(t)^m) dt with F the chi^2_1 cdf
    val, _ = __import__('scipy.integrate', fromlist=['quad']).quad(
        lambda t: 1 - stats.chi2.cdf(t, 1) ** m, 0, np.inf, limit=200)
    return val


for m in [1, 2, 5, 10]:
    v = emax_sq(m)
    print('best of', m, round(v, 3))
    page.show(f'df best of {m}', v, 2, near=f'{m} ')
sel = []
for s in range(1, 31):
    rng = np.random.default_rng(26_000_000 + s)
    z = rng.standard_normal((100_000, 10))
    sel.append(float(np.mean(np.max(z ** 2, axis=1))))
show3('sim best of 10', sel, 2, near='best of')

# ---------------------------------------------------------------- 7. worked problems
WP = 'Worked problems'
# Problem 1: k-nearest-neighbour smoother with k = 5 on n = 50 distinct inputs: df = n/k = 10
page.show('knn df', F(50, 5), 0, section=WP, near='neighbor')
# Problem 2: running mean of three on n = 7 points with end points averaged over two
n7 = 7
S = np.zeros((n7, n7))
for i in range(n7):
    lo, hi = max(0, i - 1), min(n7 - 1, i + 1)
    S[i, lo:hi + 1] = 1.0 / (hi - lo + 1)
trS = sum(F(1, min(n7 - 1, i + 1) - max(0, i - 1) + 1) for i in range(n7))
assert abs(float(trS) - np.trace(S)) < 1e-12
page.text('running mean trace', '8/3', section=WP)
page.show('running mean trace decimal', trS, 2, section=WP)
# optimism with sigma^2 = 400 (sd 20): 2 sigma^2 tr S / n
page.show('running mean optimism', F(2 * 400, 7) * trS, 1, section=WP)
# Problem 3: Cp unbiasedness for the mean-only model vs straight line, sigma^2 known
# Problem 4: soft threshold SURE for one observation y = 3, lambda = 2, sigma = 1:
# SURE = (y - yhat)^2 - 1 + 2*1{|y| > lambda} = 4 - 1 + 2 = 5
page.show('SURE y=3', 5, 0, section=WP, near='SURE')
page.show('SURE y=1', F(1) - 1 + 0, 0, section=WP, near='SURE')

page.done()

# the unit's topic page quotes a few of these numbers
topic = Page('prediction-error-and-model-choice', allow_missing=('--draft' in sys.argv))
topic.show('population N', N, 0, near='adults')
topic.show('sd at 18', math.sqrt(fvar[18]), 1, near='18')
topic.show('sd at 80', math.sqrt(fvar[80]), 1, near='80')
topic.show('df best of 10', emax_sq(10), 2, near='best of ten')
topic.show('diabetes n', n, 0, near='patients')
import statdata  # noqa: E402  (on the path through lmdata)
n_sbp = len(statdata.nhanes_sbp()[0])
assert n_sbp == 5247
topic.show('adults with a systolic reading', n_sbp, 0, near='systolic reading')
topic.done()
