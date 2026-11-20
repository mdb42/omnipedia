"""Numbers for the library article arma-models (statistics collection, unit Stochastic Processes and Time
Series).

System Python (NumPy, SciPy; pandas for the NCHS loader). statsmodels is not installed in either Python, so
every estimator is written out here and in tstools.py. Runs in about six minutes (the Iowa fits use 15 starts each, and a second set of 8 to check them).

Part 1 (exact checks): autocovariances of an AR(1), an MA(2) and an AR(2) from the psi weights against the
  closed forms and the Yule-Walker recursion; the PACF of the AR(2) by Durbin-Levinson; Durbin-Levinson
  against direct solution of the prediction equations; the MA(1) pair theta and 1/theta.
Part 2 (AR(1) estimators): Yule-Walker, least squares with an intercept, and the Gaussian maximum
  likelihood estimate (sample mean removed, exact stationary likelihood, sigma^2 profiled out, golden-section
  search), for phi = 0.5, 0.9, 0.98 and n = 52, 261; 30 seeds (1-30) x 1,000 series; median over seeds of
  the average bias, and coverage of the Wald interval phi_hat +- 1.96 sqrt((1 - phi_hat^2)/n) built on the
  least-squares estimate.
Part 3 (forecast intervals): AR(1), phi = 0.9, n = 261, fitted by maximum likelihood; coverage of the
  plug-in 95% interval at horizons 1, 4, 13, 52, against the interval with the true parameters; 30 seeds
  (101-130) x 1,000 series.
Part 4 (Iowa): weekly all-cause deaths, 2014-2018 (261 weeks) for fitting and 2019 (52 weeks) for testing.
  Regression on the trend and three annual harmonics with ARMA(p, q) errors, p <= 3, q <= 2, exact Gaussian
  likelihood (tstools.RegArma); AIC and AICc; Ljung-Box on the standardized innovations; forecasts of 2019
  from the end of 2018 with 80% and 95% intervals (including the variance of the GLS coefficients, ARMA
  parameters fixed), one-step-ahead forecasts through 2019 with parameters fixed; the seasonal naive method
  (Hyndman and Athanasopoulos, 2021, sections 5.2 and 5.5); the PACF of the least-squares residuals.
Worked problems: exact arithmetic.

Run: python tools/experiments/statistics/arma-models.py
"""
import math
import os
import sys
import time
from fractions import Fraction as Fr

import numpy as np
from scipy import linalg, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tstools as ts  # noqa: E402
from pagecheck import Page, fmt as F  # noqa: E402

T0 = time.time()
page = Page('arma-models', allow_missing='--draft' in sys.argv)
chk = page.show
Z975 = stats.norm.ppf(0.975)
Z90 = stats.norm.ppf(0.90)


def med_iqr(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))


# ---------------------------------------------------------------- Part 1
print('=== Part 1: exact checks ===')
g = ts.arma_acvf([0.6], [], 1.0, 5)
assert np.allclose(g, [0.6 ** h / 0.64 for h in range(6)], atol=1e-12)
g = ts.arma_acvf([], [0.4, 0.3], 1.0, 4)
assert np.allclose(g, [1 + 0.16 + 0.09, 0.4 + 0.4 * 0.3, 0.3, 0, 0], atol=1e-12)
chk('ma2 g0', 1 + Fr(16, 100) + Fr(9, 100), 2, near='MA(2)')
chk('ma2 g1', Fr(4, 10) + Fr(12, 100), 2, near='MA(2)')
# AR(2): X_t = 0.5 X_{t-1} + 0.3 X_{t-2} + Z_t
p1, p2 = Fr(1, 2), Fr(3, 10)
rho1 = p1 / (1 - p2)
rho2 = p1 * rho1 + p2
rho3 = p1 * rho2 + p2 * rho1
g0 = 1 / (1 - p1 * rho1 - p2 * rho2)
ga = ts.arma_acvf([0.5, 0.3], [], 1.0, 12)
assert abs(ga[0] - float(g0)) < 1e-10 and abs(ga[1] / ga[0] - float(rho1)) < 1e-12
assert abs(ga[2] / ga[0] - float(rho2)) < 1e-12 and abs(ga[3] / ga[0] - float(rho3)) < 1e-12
for lab, v, k in (('ar2 rho1', rho1, 4), ('ar2 rho2', rho2, 4), ('ar2 rho3', rho3, 4), ('ar2 g0', g0, 4)):
    chk(lab, v, k, near='AR(2)')
roots = np.roots([-0.3, -0.5, 1.0])
print('AR(2) roots', roots)
chk('ar2 root a', float(max(abs(roots))), 3, near='roots')
chk('ar2 root b', float(min(abs(roots))), 3, near='roots')
Phi, v, alpha = ts.durbin_levinson(ga)
print('AR(2) PACF', np.round(alpha[:6], 6), 'v', np.round(v[:4], 6))
assert abs(alpha[1] - float(rho1)) < 1e-12 and abs(alpha[2] - 0.3) < 1e-12 and np.all(np.abs(alpha[3:]) < 1e-12)
assert abs(v[2] - 1.0) < 1e-10 and abs(v[11] - 1.0) < 1e-10
chk('ar2 pacf1', rho1, 4, near='partial autocorrelations')
chk('ar2 v1', g0 * (1 - rho1 ** 2), 4, near='v_1')
# Durbin-Levinson against direct solution, on the sample autocovariances of Iowa's residuals (below)

# MA(1) with theta = 0.8: partial autocorrelations
_, _, a_ma = ts.durbin_levinson(ts.arma_acvf([], [0.8], 1.0, 5))
for h in (1, 2, 3, 4):
    chk(f'ma1 pacf {h}', a_ma[h], 4, near='MA(1) with')
# sample PACF of the AR(2) beyond lag 2, n = 261
v3, v4 = [], []
for seed in range(501, 531):
    rng = np.random.default_rng(seed)
    nn = 261
    z = rng.standard_normal((1000, nn + 200))
    xx = np.zeros_like(z)
    for tt in range(2, nn + 200):
        xx[:, tt] = 0.5 * xx[:, tt - 1] + 0.3 * xx[:, tt - 2] + z[:, tt]
    xx = xx[:, 200:]
    a3, a4 = [], []
    for row in xx:
        _, _, al_ = ts.durbin_levinson(ts.acvf(row, 4))
        a3.append(al_[3])
        a4.append(al_[4])
    v3.append(float(nn * np.var(a3)))
    v4.append(float(nn * np.var(a4)))
chk('pacf var3', med_iqr(v3)[0], 2, near='variance of')
chk('pacf var4', med_iqr(v4)[0], 2, near='variance of')
print('AR(2) sample PACF n Var lag 3, 4:', med_iqr(v3), med_iqr(v4))

# MA(1): theta and 1/theta
for th, s2 in ((0.5, 1.0), (2.0, 0.25)):
    gg = ts.arma_acvf([], [th], s2, 2)
    assert np.allclose(gg, [1.25, 0.5, 0.0])

# ---------------------------------------------------------------- Part 2: AR(1) estimators
print('=== Part 2: AR(1) estimators ===')


def sim_ar1(rng, phi, n, reps, sigma=1.0):
    x = np.empty((reps, n))
    x[:, 0] = rng.standard_normal(reps) * sigma / math.sqrt(1 - phi * phi)
    z = rng.standard_normal((reps, n)) * sigma
    for t in range(1, n):
        x[:, t] = phi * x[:, t - 1] + z[:, t]
    return x


def ar1_estimates(x, center=None):
    """center=None: remove the sample mean; otherwise remove the given known mean."""
    n = x.shape[1]
    d = x - (x.mean(axis=1, keepdims=True) if center is None else center)
    A = np.einsum('ij,ij->i', d, d)                     # sum_t d_t^2
    Bc = np.einsum('ij,ij->i', d[:, 1:], d[:, :-1])     # sum_t d_t d_{t-1}
    yw = Bc / A
    # least squares with an intercept: regress x_t on x_{t-1}, t = 2..n
    u = x[:, :-1] - x[:, :-1].mean(axis=1, keepdims=True)
    w = x[:, 1:] - x[:, 1:].mean(axis=1, keepdims=True)
    ls = np.einsum('ij,ij->i', u, w) / np.einsum('ij,ij->i', u, u)
    # Gaussian MLE, mean = sample mean: maximize -(n/2) log S(phi) + (1/2) log(1 - phi^2),
    # S(phi) = (1 - phi^2) d_1^2 + sum_{t>=2} (d_t - phi d_{t-1})^2
    #        = A - 2 phi Bc + phi^2 (sum_{t=1}^{n-1} d_t^2 - d_1^2)
    Cq = np.einsum('ij,ij->i', d[:, :-1], d[:, :-1]) - d[:, 0] ** 2

    def negll(ph):
        S = A - 2 * ph * Bc + ph * ph * Cq
        return 0.5 * n * np.log(S) - 0.5 * np.log(1 - ph * ph)

    lo = np.full(len(A), -0.99999)
    hi = np.full(len(A), 0.99999)
    gr = (math.sqrt(5) - 1) / 2
    c = hi - gr * (hi - lo)
    e = lo + gr * (hi - lo)
    fc, fe = negll(c), negll(e)
    for _ in range(80):
        left = fc < fe
        hi = np.where(left, e, hi)
        lo = np.where(left, lo, c)
        c_new = hi - gr * (hi - lo)
        e_new = lo + gr * (hi - lo)
        c, e = c_new, e_new
        fc, fe = negll(c), negll(e)
    ml = (lo + hi) / 2
    return yw, ls, ml


est = {}
for n in (52, 261):
    for phi in (0.5, 0.9, 0.98):
        b_yw, b_ls, b_ml, cov = [], [], [], []
        for seed in range(1, 31):
            rng = np.random.default_rng(seed * 100 + int(phi * 100) + n)
            x = sim_ar1(rng, phi, n, 1000)
            yw, ls, ml = ar1_estimates(x)
            b_yw.append(float(np.mean(yw) - phi))
            b_ls.append(float(np.mean(ls) - phi))
            b_ml.append(float(np.mean(ml) - phi))
            se = np.sqrt(np.clip(1 - ls ** 2, 0, None) / n)
            cov.append(float(np.mean(np.abs(ls - phi) <= Z975 * se)))
        est[(n, phi)] = [med_iqr(v) for v in (b_yw, b_ls, b_ml, cov)]
        r = est[(n, phi)]
        print(f'n={n} phi={phi}: bias YW {r[0][0]:+.4f}, LS {r[1][0]:+.4f}, ML {r[2][0]:+.4f}; Wald coverage {r[3][0]:.3f} ({r[3][1]:.3f}, {r[3][2]:.3f})')
        page.text(f'est row {n} {phi}', f'| {n} | {F(phi, 2)} | {F(r[0][0], 3)} | {F(r[1][0], 3)} | {F(r[2][0], 3)} | {F(r[3][0], 3)} |',
                  section='Estimation')
chk('sd 261 0.9', math.sqrt((1 - 0.81) / 261), 3, near='0.9')

# ---------------------------------------------------------------- Part 3: forecast intervals
print('=== Part 3: forecast interval coverage, AR(1) phi = 0.9, n = 261 ===')
phi, n = 0.9, 261
H = (1, 4, 13, 52)
cov_fit = {h: [] for h in H}
cov_true = {h: [] for h in H}
cov_mknown = {h: [] for h in H}      # mean known (0), phi and sigma^2 estimated
cov_pknown = {h: [] for h in H}      # phi known, mean and sigma^2 estimated
bias_mk, bias_me = [], []


def s2_of(dd, ph):
    S = (1 - ph ** 2) * dd[:, 0] ** 2 + np.sum((dd[:, 1:] - ph[:, None] * dd[:, :-1]) ** 2, axis=1)
    return S / dd.shape[1]


for seed in range(101, 131):
    rng = np.random.default_rng(seed)
    x = sim_ar1(rng, phi, n + 52, 1000)
    xt, xf = x[:, :n], x[:, n:]
    _, _, ml = ar1_estimates(xt)
    _, _, ml0 = ar1_estimates(xt, center=0.0)
    bias_mk.append(float(np.mean(ml0) - phi))
    bias_me.append(float(np.mean(ml) - phi))
    m = xt.mean(axis=1)
    d = xt - m[:, None]
    s2 = s2_of(d, ml)
    s20 = s2_of(xt, ml0)
    phk = np.full(len(m), phi)
    s2k = s2_of(d, phk)
    for h in H:
        def cover(mean_, ph_, s2_):
            pred = mean_ + ph_ ** h * (xt[:, -1] - mean_)
            sd = np.sqrt(s2_ * (1 - ph_ ** (2 * h)) / (1 - ph_ ** 2))
            return float(np.mean(np.abs(xf[:, h - 1] - pred) <= Z975 * sd))
        cov_fit[h].append(cover(m, ml, s2))
        cov_mknown[h].append(cover(np.zeros_like(m), ml0, s20))
        cov_pknown[h].append(cover(m, phk, s2k))
        pt = phi ** h * xt[:, -1]
        st = math.sqrt((1 - phi ** (2 * h)) / (1 - phi ** 2))
        cov_true[h].append(float(np.mean(np.abs(xf[:, h - 1] - pt) <= Z975 * st)))
for h in H:
    a, b = med_iqr(cov_fit[h]), med_iqr(cov_true[h])
    c0, ck = med_iqr(cov_mknown[h]), med_iqr(cov_pknown[h])
    print(f'h={h}: fitted {a[0]:.3f} ({a[1]:.3f}, {a[2]:.3f}); true {b[0]:.3f}; mean known {c0[0]:.3f}; phi known {ck[0]:.3f}')
    if h == 52:
        chk('mk52', c0[0], 3, near='mean known')
        chk('bias mean known', med_iqr(bias_mk)[0], 4, near='doubles')
        chk('bias mean est', med_iqr(bias_me)[0], 4, near='with it estimated')
        print('ML bias, mean known / estimated:', med_iqr(bias_mk), med_iqr(bias_me))
        chk('pk52', ck[0], 3, near='mean known')
    page.text(f'fc row {h}', f'| {h} | {F(math.sqrt((1 - phi ** (2 * h)) / (1 - phi ** 2)), 2)} | {F(b[0], 3)} | {F(a[0], 3)} | {F(a[1], 3)} to {F(a[2], 3)} | {F(c0[0], 3)} | {F(ck[0], 3)} |',
              section='Forecasting')

# ---------------------------------------------------------------- Part 4: Iowa
print('=== Part 4: Iowa ===')
d = ts.iowa()
y = d['allc']
t = np.arange(313)
X = ts.harmonic_design(t)
ntr = 261
assert list(d['year'][ntr:]) == [2019] * 52 and d['year'][ntr - 1] == 2018
ytr, Xtr, yte, Xte = y[:ntr], X[:ntr], y[ntr:], X[ntr:]

# least-squares residuals: ACF, PACF, Durbin-Levinson vs direct
bols, *_ = np.linalg.lstsq(Xtr, ytr, rcond=None)
eols = ytr - Xtr @ bols
gh = ts.acvf(eols, 10)
Phi, vv, al = ts.durbin_levinson(gh)
for k in (3, 10):
    direct = np.linalg.solve(linalg.toeplitz(gh[:k]), gh[1:k + 1])
    assert np.max(np.abs(direct - Phi[k])) < 1e-10
rr = gh / gh[0]
print('OLS residual acf', np.round(rr[1:6], 3), 'pacf', np.round(al[1:6], 3))
for h in (1, 2, 3, 4, 5):
    chk(f'resid acf {h}', rr[h], 2, near='partial autocorrelations of the residuals')
    chk(f'resid pacf {h}', al[h], 2, near='partial autocorrelations of the residuals')
chk('pacf band', Z975 / math.sqrt(ntr), 3, near='partial autocorrelations of the residuals')
chk('ols sd', math.sqrt(np.mean(eols ** 2)), 1, near='least-squares residuals')

fits = {}
for p in range(4):
    for q in range(3):
        fits[(p, q)] = ts.RegArma(ytr, Xtr, p, q).fit()
        if p + q:
            # a second, independent set of 8 random starts must not improve the maximum by more than 0.01
            chk2 = ts.RegArma(ytr, Xtr, p, q).fit(n_random=8, seed=1)
            assert chk2.m2ll > fits[(p, q)].m2ll - 0.01, ((p, q), chk2.m2ll, fits[(p, q)].m2ll)
best = min(fits, key=lambda k: fits[k].aicc)
amin = fits[best].aicc
assert best == (3, 1)
for p in range(4):
    cells = ' | '.join(F(fits[(p, q)].aicc - amin, 2) for q in range(3))
    page.text(f'aicc row {p}', f'| {p} | {cells} |', section='Iowa: fitting 2014 to 2018')
for key in fits:
    m = fits[key]
    print(key, f'AICc {m.aicc:.2f} AIC {m.aic:.2f} -2loglik {m.m2ll:.2f}', np.round(m.phi, 3), np.round(m.theta, 3), round(math.sqrt(m.s2), 2))
chk('aicc min', amin, 1, near='smallest')
m00, m11, m31, m10 = fits[(0, 0)], fits[(1, 1)], fits[(3, 1)], fits[(1, 0)]
for lab, m in (('11', m11), ('31', m31), ('10', m10)):
    for j, v in enumerate(m.phi, 1):
        chk(f'phi{j} {lab}', v, 3, section='Iowa: fitting 2014 to 2018')
    for j, v in enumerate(m.theta, 1):
        chk(f'theta{j} {lab}', v, 3, section='Iowa: fitting 2014 to 2018')
    chk(f'sigma {lab}', math.sqrt(m.s2), 1, section='Iowa: fitting 2014 to 2018')
chk('sigma 00', math.sqrt(m00.s2), 1, section='Iowa: fitting 2014 to 2018')
# roots of the ARMA(3,1)
ar_roots = np.roots(np.r_[-m31.phi[::-1], 1.0])
ma_root = -1 / m31.theta[0]
print('ARMA(3,1) AR roots', ar_roots, '|.|', np.abs(ar_roots), 'MA root', ma_root)
cpx = ar_roots[np.argmax(np.abs(np.imag(ar_roots)))]
chk('ar root real pos', float(max(np.real(ar_roots))), 3, near='root')
chk('ar root cpx re', float(np.real(cpx)), 3, near='root')
chk('ar root cpx im', abs(float(np.imag(cpx))), 3, near='root')
chk('ar root cpx mod', abs(cpx), 2, near='modulus')
chk('ma root 31', ma_root, 3, near='root')
period = 2 * math.pi / abs(math.atan2(np.imag(cpx), np.real(cpx)))
print('period of the complex pair (weeks):', period)
chk('cpx period', period, 1, near='period')
g31 = ts.arma_acvf(m31.phi, m31.theta, 1.0, 5)
for h in range(1, 6):
    chk(f'm31 rho {h}', g31[h] / g31[0], 2, near='lags 1 to 5')
within = sum(1 for k in fits if fits[k].aicc - amin < 3.3)
chk('models within 3.3', within, 0, near='within 3.3')
# without the margin from the unit circle, ARMA(2, 2) reaches a higher likelihood at nearly cancelling roots
u22 = ts.RegArma(ytr, Xtr, 2, 2).fit(min_root=1.0)
ar22 = np.abs(np.roots(np.r_[-u22.phi[::-1], 1.0]))
ma22 = np.abs(np.roots(np.r_[u22.theta[::-1], 1.0]))
print('ARMA(2,2) without margin:', u22.m2ll, u22.phi, u22.theta, ar22, ma22)
assert u22.m2ll < fits[(2, 2)].m2ll - 1 and ar22.max() < 1.01
chk('u22 ar mod', ar22.max(), 3, near='margin')
chk('u22 ma mod', ma22.min(), 3, near='margin')
chk('u22 m2ll', u22.m2ll, 2, near='margin')
chk('u22 aicc diff', amin - u22.aicc, 2, near='margin')
minmod = min(float(np.min(np.abs(np.roots(np.r_[c, 1.0])))) for m_ in fits.values()
             for c in ([-m_.phi[::-1]] if len(m_.phi) else []) + ([m_.theta[::-1]] if len(m_.theta) else []))
print('smallest root modulus over the reported fits:', minmod)
assert minmod > 1.05
chk('min modulus', minmod, 3, near='smallest root modulus')
u32 = ts.RegArma(ytr, Xtr, 3, 2).fit(min_root=1.0)
ma32 = np.abs(np.roots(np.r_[u32.theta[::-1], 1.0]))
print('ARMA(3,2) without margin:', u32.m2ll, u32.phi, u32.theta, ma32, u32.aicc - amin)
assert ma32.min() < 1.01 and u32.aicc > amin
chk('u32 ma mod', ma32.min(), 4, near='1.0003')
chk('u32 m2ll', u32.m2ll, 2, near='1.0003')
chk('u32 aicc diff', u32.aicc - amin, 2, near='1.0003')
# trend and forecasts under the boundary ARMA(2, 2)
cu = linalg.cho_factor(u22.s2 * u22.R, lower=True)
Cbu = np.linalg.inv(Xtr.T @ linalg.cho_solve(cu, Xtr))
chk('u22 trend', u22.beta[1], 2, near='boundary ARMA(2, 2)')
chk('u22 trend se', math.sqrt(Cbu[1, 1]), 2, near='boundary ARMA(2, 2)')
mu, sdu, _ = u22.forecast(Xte)
chk('u22 rmse 52', math.sqrt(math.fsum((yte - mu) ** 2) / 52), 1, near='boundary ARMA(2, 2)', window=600)
pu, _ = u22.one_step(y, X)
chk('u22 rmse 1', math.sqrt(math.fsum((yte - pu) ** 2) / 52), 1, near='boundary ARMA(2, 2)', window=600)
chk('m2ll 22', fits[(2, 2)].m2ll, 2, near='margin')
for r in np.abs(ar_roots):
    assert r > 1
ar11_root, ma11_root = 1 / m11.phi[0], -1 / m11.theta[0]
chk('ar root 11', ar11_root, 2, near='root')
chk('ma root 11', ma11_root, 2, near='root')
g11 = ts.arma_acvf(m11.phi, m11.theta, 1.0, 3)
for h in (1, 2, 3):
    chk(f'm11 rho {h}', g11[h] / g11[0], 3, near='fitted model')
# trend coefficient: deaths per year
for lab, m in (('31', m31), ('00', m00), ('11', m11)):
    chk(f'trend {lab}', m.beta[1], 2, section='Iowa: fitting 2014 to 2018')
# GLS standard error of the trend
se_tr = {}
for lab, m in (('31', m31), ('00', m00), ('10', m10), ('11', m11)):
    c = linalg.cho_factor(m.s2 * m.R, lower=True)
    Cb = np.linalg.inv(Xtr.T @ linalg.cho_solve(c, Xtr))
    chk(f'trend se {lab}', math.sqrt(Cb[1, 1]), 2, section='Iowa: fitting 2014 to 2018')
    print(lab, 'trend', m.beta[1], 'se', math.sqrt(Cb[1, 1]))
    se_tr[lab] = math.sqrt(Cb[1, 1])
for lab in ('10', '31', '11'):
    chk(f'se ratio % {lab}', 100 * (se_tr[lab] / se_tr['00'] - 1), 0, near='%')
# residual diagnostics: Ljung-Box on standardized innovations, 10 lags, df 10 - p - q
for lab, key in (('00', (0, 0)), ('10', (1, 0)), ('11', (1, 1)), ('31', (3, 1))):
    m = fits[key]
    u = m.innovations()
    r = ts.acf(u, 10)
    lb = ts.ljung_box(r, ntr, 10)
    dfree = 10 - key[0] - key[1]
    pv = stats.chi2.sf(lb, dfree)
    print(lab, 'LB10', lb, 'df', dfree, 'p', pv)
    chk(f'lb {lab}', lb, 1, section='Iowa: fitting 2014 to 2018')
    chk(f'lb p {lab}', pv, 3 if pv >= 0.001 else 4, section='Iowa: fitting 2014 to 2018')

# forecasts of 2019
print('--- forecasts of 2019 ---')
rows = []


def summarize(name, pred, sd80, sd95, sdshow=None):
    err = yte - pred
    rmse = math.sqrt(math.fsum(err ** 2) / 52)
    mae = math.fsum(np.abs(err)) / 52
    c95 = int(np.sum(np.abs(err) <= Z975 * sd95))
    c80 = int(np.sum(np.abs(err) <= Z90 * sd80))
    print(f'{name:40s} RMSE {rmse:.1f} MAE {mae:.1f} cover80 {c80}/52 cover95 {c95}/52 mean err {np.mean(err):.1f}')
    return rmse, mae, c80, c95, float(np.mean(err))


res = {}
for lab, m in (('31', m31), ('11', m11), ('00', m00)):
    mean, sd, _ = m.forecast(Xte)
    res[lab] = summarize(f'ARMA{lab} 52 weeks ahead', mean, sd, sd)
    if lab == '31':
        sd_rng = (sd.min(), sd.max())
        chk('fc sd min', sd.min(), 1, near='standard deviations')
        chk('fc sd max', sd.max(), 1, near='standard deviations')
        chk('fc sd h1', sd[0], 1, near='standard deviations')
    pred1, sd1 = m.one_step(y, X)
    res[lab + 'os'] = summarize(f'ARMA{lab} one step ahead', pred1, sd1, sd1)
# least squares with independent errors: OLS prediction interval with t quantile and leverage
s_ols = math.sqrt(np.sum(eols ** 2) / (ntr - 8))
XtXi = np.linalg.inv(Xtr.T @ Xtr)
lev = np.einsum('ij,jk,ik->i', Xte, XtXi, Xte)
sd_ols = s_ols * np.sqrt(1 + lev)
tq95 = stats.t.ppf(0.975, ntr - 8) / Z975
tq80 = stats.t.ppf(0.90, ntr - 8) / Z90
res['ols'] = summarize('OLS, independent errors', Xte @ bols, sd_ols * tq80, sd_ols * tq95)
# seasonal naive
sn = y[ntr - 52:ntr]
e_sn = ytr[52:] - ytr[:-52]
s_sn = math.sqrt(math.fsum(e_sn ** 2) / (ntr - 52))
res['sn'] = summarize('seasonal naive', sn, np.full(52, s_sn), np.full(52, s_sn))
res['snos'] = res['sn']
chk('s_sn', s_sn, 1, near='209 differences')
chk('s_ols', s_ols, 1, near='degrees of freedom')
for key, name in (('31', 'ARMA(3, 1) errors'), ('11', 'ARMA(1, 1) errors'), ('ols', 'independent errors'), ('sn', 'seasonal naive')):
    r = res[key]
    page.text(f'fc2019 row {key}', f'| {name} | {F(r[0], 1)} | {F(r[1], 1)} | {r[2]} of 52 | {r[3]} of 52 |',
              section='Iowa: forecasting 2019')
for key, name in (('31os', 'ARMA(3, 1) errors'), ('11os', 'ARMA(1, 1) errors'), ('00os', 'independent errors')):
    r = res[key]
    page.text(f'os row {key}', f'| {name} | {F(r[0], 1)} | {F(r[1], 1)} | {r[2]} of 52 | {r[3]} of 52 |',
              section='Iowa: forecasting 2019')
chk('mean err 31', res['31'][4], 1, section='Iowa: forecasting 2019')
chk('mean err sn', res['sn'][4], 1, section='Iowa: forecasting 2019')
chk('2018 mean', float(np.mean(y[ntr - 52:ntr])), 1, section='Iowa: forecasting 2019')
chk('2019 mean', float(np.mean(yte)), 1, section='Iowa: forecasting 2019')

# ---------------------------------------------------------------- Worked problems
print('=== Worked problems ===')
# Problem 1: AR(1) with phi = 0.6, sigma^2 = 1: forecasts and intervals
ph = Fr(3, 5)
for h, k in ((1, 0), (2, 2), (3, 4)):
    v = (1 - ph ** (2 * h)) / (1 - ph ** 2)
    chk(f'p1 var h{h}', v, k, section='Worked problems')
chk('p1 limit var', 1 / (1 - ph ** 2), 4, section='Worked problems')
chk('p1 sd h1', 1.0, 2, section='Worked problems')
chk('p1 sd h3', math.sqrt(float((1 - ph ** 6) / (1 - ph ** 2))), 3, section='Worked problems')
chk('p1 forecast h3', ph ** 3 * 5, 2, section='Worked problems')
chk('p1 sd h2', math.sqrt(1.36), 3, section='Worked problems')
chk('p1 half h2', Z975 * math.sqrt(1.36), 2, section='Worked problems')
chk('p1 half h3', Z975 * math.sqrt(1.4896), 2, section='Worked problems')
chk('p3 phi11 rho1', rho1 * rho1, 4, section='Worked problems')
# Problem 2: MA(1) invertible representative of rho(1) = 0.4
r1 = Fr(2, 5)
disc = math.sqrt(1 - 4 * float(r1) ** 2)
th_small = (1 - disc) / (2 * float(r1))
th_big = (1 + disc) / (2 * float(r1))
chk('p2 theta small', th_small, 1, section='Worked problems')
chk('p2 theta big', th_big, 0, section='Worked problems')
assert abs(th_small * th_big - 1) < 1e-12
# Problem 3: Durbin-Levinson by hand for the AR(2) example, n = 1, 2, 3
chk('p3 phi11', rho1, 4, section='Worked problems')
phi22 = (rho2 - rho1 * rho1) / (1 - rho1 * rho1)
chk('p3 phi22', phi22, 1, section='Worked problems')
assert phi22 == p2
phi21 = rho1 - phi22 * rho1
assert phi21 == p1
chk('p3 rho2 - rho1^2', rho2 - rho1 * rho1, 4, section='Worked problems')
chk('p3 1 - rho1^2', 1 - rho1 * rho1, 4, section='Worked problems')
v1 = g0 * (1 - rho1 ** 2)
v2 = v1 * (1 - phi22 ** 2)
assert v2 == 1
chk('p3 v1', v1, 4, section='Worked problems')
num3 = rho3 - phi21 * rho2 - phi22 * rho1
assert num3 == 0
# Problem 4: AICc arithmetic for the ARMA(3,1) and ARMA(1,1)
for lab, m in (('31', m31), ('11', m11)):
    chk(f'p4 m2ll {lab}', m.m2ll, 2, section='Worked problems')
    chk(f'p4 aic {lab}', m.aic, 2, section='Worked problems')
    chk(f'p4 aicc {lab}', m.aicc, 2, section='Worked problems')
    chk(f'p4 K {lab}', m.npar, 0, section='Worked problems')
    corr = 2 * m.npar * (m.npar + 1) / (ntr - m.npar - 1)
    chk(f'p4 corr {lab}', corr, 2, section='Worked problems')

page.done()
print(f'done in {time.time() - T0:.0f} s')
