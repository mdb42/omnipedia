"""Numbers for the library article hotellings-t-squared (Multivariate Statistics unit).

System Python (NumPy, SciPy, pandas). Data: NHANES 2017-2018 adults through mvbdata.adults() (pinned CDC
files, cached in the system temp folder). Runs in about half a minute.

Part 1  One sample: the 25 adults aged 60 and over of applied-statistics/hypothesis-tests-for-a-mean.py
        (default_rng(1), drawn with replacement from the 1,923 adults aged 60+, reproduced exactly: mean
        systolic 133.19, s = 18.76), now with their diastolic means, tested against the all-adult means
        (systolic over the 5,247 adults, diastolic over the 5,232 with a diastolic reading). T^2, its F
        form, the two t tests, Bonferroni, the likelihood ratio from determinants, invariance (change of
        units and a random nonsingular map), the direction of the largest t (checked on a grid of
        200,001 directions), simultaneous intervals (T^2 and Bonferroni), the widths as p grows.
Part 2  Two samples: the course's 20 men and 20 women of applied-statistics/two-sample-t-test.py (same
        seed and draw order, reproduced exactly), with their diastolic means. Group populations for
        Part 4: adults 40-59 and 60+, men and women (adults with a diastolic reading).
Part 3  Normal theory simulation, two samples of 20: size and power of T^2 against Bonferroni-corrected
        two-sample t tests in seven scenarios; 30 seeds (default_rng(30_000 + 100 * scenario + seed)) x
        2,000 samples; median and IQR over the seeds; exact T^2 power from the noncentral F.
Part 4  The NHANES population: 60+ against 40-59 (power), men against women (power), and a null made by
        shifting the 40-59 adults to the 60+ mean; 30 seeds (default_rng(40_000 + 100 * case + seed)) x
        2,000 samples, each group's sample drawn without replacement.
Part 5  Worked problems.
Writes data/hotellings-t-squared.json for the figure. Checks every shown value against the article
(pass --draft to print without checking while the article is missing).
"""
import json
import math
import os
import sys
from fractions import Fraction

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import mvbdata  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

SLUG = 'hotellings-t-squared'
page = Page(SLUG, allow_missing='--draft' in sys.argv)
SEEDS = range(30)
REPS = 2000
out = {}


def show(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def t2_one(X, mu0):
    n, p = X.shape
    xbar = X.mean(0)
    S = np.cov(X.T)
    d = xbar - mu0
    T2 = n * d @ np.linalg.solve(S, d)
    F = (n - p) / (p * (n - 1)) * T2
    return xbar, S, T2, F, stats.f.sf(F, p, n - p)


def t2_two(X1, X2):
    n1, p = X1.shape
    n2 = X2.shape[0]
    d = X1.mean(0) - X2.mean(0)
    Sp = ((n1 - 1) * np.cov(X1.T) + (n2 - 1) * np.cov(X2.T)) / (n1 + n2 - 2)
    T2 = n1 * n2 / (n1 + n2) * d @ np.linalg.solve(Sp, d)
    m = n1 + n2 - 2
    F = (m - p + 1) / (p * m) * T2
    return d, Sp, T2, F, stats.f.sf(F, p, m - p + 1)


A = mvbdata.adults()
P = A.dropna(subset=['dbp']).reset_index(drop=True)

# ---------------------------------------------------------------- Part 1
print('=== Part 1: one sample, 25 adults aged 60+ ===')
show('adults', len(A), 0, near='adults')
show('adults with diastolic', len(P), 0, near='diastolic')
mu0 = np.array([A.sbp.mean(), P.dbp.mean()])
show('mu0 sys', mu0[0], 2, near='126.36')
show('mu0 dia', mu0[1], 2, section='The running sample')
old_i = np.flatnonzero(A.age.to_numpy() >= 60)
show('N 60+', len(old_i), 0, near='aged 60')
pop_old = A.loc[old_i, ['sbp', 'dbp']]
show('60+ pop sys', pop_old.sbp.mean(), 2, section='The running sample')
show('60+ pop dia', pop_old.dbp.mean(), 2, section='The running sample')
rng = np.random.default_rng(1)
ii = old_i[rng.choice(len(old_i), 25)]          # with replacement, as the course script
X = A.loc[ii, ['sbp', 'dbp']].to_numpy()
assert not np.isnan(X).any()
assert round(X[:, 0].mean(), 2) == 133.19 and round(X[:, 0].std(ddof=1), 2) == 18.76
n, p = X.shape
xbar, S, T2, F, pv = t2_one(X, mu0)
print('xbar', xbar, 'S', S, 'T2', T2, 'F', F, 'p', pv)
show('xbar1', xbar[0], 2, section='The running sample')
show('xbar2', xbar[1], 2, section='The running sample')
show('S11', S[0, 0], 2, section='The running sample')
show('S12', S[0, 1], 2, section='The running sample')
show('S22', S[1, 1], 2, section='The running sample')
r_s = S[0, 1] / math.sqrt(S[0, 0] * S[1, 1])
show('sample corr', r_s, 3, section='The running sample')
show('T2 one', T2, 3)
show('F one', F, 3)
show('p one', pv, 4)
Fcrit = stats.f.ppf(0.95, p, n - p)
show('F crit 2,23', Fcrit, 4)
T2crit = p * (n - 1) / (n - p) * Fcrit
show('T2 crit one', T2crit, 3)
tj = (xbar - mu0) / np.sqrt(np.diag(S) / n)
pj = 2 * stats.t.sf(np.abs(tj), n - 1)
for j, nm in enumerate(('sys', 'dia')):
    show(f't {nm}', tj[j], 3)
    show(f'p {nm}', pj[j], 4)
    if nm == 'sys':
        show('p sys 3', pj[j], 3, near='four places')
tb = stats.t.ppf(1 - 0.05 / 4, n - 1)
show('bonf t crit 24', tb, 4)
show('sum t^2', tj @ tj, 3)
# the largest t: direction S^{-1}(xbar - mu0)
dv = xbar - mu0
a_star = np.linalg.solve(S, dv)
a_star_n = a_star / a_star[0]
assert a_star_n[1] < 0                     # the page says "systolic minus 2.735 times diastolic"
show('a* dia weight (sys = 1)', -a_star_n[1], 3, section='The largest t statistic', near='minus')
show('deviation sys', xbar[0] - mu0[0], 2, section='The running sample')
show('deviation dia', xbar[1] - mu0[1], 2, section='The running sample')
t_star = a_star @ dv / math.sqrt(a_star @ S @ a_star / n)
assert abs(t_star ** 2 - T2) < 1e-9
ang = np.linspace(0, np.pi, 200001)
grid = np.column_stack([np.cos(ang), np.sin(ang)])
tg = (grid @ dv) / np.sqrt(np.einsum('ij,jk,ik->i', grid, S, grid) / n)
assert abs((tg ** 2).max() - T2) < 1e-6 * T2
show('max |t|', math.sqrt(T2), 3, section='The largest t statistic')
show('sqrt T2 crit', math.sqrt(T2crit), 3)
# the largest-t combination scaled to whole numbers: systolic - k diastolic
# likelihood ratio from determinants (MLE divisors n)
Ahat = (n - 1) * S
Sig1 = Ahat / n
Sig0 = Sig1 + np.outer(dv, dv)
lam_2n = np.linalg.det(Sig1) / np.linalg.det(Sig0)
assert abs(lam_2n - 1 / (1 + T2 / (n - 1))) < 1e-12
m2lnL = -n * math.log(lam_2n)
show('Lambda^{2/n}', lam_2n, 4, section='The likelihood ratio test')
show('-2 ln Lambda one', m2lnL, 3, section='The likelihood ratio test')
show('chi2 approx p', stats.chi2.sf(m2lnL, 2), 4, section='The likelihood ratio test')
show('det Sig1', np.linalg.det(Sig1), 0, section='The likelihood ratio test', near='For the 25 adults')
show('det Sig0', np.linalg.det(Sig0), 0, section='The likelihood ratio test', near='For the 25 adults')
# invariance: change of units to kPa and a random nonsingular map
kpa = 0.133322
assert abs(t2_one(X * kpa, mu0 * kpa)[2] - T2) < 1e-9
M = np.random.default_rng(7).normal(size=(2, 2))
bvec = np.array([3.0, -1.0])
assert abs(t2_one(X @ M.T + bvec, M @ mu0 + bvec)[2] - T2) < 1e-8
# pulse pressure and mean arterial pressure form of the same data: same T^2
Mpp = np.array([[1.0, -1.0], [1 / 3, 2 / 3]])
xpp, Spp, T2pp, _, _ = t2_one(X @ Mpp.T, Mpp @ mu0)
assert abs(T2pp - T2) < 1e-9
show('pp xbar', xpp[0], 2, section='Invariance under linear maps')
show('pp mu0', (Mpp @ mu0)[0], 2, section='Invariance under linear maps')
show('map xbar', xpp[1], 2, section='Invariance under linear maps')
show('map mu0', (Mpp @ mu0)[1], 2, section='Invariance under linear maps')
tpp = (xpp - Mpp @ mu0) / np.sqrt(np.diag(Spp) / n)
show('pp t', tpp[0], 3, section='Invariance under linear maps')
show('map t', tpp[1], 3, section='Invariance under linear maps')
# simultaneous intervals for the two means
c_T = math.sqrt(T2crit)
half_T = c_T * np.sqrt(np.diag(S) / n)
half_B = tb * np.sqrt(np.diag(S) / n)
for j, nm in enumerate(('sys', 'dia')):
    show(f'T2 lo {nm}', xbar[j] - half_T[j], 2, section='Simultaneous intervals')
    show(f'T2 hi {nm}', xbar[j] + half_T[j], 2, section='Simultaneous intervals')
    show(f'B lo {nm}', xbar[j] - half_B[j], 2, section='Simultaneous intervals')
    show(f'B hi {nm}', xbar[j] + half_B[j], 2, section='Simultaneous intervals')
show('width ratio', c_T / tb, 3, section='Simultaneous intervals')
# the pulse-pressure interval under T^2 excludes the all-adult value?
pp_half = c_T * math.sqrt(Spp[0, 0] / n)
show('pp T2 lo', xpp[0] - pp_half, 2, section='Simultaneous intervals')
show('pp T2 hi', xpp[0] + pp_half, 2, section='Simultaneous intervals')
for pp in (1, 2, 3, 5, 10, 20):
    cT = math.sqrt(pp * (n - 1) / (n - pp) * stats.f.ppf(0.95, pp, n - pp))
    cB = stats.t.ppf(1 - 0.05 / (2 * pp), n - 1)
    page.text(f'width row p={pp}', f'| {pp} | {cT:.3f} | {cB:.3f} | {cT / cB:.2f} |', section='Simultaneous intervals')
# figure: 95% confidence ellipse for mu, rectangles
th = np.linspace(0, 2 * np.pi, 400)
L = np.linalg.cholesky(S / n)
ell = xbar[:, None] + c_T * L @ np.vstack([np.cos(th), np.sin(th)])
out['one'] = dict(xbar=xbar.tolist(), mu0=mu0.tolist(), ellipse=ell.T.tolist(),
                  tbox=[[xbar[j] - half_T[j], xbar[j] + half_T[j]] for j in range(2)],
                  bbox=[[xbar[j] - half_B[j], xbar[j] + half_B[j]] for j in range(2)])
# check that mu0 lies outside the ellipse and inside the Bonferroni box
assert T2 > T2crit and all(abs(tj) < tb)

# ---------------------------------------------------------------- Part 2
print('\n=== Part 2: two samples ===')
men_i = np.flatnonzero(A.sex.to_numpy() == 1)
wom_i = np.flatnonzero(A.sex.to_numpy() == 2)
g = np.random.default_rng(1)
ia = men_i[g.choice(len(men_i), 20, replace=False)]
ib = wom_i[g.choice(len(wom_i), 20, replace=False)]
Xm_ = A.loc[ia, ['sbp', 'dbp']].to_numpy()
Xw_ = A.loc[ib, ['sbp', 'dbp']].to_numpy()
assert not np.isnan(Xm_).any() and not np.isnan(Xw_).any()
assert abs(Xm_[:, 0].mean() - 126.95) < 1e-9 and round(Xw_[:, 0].mean(), 3) == 122.817
dmw, Spmw, T2mw, Fmw, pmw = t2_two(Xm_, Xw_)
print('d', dmw, 'Sp', Spmw, 'T2', T2mw, 'F', Fmw, 'p', pmw)
show('mw sbp men', Xm_[:, 0].mean(), 3, section='Men and women')
show('mw sbp women', Xw_[:, 0].mean(), 3, section='Men and women')
tsys = dmw[0] / math.sqrt(Spmw[0, 0] * 0.1)
show('mw t sys', tsys, 3, section='Men and women')
show('mw p sys', 2 * stats.t.sf(abs(tsys), 38), 4, section='Men and women')
show('mw p sys 3', 2 * stats.t.sf(abs(tsys), 38), 3, section='Men and women')
lr2 = 40 * math.log(1 + T2mw / 38)
show('two-sample -2 ln Lambda', lr2, 3, section='Two samples')
show('mw dbp men', Xm_[:, 1].mean(), 2, section='Men and women')
show('mw dbp women', Xw_[:, 1].mean(), 2, section='Men and women')
show('mw d dbp', dmw[1], 2, section='Men and women')
show('mw Sp11', Spmw[0, 0], 2, section='Men and women')
show('mw Sp12', Spmw[0, 1], 2, section='Men and women')
show('mw Sp22', Spmw[1, 1], 2, section='Men and women')
show('mw corr', Spmw[0, 1] / math.sqrt(Spmw[0, 0] * Spmw[1, 1]), 3, section='Men and women')
show('mw T2', T2mw, 3, section='Men and women')
show('mw F', Fmw, 3, section='Men and women')
show('mw p', pmw, 3, section='Men and women')
show('F crit 2,37', stats.f.ppf(0.95, 2, 37), 4, section='Men and women')
tmw = dmw / np.sqrt(np.diag(Spmw) * 0.1)
show('mw t dia', tmw[1], 3, section='Men and women')
show('mw p dia', 2 * stats.t.sf(abs(tmw[1]), 38), 3, section='Men and women')
Dmw = dmw @ np.linalg.solve(Spmw, dmw)
show('mw D2', Dmw, 4, section='Men and women')
assert abs(T2mw - 10 * Dmw) < 1e-9
amw = np.linalg.solve(Spmw, dmw)
show('mw direction dia per sys', amw[1] / amw[0], 2, section='Men and women')

mid = P[(P.age >= 40) & (P.age <= 59)][['sbp', 'dbp']].to_numpy()
old = P[P.age >= 60][['sbp', 'dbp']].to_numpy()
show('N mid', len(mid), 0, section='Samples from NHANES')
show('N old', len(old), 0, section='Samples from NHANES')
for nm, G in (('mid', mid), ('old', old)):
    show(f'{nm} mean sbp', G[:, 0].mean(), 2, section='Samples from NHANES')
    show(f'{nm} mean dbp', G[:, 1].mean(), 2, section='Samples from NHANES')
    show(f'{nm} corr', np.corrcoef(G.T)[0, 1], 3, section='Samples from NHANES')

# ---------------------------------------------------------------- Part 3
print('\n=== Part 3: normal simulation, n1 = n2 = 20 ===')


def equicorr(pp, rho):
    return (1 - rho) * np.eye(pp) + rho * np.ones((pp, pp))


def sim_normal(Sigma, delta, n1, n2, rng, reps):
    pp = len(delta)
    L = np.linalg.cholesky(Sigma)
    Z1 = rng.standard_normal((reps, n1, pp)) @ L.T
    Z2 = rng.standard_normal((reps, n2, pp)) @ L.T + delta
    return rejections(Z1, Z2)


def rejections(Y1, Y2):
    reps, n1, pp = Y1.shape
    n2 = Y2.shape[1]
    m1, m2 = Y1.mean(1), Y2.mean(1)
    C1 = Y1 - m1[:, None, :]
    C2 = Y2 - m2[:, None, :]
    Sp = (np.einsum('rni,rnj->rij', C1, C1) + np.einsum('rni,rnj->rij', C2, C2)) / (n1 + n2 - 2)
    d = m2 - m1
    T2 = n1 * n2 / (n1 + n2) * np.einsum('ri,ri->r', d, np.linalg.solve(Sp, d[..., None])[..., 0])
    m = n1 + n2 - 2
    F = (m - pp + 1) / (pp * m) * T2
    rejT = F > stats.f.ppf(0.95, pp, m - pp + 1)
    se = np.sqrt(np.einsum('rii->ri', Sp) * (1 / n1 + 1 / n2))
    rejB = (np.abs(d / se) > stats.t.ppf(1 - 0.05 / (2 * pp), m)).any(axis=1)
    return rejT, rejB


SCEN = [
    # name, p, rho, delta
    ('null, p = 2', 2, 0.6, [0.0, 0.0]),
    ('same direction', 2, 0.6, [0.5, 0.5]),
    ('opposite directions', 2, 0.6, [0.5, -0.5]),
    ('one variable', 2, 0.6, [0.7, 0.0]),
    ('same direction, rho = 0', 2, 0.0, [0.5, 0.5]),
    ('null, p = 10', 10, 0.3, [0.0] * 10),
    ('one of ten', 10, 0.3, [0.9] + [0.0] * 9),
]
res3 = []
for k, (name, pp, rho, delta) in enumerate(SCEN):
    Sigma = equicorr(pp, rho)
    delta = np.array(delta)
    shT, shB = [], []
    for s in SEEDS:
        rT, rB = sim_normal(Sigma, delta, 20, 20, np.random.default_rng(30_000 + 100 * k + s), REPS)
        shT.append(sd.share(rT))
        shB.append(sd.share(rB))
    mT, mB = sd.median_iqr(shT), sd.median_iqr(shB)
    lam = 10 * delta @ np.linalg.solve(Sigma, delta)
    exact = stats.ncf.sf(stats.f.ppf(0.95, pp, 39 - pp), pp, 39 - pp, lam) if lam > 0 else 0.05
    res3.append(dict(name=name, p=pp, rho=rho, delta=delta.tolist(), lam=lam, exact=exact,
                     T=[float(v) for v in mT], B=[float(v) for v in mB]))
    print(f'{name:28s} lam {lam:6.3f} exact {exact:.4f}  T2 {mT[0]:.4f} ({mT[1]:.4f}-{mT[2]:.4f})  '
          f'Bonf {mB[0]:.4f} ({mB[1]:.4f}-{mB[2]:.4f})')
    row = f'| {name} |'
    page.text(f'S{k} row T', f'{mT[0]:.3f} ({mT[1]:.3f} to {mT[2]:.3f})', section='Size and power')
    page.text(f'S{k} row B', f'{mB[0]:.3f} ({mB[1]:.3f} to {mB[2]:.3f})', section='Size and power')
    if lam > 0:
        show(f'S{k} lam', lam, 2, section='Size and power')
        show(f'S{k} exact', exact, 3, section='Size and power')
    # the exact T2 power must sit inside the simulated IQR widened by Monte Carlo error
    # the exact T^2 power (0.05 under the null) lies inside the simulated interquartile range
    assert float(mT[1]) <= exact <= float(mT[2]), (name, [float(v) for v in mT], exact)
out['normal'] = res3

# ---------------------------------------------------------------- Part 4
print('\n=== Part 4: the NHANES population ===')
men = P[P.sex == 1][['sbp', 'dbp']].to_numpy()
wom = P[P.sex == 2][['sbp', 'dbp']].to_numpy()
show('men N', len(men), 0, section='Samples from NHANES')
show('women N', len(wom), 0, section='Samples from NHANES')
for nm, G in (('men', men), ('wom', wom)):
    show(f'{nm} mean sbp', G[:, 0].mean(), 2, section='Samples from NHANES')
    show(f'{nm} mean dbp', G[:, 1].mean(), 2, section='Samples from NHANES')
mid_shift = mid + (old.mean(0) - mid.mean(0))


def draw(G, n, reps, rng):
    keys = rng.random((reps, len(G)))
    idx = np.argpartition(keys, n, axis=1)[:, :n]
    return G[idx]


CASES = [('60+ vs 40-59', old, mid, (10, 20, 30)),
         ('men vs women', men, wom, (20, 50, 100)),
         ('null: 60+ vs shifted 40-59', old, mid_shift, (10, 20))]
res4 = []
for k, (name, G1, G2, ns) in enumerate(CASES):
    for nn in ns:
        shT, shB = [], []
        for s in SEEDS:
            rng = np.random.default_rng(40_000 + 100 * k + s)
            rT, rB = rejections(draw(G2, nn, REPS, rng), draw(G1, nn, REPS, rng))
            shT.append(sd.share(rT))
            shB.append(sd.share(rB))
        mT, mB = sd.median_iqr(shT), sd.median_iqr(shB)
        res4.append(dict(name=name, n=nn, T=[float(v) for v in mT], B=[float(v) for v in mB]))
        print(f'{name:28s} n {nn:4d}  T2 {mT[0]:.4f} ({mT[1]:.4f}-{mT[2]:.4f})  '
              f'Bonf {mB[0]:.4f} ({mB[1]:.4f}-{mB[2]:.4f})')
        page.text(f'C{k} n{nn} T', f'{mT[0]:.3f} ({mT[1]:.3f} to {mT[2]:.3f})', section='Samples from NHANES')
        page.text(f'C{k} n{nn} B', f'{mB[0]:.3f} ({mB[1]:.3f} to {mB[2]:.3f})', section='Samples from NHANES')
out['nhanes'] = res4
# population noncentralities per adult pair (two groups of n: lambda = n/2 * Delta^2 with pooled Sigma)
for nm, G1, G2 in (('age', old, mid), ('sex', men, wom)):
    dd_ = G1.mean(0) - G2.mean(0)
    Sg = (np.cov(G1.T) + np.cov(G2.T)) / 2
    D2p = dd_ @ np.linalg.solve(Sg, dd_)
    show(f'{nm} pop Delta2', D2p, 3, section='Samples from NHANES')
    show(f'{nm} pop diff sbp', dd_[0], 2, section='Samples from NHANES')
    show(f'{nm} pop diff dbp', abs(dd_[1]), 2, section='Samples from NHANES')

# ---------------------------------------------------------------- Part 5
print('\n=== Part 5: worked problems ===')
# Problem 1: T^2 by hand, four observations, p = 2, exact fractions
Y = np.array([[2, 1], [4, 3], [3, 5], [7, 3]])
fr = [[Fraction(int(v)) for v in row] for row in Y]
yb = [sum(r[j] for r in fr) / 4 for j in range(2)]
Sfr = [[sum((r[i] - yb[i]) * (r[j] - yb[j]) for r in fr) / 3 for j in range(2)] for i in range(2)]
det = Sfr[0][0] * Sfr[1][1] - Sfr[0][1] ** 2
m0 = [Fraction(2), Fraction(2)]
dvf = [yb[0] - m0[0], yb[1] - m0[1]]
q = (Sfr[1][1] * dvf[0] ** 2 - 2 * Sfr[0][1] * dvf[0] * dvf[1] + Sfr[0][0] * dvf[1] ** 2) / det
T2p = 4 * q
Fp = Fraction(4 - 2, 2 * 3) * T2p
print('P1 ybar', yb, 'S', Sfr, 'det', det, 'T2', T2p, 'F', Fp, 'p', stats.f.sf(float(Fp), 2, 2))
assert abs(float(T2p) - t2_one(Y.astype(float), np.array([2.0, 2.0]))[2]) < 1e-12
for lab, v in (('P1 S11', Sfr[0][0]), ('P1 S12', Sfr[0][1]), ('P1 S22', Sfr[1][1]), ('P1 det', det),
               ('P1 T2', T2p), ('P1 F', Fp)):
    page.text(lab, str(v), section='Worked problems')
show('P1 T2 dec', T2p, 3, section='Worked problems')
show('P1 F dec', Fp, 3, section='Worked problems')
pP1 = stats.f.sf(float(Fp), 2, 2)
assert abs(pP1 - 1 / (1 + float(Fp))) < 1e-12        # F(2, 2) tail is 1/(1 + x)
show('P1 p', Fraction(1) / (1 + Fp), 3, section='Worked problems')
page.text('P1 p frac', str(Fraction(1) / (1 + Fp)), section='Worked problems')
assert abs(stats.f.ppf(0.95, 2, 2) - 19) < 1e-9
# Problem 2: sample size for 60+ against 40-59 at power 0.9 (population Delta^2, pooled covariance)
dd_ = old.mean(0) - mid.mean(0)
Sg = (np.cov(old.T) + np.cov(mid.T)) / 2
D2p = dd_ @ np.linalg.solve(Sg, dd_)
show('P2 Delta2', D2p, 3, section='Worked problems')
for nn in range(5, 60):
    lam = nn / 2 * D2p
    pw = stats.ncf.sf(stats.f.ppf(0.95, 2, 2 * nn - 3), 2, 2 * nn - 3, lam)
    if pw >= 0.9:
        break
pw_prev = stats.ncf.sf(stats.f.ppf(0.95, 2, 2 * nn - 5), 2, 2 * nn - 5, (nn - 1) / 2 * D2p)
show('P2 n per group', nn, 0, section='Worked problems', near='per group')
show('P2 power', pw, 3, section='Worked problems')
show('P2 power n-1', pw_prev, 3, section='Worked problems')
show('P2 lam', nn / 2 * D2p, 2, section='Worked problems')
dsys = dd_[0] / math.sqrt(Sg[0, 0])
show('P2 sys effect', dsys, 3, section='Worked problems')
pw_s = stats.ncf.sf(stats.f.ppf(0.95, 1, 2 * nn - 2), 1, 2 * nn - 2, nn / 2 * dsys ** 2)
show('P2 sys-only power', pw_s, 3, section='Worked problems')
for mm in range(5, 400):
    if stats.ncf.sf(stats.f.ppf(0.95, 1, 2 * mm - 2), 1, 2 * mm - 2, mm / 2 * dsys ** 2) >= 0.9:
        break
show('P2 sys-only n', mm, 0, section='Worked problems', near='systolic alone')
# Problem 3: the pulse pressure of the 25 older adults, the T^2 interval and the single-contrast t interval
t24 = stats.t.ppf(0.975, n - 1)
show('P3 t 24', t24, 4, section='Worked problems')
show('P3 sd pp', math.sqrt(Spp[0, 0]), 2, section='Worked problems')
show('P3 var pp', Spp[0, 0], 2, section='Worked problems')
show('P3 t lo', xpp[0] - t24 * math.sqrt(Spp[0, 0] / n), 2, section='Worked problems')
show('P3 t hi', xpp[0] + t24 * math.sqrt(Spp[0, 0] / n), 2, section='Worked problems')
assert abs(Spp[0, 0] - (S[0, 0] - 2 * S[0, 1] + S[1, 1])) < 1e-9

path = os.path.join(HERE, 'data', f'{SLUG}.json')
with open(path, 'w', encoding='utf-8') as fh:
    json.dump(out, fh, indent=1)
print('wrote', path)
page.done()
