"""Numbers for the library article `iteratively-reweighted-least-squares` (statistics collection, unit
Generalized Linear Models). System Python (NumPy, SciPy, pandas through glmdata). About 10 seconds.

1. The six groups, logit link: IRLS from beta = 0, iteration by iteration (coefficients, log-likelihood,
   working weights and working responses of the first step); each step checked to be (a) a weighted least
   squares fit of the working response and (b) the Fisher scoring and the Newton step.
2. Scoring against Newton for the non-canonical links (probit, complementary log-log, log, identity):
   iterations, errors per iteration, the contraction matrix I - Info^{-1} J at the estimate and its
   spectral radius against the observed rate; expected against observed standard errors.
3. Step halving: the log link from the intercept-only start (Newton lowers the log-likelihood on its first
   step); the logit link on all 5,107 adults from a poor start (full Newton steps diverge; halved steps
   converge).
4. All 5,107 adults, logit link: IRLS iterations from zero; check against a general-purpose optimizer.
5. The identity link on all adults: the iteration stalls at the boundary (link-functions, Theorem 4).
6. Worked problems: the first IRLS step for the 23 Challenger flights in exact arithmetic; the normal
   linear model in one step; the dispersion cancels (gamma example); the Poisson log-linear model.
Every number shown is asserted and checked against the article (pagecheck.Page).
"""
import math
import os
import sys
from fractions import Fraction

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glmdata as gd  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

page = Page('iteratively-reweighted-least-squares', allow_missing='--draft' in sys.argv)
SEC_TABLE = 'IRLS on the six groups'

print('1. Six groups, logit, from beta = 0')
G = gd.grouped()
m = G['total'].astype(float)
y = G['cases'] / m
X = np.column_stack([np.ones(6), G['agegrp'] == 1, G['agegrp'] == 2, G['obese']]).astype(float)
r = gd.fit(X, y, 'binomial', 'logit', w=m, beta0=np.zeros(4), method='newton', halving=False, tol=1e-13)
rs = gd.fit(X, y, 'binomial', 'logit', w=m, beta0=np.zeros(4), method='scoring', halving=False, tol=1e-13)
for (b1, l1), (b2, l2) in zip(r['history'], rs['history']):
    assert np.max(np.abs(b1 - b2)) < 1e-12
hist = r['history']
for t, (b, ll) in enumerate(hist):
    print(f'  {t}: {np.round(b, 5)} {ll:.4f}')
show_rows = 7
for t in range(show_rows):
    b, ll = hist[t]
    for j in range(4):
        page.text(f'iter {t} b{j}', fmt(b[j], 4), near=f'| {t} |', window=90, section=SEC_TABLE)
    page.text(f'iter {t} loglik', fmt(ll, 2), near=f'| {t} |', window=110, section=SEC_TABLE)
bhat = r['beta']
# iterations until the coefficients agree with the limit to 4 decimals
agree = next(t for t, (b, _) in enumerate(hist) if all(fmt(b[j], 4) == fmt(bhat[j], 4) for j in range(4)))
print('  agrees to 4 decimals from iteration', agree)
assert agree == 6
# the first step in detail: at beta = 0, mu = 1/2, W_i = m_i / 4, z_i = 4 (y_i - 1/2)
mu0 = np.full(6, 0.5)
W0 = m * 0.25
z0 = (y - mu0) / 0.25
for i in range(6):
    page.show(f'z0 {i}', z0[i], 3, section=SEC_TABLE)
    page.show(f'W0 {i}', W0[i], 0, section=SEC_TABLE, near='weights')
b1 = np.linalg.solve((X.T * W0) @ X, X.T @ (W0 * z0))
assert np.max(np.abs(b1 - hist[1][0])) < 1e-12
# the WLS step equals the scoring step and the Newton step at every iteration
for b, _ in hist[:-1]:
    eta, mu, W, U, info, J = gd.pieces(X, b, 'binomial', 'logit', m, np.zeros(6), y)
    z = eta + (y - mu) / (mu * (1 - mu))
    wls = np.linalg.solve((X.T * W) @ X, X.T @ (W * z))
    assert np.max(np.abs(wls - (b + np.linalg.solve(info, U)))) < 1e-9
    assert np.max(np.abs(wls - (b + np.linalg.solve(J, U)))) < 1e-9
# final weights, standard errors
se = np.sqrt(np.diag(r['cov']))
for j in range(4):
    page.show(f'se {j}', se[j], 4, near='standard errors')
page.show('obesity z', bhat[3] / se[3], 2, near='standard errors')
# the hat matrix of the last weighted fit: leverages sum to p
eta, mu, W, U, info, J = gd.pieces(X, bhat, 'binomial', 'logit', m, np.zeros(6), y)
Hd = np.sqrt(W)[:, None] * X @ np.linalg.solve((X.T * W) @ X, (X * np.sqrt(W)[:, None]).T)
lev = np.diag(Hd)
assert abs(lev.sum() - 4) < 1e-12
print('  leverages', np.round(lev, 4))
page.show('largest leverage', lev.max(), 3)
page.show('smallest leverage', lev.min(), 3)

print('2. Scoring against Newton')
NAMES = {'probit': 'Probit', 'cloglog': 'Complementary log-log', 'log': 'Log', 'identity': 'Identity',
         'logit': 'Logit'}
rates = {}
curves = {}
for link in ['logit', 'probit', 'cloglog', 'log', 'identity']:
    rn = gd.fit(X, y, 'binomial', link, w=m, method='newton', tol=1e-14)
    rsc = gd.fit(X, y, 'binomial', link, w=m, method='scoring', tol=1e-14)
    assert np.max(np.abs(rn['beta'] - rsc['beta'])) < 1e-10
    bh = rn['beta']
    # iterations needed for an error below 1e-8 (max abs) from the common start
    def need(res):
        errs = [np.max(np.abs(b - bh)) for b, _ in res['history']]
        return next(t for t, e in enumerate(errs) if e < 1e-8), errs
    kn, en = need(rn)
    ks, es = need(rsc)
    M = np.eye(4) - np.linalg.solve(rn['info'], rn['J'])
    ev = np.linalg.eigvals(M)
    assert np.max(np.abs(ev.imag)) < 1e-12
    rho = float(np.max(np.abs(ev.real)))
    rates[link] = (rho, es)
    curves[link] = {'newton': [float(e) for e in en], 'scoring': [float(e) for e in es], 'rho': rho}
    print(f'  {link}: Newton {kn}, scoring {ks}, rho {rho:.4f}')
    page.text(f'{link} newton steps', str(kn), near=f'| {NAMES[link]} |', window=40, section='How fast does it converge?')
    page.text(f'{link} scoring steps', str(ks), near=f'| {NAMES[link]} |', window=50, section='How fast does it converge?')
    page.text(f'{link} rho', fmt(rho, 3) if rho > 1e-9 else '0', near=f'| {NAMES[link]} |', window=70,
              section='How fast does it converge?')
    se_e = np.sqrt(np.diag(np.linalg.inv(rn['info'])))
    se_o = np.sqrt(np.diag(np.linalg.inv(rn['J'])))
    if link == 'identity':
        for j in range(4):
            page.show(f'identity se expected {j}', se_e[j], 4, near='| expected |', section='Two standard errors')
            page.show(f'identity se observed {j}', se_o[j], 4, near='| observed |', section='Two standard errors')
    if link == 'logit':
        assert np.max(np.abs(se_e - se_o)) < 1e-12 and rho < 1e-12
    if link == 'log':
        page.show('log se obese expected', se_e[3], 4, near='log link')
        page.show('log se obese observed', se_o[3], 4, near='log link')
        page.show('log se 40-59 observed', se_o[1], 4, near='log link')
        page.show('log se 40-59 expected', se_e[1], 4, near='log link')
import json  # noqa: E402
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
with open(os.path.join(HERE, 'data', 'iteratively-reweighted-least-squares.json'), 'w') as fh:
    json.dump(curves, fh, indent=1)
# the observed rate of scoring for the identity link: geometric mean of the ratio over steps 6 to 16
rho, es = rates['identity']
obs_rate = (es[16] / es[6]) ** (1 / 10)
print(f'  identity: observed mean ratio {obs_rate:.4f} against rho {rho:.4f}')
page.show('identity observed rate', obs_rate, 3, near='per step')
assert abs(obs_rate - rho) < 0.01
# the two nearly tied eigenvalues of M (identity link) and the alternating per-step ratios
rid_n = gd.fit(X, y, 'binomial', 'identity', w=m, method='newton', tol=1e-14)
evs = np.sort(np.linalg.eigvals(np.eye(4) - np.linalg.solve(rid_n['info'], rid_n['J'])).real)
print('  identity eigenvalues of M', np.round(evs, 4))
page.show('largest eigenvalue', evs[-1], 3, near='nearly tie')
page.show('negative eigenvalue', evs[0], 3, near='nearly tie')
assert evs[0] < 0 and abs(abs(evs[0]) - evs[-1]) < 0.005
ratios = [es[t + 1] / es[t] for t in range(1, 15)]
print('  per-step ratios', np.round(ratios, 3))
lo_r, hi_r = ratios[0::2], ratios[1::2]
assert all(0.24 < v < 0.28 for v in lo_r) and all(0.36 < v < 0.40 for v in hi_r), (lo_r, hi_r)
# the shown factors: medians of the low-side and high-side per-step ratios from iteration 6 to 16
late = [es[t + 1] / es[t] for t in range(6, 16)]
low_med = float(np.median([v for v in late if v < rho]))
high_med = float(np.median([v for v in late if v > rho]))
print('  medians from iteration 6:', round(low_med, 4), round(high_med, 4))
page.show('low ratio', low_med, 2, near='alternates')
page.show('high ratio', high_med, 2, near='alternates')
# the binomial coefficients of the grouped data: grouped and Bernoulli log-likelihoods differ by this constant
from scipy.special import gammaln as _gl  # noqa: E402
const = math.fsum(_gl(m + 1) - _gl(G['cases'] + 1) - _gl(m - G['cases'] + 1))
page.show('binomial coefficient constant', const, 2, near='binomial coefficients')
a_ = gd.adults()
yb = a_['diabetes'].astype(float)
bern0 = len(yb) * math.log(0.5)
assert abs(hist[0][1] - (bern0 + const)) < 1e-6

print('3. Step halving')
# (a) log link, six groups, intercept-only start ln(0.1353) = -2 (every group at e^{-2})
for meth in ('newton', 'scoring'):
    rr = gd.fit(X, y, 'binomial', 'log', w=m, beta0=[-2.0, 0, 0, 0], method=meth, halving=False)
    print(f'  log {meth} unhalved: {[round(l, 2) for _, l in rr["history"][:7]]}')
rn_raw = gd.fit(X, y, 'binomial', 'log', w=m, beta0=[-2.0, 0, 0, 0], method='newton', halving=False)
ls = [l for _, l in rn_raw['history']]
page.show('log start loglik', ls[0], 2, near='Newton')
page.show('log newton step1', ls[1], 2, near='Newton')
assert ls[1] < ls[0] and all(ls[i + 1] >= ls[i] - 1e-9 for i in range(1, len(ls) - 1))
rh = gd.fit(X, y, 'binomial', 'log', w=m, beta0=[-2.0, 0, 0, 0], method='newton', halving=True)
assert rh['halvings'][0] == 1 and sum(rh['halvings']) == 1
lh = [l for _, l in rh['history']]
page.show('log halved step1', lh[1], 2, near='halved')
page.show('e^-2', math.exp(-2), 4)
rsc = gd.fit(X, y, 'binomial', 'log', w=m, beta0=[-2.0, 0, 0, 0], method='scoring', halving=False)
lsc = [l for _, l in rsc['history']]
assert all(lsc[i + 1] >= lsc[i] - 1e-9 for i in range(len(lsc) - 1))
page.show('log scoring step1', lsc[1], 2, near='scoring')
# (b) logit link, all adults, start (5, -0.1, 0), stable log-likelihood from eta
a = gd.adults()
yA = a['diabetes'].astype(float)
n = len(yA)
XA = np.column_stack([np.ones(n), a['age'], a['obese']]).astype(float)


def ll_logit(b):
    eta = XA @ b
    return math.fsum(yA * eta - np.logaddexp(0, eta))


def newton_logit(b):
    p = expit(XA @ b)
    W = p * (1 - p)
    return np.linalg.solve((XA.T * W) @ XA, XA.T @ (yA - p))


b = np.array([5.0, -0.1, 0.0])
seq = [ll_logit(b)]
bs = [b.copy()]
for _ in range(8):
    try:
        b = b + newton_logit(b)
    except np.linalg.LinAlgError:
        break
    if not np.all(np.isfinite(b)):
        break
    seq.append(ll_logit(b))
    bs.append(b.copy())
print('  logit full Newton from (5, -0.1, 0):', [round(v, 1) for v in seq])
for k in range(4):
    page.show(f'diverging loglik {k}', seq[k], 1, near='full Newton')
assert seq[2] < seq[1] and seq[3] < seq[2] and seq[4] < seq[3]
page.show('diverging slope at step 4', bs[4][1], 2, near='full Newton')
assert seq[4] < -2_000_000
rhv = gd.fit(XA, yA, 'binomial', 'logit', beta0=[5.0, -0.1, 0.0], method='newton', halving=True)
lhv = [l for _, l in rhv['history']]
print('  halved:', [round(v, 1) for v in lhv], rhv['halvings'])
assert sum(rhv['halvings']) == 1 and rhv['halvings'][1] == 1
page.show('halved iterations', rhv['iterations'], 0, near='halving')
page.show('halved step 2 loglik', lhv[2], 1, near='halving')

print('4. All adults, logit, from zero')
rz = gd.fit(XA, yA, 'binomial', 'logit', beta0=np.zeros(3), method='newton', halving=False, tol=1e-13)
lz = [l for _, l in rz['history']]
print('  ', [round(v, 2) for v in lz], rz['iterations'])
page.show('full from zero start', lz[0], 1, near='where the log-likelihood is')
page.show('full iterations to 4 decimals', next(t for t, (bb, _) in enumerate(rz['history'])
                                               if all(fmt(bb[j], 5) == fmt(rz['beta'][j], 5) for j in range(3))),
          0, near='iterations')
for j, places in zip(range(3), (4, 5, 4)):
    page.show(f'full beta {j}', rz['beta'][j], places)
page.show('full loglik', rz['loglik'], 2)
opt = minimize(lambda bb: -ll_logit(bb), np.zeros(3), method='BFGS', options={'gtol': 1e-8, 'maxiter': 2000})
print('  BFGS', opt.x, -opt.fun, opt.nit)
assert np.max(np.abs(opt.x - rz['beta'])) < 2e-3 and abs(-opt.fun - rz['loglik']) < 1e-6
page.show('BFGS iterations', opt.nit, 0, near='BFGS')
sez = np.sqrt(np.diag(rz['cov']))
page.show('full se age', sez[1], 5)
page.show('full se obese', sez[2], 4)

print('5. Identity link on all adults: the iteration stalls at the edge')
ri = gd.fit(XA, yA, 'binomial', 'identity', beta0=[yA.mean(), 0, 0], method='scoring', halving=True, maxit=200)
print('  ', ri['beta'], ri['loglik'], ri['mu'].min(), np.round(ri['U'], 2), sum(ri['halvings']))
page.show('identity stalled loglik', ri['loglik'], 1, near='stall')
assert ri['mu'].min() < 1e-10 and abs(ri['loglik'] - (-1904.7199)) < 0.01

print('6. Worked problems')
# (a) Challenger: first IRLS step from zero, exact
temp = [66, 70, 69, 68, 67, 72, 73, 70, 57, 63, 70, 78, 67, 53, 67, 75, 70, 81, 76, 79, 75, 76, 58]
dist = [0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1]
nC = len(temp)
Sx = sum(temp)
Sxx = sum(t * t for t in temp)
Sz = sum(Fraction(4) * (d - Fraction(1, 2)) for d in dist)
Sxz = sum(Fraction(4) * t * (d - Fraction(1, 2)) for t, d in zip(temp, dist))
det = nC * Sxx - Sx * Sx
b1C = (nC * Sxz - Sx * Sz) / det
b0C = (Sz - b1C * Sx) / nC
print('  Challenger first step', float(b0C), float(b1C))
page.show('Sx', Sx, 0, near='sum')
page.show('Sxx', Sxx, 0, near='sum')
page.show('Sz', Sz, 0, near='sum')
page.show('Sxz', Sxz, 0, near='sum')
page.show('b0 step 1', b0C, 5)
page.show('b1 step 1', b1C, 5)
page.text('det', f'{det:,}'.replace(',', '{,}'))
page.show('sum x (y - 1/2)', Sxz / 4, 0, near='products')
assert b1C == Fraction(-157, 1050) and b0C == Fraction(202, 21)
page.text('b1 exact', '-157/1{,}050')
page.text('b0 exact', '202/21')
page.show('3768', -(nC * Sxz - Sx * Sz), 0, near='25{,}200')
# logit errors per step from the default start (the figure), quoted in the text
el = curves['logit']['newton']
page.show('logit err 0', el[0], 3, near='largest errors')
page.show('logit err 1', el[1], 5, near='largest errors')
page.show('logit err 2', el[2], 10, near='largest errors')
# identity standard errors differ by up to about 15%
rid = gd.fit(X, y, 'binomial', 'identity', w=m, method='newton')
se_e = np.sqrt(np.diag(np.linalg.inv(rid['info'])))
se_o = np.sqrt(np.diag(np.linalg.inv(rid['J'])))
diff = np.max(np.abs(se_o / se_e - 1))
print('  identity se: largest relative difference', diff)
assert 0.13 < diff < 0.17
# the stall: 200 iterations, and the score at the stall
assert ri['iterations'] == 200
page.show('stall iterations', ri['iterations'], 0, near='run for')
# the logistic-regression page shows 9.61905 and -0.14952 for iteration 1
assert fmt(b0C, 5) == '9.61905' and fmt(b1C, 5) == fmt(Fraction(-14952, 100000), 5)
# (b) Poisson log-linear, gamma dispersion cancels: scoring steps independent of phi
xg = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
yg = np.array([2.0, 3.5, 3.0, 6.0, 7.5])
Xg = np.column_stack([np.ones(5), xg])
r1 = gd.fit(Xg, yg, 'gamma', 'log', method='scoring', phi=1.0)
r2 = gd.fit(Xg, yg, 'gamma', 'log', method='scoring', phi=0.2)
for (b1_, _), (b2_, _) in zip(r1['history'], r2['history']):
    assert np.max(np.abs(b1_ - b2_)) < 1e-12
# (c) normal, identity link: one step gives least squares from any start
Xn = np.column_stack([np.ones(5), xg])
rn1 = gd.fit(Xn, yg, 'normal', 'identity', beta0=[10.0, -3.0], method='scoring', halving=False)
ols = np.linalg.lstsq(Xn, yg, rcond=None)[0]
assert np.max(np.abs(rn1['history'][1][0] - ols)) < 1e-12

page.done()
