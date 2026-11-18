"""Numbers for the library article `ridge-and-lasso-regression` (Ridge and Lasso Regression),
statistics collection, Linear Models unit.

Either Python (NumPy and scikit-learn, which ships the diabetes data and is used only to load it
and to cross-check the lasso knots with lars_path); about 2 to 3 minutes. Run from the
repository root:

    python tools/experiments/statistics/ridge-and-lasso-regression.py

The diabetes data of Efron, Hastie, Johnstone and Tibshirani (2004): 442 patients, ten inputs
(age, sex, bmi, bp, s1..s6) in original units, through ../data-science/dsdata.py.
Inputs are centered and scaled to unit variance (divisor n); the response is centered.
Ridge minimizes |y - X b|^2 + lam |b|^2; the lasso minimizes (1/2)|y - X b|^2 + lam |b|_1.
Both are written on the page with kappa = lam / n, so that kappa is on the scale of correlations.

Sections:
1. Least squares, collinearity and the singular values.
2. Ridge: the solution, shrinkage factors, effective degrees of freedom, the exact
   leave-one-out identity, GCV, and the bias-variance calculation behind the existence theorem
   of Hoerl and Kennard (exact, plus a check by simulation: 30 seeds 17,000,000 + s, 1,000
   responses each).
3. Lasso: coordinate descent against the LARS knots, the order of entry, lambda_max, the KKT
   conditions, the orthonormal case.
4. Prediction on held-out patients: 30 seeds (18,000,000 + s), training sets of 50 and 221.
5. Degrees of freedom of the lasso by simulation: 30 seeds (19,000,000 + s), 200 responses each.
6. Worked problems.
Writes data/ridge-and-lasso-regression.json for tools/figures/ridge-and-lasso-regression.py.
"""
import json
import math
import os
import sys
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data-science'))
import dsdata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('ridge-and-lasso-regression', allow_missing=('--draft' in sys.argv))
Xraw, yraw, names = dsdata.diabetes()
n, P = Xraw.shape
NAMES = ['age', 'sex', 'BMI', 'BP', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6']
assert n == 442 and P == 10


def standardize(Xa, ya):
    mx = Xa.mean(0)
    sx = Xa.std(0)          # divisor n
    return (Xa - mx) / sx, ya - ya.mean(), mx, sx, ya.mean()


X, y, MX, SX, YBAR = standardize(Xraw, yraw)
G = X.T @ X
c = X.T @ y


def ridge(G, c, lam):
    return np.linalg.solve(G + lam * np.eye(len(c)), c)


def soft(z, g):
    return np.sign(z) * max(abs(z) - g, 0.0)


def kkt_polish(G, c, lam, b):
    """Given an approximate solution, solve the KKT equations on its active set and signs.
    Returns the exact solution if it satisfies every KKT condition, else None."""
    A = np.nonzero(b)[0]
    if len(A) == 0:
        return b if np.all(np.abs(c) <= lam * (1 + 1e-12)) else None
    sA = np.sign(b[A])
    bA = np.linalg.solve(G[np.ix_(A, A)], c[A] - lam * sA)
    if np.any(np.sign(bA) != sA):
        return None
    out = np.zeros(len(c))
    out[A] = bA
    g = c - G @ out
    inact = np.setdiff1d(np.arange(len(c)), A)
    if np.all(np.abs(g[inact]) <= lam * (1 + 1e-10) + 1e-9):
        return out
    return None


def lasso_cd(G, c, lam, beta=None, tol=1e-7, maxit=200000):
    """Coordinate descent with covariance updates for (1/2)|y - Xb|^2 + lam |b|_1, the update
    derived on the page; each round of sweeps is followed by an exact solve of the KKT
    equations on the current active set, accepted only if every KKT condition holds."""
    p = len(c)
    b = np.zeros(p) if beta is None else beta.copy()
    sweeps = 0
    while sweeps < maxit:
        for _ in range(20):
            sweeps += 1
            biggest = 0.0
            for j in range(p):
                zj = c[j] - G[j] @ b + G[j, j] * b[j]
                new = soft(zj, lam) / G[j, j]
                biggest = max(biggest, abs(new - b[j]))
                b[j] = new
            if biggest < tol:
                break
        exact = kkt_polish(G, c, lam, b)
        if exact is not None:
            return exact
    raise RuntimeError('no convergence')


# ======================= 1. least squares =======================
print('1. Least squares')
bols = np.linalg.solve(G, c)
e = y - X @ bols
RSS = math.fsum(e * e)
s2 = RSS / (n - P - 1)
R = G / n
VIF = np.diag(np.linalg.inv(R))
for j in range(P):
    print(f'  {NAMES[j]:4s} ols {bols[j]:9.3f}  VIF {VIF[j]:6.2f}')
page.show('ols S1', bols[4], 1, near='S1')
page.show('ols S2', bols[5], 1, near='S2')
page.show('ols BMI', bols[2], 1, near='BMI')
page.show('VIF S1', VIF[4], 1, near='variance inflation factor')
page.show('VIF S2', VIF[5], 1, near='variance inflation factor')
page.show('s', math.sqrt(s2), 2, near='residual standard')
r12 = R[4, 5]
page.show('corr S1 S2', r12, 3, near='correlation')
d2 = np.linalg.eigvalsh(G)[::-1]          # squared singular values d_j^2 of X
ev = d2 / n                                # eigenvalues of the correlation matrix
print('  eigenvalues of R:', np.round(ev, 4))
page.show('eig max', ev[0], 3, near='eigenvalues')
page.show('eig min', ev[-1], 4, near='eigenvalues')
page.show('condition', math.sqrt(ev[0] / ev[-1]), 1, near='condition number')
U, dsv, Vt = np.linalg.svd(X, full_matrices=False)
alpha_ols = (U.T @ y) / dsv
Vmin = Vt[-1]
print('  smallest direction:', dict(zip(NAMES, np.round(Vmin, 3))))
big = np.argsort(-np.abs(Vmin))[:4]
for j in big:
    page.show(f'vmin {NAMES[j]}', abs(Vmin[j]), 2, near='smallest')
se_ols = np.sqrt(s2 * np.diag(np.linalg.inv(G)))
page.show('se S1', se_ols[4], 1, near='standard error')
# sum |b| in unit-length scaling, as in Efron et al. (2004)
t_ols = math.fsum(np.abs(bols) * math.sqrt(n))
page.show('t ols unit length', t_ols, 2, near='3460')

# ======================= 2. ridge =======================
print('2. Ridge')
kgrid = np.exp(np.linspace(math.log(1e-4), math.log(1e3), 141))     # kappa = lam / n


def df_ridge(lam):
    return math.fsum(d2 / (d2 + lam))


# exact leave-one-out for ridge with the intercept unpenalized: augmented design [1, X]
A = np.column_stack([np.ones(n), Xraw])
yr = yraw.astype(float)
# standardization uses the full data (a fixed transformation of the inputs)
Astd = np.column_stack([np.ones(n), X])


def ridge_loo(lam):
    Dpen = np.diag([0.0] + [lam] * P)
    M = Astd.T @ Astd + Dpen
    Minv = np.linalg.inv(M)
    S = Astd @ Minv @ Astd.T
    fit = S @ yr
    return math.fsum(((yr - fit) / (1 - np.diag(S))) ** 2) / n, fit, S


def ridge_loo_brute(lam):
    out = []
    for i in range(n):
        keep = np.arange(n) != i
        Dpen = np.diag([0.0] + [lam] * P)
        b = np.linalg.solve(Astd[keep].T @ Astd[keep] + Dpen, Astd[keep].T @ yr[keep])
        out.append((yr[i] - Astd[i] @ b) ** 2)
    return math.fsum(out) / n


for kap in (0.01, 0.1, 1.0):
    a_ = ridge_loo(kap * n)[0]
    b_ = ridge_loo_brute(kap * n)
    assert abs(a_ - b_) < 1e-8 * a_, (a_, b_)
loo = np.array([ridge_loo(k * n)[0] for k in kgrid])
gcv = np.array([(lambda f, S: math.fsum((yr - f) ** 2) / n / (1 - np.trace(S) / n) ** 2)(*ridge_loo(k * n)[1:])
                for k in kgrid])
iL, iG = int(np.argmin(loo)), int(np.argmin(gcv))


def golden(f, a, b, tol=1e-12):
    """Minimize f on [a, b] (log kappa) by golden-section search."""
    g = (math.sqrt(5) - 1) / 2
    c_, d_ = b - g * (b - a), a + g * (b - a)
    while b - a > tol:
        if f(c_) < f(d_):
            b, d_ = d_, c_
            c_ = b - g * (b - a)
        else:
            a, c_ = c_, d_
            d_ = a + g * (b - a)
    return math.exp((a + b) / 2)


def gcv_at(k):
    f_, S_ = ridge_loo(k * n)[1:]
    return math.fsum((yr - f_) ** 2) / n / (1 - np.trace(S_) / n) ** 2


# refine the grid minima (grid spacing is a factor of about 1.12)
kL = golden(lambda t: ridge_loo(math.exp(t) * n)[0], math.log(kgrid[iL - 1]), math.log(kgrid[iL + 1]))
kG = golden(lambda t: gcv_at(math.exp(t)), math.log(kgrid[iG - 1]), math.log(kgrid[iG + 1]))
print(f'  LOO min at kappa {kL:.5f} (df {df_ridge(kL * n):.3f}) value {loo[iL]:.2f}; OLS LOO {ridge_loo(0)[0]:.2f}')
print(f'  GCV min at kappa {kG:.5f} (df {df_ridge(kG * n):.3f})')
page.show('ridge loo kappa', kL, 4, near='leave-one-out')
page.show('ridge loo df', df_ridge(kL * n), 2, near='leave-one-out')
page.show('ridge loo min', ridge_loo(kL * n)[0], 0, near='leave-one-out')
page.show('ols loo', ridge_loo(0)[0], 0, near='leave-one-out')
page.show('ridge gcv kappa', kG, 4, near='generalized cross-validation')
bR = ridge(G, c, kL * n)
shrink = d2 / (d2 + kL * n)
print('  shrinkage factors at LOO choice:', np.round(shrink, 4))
page.show('shrink max', shrink[0], 3, near='shrinkage factors')
page.show('shrink min', shrink[-1], 3, near='shrinkage factors')
for j in (2, 4, 5, 8):
    print(f'  ridge {NAMES[j]} {bR[j]:.3f}')
page.show('ridge S1', bR[4], 1, near='S1')
page.show('ridge S2', bR[5], 1, near='S2')
page.show('ridge BMI', bR[2], 1, near='BMI')
page.show('ridge S5', bR[8], 1, near='S5')
page.show('ols S5', bols[8], 1, near='S5')
# the S2 ridge coefficient is exactly zero at isolated penalties: find them
kk = np.exp(np.linspace(math.log(1e-4), math.log(1e3), 4001))
v2 = np.array([ridge(G, c, k * n)[5] for k in kk])
roots = []
for i in np.nonzero(np.sign(v2[:-1]) != np.sign(v2[1:]))[0]:
    lo_, hi_ = math.log(kk[i]), math.log(kk[i + 1])
    for _ in range(100):
        mid = (lo_ + hi_) / 2
        if np.sign(ridge(G, c, math.exp(mid) * n)[5]) == np.sign(v2[i]):
            lo_ = mid
        else:
            hi_ = mid
    roots.append(math.exp((lo_ + hi_) / 2))
print('  S2 ridge zeros at kappa', roots)
assert len(roots) == 2
# all positive roots of the numerator polynomial of the S2 coefficient (Cramer's rule in the
# principal basis: beta_j = sum_k V_jk z_k / (d_k^2 + lam), z = D U'y)
zc = dsv * (U.T @ y)
num = np.poly1d([0.0])
for k_ in range(P):
    term_ = np.poly1d([Vt[k_, 5] * zc[k_]])
    for l_ in range(P):
        if l_ != k_:
            term_ = term_ * np.poly1d([1.0, dsv[l_] ** 2])
    num = num + term_
rts = np.roots(num.coeffs)
pos = sorted(r.real / n for r in rts if abs(r.imag) < 1e-9 * max(1, abs(r)) and r.real > 0)
print('  S2 numerator: degree', num.order, 'positive roots (kappa):', pos)
assert len(pos) == 2 and all(abs(a_ - b_) < 1e-6 * b_ for a_, b_ in zip(pos, roots))
page.show('S2 zero 1', roots[0], 3, near='exactly zero')
page.show('S2 zero 2', roots[1], 2, near='exactly zero')
# a larger penalty to show the path
for kap in (1.0, 10.0):
    bb = ridge(G, c, kap * n)
    print(f'  kappa {kap}: df {df_ridge(kap * n):.3f}, S1 {bb[4]:.2f}, S2 {bb[5]:.2f}, BMI {bb[2]:.2f}')
b1 = ridge(G, c, 1.0 * n)
page.show('ridge k1 df', df_ridge(1.0 * n), 2, near='kappa = 1')
page.show('ridge k1 S1', b1[4], 2, near='kappa = 1')
page.show('ridge k1 S2', b1[5], 2, near='kappa = 1')

# Hoerl-Kennard: truth = least-squares fit, sigma^2 = s^2; exact MSE in canonical coordinates
alpha = alpha_ols                     # rotated true coefficients V' beta
sig2 = s2


def mse_parts(lam):
    var = math.fsum(sig2 * d2s / (d2s + lam) ** 2 for d2s in dsv ** 2)
    bias2 = math.fsum((lam * a / (d + lam)) ** 2 for a, d in zip(alpha, dsv ** 2))
    return var, bias2


mse0 = mse_parts(0.0)[0]
assert abs(mse0 - sig2 * math.fsum(1 / dsv ** 2)) < 1e-9 * mse0
kfine = np.exp(np.linspace(math.log(1e-5), math.log(10), 2001))
tot = np.array([math.fsum(mse_parts(k * n)) for k in kfine])
iS = int(np.argmin(tot))
kstar = kfine[iS]
hk_bound = sig2 / np.max(alpha ** 2)
print(f'  MSE(0) {mse0:.3f}; min {tot[iS]:.3f} at kappa {kstar:.5f}; ratio {tot[iS] / mse0:.4f}; HK bound kappa {hk_bound / n:.6f}')
page.show('mse0', mse0, 1, near='total mean squared error')
page.show('mse min', tot[iS], 1, near='minimum')
page.show('mse ratio', 100 * tot[iS] / mse0, 0, near='percent')
page.show('kstar', kstar, 5, near='minimum')
page.show('hk bound kappa', hk_bound / n, 5, near='guarantee')
page.show('df at kstar', df_ridge(kstar * n), 2, near='minimum')
# check the decrease for every lam below the bound, on a grid
small_l = np.linspace(0, hk_bound, 200)[1:]
vals = [math.fsum(mse_parts(l)) for l in small_l]
assert all(b < a for a, b in zip([mse0] + vals[:-1], vals))
# variance and bias of the smallest-direction coordinate
page.show('var share smallest', sig2 / dsv[-1] ** 2 / mse0 * 100, 0, near='smallest')
# shrinkage factors at the best kappa, and the share of the MSE reduction from the smallest direction
fk = (dsv ** 2) / (dsv ** 2 + kstar * n)
page.show('shrink smallest at kstar', fk[-1], 2, near='smallest principal direction')
page.show('shrink others at kstar', fk[-2], 2, near='other nine')
def term(j, lam):
    return (sig2 * dsv[j] ** 2 + lam ** 2 * alpha[j] ** 2) / (dsv[j] ** 2 + lam) ** 2
gain_small = term(P - 1, 0.0) - term(P - 1, kstar * n)
page.show('gain share smallest', 100 * gain_small / (mse0 - tot[iS]), 0, near='of the reduction')
# simulation check, 30 seeds x 1000 responses
mu = X @ bols
Bk = np.linalg.inv(G + kstar * n * np.eye(P)) @ X.T
Bo = np.linalg.inv(G) @ X.T
ratios = []
for s in range(30):
    rng = np.random.default_rng(17_000_000 + s)
    Y = mu[:, None] + math.sqrt(sig2) * rng.standard_normal((n, 1000))
    eo = Bo @ Y - bols[:, None]
    er = Bk @ Y - bols[:, None]
    ratios.append(math.fsum((er ** 2).ravel()) / math.fsum((eo ** 2).ravel()))
rs = sorted(ratios)
med = (rs[14] + rs[15]) / 2


def quart(v, q):
    pos = 29 * q
    lo = int(pos)
    return v[lo] + (v[min(lo + 1, 29)] - v[lo]) * (pos - lo)


print(f'  simulated MSE ratio median {med:.4f} IQR {quart(rs, .25):.4f} {quart(rs, .75):.4f}')
page.show('sim ratio med', 100 * med, 1, near='simulated')
page.show('sim ratio q1', 100 * quart(rs, .25), 1, near='simulated')
page.show('sim ratio q3', 100 * quart(rs, .75), 1, near='simulated')

# ======================= 3. lasso =======================
print('3. Lasso')
lam_max = float(np.max(np.abs(c)))
jmax = int(np.argmax(np.abs(c)))
assert NAMES[jmax] == 'BMI'
page.show('lam_max/n', lam_max / n, 3, near='lambda_{\\max}')
assert np.all(lasso_cd(G, c, lam_max) == 0)
assert np.count_nonzero(lasso_cd(G, c, lam_max * (1 - 1e-6))) == 1
# knots from scikit-learn's LARS-lasso (objective (1/2n)|.|^2 + a|b|_1, so lam = n a)
from sklearn.linear_model import lars_path  # noqa: E402
alphas, active, coefs = lars_path(X, y, method='lasso')
knots = alphas * n
ZTOL = 1e-10                      # LARS returns values like 1e-15 where a coefficient is zero
coefs = np.where(np.abs(coefs) < ZTOL, 0.0, coefs)
order = []
for k in range(1, coefs.shape[1]):
    for j in np.nonzero(coefs[:, k])[0]:
        if j not in order and coefs[j, k - 1] == 0:
            order.append(int(j))
print('  entry order:', [NAMES[j] for j in order], 'knots kappa:', np.round(knots / n, 4))
assert [NAMES[j] for j in order[:4]] == ['BMI', 'S5', 'BP', 'S3']
for k, lam in enumerate(knots):
    b_cd = lasso_cd(G, c, lam)
    assert np.allclose(b_cd, coefs[:, k], atol=1e-7), (k, b_cd, coefs[:, k])
page.text('entry 5', NAMES[order[4]])
page.text('entry 6', NAMES[order[5]])
page.show('knot 2 kappa', knots[1] / n, 3, near='S5')
page.show('knot 3 kappa', knots[2] / n, 3, near='S5')
# does any coefficient leave the active set on the path?
drops = []
for k in range(1, coefs.shape[1]):
    for j in range(P):
        if coefs[j, k - 1] != 0 and coefs[j, k] == 0:
            drops.append((NAMES[j], knots[k] / n))
print('  drops:', drops)
# t = 1000 in unit-length scaling: which variables are active?
tl = np.array([math.fsum(np.abs(coefs[:, k]) * math.sqrt(n)) for k in range(coefs.shape[1])])
k1000 = int(np.searchsorted(tl, 1000))
act1000 = [NAMES[j] for j in np.nonzero(coefs[:, k1000])[0]]   # coefs already zeroed below ZTOL
assert sorted(act1000) == sorted(['BMI', 'S5', 'BP', 'S3']), act1000
assert abs(tl[-1] - t_ols) < 1e-6
# S3 enters with a negative sign, returns to zero, and re-enters positive
j3 = NAMES.index('S3')
sgn = np.sign(coefs[j3])
first_neg = int(np.argmax(sgn < 0))
k_zero = next(k for k in range(first_neg, coefs.shape[1]) if sgn[k] == 0)
k_back = next(k for k in range(k_zero, coefs.shape[1]) if sgn[k] != 0)
assert np.all(sgn[first_neg:k_zero] < 0) and np.all(sgn[k_zero:k_back] == 0)
assert np.all(sgn[k_back:] > 0) and coefs[j3, -1] > 0
assert drops == [('S3', knots[k_zero] / n)], drops
# the knots bracket the zero stretch: S3 is zero strictly inside it and nonzero just outside
zlo, zhi = knots[k_back - 1] / n, knots[k_zero] / n
print(f'  S3 zero for kappa in [{zlo:.4f}, {zhi:.4f}]')
for kap, want in ((zhi * 1.01, -1), ((zlo + zhi) / 2, 0), (zlo * 0.99, 1)):
    assert np.sign(lasso_cd(G, c, kap * n)[j3]) == want, kap
page.show('S3 drop kappa', zhi, 3, near='S3')
page.show('S3 back kappa', zlo, 3, near='S3')
# the two-input picture (BMI and BP alone), budget t = 15
i2 = [2, 3]
G2, c2 = G[np.ix_(i2, i2)], c[i2]
b2ols = np.linalg.solve(G2, c2)
lam_corner = c2[0] - G2[0, 0] * 15.0          # lasso solution (15, 0) needs this lambda
assert lam_corner > 0 and abs(c2[1] - G2[1, 0] * 15.0) <= lam_corner   # KKT for BP at zero
assert np.allclose(lasso_cd(G2, c2, lam_corner), [15.0, 0.0])
lo_, hi_ = 0.0, 1e7
for _ in range(200):
    mid = (lo_ + hi_) / 2
    if np.linalg.norm(np.linalg.solve(G2 + mid * np.eye(2), c2)) > 15.0:
        lo_ = mid
    else:
        hi_ = mid
b2r = np.linalg.solve(G2 + hi_ * np.eye(2), c2)
page.show('two ols BMI', b2ols[0], 1, near='BMI and BP')
page.show('two ols BP', b2ols[1], 1, near='BMI and BP')
page.show('two ridge BMI', b2r[0], 1, near='disk')
page.show('two ridge BP', b2r[1], 1, near='disk')
# 10-fold CV on the full data, folds from seed 20261118
rng = np.random.default_rng(20261118)
fold = rng.permutation(n) % 10
lgrid = lam_max / n * np.exp(np.linspace(0, math.log(1e-4), 100))      # kappa grid
cv = np.zeros((10, len(lgrid)))
for f in range(10):
    tr, te = fold != f, fold == f
    Xt, yt, mx, sx, yb = standardize(Xraw[tr], yraw[tr])
    Gt, ct = Xt.T @ Xt, Xt.T @ yt
    b = np.zeros(P)
    for k, kap in enumerate(lgrid):
        b = lasso_cd(Gt, ct, kap * tr.sum(), b)
        pred = yb + ((Xraw[te] - mx) / sx) @ b
        cv[f, k] = math.fsum((yraw[te] - pred) ** 2) / te.sum()
cvm = cv.mean(0)
cv_ols = []
for f in range(10):
    tr, te = fold != f, fold == f
    Xt, yt, mx, sx, yb = standardize(Xraw[tr], yraw[tr])
    bo = np.linalg.solve(Xt.T @ Xt, Xt.T @ yt)
    pred = yb + ((Xraw[te] - mx) / sx) @ bo
    cv_ols.append(math.fsum((yraw[te] - pred) ** 2) / te.sum())
cv_ols_mean = math.fsum(cv_ols) / 10
print(f'  least squares, same folds: {cv_ols_mean:.1f}')
assert abs(cvm.min() - cv_ols_mean) / cv_ols_mean < 0.001
assert abs(ridge_loo(kL * n)[0] - ridge_loo(0)[0]) / ridge_loo(0)[0] < 0.001
page.show('cv ols', cv_ols_mean, 1, near='same folds')
cvse = cv.std(0, ddof=1) / math.sqrt(10)
iM = int(np.argmin(cvm))
i1 = int(np.min(np.nonzero(cvm <= cvm[iM] + cvse[iM])[0]))
bM = lasso_cd(G, c, lgrid[iM] * n)
b1se = lasso_cd(G, c, lgrid[i1] * n)
print(f'  CV min kappa {lgrid[iM]:.4f} cv {cvm[iM]:.1f} nonzero {np.count_nonzero(bM)}: {[NAMES[j] for j in np.nonzero(bM)[0]]}')
print(f'  1SE   kappa {lgrid[i1]:.4f} cv {cvm[i1]:.1f} nonzero {np.count_nonzero(b1se)}: {[NAMES[j] for j in np.nonzero(b1se)[0]]}')
page.show('lasso cv kappa', lgrid[iM], 3, near='cross-validation')
page.show('lasso cv nonzero', np.count_nonzero(bM), 0, near='cross-validation')
page.show('lasso 1se kappa', lgrid[i1], 2, near='one-standard-error')
page.show('lasso 1se nonzero', np.count_nonzero(b1se), 0, near='one-standard-error')
page.show('cv min', cvm[iM], 1, near='same folds')
page.show('cv gap', cv_ols_mean - cvm.min(), 1, near='lower by')
page.show('cv gap pct', 100 * (cv_ols_mean - cvm.min()) / cv_ols_mean, 3, near='lower by')
page.show('cv 1se', cvm[i1], 0, near='one-standard-error')
for j in np.nonzero(b1se)[0]:
    print(f'   1se {NAMES[j]} {b1se[j]:.2f} (ols {bols[j]:.2f})')
# KKT check at the 1SE solution
grad = c - G @ b1se
for j in range(P):
    if b1se[j] != 0:
        assert abs(grad[j] - lgrid[i1] * n * np.sign(b1se[j])) < 1e-6 * n
    else:
        assert abs(grad[j]) <= lgrid[i1] * n + 1e-6
inactive_corr = max(abs(grad[j]) / n for j in range(P) if b1se[j] == 0)
page.show('kkt max inactive', inactive_corr, 2, near='inactive')
page.show('kkt lambda', lgrid[i1], 2, near='inactive')

# the orthonormal case, checked numerically on a random orthonormal design
rng = np.random.default_rng(7)
Qo, _ = np.linalg.qr(rng.standard_normal((40, 5)))
yo = rng.standard_normal(40) * 2
bo = Qo.T @ yo
for lam in (0.3, 1.0, 2.5):
    bl = lasso_cd(Qo.T @ Qo, Qo.T @ yo, lam)
    assert np.allclose(bl, [soft(v, lam) for v in bo], atol=1e-9)
    assert np.allclose(ridge(Qo.T @ Qo, Qo.T @ yo, lam), bo / (1 + lam))

# ======================= 4. prediction on held-out patients =======================
print('4. Held-out prediction, 30 seeds')
kgrid_r = np.exp(np.linspace(math.log(1e-4), math.log(1e2), 60))
results = {}
for ntr in (50, 221):
    rows = []
    sel = np.zeros(P, int)
    for s in range(30):
        rng = np.random.default_rng(18_000_000 + s)
        perm = rng.permutation(n)
        tr, te = perm[:ntr], perm[ntr:]
        fold = rng.permutation(ntr) % 10
        Xt, yt, mx, sx, yb = standardize(Xraw[tr], yraw[tr])
        Gt, ct = Xt.T @ Xt, Xt.T @ yt
        lmax = float(np.max(np.abs(ct))) / ntr
        lg = lmax * np.exp(np.linspace(0, math.log(1e-4), 60))
        cvr = np.zeros((10, len(kgrid_r)))
        cvl = np.zeros((10, len(lg)))
        for f in range(10):
            a, bmask = fold != f, fold == f
            Xa, ya, mxa, sxa, yba = standardize(Xraw[tr][a], yraw[tr][a])
            Ga, ca = Xa.T @ Xa, Xa.T @ ya
            Xb = (Xraw[tr][bmask] - mxa) / sxa
            yb_true = yraw[tr][bmask]
            for k, kap in enumerate(kgrid_r):
                cvr[f, k] = math.fsum((yb_true - yba - Xb @ ridge(Ga, ca, kap * a.sum())) ** 2)
            bb = np.zeros(P)
            for k, kap in enumerate(lg):
                bb = lasso_cd(Ga, ca, kap * a.sum(), bb)
                cvl[f, k] = math.fsum((yb_true - yba - Xb @ bb) ** 2)
        kr = kgrid_r[int(np.argmin(cvr.sum(0)))]
        kl = lg[int(np.argmin(cvl.sum(0)))]
        Xte = (Xraw[te] - mx) / sx
        def mse(b):
            return math.fsum((yraw[te] - yb - Xte @ b) ** 2) / len(te)
        b_ols = np.linalg.lstsq(Xt, yt, rcond=None)[0]
        b_r = ridge(Gt, ct, kr * ntr)
        b_l = lasso_cd(Gt, ct, kl * ntr)
        sel += (b_l != 0)
        rows.append((mse(b_ols), mse(b_r), mse(b_l), int(np.count_nonzero(b_l)),
                     mse(np.zeros(P))))
    arr = np.array(rows)
    def mi(v):
        v = sorted(v)
        return (v[14] + v[15]) / 2, quart(v, .25), quart(v, .75)
    res = {lab: mi(arr[:, j]) for j, lab in enumerate(['ols', 'ridge', 'lasso', 'k', 'null'])}
    res['ridge_ratio'] = mi(arr[:, 1] / arr[:, 0])
    res['lasso_ratio'] = mi(arr[:, 2] / arr[:, 0])
    res['ridge_wins'] = int((arr[:, 1] < arr[:, 0]).sum())
    res['lasso_wins'] = int((arr[:, 2] < arr[:, 0]).sum())
    res['sel'] = dict(zip(NAMES, sel.tolist()))
    results[ntr] = res
    print(f'  n_train {ntr}:', {k: (np.round(v, 3) if isinstance(v, tuple) else v) for k, v in res.items()})
    for lab in ('ols', 'ridge', 'lasso'):
        m_, a_, b_ = res[lab]
        page.show(f'{ntr} {lab} med', m_, 0, near=f'With {ntr} training patients', window=420)
        page.show(f'{ntr} {lab} q1', a_, 0, near=f'With {ntr} training patients', window=420)
        page.show(f'{ntr} {lab} q3', b_, 0, near=f'With {ntr} training patients', window=420)
    page.show(f'{ntr} ridge wins', res['ridge_wins'], 0, near=f'With {ntr} training patients', window=420)
    page.show(f'{ntr} lasso wins', res['lasso_wins'], 0, near=f'With {ntr} training patients', window=420)
    page.show(f'{ntr} lasso k med', res['k'][0], 1, near=f'With {ntr} training patients', window=420)
    page.show(f'{ntr} ridge ratio', res['ridge_ratio'][0], 2, near='median ratio')
    page.show(f'{ntr} lasso ratio', res['lasso_ratio'][0], 2, near='median ratio')
for nm_ in ('BMI', 'S5', 'S1', 'S2'):
    page.show(f'sel50 {nm_}', results[50]['sel'][nm_], 0, near='50 training')
    page.show(f'sel221 {nm_}', results[221]['sel'][nm_], 0, near='with 221')

# ======================= 5. degrees of freedom of the lasso =======================
print('5. Lasso degrees of freedom, 30 seeds x 200')
lam_df = lgrid[i1] * n
mu = X @ bols
sig = math.sqrt(s2)
dfcov, dfnz = [], []
for s in range(30):
    rng = np.random.default_rng(19_000_000 + s)
    acc, nz = [], []
    b = np.zeros(P)
    for rep in range(200):
        eps = sig * rng.standard_normal(n)
        ys = mu + eps
        ys_c = ys - ys.mean()
        b = lasso_cd(G, X.T @ ys_c, lam_df, b)
        fit = ys.mean() + X @ b
        acc.append(math.fsum(fit * eps))
        nz.append(np.count_nonzero(b) + 1)          # + 1 for the intercept
    dfcov.append(math.fsum(acc) / 200 / s2)
    dfnz.append(F(int(sum(nz)), 200))              # exact: a count over 200 replications
v1, v2 = sorted(dfcov), sorted(dfnz)
print(f'  df by covariance: median {(v1[14]+v1[15])/2:.3f} IQR {quart(v1,.25):.3f}-{quart(v1,.75):.3f}')
print(f'  mean nonzero + 1: median {(v2[14]+v2[15])/2:.3f} IQR {quart(v2,.25):.3f}-{quart(v2,.75):.3f}')
page.show('df cov med', (v1[14] + v1[15]) / 2, 2, near='covariance')
page.show('df cov q1', quart(v1, .25), 2, near='covariance')
page.show('df cov q3', quart(v1, .75), 2, near='covariance')
page.show('df nz med', (v2[14] + v2[15]) / 2, 2, near='nonzero')   # exact Fraction: half-way values round up
page.show('df nz q1', v2[7] + (v2[8] - v2[7]) * F(1, 4), 2, near='nonzero')     # quart() in exact arithmetic
page.show('df nz q3', v2[21] + (v2[22] - v2[21]) * F(3, 4), 2, near='nonzero')

# ======================= 6. worked problems =======================
print('6. Worked problems')
# Problem 1: two standardized inputs with correlation rho, X'X = n [[1, r], [r, 1]]
nn, rho = 100, F(9, 10)
Gp = [[nn, nn * rho], [nn * rho, nn]]
cp = [F(60), F(50)]                       # X'y
det = Gp[0][0] * Gp[1][1] - Gp[0][1] ** 2
bo_ = [(Gp[1][1] * cp[0] - Gp[0][1] * cp[1]) / det, (Gp[0][0] * cp[1] - Gp[0][1] * cp[0]) / det]
lam = F(10)
Gl = [[Gp[0][0] + lam, Gp[0][1]], [Gp[1][0], Gp[1][1] + lam]]
detl = Gl[0][0] * Gl[1][1] - Gl[0][1] ** 2
br_ = [(Gl[1][1] * cp[0] - Gl[0][1] * cp[1]) / detl, (Gl[0][0] * cp[1] - Gl[0][1] * cp[0]) / detl]
print('  wp1 ols', bo_, [float(v) for v in bo_], 'ridge', br_, [float(v) for v in br_])
for lab, v in zip(['wp1 ols1', 'wp1 ols2'], bo_):
    page.text(lab, f'{v.numerator}/{v.denominator}' if v.denominator != 1 else str(v.numerator))
for lab, v in zip(['wp1 r1', 'wp1 r2'], br_):
    page.show(lab, v, 4, section='Worked problems')
# eigen: d^2 = n (1 +- rho)
page.show('wp1 d2 big', nn * (1 + rho), 0, section='Worked problems')
page.show('wp1 d2 small', nn * (1 - rho), 0, section='Worked problems')
page.show('wp1 f big', (nn * (1 + rho)) / (nn * (1 + rho) + lam), 3, section='Worked problems')
page.show('wp1 f small', (nn * (1 - rho)) / (nn * (1 - rho) + lam), 3, section='Worked problems')
# Problem 2: lasso on the same two inputs: lambda_max and the first knot
lmax2 = max(abs(v) for v in cp)
page.show('wp2 lmax', lmax2, 0, section='Worked problems')
# with only input 1 active: b1 = (60 - lam)/100; input 2 enters when |50 - 90 b1| = lam
# 50 - 0.9 (60 - lam) = lam -> 50 - 54 + 0.9 lam = lam -> lam = -40 ? check sign
# correlation of input 2 with residual: c2 - G21 b1 = 50 - 90 (60 - lam)/100 = -4 + 0.9 lam
# enters when |-4 + 0.9 lam| = lam: lam = -4 + 0.9 lam -> lam = -40 (no); 4 - 0.9 lam = lam -> lam = 40/19
lam2 = F(40, 19)
b1_at = (cp[0] - lam2) / nn
assert abs(cp[1] - Gp[1][0] * b1_at) == lam2
page.text('wp2 knot', '40/19')
page.show('wp2 knot dec', lam2, 2, section='Worked problems')
page.show('wp2 b1 at knot', b1_at, 4, section='Worked problems')
# at lam = 1 both active: solve G b = c - lam * s with s = (+1, -1)
lam1 = F(1)
rhs = [cp[0] - lam1, cp[1] + lam1]
bb_ = [(Gp[1][1] * rhs[0] - Gp[0][1] * rhs[1]) / det, (Gp[0][0] * rhs[1] - Gp[0][1] * rhs[0]) / det]
print('  wp2 lasso at lam 1:', bb_, [float(v) for v in bb_])
assert bb_[0] > 0 and bb_[1] < 0
for lab, v in zip(['wp2 b1', 'wp2 b2'], bb_):
    page.text(lab, f'{v.numerator}/{v.denominator}')
# Problem 3: Hoerl-Kennard, one direction
# MSE(lam) = sig2 d2/(d2+lam)^2 + lam^2 a^2/(d2+lam)^2, minimized at lam = sig2/a^2
d2_, a_, s2_ = F(4), F(1), F(2)
lamopt = s2_ / a_ ** 2
mse = lambda l: (s2_ * d2_ + l * l * a_ * a_) / (d2_ + l) ** 2
assert mse(lamopt) < mse(lamopt - F(1, 1000)) and mse(lamopt) < mse(lamopt + F(1, 1000))
page.text('wp3 mse0', f'{mse(0).numerator}/{mse(0).denominator}')
page.text('wp3 mseopt', f'{mse(lamopt).numerator}/{mse(lamopt).denominator}')
assert mse(lamopt) == s2_ / (d2_ + lamopt)

json.dump({
    'names': NAMES,
    'ridge_kappa': kgrid.tolist(),
    'ridge_path': [ridge(G, c, k * n).tolist() for k in kgrid],
    'ridge_df': [df_ridge(k * n) for k in kgrid],
    'ridge_loo': loo.tolist(), 'ridge_loo_kappa': float(kL),
    'lasso_kappa': lgrid.tolist(),
    'lasso_path': [lasso_cd(G, c, k * n).tolist() for k in lgrid],
    'lasso_cv': cvm.tolist(), 'lasso_cvse': cvse.tolist(), 'lasso_min': float(lgrid[iM]),
    'lasso_1se': float(lgrid[i1]),
    'hk_kappa': kfine.tolist(), 'hk_var': [mse_parts(k * n)[0] for k in kfine],
    'hk_bias2': [mse_parts(k * n)[1] for k in kfine], 'hk_kstar': float(kstar),
    'hk_bound': float(hk_bound / n),
    'two': {'G': (G[np.ix_([2, 3], [2, 3])]).tolist(), 'c': c[[2, 3]].tolist(), 'yy': float(y @ y)},
}, open(os.path.join(HERE, 'data', 'ridge-and-lasso-regression.json'), 'w'))
page.done()
