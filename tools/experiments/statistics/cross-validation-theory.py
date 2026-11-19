"""Numbers for the library article cross-validation-theory (Statistics / Prediction Error and Model Choice).

Needs the system Python (NumPy, SciPy, scikit-learn for load_diabetes; pandas through
lmdata.py and ../applied-statistics/descdata.py, whose NHANES files are pinned by SHA-256 and cached in the system temp
folder). About 3 minutes.

Data
- NHANES 2017-2018: the 5,176 adults of lmdata.nhanes_lm() (mean systolic pressure, age 18-80, with a BMI; the unit's population), a finite
  population (survey weights ignored). Age is rescaled to t = (age - 49)/31 and polynomials are fitted in the
  Legendre basis.
- The diabetes data of Efron, Hastie, Johnstone and Tibshirani (2004): sklearn.datasets.load_diabetes(
  scaled=False), 442 patients, ten inputs, bundled with scikit-learn (nothing is downloaded).

What is computed
1. The leave-one-out shortcut against n explicit refits: least squares (cubic), ridge (degree 8, lambda = 1 on
   the non-constant coefficients), a penalized cubic B-spline (20 functions, second-difference penalty 10), and
   Nadaraya-Watson (Gaussian kernel, bandwidth 5 years) on 200 NHANES adults drawn with seed 20261119; and
   k-nearest neighbours (k = 10) on the diabetes inputs BMI, BP and S5 (standardized), where the shortcut fails
   and equals the leave-one-out error of the 9-nearest-neighbour rule instead.
2. Degree 0-8 on all 5,176 adults: leave-one-out (PRESS/n), GCV, ten-fold CV over fold seeds 1-30, the
   naive standard error, and the Golub-Heath-Wahba bound.
3. Theorem 1 of Bates, Hastie and Tibshirani on the diabetes design: y simulated from the fitted ten-input
   model with normal errors (fixed X), 30 seeds x 1,000 replicates; correlation of CV with Err_T.
4. Simulation on NHANES: training sets of n = 100 drawn with replacement from the population, cubic fits,
   30 seeds x 400 sets; the exact conditional error Err_T over the population; 2-, 5-, 10-fold and
   leave-one-out CV; the learning curve at 50, 80, 90, 99 and 100 points; correlations; naive standard
   errors and coverage; the covariance components a1, a2, a3 of the ten-fold errors.
5. Worked problems (exact rational arithmetic).

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.
Run: python tools/experiments/statistics/cross-validation-theory.py [--draft]
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.interpolate import BSpline
from sklearn.datasets import load_diabetes

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import lmdata  # noqa: E402  (the unit's population: 5,176 adults)
from pagecheck import Page  # noqa: E402

page = Page('cross-validation-theory', allow_missing='--draft' in sys.argv)
show = page.show
SEEDS = range(1, 31)


def median_iqr(v):
    q = np.percentile(np.asarray(v, float), [25, 50, 75])
    return q[1], q[0], q[2]


def mi(label, v, places, near=None, section=None):
    m, lo, hi = median_iqr(v)
    show(label + ' median', m, places, near=near, section=section)
    show(label + ' q1', lo, places, near=near, section=section)
    show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


def leg(t, d):
    return np.polynomial.legendre.legvander(t, d)


_pop = lmdata.nhanes_lm()
y_pop = _pop.sbp.to_numpy(dtype=float)
age_pop = _pop.age.to_numpy(dtype=float)
N = len(y_pop)
assert N == 5176
t_pop = (age_pop - 49) / 31

# ---------------------------------------------------------------- 1. the shortcut against refits
print('1. shortcut against explicit refits')
rng = np.random.default_rng(20261119)
idx = rng.choice(N, 200, replace=False)
ys, ts, ages = y_pop[idx], t_pop[idx], age_pop[idx]
n1 = len(ys)


def penalized_fit(B, P):
    """S for min |y - B c|^2 + c' P c; and a refit function for a subset."""
    S = B @ np.linalg.solve(B.T @ B + P, B.T)
    return S


def loo_brute_penalized(B, P, y):
    out = np.empty(len(y))
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        c = np.linalg.solve(B[keep].T @ B[keep] + P, B[keep].T @ y[keep])
        out[i] = B[i] @ c
    return out


def shortcut(S, y):
    yh = S @ y
    return y - (y - yh) / (1 - np.diag(S))      # the implied leave-one-out prediction


checks = {}
# least squares, cubic
B = leg(ts, 3)
P = np.zeros((4, 4))
checks['ls'] = (B, P)
# ridge, degree 8, lambda 1 on non-constant coefficients
B = leg(ts, 8)
P = np.diag([0.0] + [1.0] * 8)
checks['ridge'] = (B, P)
# penalized cubic B-spline, 20 functions on [-1.001, 1.001], second-difference penalty 10
nb, deg = 20, 3
inner = np.linspace(-1.001, 1.001, nb - deg + 1)
knots = np.concatenate([[inner[0]] * deg, inner, [inner[-1]] * deg])
B = BSpline.design_matrix(ts, knots, deg).toarray()
D = np.diff(np.eye(nb), 2, axis=0)
checks['pspline'] = (B, 10.0 * D.T @ D)
maxdiff = {}
for name, (B, P) in checks.items():
    S = penalized_fit(B, P)
    brute = loo_brute_penalized(B, P, ys)
    sc = shortcut(S, ys)
    maxdiff[name] = float(np.max(np.abs(brute - sc)))
    if name in ('ridge', 'pspline'):
        show(f'tr S {name}', np.trace(S), 3, near='trace')
    print(f'  {name}: max |brute - shortcut| = {maxdiff[name]:.2e}, tr S = {np.trace(S):.3f}, '
          f'max S_ii = {np.diag(S).max():.4f}')
# Nadaraya-Watson, Gaussian kernel, bandwidth 5 years
K = np.exp(-0.5 * ((ages[:, None] - ages[None, :]) / 5.0) ** 2)
S_nw = K / K.sum(axis=1, keepdims=True)
brute = np.array([np.sum(K[i] * ys * (np.arange(n1) != i)) / (K[i].sum() - K[i, i]) for i in range(n1)])
maxdiff['nw'] = float(np.max(np.abs(brute - shortcut(S_nw, ys))))
print(f'  nw: max diff {maxdiff["nw"]:.2e}')
for k_, v in maxdiff.items():
    assert v < 1e-8, (k_, v)
page.text('agreement', '10^{-8}', near='refits')       # the page says the two agree to within 10^{-8}
# k-nearest neighbours on the diabetes data
Xd, yd = load_diabetes(return_X_y=True, scaled=False)
nd = len(yd)
Z = Xd[:, [2, 3, 8]]   # BMI, BP, S5: no distance ties among the first eleven neighbours
Z = (Z - Z.mean(0)) / Z.std(0)
dist = np.sqrt(((Z[:, None, :] - Z[None, :, :]) ** 2).sum(-1))
order = np.argsort(dist, axis=1, kind='stable')
assert np.all(order[:, 0] == np.arange(nd))        # each point is its own nearest neighbour
srt = np.sort(dist, axis=1)
assert not np.any(np.isclose(srt[:, 9], srt[:, 10]) | np.isclose(srt[:, 10], srt[:, 11]))
kk = 10
S_knn = np.zeros((nd, nd))
for i in range(nd):
    S_knn[i, order[i, :kk]] = 1 / kk
loo_knn10 = np.array([yd[order[i, 1:kk + 1]].mean() for i in range(nd)])   # k = 10 others
loo_knn9 = np.array([yd[order[i, 1:kk]].mean() for i in range(nd)])        # k - 1 = 9 others
sc = shortcut(S_knn, yd)
assert np.max(np.abs(sc - loo_knn9)) < 1e-9
cv_true10 = np.mean((yd - loo_knn10) ** 2)
cv_short = np.mean((yd - sc) ** 2)
print(f'  knn: true LOO (k=10) {cv_true10:.1f}, shortcut {cv_short:.1f} (= LOO of 9-NN)')
show('knn true loo', cv_true10, 1, near='k = 10')
show('knn shortcut', cv_short, 1, near='k = 10')

# ---------------------------------------------------------------- 2. degrees 0-8 on all adults
print('2. degrees 0-8 on the 5,176 adults')
DM = 8
Qp, _ = np.linalg.qr(leg(t_pop, DM))
loo, gcv, rssn, loo_sq = [], [], [], []
for d in range(DM + 1):
    Qd = Qp[:, :d + 1]
    h = np.sum(Qd ** 2, axis=1)
    e = y_pop - Qd @ (Qd.T @ y_pop)
    loo_sq.append((e / (1 - h)) ** 2)
    loo.append(np.mean((e / (1 - h)) ** 2))
    rssn.append(e @ e / N)
    gcv.append((e @ e / N) / (1 - (d + 1) / N) ** 2)
cv10 = np.zeros((len(SEEDS), DM + 1))
se10 = np.zeros((len(SEEDS), DM + 1))
X8 = leg(t_pop, DM)
for s_i, seed in enumerate(SEEDS):
    perm = np.random.default_rng(seed).permutation(N)
    fold = np.empty(N, int)
    fold[perm] = np.arange(N) % 10
    for d in range(DM + 1):
        err = np.empty(N)
        Xd_ = X8[:, :d + 1]
        for k_ in range(10):
            te = fold == k_
            b, *_ = np.linalg.lstsq(Xd_[~te], y_pop[~te], rcond=None)
            err[te] = (y_pop[te] - Xd_[te] @ b) ** 2
        cv10[s_i, d] = err.mean()
        fm = np.array([err[fold == k_].mean() for k_ in range(10)])
        se10[s_i, d] = fm.std(ddof=1) / math.sqrt(10)
sec = 'Blood pressure by age'
for d in range(DM + 1):
    m = np.median(cv10[:, d])
    print(f'  d={d} train {rssn[d]:.3f} LOO {loo[d]:.3f} GCV {gcv[d]:.3f} 10-fold median {m:.3f} '
          f'IQR {np.percentile(cv10[:, d], 25):.3f}-{np.percentile(cv10[:, d], 75):.3f}')
    near = f'| {d} |'
    show(f'train d={d}', rssn[d], 2, near=near, section=sec)
    show(f'loo d={d}', loo[d], 2, near=near, section=sec)
    show(f'gcv d={d}', gcv[d], 2, near=near, section=sec)
    show(f'cv10 d={d}', m, 2, near=near, section=sec)
assert int(np.argmin(loo)) == 5 and int(np.argmin(gcv)) == 5
choice10 = np.argmin(cv10, axis=1)
cnt = np.bincount(choice10, minlength=DM + 1)
print('  ten-fold choices over 30 fold seeds:', cnt)
for d in range(DM + 1):
    if cnt[d]:
        show(f'cv10 chooses {d}', int(cnt[d]), 0, near='fold seeds', section=sec)
show('se10 d=5 median', float(np.median(se10[:, 5])), 2, section=sec)
show('cv10 d=5 spread q1', float(np.percentile(cv10[:, 5], 25)), 2, section=sec)
show('cv10 d=5 spread q3', float(np.percentile(cv10[:, 5], 75)), 2, section=sec)
show('loo d5 - d1', loo[1] - loo[5], 2, section=sec)
dpair = loo_sq[5] - loo_sq[1]
se_pair = dpair.std(ddof=1) / math.sqrt(N)
se_single = loo_sq[5].std(ddof=1) / math.sqrt(N)
print(f'  paired difference {dpair.mean():.3f}, naive se {se_pair:.3f}, ratio {-dpair.mean()/se_pair:.2f}; single se {se_single:.2f}')
show('paired se', se_pair, 2, section=sec)
show('paired ratio', -dpair.mean() / se_pair, 1, section=sec)
show('single loo se', se_single, 2, section=sec)
mu1 = 6 / N
hbound = 3 * mu1 / (1 - mu1) ** 2
show('GHW bound d=5', hbound, 5, section=sec)

# ---------------------------------------------------------------- 3. Bates et al. Theorem 1 on the diabetes design
print('3. fixed diabetes design, normal errors')
A = np.column_stack([np.ones(nd), Xd])
p_ = A.shape[1]
beta_hat = np.linalg.lstsq(A, yd, rcond=None)[0]
res = yd - A @ beta_hat
sig2 = res @ res / (nd - p_)
show('sigma2 diabetes', sig2, 1, near='\\sigma^2')
Minv = np.linalg.inv(A.T @ A)
H = A @ Minv @ A.T
hdiag = np.diag(H)
Sigma = A.T @ A / nd                               # second-moment matrix of the 442 input rows
ErrX = sig2 * (1 + np.trace(Sigma @ Minv))
show('ErrX', ErrX, 1, near='Err}_X')
show('1 + p/n', 1 + p_ / nd, 4, near='Err}_X')
cor_loo, cor_cv10, sd_errT, sd_loo, mean_loo = [], [], [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(100 + seed)
    R = 1000
    E = math.sqrt(sig2) * rng.standard_normal((R, nd))
    Y = A @ beta_hat + E
    Bh = Y @ (A @ Minv)                             # rows: fitted coefficients
    D_ = Bh - beta_hat
    errT = sig2 + np.einsum('rj,jk,rk->r', D_, Sigma, D_)
    Eres = Y - Y @ H                                # residuals (H symmetric)
    looR = np.mean((Eres / (1 - hdiag)) ** 2, axis=1)
    cv = np.empty(R)
    for r in range(R):
        perm = rng.permutation(nd)
        fold = np.empty(nd, int)
        fold[perm] = np.arange(nd) % 10
        err = np.empty(nd)
        for k_ in range(10):
            te = fold == k_
            b = np.linalg.lstsq(A[~te], Y[r, ~te], rcond=None)[0]
            err[te] = (Y[r, te] - A[te] @ b) ** 2
        cv[r] = err.mean()
    cor_loo.append(np.corrcoef(looR, errT)[0, 1])
    cor_cv10.append(np.corrcoef(cv, errT)[0, 1])
    sd_errT.append(errT.std(ddof=1))
    sd_loo.append(looR.std(ddof=1))
    mean_loo.append(looR.mean())
sec = 'The diabetes design with normal errors'
mi('cor loo errT', cor_loo, 3, section=sec)
mi('cor cv10 errT', cor_cv10, 3, section=sec)
show('sd errT', float(np.median(sd_errT)), 1, section=sec)
show('sd loo', float(np.median(sd_loo)), 1, section=sec)
show('mean loo', float(np.median(mean_loo)), 1, section=sec)
# Var(Err_T | X) exactly: Err_T - sigma^2 = D' Sigma D with D ~ N(0, sigma^2 Minv)
ev = np.linalg.eigvals(Sigma @ Minv).real * sig2
show('sd errT exact', math.sqrt(2 * np.sum(ev ** 2)), 1, section=sec)
show('E errT exact', sig2 + np.sum(ev), 1, section=sec)

# ---------------------------------------------------------------- 4. NHANES simulation, n = 100, cubic
print('4. NHANES simulation, n = 100, cubic')
n = 100
DEG = 3
Xpop = leg(t_pop, DEG)
KS = (2, 5, 10)
SETS = 400


def fit(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def err_T(b):
    r = y_pop - Xpop @ b
    return r @ r / N


res_seed = []
lc_sizes = (50, 80, 90, 99, 100)
for seed in SEEDS:
    rng = np.random.default_rng(2000 + seed)
    errT = np.empty(SETS)
    cvs = {K: np.empty(SETS) for K in KS + (n,)}
    ses = {K: np.empty(SETS) for K in KS + (n,)}
    E10 = np.empty((SETS, n))
    for s in range(SETS):
        ii = rng.integers(0, N, n)
        X, y = Xpop[ii], y_pop[ii]
        errT[s] = err_T(fit(X, y))
        for K in KS:
            m = n // K
            e = np.empty(n)
            fm = np.empty(K)
            for k_ in range(K):
                te = np.zeros(n, bool)
                te[k_ * m:(k_ + 1) * m] = True        # the order is already random: contiguous folds
                b = fit(X[~te], y[~te])
                e[te] = (y[te] - X[te] @ b) ** 2
                fm[k_] = e[te].mean()
            cvs[K][s] = e.mean()
            ses[K][s] = e.std(ddof=1) / math.sqrt(n)   # Bates et al.'s naive se from the n losses
            if K == 10:
                E10[s] = e
        Hs = X @ np.linalg.solve(X.T @ X, X.T)
        r = y - Hs @ y
        e = (r / (1 - np.diag(Hs))) ** 2
        cvs[n][s] = e.mean()
        ses[n][s] = e.std(ddof=1) / math.sqrt(n)
    lc = {}
    for m_ in lc_sizes:
        if m_ == n:
            lc[m_] = errT
            continue
        lc[m_] = np.array([err_T(fit(Xpop[j], y_pop[j])) for j in (rng.integers(0, N, m_) for _ in range(SETS))])
    C = np.cov(E10, rowvar=False)
    same = np.equal.outer(np.arange(n) // 10, np.arange(n) // 10)
    off = ~np.eye(n, dtype=bool)
    a1 = np.mean(np.diag(C))
    a2 = C[same & off].mean()
    a3 = C[~same].mean()
    res_seed.append(dict(errT=errT, cvs=cvs, ses=ses, lc=lc, a=(a1, a2, a3), E10=E10))

Err = np.mean([np.mean(r['errT']) for r in res_seed])
show('Err(100) overall', Err, 2, near='Err} = ')
sec = 'Simulation: what the estimates track'
lcm = {m_: median_iqr([r['lc'][m_].mean() for r in res_seed]) for m_ in lc_sizes}
for m_ in lc_sizes:            # medians over seeds, printed only; the page shows the pooled means below
    print(f'  learning curve median Err({m_}) = {lcm[m_][0]:.2f}')
rows = {}
for K in KS + (n,):
    mean_cv = [r['cvs'][K].mean() for r in res_seed]
    sd_cv = [r['cvs'][K].std(ddof=1) for r in res_seed]
    cor = [np.corrcoef(r['cvs'][K], r['errT'])[0, 1] for r in res_seed]
    se_mean = [r['ses'][K].mean() for r in res_seed]
    cover_T = [Fr(int(np.sum(np.abs(r['cvs'][K] - r['errT']) <= 1.96 * r['ses'][K])), SETS) for r in res_seed]
    cover_E = [Fr(int(np.sum(np.abs(r['cvs'][K] - Err) <= 1.96 * r['ses'][K])), SETS) for r in res_seed]
    cover_O = [Fr(int(np.sum(np.abs(r['cvs'][K] - Err) <= 1.96 * r['cvs'][K].std(ddof=1))), SETS) for r in res_seed]
    rms_se = [math.sqrt(np.mean(r['ses'][K] ** 2)) for r in res_seed]
    skew = [stats.skew(r['cvs'][K]) for r in res_seed]
    cor_se = [np.corrcoef(r['cvs'][K], r['ses'][K])[0, 1] for r in res_seed]
    rows[K] = dict(mean=median_iqr(mean_cv), sd=median_iqr(sd_cv), cor=median_iqr(cor), se=median_iqr(se_mean),
                   covT=median_iqr([float(c) for c in cover_T]), covE=median_iqr([float(c) for c in cover_E]),
                   covO=median_iqr([float(c) for c in cover_O]), rms=median_iqr(rms_se), skew=median_iqr(skew),
                   corse=median_iqr(cor_se))
    print(f'    oracle cover {rows[K]["covO"][0]:.3f} rms se {rows[K]["rms"][0]:.2f} skew {rows[K]["skew"][0]:.2f} '
          f'cor(cv, se) {rows[K]["corse"][0]:.3f}')
    lab = 'LOO' if K == n else f'{K}-fold'
    print(f'  {lab}: mean {rows[K]["mean"][0]:.2f} sd {rows[K]["sd"][0]:.2f} cor {rows[K]["cor"][0]:.3f} '
          f'naive se {rows[K]["se"][0]:.2f} cover ErrT {rows[K]["covT"][0]:.3f} cover Err {rows[K]["covE"][0]:.3f}')
    near = '| Leave-one-out |' if K == n else f'| {K}-fold |'
    show(f'{lab} mean', rows[K]['mean'][0], 2, near=near, section=sec)
    show(f'{lab} sd', rows[K]['sd'][0], 2, near=near, section=sec)
    show(f'{lab} cor', rows[K]['cor'][0], 3, near=near, section=sec)
    show(f'{lab} se', rows[K]['se'][0], 2, near=near, section=sec)
    show(f'{lab} covT', rows[K]['covT'][0], 3, near=near, section=sec)
    show(f'{lab} covE', rows[K]['covE'][0], 3, near=near, section=sec)
pooled = {}
for K, m_ in ((2, 50), (5, 80), (10, 90), (n, 99), (None, 100)):
    lcv = np.concatenate([r['lc'][m_] for r in res_seed])
    pooled[m_] = (lcv.mean(), lcv.std(ddof=1) / math.sqrt(len(lcv)))
    if K is not None:
        cvv = np.concatenate([r['cvs'][K] for r in res_seed])
        dif = cvv.mean() - lcv.mean()
        se_d = math.sqrt(cvv.var(ddof=1) / len(cvv) + lcv.var(ddof=1) / len(lcv))
        print(f'  K={K}: pooled CV {cvv.mean():.2f} vs Err({m_}) {lcv.mean():.2f}, difference {dif:.2f} (MC se {se_d:.2f})')
        lab = 'LOO' if K == n else f'{K}-fold'
        show(f'pooled {lab}', cvv.mean(), 2, section='What K-fold cross-validation estimates')
        show(f'pooled Err({m_})', lcv.mean(), 2, section='What K-fold cross-validation estimates')
        show(f'pooled diff se {lab}', se_d, 2, section='What K-fold cross-validation estimates')
        assert abs(dif) < 0.5 * se_d, (K, dif, se_d)          # within half a Monte Carlo standard error
sec3 = 'Why the naive standard error is too small'
show('skew 10', rows[10]['skew'][0], 2, near='skewness', section=sec3)
show('cor cv se 10', rows[10]['corse'][0], 3, near='rose and fell', section=sec3)
show('oracle 10', rows[10]['covO'][0], 3, near='true standard deviation', section=sec3)
show('oracle loo', rows[n]['covO'][0], 3, near='true standard deviation', section=sec3)
show('2-fold excess', pooled[50][0] - Err, 0, near='overstates', section='What K-fold cross-validation estimates')
sd_errT = [r['errT'].std(ddof=1) for r in res_seed]
show('sd errT nhanes', float(np.median(sd_errT)), 2, section=sec)
a = np.array([r['a'] for r in res_seed])
sec2 = 'Why the naive standard error is too small'
a1m, a2m, a3m = (float(np.median(a[:, j])) for j in range(3))
show('a1', a1m, 0, section=sec2)
show('a2', a2m, 0, section=sec2)
show('a3', a3m, 0, section=sec2)
Vpred = a1m / n + 9 * a2m / n + 90 * a3m / n
show('V pred sd', math.sqrt(Vpred), 2, section=sec2)
show('naive sd', math.sqrt(a1m / n), 2, section=sec2)
show('Enaive sd', math.sqrt((a1m - Vpred) / (n - 1)), 2, section=sec2)
show('ratio var', Vpred / ((a1m - Vpred) / (n - 1)), 2, section=sec2)
for j, lab in ((1, 'a2'), (2, 'a3')):
    show(f'{lab} q1', float(np.percentile(a[:, j], 25)), 0, section=sec2)
    show(f'{lab} q3', float(np.percentile(a[:, j], 75)), 0, section=sec2)
# the same components from all 12,000 training sets pooled (each seed centred on its own means)
Ep = np.concatenate([r['E10'] - r['E10'].mean(0) for r in res_seed])
Cp = Ep.T @ Ep / (len(Ep) - len(res_seed))
same = np.equal.outer(np.arange(n) // 10, np.arange(n) // 10)
off = ~np.eye(n, dtype=bool)
pa2, pa3 = Cp[same & off].mean(), Cp[~same].mean()
print(f'  pooled a2 {pa2:.1f} a3 {pa3:.1f}')
show('pooled a2', pa2, 0, section=sec2)
show('pooled a3', pa3, 0, section=sec2)
# coverage diagnostics for ten folds: one-sided misses, a shuffled se, the noise of the se
above, below, shuf, shuf_r, cvse, tq = [], [], [], [], [], []
for s_i, r in enumerate(res_seed):
    cv_, se_ = r['cvs'][10], r['ses'][10]
    above.append(Fr(int(np.sum(Err > cv_ + 1.96 * se_)), SETS))
    below.append(Fr(int(np.sum(Err < cv_ - 1.96 * se_)), SETS))
    se_s = np.random.default_rng(3000 + s_i).permutation(se_)
    shuf.append(Fr(int(np.sum(np.abs(cv_ - Err) <= 1.96 * se_s)), SETS))
    cvse.append(se_.std(ddof=1) / se_.mean())
    tq.append((cv_ - Err) / se_)
above_m, below_m, shuf_m = (float(np.median([float(x) for x in v])) for v in (above, below, shuf))
tq = np.concatenate(tq)
t_lo, t_hi = np.percentile(tq, [2.5, 97.5])
print(f'  ten-fold: truth above {above_m:.4f}, below {below_m:.4f}, shuffled-se cover {shuf_m:.4f} '
      f'(actual {rows[10]["covE"][0]:.4f}), cv of se {np.median(cvse):.3f}, t quantiles {t_lo:.2f} {t_hi:.2f}')
assert above_m > 5 * below_m                       # the misses are one-sided
assert shuf_m <= rows[10]['covE'][0] + 0.005        # breaking the coupling does not raise coverage
assert rows[10]['covO'][0] > 0.94                   # with the true SD the interval covers about 95%
show('above', above_m, 3, section=sec2)
show('below', below_m, 3, section=sec2)
show('shuffled cover', shuf_m, 3, section=sec2)
show('cv of se', float(np.median(cvse)), 2, section=sec2)
show('t lo', t_lo, 2, section=sec2)
show('t hi', t_hi, 2, section=sec2)
# Problem 3: from a1 and the observed variance of the estimate alone
Vobs = float(np.median([r['cvs'][10].var(ddof=1) for r in res_seed]))
sec4 = 'Worked problems'
show('wp3 a1', a1m, 0, section=sec4)
show('wp3 sd obs', math.sqrt(Vobs), 2, section=sec4)
show('wp3 Vobs', Vobs, 1, section=sec4)
show('wp3 a1/n', a1m / n, 1, section=sec4)
nV_shown = 100 * Fr(round(Vobs * 10), 10)                 # from the rounded V = 4,282.7 shown in the problem
show('wp3 nV', nV_shown, 0, section=sec4)
show('wp3 cov sum', nV_shown - round(a1m), 0, section=sec4)
# coverage with a fixed half-width at the naive root mean square (the covariance share alone)
fixedw = [Fr(int(np.sum(np.abs(r['cvs'][10] - Err) <= 1.96 * math.sqrt(np.mean(r['ses'][10] ** 2)))), SETS)
          for r in res_seed]
fixed_m = float(np.median([float(x) for x in fixedw]))
print(f'  fixed-width coverage {fixed_m:.4f}')
assert rows[10]['covE'][0] < fixed_m <= rows[10]['covO'][0] + 0.005
show('fixed width cover', fixed_m, 3, section=sec2)
show('wp3 Ese', math.sqrt((a1m - Vobs) / (n - 1)), 2, section=sec4)
show('wp3 ratio', Vobs / ((a1m - Vobs) / (n - 1)), 2, section=sec4)

# ---------------------------------------------------------------- 5. worked problems (exact)
print('5. worked problems')
sec = 'Worked problems'
xs = [Fr(0), Fr(1), Fr(2), Fr(3)]
yw = [Fr(1), Fr(3), Fr(2), Fr(6)]
nw_ = 4
xb = sum(xs) / nw_
sxx = sum((x - xb) ** 2 for x in xs)
yb = sum(yw) / nw_
b1 = sum((x - xb) * (y - yb) for x, y in zip(xs, yw)) / sxx
b0 = yb - b1 * xb
hh = [Fr(1, nw_) + (x - xb) ** 2 / sxx for x in xs]
ee = [y - b0 - b1 * x for x, y in zip(xs, yw)]
dele = [e / (1 - h) for e, h in zip(ee, hh)]
press = sum(d * d for d in dele)
# brute check
for i in range(nw_):
    xi = [x for j, x in enumerate(xs) if j != i]
    yi = [y for j, y in enumerate(yw) if j != i]
    xbi, ybi = sum(xi) / 3, sum(yi) / 3
    b1i = sum((x - xbi) * (y - ybi) for x, y in zip(xi, yi)) / sum((x - xbi) ** 2 for x in xi)
    b0i = ybi - b1i * xbi
    assert yw[i] - (b0i + b1i * xs[i]) == dele[i]
print('  b0, b1', b0, b1, 'h', hh, 'e', ee, 'deleted', dele, 'PRESS', press)
for v in (b0, b1):
    show('wp b', v, 2, section=sec)
for v in hh:
    show('wp h', v, 2, section=sec)
for v in ee:
    show('wp e', v, 2, section=sec)
for v in dele:
    show('wp deleted', v, 4, section=sec)
show('wp PRESS', press, 4, section=sec)
show('wp LOO', press / 4, 4, section=sec)
rss_w = sum(e * e for e in ee)
show('wp RSS', rss_w, 2, section=sec)
show('wp GCV', (rss_w / 4) / (1 - Fr(2, 4)) ** 2, 2, section=sec)
show('wp w end', (Fr(3, 10) / Fr(1, 2)) ** 2, 2, section=sec)
show('wp w mid', (Fr(7, 10) / Fr(1, 2)) ** 2, 2, section=sec)
wts = [((1 - h) / (1 - Fr(2, 4))) ** 2 for h in hh]
wsum = sum(w * d * d for w, d in zip(wts, dele))
assert wsum / 4 == (rss_w / 4) / (1 - Fr(2, 4)) ** 2          # Proposition 1 (i) on the four points
show('wp x=2 contribution', wts[2] * dele[2] ** 2, 2, section=sec)
show('wp weighted sum', wsum, 2, section=sec)
# Nadaraya-Watson leave-one-out by hand: three points, weights
Kw = [[Fr(1), Fr(1, 2), Fr(1, 4)], [Fr(1, 2), Fr(1), Fr(1, 2)], [Fr(1, 4), Fr(1, 2), Fr(1)]]
yk = [Fr(2), Fr(4), Fr(9)]
i = 1
Sii = Kw[i][i] / sum(Kw[i])
yhat = sum(k * y for k, y in zip(Kw[i], yk)) / sum(Kw[i])
loo_direct = (Kw[i][0] * yk[0] + Kw[i][2] * yk[2]) / (Kw[i][0] + Kw[i][2])
assert yk[i] - loo_direct == (yk[i] - yhat) / (1 - Sii)
show('nw Sii', Sii, 2, section=sec)
show('nw yhat', yhat, 2, section=sec)
show('nw loo', loo_direct, 2, section=sec)
show('nw resid', yk[i] - loo_direct, 2, section=sec)
# data for tools/figures/cross-validation-theory.py: seed 1's ten-fold estimates and naive standard errors
import json  # noqa: E402
(HERE / 'data').mkdir(exist_ok=True)
with open(HERE / 'data' / 'cross-validation-theory.json', 'w', encoding='utf-8') as fh:
    json.dump({'Err': round(float(Err), 4),
               'cv10': [round(float(v), 3) for v in res_seed[0]['cvs'][10]],
               'se10': [round(float(v), 3) for v in res_seed[0]['ses'][10]]}, fh)
page.done()
