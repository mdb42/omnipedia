"""Numbers for the Library article factor-analysis.

Data: nine mental ability tests taken by 301 children (Holzinger and Swineford, 1939; the
nine-test subset used by Joreskog, 1969, and lavaan), loaded by dsdata.holzinger(). Standardized
with the population standard deviation, so their covariance matrix is exactly the correlation
matrix R, which is all that maximum likelihood factor analysis uses.

1. The correlation matrix.
2. Spearman's one-factor model by hand on the three verbal tests: each loading from a triad of
   correlations, communalities and uniquenesses, checked against a maximum likelihood fit.
3. Eigenvalues of R (for the Kaiser rule and the scree plot).
4. Maximum likelihood factor analysis (scikit-learn FactorAnalysis, which maximizes the Gaussian
   likelihood) with m = 1, 2, 3, 4 factors: log-likelihood, the largest and root-mean-square
   residual correlation (off-diagonal of R - (Lambda Lambda^T + Psi)), and the number of
   parameters. Checked against a direct minimization of the ML discrepancy with scipy.
5. The three-factor solution unrotated and after varimax rotation (Kaiser, 1958; raw varimax,
   implemented here and checked against scikit-learn's rotation), communalities, uniquenesses,
   and proof by computation that rotation leaves Lambda Lambda^T unchanged.
6. Principal components of the same R: the first three components' correlations with the tests
   (eigenvector times square root of eigenvalue), varimax-rotated, and the communalities they
   imply, against the factor model's.
7. Factor scores: correlations between the estimated scores (scikit-learn transform, the
   posterior mean) of the three rotated factors.
Writes data/factor-analysis.json for tools/figures/factor-analysis.py.

Run: python tools/experiments/data-science/factor-analysis.py
"""
import os
import sys
import warnings

import numpy as np
from scipy.optimize import minimize
from sklearn.decomposition import FactorAnalysis

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import harman74, holzinger, jsonable, save  # noqa: E402

warnings.filterwarnings('ignore')
np.set_printoptions(linewidth=160, suppress=True)
out = {}
X, names, school = holzinger()
n, p = X.shape
Z = (X - X.mean(0)) / X.std(0)
R = np.corrcoef(X.T)
short = ['visual', 'cubes', 'lozenges', 'paragraph', 'sentence', 'word meaning', 'addition',
         'counting dots', 'capitals']

# ---------------------------------------------------------------- 1. correlations
print('== 1. Correlation matrix (n = %d; schools %s)' % (n, {s: school.count(s) for s in sorted(set(school))}))
for i in range(p):
    print(f'  {short[i]:13s}', ' '.join(f'{v:6.3f}' for v in R[i]))
out['R'] = R
hn, HR = harman74()
hidx = [hn.index(c) for c in ('VisualPerception', 'Cubes', 'Flags', 'PargraphComprehension', 'SentenceCompletion',
                              'WordMeaning', 'Addition', 'CountingDots', 'StraightCurvedCapitals')]
gw = np.array([s_ == 'Grant-White' for s_ in school])
dH = np.corrcoef(X[gw].T) - HR[np.ix_(hidx, hidx)]
i_, j_ = np.unravel_index(np.abs(dH).argmax(), dH.shape)
print(f'  Grant-White ({gw.sum()} children) vs Harman74.cor: largest difference {dH[i_, j_]:+.3f} '
      f'({short[i_]}, {short[j_]}); entries differing by more than 0.05: '
      f'{int((np.abs(dH[np.triu_indices(p, 1)]) > 0.05).sum())} of 36')
out['names'] = short


def varimax(L, iters=500, tol=1e-12):
    """Raw varimax rotation. Returns (rotated loadings, rotation matrix)."""
    k = L.shape[1]
    T = np.eye(k)
    crit = 0
    for _ in range(iters):
        LT = L @ T
        u, s, vt = np.linalg.svd(L.T @ (LT ** 3 - LT @ np.diag((LT ** 2).sum(0)) / L.shape[0]))
        T = u @ vt
        new = s.sum()
        if new - crit < tol:
            break
        crit = new
    return L @ T, T


def vcrit(L):
    """Varimax criterion: sum over factors of the variance of the squared loadings."""
    return float(((L ** 2).var(0)).sum())


def tidy(L):
    """Order factors by sum of squared loadings and make each one's largest loading positive."""
    order = np.argsort(-(L ** 2).sum(0))
    L = L[:, order]
    return L * np.sign(L[np.abs(L).argmax(0), range(L.shape[1])])


# ---------------------------------------------------------------- 2. one factor by hand
print('\n== 2. One factor, three verbal tests')
a, b, c = 3, 4, 5
rab, rac, rbc = R[a, b], R[a, c], R[b, c]
lam = {short[a]: np.sqrt(rab * rac / rbc), short[b]: np.sqrt(rab * rbc / rac), short[c]: np.sqrt(rac * rbc / rab)}
print(f'  r(paragraph, sentence) {rab:.4f}, r(paragraph, word meaning) {rac:.4f}, r(sentence, word meaning) {rbc:.4f}')
for k_, v in lam.items():
    print(f'  {k_:13s} loading {v:.4f}, communality {v * v:.4f}, uniqueness {1 - v * v:.4f}')
fa1 = FactorAnalysis(1, max_iter=5000, tol=1e-10).fit(Z[:, [a, b, c]])
print('  ML fit loadings', np.abs(fa1.components_[0]).round(4), 'uniquenesses', fa1.noise_variance_.round(4))
out['triad'] = {'r': [rab, rac, rbc], 'lam': list(lam.values())}

# ---------------------------------------------------------------- 3. eigenvalues
print('\n== 3. Eigenvalues of R')
ev, V = np.linalg.eigh(R)
ev, V = ev[::-1], V[:, ::-1]
print('  ', ev.round(3), 'sum', round(float(ev.sum()), 3), 'PVE first 3', (ev[:3] / p).round(4), 'cum', round(float(ev[:3].sum() / p), 4))
out['ev'] = ev

# ---------------------------------------------------------------- 4. ML fits
print('\n== 4. Maximum likelihood fits')


def discrepancy(theta, m):
    L = theta[:p * m].reshape(p, m)
    psi = np.exp(theta[p * m:])
    S = L @ L.T + np.diag(psi)
    sign, logdet = np.linalg.slogdet(S)
    return logdet + np.trace(R @ np.linalg.inv(S)) - np.linalg.slogdet(R)[1] - p


fits = {}
for m in (1, 2, 3, 4):
    fa = FactorAnalysis(m, max_iter=10000, tol=1e-12).fit(Z)
    L = fa.components_.T
    Sig = L @ L.T + np.diag(fa.noise_variance_)
    res = R - Sig
    off = res[~np.eye(p, dtype=bool)]
    npar = p * m + p - m * (m - 1) // 2
    dfree = ((p - m) ** 2 - (p + m)) // 2
    F = np.linalg.slogdet(Sig)[1] + np.trace(R @ np.linalg.inv(Sig)) - np.linalg.slogdet(R)[1] - p
    # independent check: minimize the ML discrepancy directly
    rng = np.random.default_rng(742)
    th0 = np.concatenate([0.5 * rng.standard_normal(p * m), np.log(np.full(p, 0.5))])
    best = minimize(discrepancy, th0, args=(m,), method='L-BFGS-B', options={'maxiter': 20000, 'maxfun': 200000})
    Lc = best.x[:p * m].reshape(p, m)
    Sc = Lc @ Lc.T + np.diag(np.exp(best.x[p * m:]))
    print(f'  m = {m}: mean log-lik per child {fa.score(Z):.4f}, ML discrepancy F {F:.4f} (scipy {best.fun:.4f}), '
          f'max |residual r| {np.abs(off).max():.3f}, RMS residual {np.sqrt((off ** 2).mean()):.3f}, '
          f'free parameters {npar}, degrees of freedom {dfree}, max |Sigma - Sigma_scipy| {np.abs(Sig - Sc).max():.4f}, '
          f'tr(R Sigma^-1) {np.trace(R @ np.linalg.inv(Sig)):.4f}')
    fits[m] = {'L': L, 'psi': fa.noise_variance_, 'res': res, 'fa': fa}
out['fit'] = {str(m): {'maxres': float(np.abs(fits[m]['res'][~np.eye(p, dtype=bool)]).max()),
                      'rms': float(np.sqrt((fits[m]['res'][~np.eye(p, dtype=bool)] ** 2).mean()))} for m in fits}
print('  m = 2 residual correlations above 0.1 in absolute value:')
r2 = fits[2]['res']
for i in range(p):
    for j in range(i + 1, p):
        if abs(r2[i, j]) > 0.1:
            print(f'    {short[i]} - {short[j]}: {r2[i, j]:.3f}')

# ---------------------------------------------------------------- 5. three factors, rotation
print('\n== 5. Three factors: unrotated and varimax')
L3, psi3 = fits[3]['L'], fits[3]['psi']
Lu = tidy(L3.copy())
Lr, T = varimax(L3)
Lr = tidy(Lr)
h2 = (L3 ** 2).sum(1)
print('  test           unrotated F1 F2 F3        varimax F1 F2 F3      communality uniqueness')
for i in range(p):
    print(f'  {short[i]:13s} {Lu[i, 0]:6.3f} {Lu[i, 1]:6.3f} {Lu[i, 2]:6.3f}    {Lr[i, 0]:6.3f} {Lr[i, 1]:6.3f} {Lr[i, 2]:6.3f}'
          f'     {h2[i]:.3f}  {psi3[i]:.3f}')
print('  communality + uniqueness:', (h2 + psi3).round(4))
print('  max |LL^T - (LT)(LT)^T|', float(np.abs(L3 @ L3.T - Lr @ Lr.T).max()))
print('  rotation matrix orthogonal: max |T^T T - I|', float(np.abs(T.T @ T - np.eye(3)).max()))
print('  varimax criterion unrotated', round(vcrit(Lu), 4), 'rotated', round(vcrit(Lr), 4))
print('  sums of squared loadings: unrotated', (Lu ** 2).sum(0).round(3), 'rotated', (Lr ** 2).sum(0).round(3),
      'total', round(float(h2.sum()), 3), 'share of 9', round(float(h2.sum() / p), 4))
hh = np.sqrt(h2)[:, None]
Ln = varimax(L3 / hh)[0] * hh
# match columns to the raw solution by largest absolute inner product, then fix signs
match = [int(np.argmax(np.abs(Ln.T @ Lr[:, k]))) for k in range(3)]
Ln = Ln[:, match] * np.sign(np.sum(Ln[:, match] * Lr, 0))
print('  Kaiser-normalized varimax: max |difference from raw varimax|', round(float(np.abs(Ln - Lr).max()), 3))
sk = FactorAnalysis(3, rotation='varimax', max_iter=10000, tol=1e-12).fit(Z)
Lsk = tidy(sk.components_.T)
print('  scikit-learn varimax: max |difference|', float(np.abs(Lsk - Lr).max()))
# hand check for one test
i = 3
print(f'  paragraph: {Lr[i, 0]:.3f}^2 + {Lr[i, 1]:.3f}^2 + {Lr[i, 2]:.3f}^2 = {float((Lr[i] ** 2).sum()):.3f}')
out['L3'] = {'unrot': Lu, 'rot': Lr, 'h2': h2, 'psi': psi3}

# ---------------------------------------------------------------- 6. PCA on the same R
print('\n== 6. Principal components of R, three components')
C = V[:, :3] * np.sqrt(ev[:3])
Cr, _ = varimax(C)
Cr = tidy(Cr)
hp = (C ** 2).sum(1)
print('  test           PC corr (varimax) 1 2 3     PCA communality   FA communality')
for i in range(p):
    print(f'  {short[i]:13s} {Cr[i, 0]:6.3f} {Cr[i, 1]:6.3f} {Cr[i, 2]:6.3f}       {hp[i]:.3f}          {h2[i]:.3f}')
print('  mean communality PCA', round(float(hp.mean()), 3), 'FA', round(float(h2.mean()), 3))
offp = (R - C @ C.T)[~np.eye(p, dtype=bool)]
print('  PCA reproduces off-diagonal correlations: max |residual|', round(float(np.abs(offp).max()), 3),
      'RMS', round(float(np.sqrt((offp ** 2).mean())), 3))
out['pca'] = {'rot': Cr, 'h2': hp}

# ---------------------------------------------------------------- 7. factor scores
print('\n== 7. Factor scores')
Fs = sk.transform(Z)
# align to tidy order/sign
order = np.argsort(-(sk.components_.T ** 2).sum(0))
Lraw = sk.components_.T[:, order]
sg = np.sign(Lraw[np.abs(Lraw).argmax(0), range(3)])
Fs = Fs[:, order] * sg
print('  score correlations', np.corrcoef(Fs.T).round(3).tolist())
print('  score SDs', Fs.std(0).round(3))

save('factor-analysis', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402

from scipy.stats import chi2  # noqa: E402


def rh(v, d):
    """Round half up at d decimals."""
    return float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


assert rh(ev.min(), 3) == 0.238          # R is nonsingular
# The discrepancy is nonnegative: F = sum(mu - log mu - 1) over the eigenvalues mu of Sigma^-1 R
for m in (1, 2, 3):
    L, psi = fits[m]['L'], fits[m]['psi']
    Sig = L @ L.T + np.diag(psi)
    mu = np.linalg.eigvals(np.linalg.solve(Sig, R)).real
    Fm = np.linalg.slogdet(Sig)[1] + np.trace(R @ np.linalg.inv(Sig)) - np.linalg.slogdet(R)[1] - p
    assert abs(Fm - float(np.sum(mu - np.log(mu) - 1))) < 1e-10 and np.all(mu > 0)

# Worked problem 1: at the ML solution tr(R Sigma^-1) = p, so F = log|Sigma| - log|R|
print('  WP1: stationarity conditions and tr(R Sigma^-1) at the ML fits')
wp = {}
for m in (1, 2, 3, 4):
    L, psi = fits[m]['L'], fits[m]['psi']
    Sig = L @ L.T + np.diag(psi)
    Si = np.linalg.inv(Sig)
    G = Si @ (Sig - R) @ Si
    tr = float(np.trace(R @ Si))
    Fm = np.linalg.slogdet(Sig)[1] + tr - np.linalg.slogdet(R)[1] - p
    ldr = np.linalg.slogdet(Sig)[1] - np.linalg.slogdet(R)[1]
    wp[m] = {'tr': tr, 'F': Fm, 'ldr': ldr, 'gL': float(np.abs(G @ L).max()), 'gpsi': float(np.abs(np.diag(G)).max()),
             'minpsi': float(psi.min()), 'argminpsi': short[int(np.argmin(psi))]}
    print(f'    m = {m}: max|grad wrt Lambda| {wp[m]["gL"]:.1e}, max|grad wrt psi| {wp[m]["gpsi"]:.1e}, '
          f'tr(R Sigma^-1) {tr:.6f}, F {Fm:.4f}, log-det ratio {ldr:.4f}, smallest uniqueness {psi.min():.3f} ({wp[m]["argminpsi"]})')
for m in (1, 2, 3):
    assert wp[m]['gL'] < 1e-9 and wp[m]['gpsi'] < 1e-5 and abs(wp[m]['tr'] - p) < 1e-6
    assert abs(wp[m]['F'] - wp[m]['ldr']) < 1e-6
assert rh(wp[4]['minpsi'], 3) == 0.014 and wp[4]['gpsi'] > 1e-3      # four factors: near the boundary
assert wp[4]['argminpsi'] == 'addition' and rh(1 - wp[4]['minpsi'], 3) == 0.986
assert rh(max(wp[m]['gpsi'] for m in (1, 2, 3)), 7) < 2e-7 and rh(wp[4]['gpsi'], 3) == 0.007

# (independent review) scikit-learn's four-factor fit stops short of the maximum. Minimize F directly with
# 0 <= psi_j <= 1 (20 seeded starts): the maximum puts the uniqueness of addition on the boundary psi = 0.


def f_and_grad(th, m):
    L = th[:p * m].reshape(p, m)
    ps = th[p * m:]
    S = L @ L.T + np.diag(ps)
    Si = np.linalg.inv(S)
    G = Si @ (S - R) @ Si
    val = np.linalg.slogdet(S)[1] + np.trace(R @ Si) - np.linalg.slogdet(R)[1] - p
    return val, np.concatenate([(2 * G @ L).ravel(), np.diag(G)])


b4 = None
for st in range(20):
    rng4 = np.random.default_rng(st)
    th0 = np.concatenate([0.4 * rng4.standard_normal(p * 4), rng4.uniform(0.2, 0.8, p)])
    r4 = minimize(f_and_grad, th0, args=(4,), jac=True, method='L-BFGS-B',
                  bounds=[(None, None)] * (p * 4) + [(0, 1)] * p,
                  options={'ftol': 1e-16, 'gtol': 1e-12, 'maxiter': 50000, 'maxfun': 500000})
    if b4 is None or r4.fun < b4.fun:
        b4 = r4
L4 = b4.x[:p * 4].reshape(p, 4)
psi4 = b4.x[p * 4:]
S4 = L4 @ L4.T + np.diag(psi4)
Si4 = np.linalg.inv(S4)
G4 = Si4 @ (S4 - R) @ Si4
F4 = float(b4.fun)
res4 = (R - S4)[~np.eye(p, dtype=bool)]
ja = short.index('addition')
print(f'    m = 4, constrained optimum: F {F4:.6f}, uniqueness of addition {psi4[ja]:.1e}, G_jj there {G4[ja, ja]:.4f}, '
      f'max|G_jj psi_j| {np.abs(np.diag(G4) * psi4).max():.1e}, tr(R Sigma^-1) {np.trace(R @ Si4):.6f}, '
      f'max residual {np.abs(res4).max():.3f}, RMS {np.sqrt((res4 ** 2).mean()):.3f}')
assert psi4[ja] < 1e-10 and int(np.argmin(psi4)) == ja and np.sort(psi4)[1] > 0.19
assert G4[ja, ja] > 0 and rh(G4[ja, ja], 4) == 0.0064            # KKT: positive derivative at the bound
assert np.abs(np.diag(G4) * psi4).max() < 1e-8 and np.abs(G4 @ L4).max() < 1e-6
assert abs(np.trace(R @ Si4) - p) < 1e-6 and F4 < wp[4]['F'] and rh(F4, 6) == 0.017327
assert rh(np.abs(res4).max(), 3) == 0.023 and rh(np.sqrt((res4 ** 2).mean()), 3) == 0.010
wp[4]['F'] = F4

# Worked problem 2: likelihood ratio test for m factors with Bartlett's correction
print('  WP2: (n - 1 - (2p + 4m + 5)/6) F against chi-squared with ((p - m)^2 - (p + m))/2 df')
lrt = {}
for m in (1, 2, 3, 4):
    Fm = wp[m]['F']
    cfac = (n - 1) - (2 * p + 4 * m + 5) / 6
    dfm = ((p - m) ** 2 - (p + m)) // 2
    stat = cfac * Fm
    pv = float(chi2.sf(stat, dfm))
    lrt[m] = (stat, dfm, pv)
    print(f'    m = {m}: multiplier {cfac:.4f}, statistic {stat:.2f}, df {dfm}, p-value {pv:.3g}')
assert rh(lrt[1][0], 1) == 306.2 and lrt[1][2] < 1e-40
assert rh(lrt[2][0], 1) == 127.7 and lrt[2][2] < 1e-15
assert rh(lrt[3][0], 2) == 22.40 and lrt[3][1] == 12 and rh(lrt[3][2], 3) == 0.033
assert rh(lrt[4][0], 2) == 5.09 and lrt[4][1] == 6 and rh(lrt[4][2], 2) == 0.53
assert rh(chi2.ppf(0.95, 12), 2) == 21.03

# Worked problem 3: the covariance of the estimated factor scores
print('  WP3: factor scores f_hat = Lambda^T Sigma^-1 x (rotated factors)')
Lv = sk.components_.T[:, order] * sg
psiv = sk.noise_variance_
Sig = Lv @ Lv.T + np.diag(psiv)
Si = np.linalg.inv(Sig)
post = np.linalg.solve(np.eye(3) + Lv.T @ np.diag(1 / psiv) @ Lv, Lv.T @ np.diag(1 / psiv))
print(f'    max |posterior-mean weights - Lambda^T Sigma^-1| {np.abs(post - Lv.T @ Si).max():.1e}; '
      f'max |scores - Z Sigma^-1 Lambda| {np.abs(Fs - Z @ Si @ Lv).max():.1e}')
assert np.abs(post - Lv.T @ Si).max() < 1e-10 and np.abs(Fs - Z @ Si @ Lv).max() < 1e-10
Cmod = Lv.T @ Si @ Lv
Csam = np.cov(Fs.T, ddof=0)
print('    model covariance Lambda^T Sigma^-1 Lambda:', Cmod.round(4).tolist())
print('    sample covariance of the scores:          ', Csam.round(4).tolist())
assert np.abs(Cmod - Csam).max() < 1e-5
sdm = np.sqrt(np.diag(Cmod))
cm = Cmod / np.outer(sdm, sdm)
print(f'    SDs (= correlation of each estimate with its factor) {sdm.round(3).tolist()}; '
      f'variances {np.diag(Cmod).round(3).tolist()}; correlations {cm[0, 1]:.3f}, {cm[0, 2]:.3f}, {cm[1, 2]:.3f}')
assert [rh(v, 3) for v in sdm] == [0.937, 0.835, 0.812]
assert [rh(v, 3) for v in np.diag(Cmod)] == [0.878, 0.697, 0.659]
assert [rh(cm[0, 1], 3), rh(cm[0, 2], 3), rh(cm[1, 2], 3)] == [0.034, 0.067, 0.101]
# what-if: without capitals' cross-loadings, the speed-spatial correlation of the estimates
jc = short.index('capitals')
for col, nm in ((2, 'spatial'), (1, 'speed')):
    Lw = Lv.copy()
    Lw[jc, col] = 0
    Sw = Lw @ Lw.T + np.diag(psiv)
    Cw = Lw.T @ np.linalg.inv(Sw) @ Lw
    cw = Cw[1, 2] / np.sqrt(Cw[1, 1] * Cw[2, 2])
    print(f'    capitals {nm} loading set to 0: speed-spatial correlation of the estimates {cw:.3f}')
    assert rh(cw, 3) == {'spatial': 0.051, 'speed': 0.055}[nm]
print('  review pass: all asserts passed')

# ---------------------------------------------------------------- Library revision (Dec 2026)
# Asserts the page's remaining printed values, rounded half up from the unrounded results.
print('\n== Library revision (Dec 2026)')
assert n == 301 and school.count('Pasteur') == 156 and school.count('Grant-White') == 145
blocks = {'spatial': [0, 1, 2], 'verbal': [3, 4, 5], 'speed': [6, 7, 8]}
for bname, (lo, hi) in {'verbal': (0.70, 0.73), 'speed': (0.34, 0.49), 'spatial': (0.30, 0.44)}.items():
    w = [R[i, j] for k, i in enumerate(blocks[bname]) for j in blocks[bname][k + 1:]]
    assert rh(min(w), 2) == lo and rh(max(w), 2) == hi, bname
assert rh(max(R[i, j] for i in blocks['verbal'] for j in blocks['speed']), 2) == 0.23
between = [(i, j) for i in range(p) for j in range(i + 1, p) if not any(i in b and j in b for b in blocks.values())]
high = [(i, j) for i, j in between if R[i, j] >= 0.25]
print(f'  between-block correlations: {len(between)}, below 0.25: {len(between) - len(high)}, '
      f'the rest: {[(short[i], short[j]) for i, j in high]}')
assert len(between) == 27 and len(high) == 5 and all({0, 8} & {i, j} for i, j in high)
neg = [(short[i], short[j], R[i, j]) for i, j in zip(*np.triu_indices(p, 1)) if R[i, j] < 0]
assert len(neg) == 1 and neg[0][:2] == ('cubes', 'addition') and rh(neg[0][2], 3) == -0.076
assert round(float(dH[i_, j_]), 2) == 0.19 and (short[i_], short[j_]) == ('cubes', 'lozenges')
assert int((np.abs(dH[np.triu_indices(p, 1)]) > 0.05).sum()) == 2
# one factor by hand, and the ML fit to the three verbal tests
assert [rh(v, 4) for v in (rab, rac, rbc)] == [0.7332, 0.7045, 0.7200]
assert [rh(v, 4) for v in lam.values()] == [0.8470, 0.8656, 0.8317]
assert [rh(v * v, 4) for v in lam.values()] == [0.7174, 0.7493, 0.6918]
assert [rh(1 - v * v, 4) for v in lam.values()] == [0.2826, 0.2507, 0.3082]
assert [rh(v, 4) for v in np.abs(fa1.components_[0])] == [rh(v, 4) for v in lam.values()]
assert [rh(v, 4) for v in fa1.noise_variance_] == [rh(1 - v * v, 4) for v in lam.values()]
assert [rh(v, 3) for v in ev[:4]] == [3.217, 1.637, 1.366, 0.699]
# the table of fits: F, degrees of freedom, residuals; parameter counts
tabF = {1: (1.036, 27, 0.450, 0.160), 2: (0.433, 19, 0.216, 0.085), 3: (0.076, 12, 0.042, 0.019),
        4: (0.017, 6, 0.023, 0.010)}
for m, (Fv, dfv, mx, rms) in tabF.items():
    off = fits[m]['res'][~np.eye(p, dtype=bool)]
    Fm = wp[m]['F']
    assert rh(Fm, 3) == Fv and ((p - m) ** 2 - (p + m)) // 2 == dfv, m
    assert rh(np.abs(off).max(), 3) == mx and rh(np.sqrt((off ** 2).mean()), 3) == rms, m
assert p * 3 + p - 3 == 33 and p * (p + 1) // 2 - 33 == 12 and p * 1 + p - 0 == 18
r2v = fits[2]['res']
big2 = sorted((short[i], short[j], rh(r2v[i, j], 3)) for i in range(p) for j in range(i + 1, p) if abs(r2v[i, j]) > 0.2)
print('  m = 2 residuals above 0.2 in size:', big2)
assert big2 == [('addition', 'counting dots', 0.216), ('cubes', 'addition', -0.203), ('cubes', 'lozenges', 0.203)]
for m in (1, 2, 3):
    assert wp[m]['gL'] < 1e-12 and rh(wp[m]['tr'], 6) == 9.0
assert rh(fits[4]['psi'].min(), 3) == 0.014 and rh(np.linalg.slogdet(fits[4]['L'] @ fits[4]['L'].T
       + np.diag(fits[4]['psi']))[1] + np.trace(R @ np.linalg.inv(fits[4]['L'] @ fits[4]['L'].T
       + np.diag(fits[4]['psi']))) - np.linalg.slogdet(R)[1] - p, 4) == 0.0174
# three factors: unrotated and varimax loadings, communalities, uniquenesses
page_L = np.array([
    [0.488, 0.313, 0.389, 0.320, 0.130, 0.607, 0.487, 0.513],
    [0.244, 0.173, 0.402, 0.135, -0.041, 0.481, 0.251, 0.749],
    [0.272, 0.407, 0.466, 0.080, 0.113, 0.662, 0.457, 0.543],
    [0.835, -0.152, -0.032, 0.838, 0.078, 0.113, 0.721, 0.279],
    [0.839, -0.209, -0.097, 0.867, 0.071, 0.032, 0.757, 0.243],
    [0.823, -0.129, 0.016, 0.815, 0.066, 0.162, 0.695, 0.305],
    [0.231, 0.484, -0.460, 0.104, 0.696, -0.063, 0.499, 0.501],
    [0.270, 0.621, -0.267, 0.077, 0.703, 0.175, 0.530, 0.470],
    [0.376, 0.561, 0.023, 0.169, 0.511, 0.408, 0.456, 0.544]])
got_L = np.column_stack([Lu, Lr, h2, psi3])
assert all(rh(got_L[i, k], 3) == page_L[i, k] for i in range(p) for k in range(8))
assert rh(Lu[:, 0].min(), 2) == 0.23 and rh(Lu[:, 0].max(), 2) == 0.84
assert rh(vcrit(Lu), 3) == 0.104 and rh(vcrit(Lr), 3) == 0.169
assert rh(float(np.abs(Ln - Lr).max()), 3) == 0.054
assert np.abs(Lr[3:6, 1:]).max() < 0.17
# PCA on the same R
page_hp = [0.587, 0.545, 0.630, 0.815, 0.825, 0.793, 0.722, 0.692, 0.611]
assert [rh(v, 3) for v in hp] == page_hp and rh(hp.mean(), 3) == 0.691 and rh(h2.mean(), 3) == 0.539
assert hp[1] > 2 * h2[1]
assert rh(np.abs(offp).max(), 3) == 0.212 and rh(np.sqrt((offp ** 2).mean()), 3) == 0.083
# factor scores: sample standard deviations as printed on the page
assert [rh(v, 3) for v in Fs.std(0)] == [0.937, 0.835, 0.812]
# likelihood ratio table; the fixed-sequence reading (m = 1, 2, 3, 4 at 5%, stop at the first non-rejection)
assert [rh((n - 1) - (2 * p + 4 * m + 5) / 6, 2) for m in (1, 2, 3, 4)] == [295.50, 294.83, 294.17, 293.50]
assert rh(lrt[1][0], 2) == 306.17 and rh(lrt[2][0], 2) == 127.72
assert float(f'{lrt[1][2]:.0e}') == 4e-49 and float(f'{lrt[2][2]:.0e}') == 4e-18
seq = [m for m in (1, 2, 3, 4) if lrt[m][2] < 0.05]
stop = next(m for m in (1, 2, 3, 4) if lrt[m][2] >= 0.05)
print(f'  fixed sequence at 5%: rejected m = {seq}, first not rejected m = {stop} (p {lrt[stop][2]:.3f})')
assert seq == [1, 2, 3] and stop == 4 and rh(lrt[3][2], 4) == 0.0333
pv = sorted(lrt[m][2] for m in lrt)
holm = np.maximum.accumulate([min(1.0, (4 - k) * v) for k, v in enumerate(pv)])
holm3 = holm[pv.index(lrt[3][2])]
print(f'  Holm-adjusted p for three factors, ignoring the nesting: {holm3:.4f}')
assert rh(holm3, 3) == 0.067
print('  library revision: all asserts passed')
