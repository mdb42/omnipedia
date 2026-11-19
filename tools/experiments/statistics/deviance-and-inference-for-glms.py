"""Numbers for the library article deviance-and-inference-for-glms (Statistics / Generalized Linear Models).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loader). About one minute (Python 3.13).

Data: the 5,107 NHANES 2017-2018 adults of probdata.nhanes_risk() (777 with diagnosed diabetes), diabetes on
age group (18-39, 40-59, 60 and over) and obesity (BMI >= 30), grouped into the unit's six binomial rows, and
on age and BMI in years and kg/m^2 for the ungrouped (0/1) fits.

What is computed
1. The analysis of deviance for the grouped rows: null, age, age + obese, age x obese (saturated); the same
   models fitted to the 5,107 0/1 responses; differences of deviances equal in the two forms.
2. Residuals of the age + obese model (Pearson and deviance) in the six rows.
3. Wald, likelihood ratio and score statistics for obesity given age; the score statistic against the
   Mantel-Haenszel statistic (variance with n_k - 1) and its form with n_k; the Wald and profile likelihood
   intervals for the odds ratio.
4. The deviance of a 0/1 logistic fit as a function of the fitted values only, checked on two models.
5. Separation: the share of random samples of n adults (n = 50, 100, 200, 400, 800; 30 seeds, 1,000 samples
   each, numpy default_rng(20261118 + seed)) for which the age + obese MLE does not exist; one separated
   sample in detail (scoring iterates, LR and Wald tests, Firth's estimate, profile limits).
6. Sizes of the three tests of obesity at n = 200 and 500 when obesity has no effect within age groups
   (30 seeds, 1,000 samples each, default_rng(20261119 + seed)).
7. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/deviance-and-inference-for-glms.py [--draft]
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import probdata as pb  # noqa: E402
import glmcount as gc  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('deviance-and-inference-for-glms', allow_missing='--draft' in sys.argv)
show = page.show
Z975 = stats.norm.ppf(0.975)
CHI1 = stats.chi2.ppf(0.95, 1)

# ---- data --------------------------------------------------------------------------------------
adults = pb.nhanes_risk()
N = len(adults)
assert N == 5107 and adults.diabetes.sum() == 777
show('adults', N, 0, near='adults')
show('with diabetes', 777, 0, near='diabetes')
AG = adults.agegrp.to_numpy()
OB = adults.obese.to_numpy()
DI = adults.diabetes.to_numpy().astype(float)
CELL = AG * 2 + OB                    # 0..5: (18-39, not obese), (18-39, obese), (40-59, ...), ...


def grouped(cells, y):
    """successes and totals in the six cells"""
    s = np.bincount(cells, weights=y, minlength=6)
    m = np.bincount(cells, minlength=6).astype(float)
    return s, m


S, M = grouped(CELL, DI)
assert list(S) == [12, 22, 69, 140, 264, 270] and list(M) == [1040, 640, 860, 697, 1108, 762]
one = np.ones(6)
a1 = np.array([0, 0, 1, 1, 0, 0], float)
a2 = np.array([0, 0, 0, 0, 1, 1], float)
ob = np.array([0, 1, 0, 1, 0, 1], float)
DESIGNS = {
    'null': np.c_[one],
    'age': np.c_[one, a1, a2],
    'age + obese': np.c_[one, a1, a2, ob],
    'age x obese': np.c_[one, a1, a2, ob, a1 * ob, a2 * ob],
}


def gfit(X, s, m):
    keep = m > 0
    return gc.fit(X[keep], s[keep] / m[keep], 'binomial', w=m[keep])


print('\n1. Analysis of deviance, grouped and ungrouped')
FITS = {k: gfit(X, S, M) for k, X in DESIGNS.items()}
ONE = np.ones(N)
A1, A2 = (AG == 1).astype(float), (AG == 2).astype(float)
UDES = {'null': np.c_[ONE], 'age': np.c_[ONE, A1, A2], 'age + obese': np.c_[ONE, A1, A2, OB],
        'age x obese': np.c_[ONE, A1, A2, OB, A1 * OB, A2 * OB]}
UFITS = {k: gc.fit(X, DI, 'binomial') for k, X in UDES.items()}
for k in DESIGNS:
    f, u = FITS[k], UFITS[k]
    print(f'  {k:12s} p={f["p"]} D={f["deviance"]:.4f} X2={f["pearson"]:.4f} l={f["loglik"]:.4f} '
          f'D01={u["deviance"]:.4f} l01={u["loglik"]:.4f}')
D = {k: FITS[k]['deviance'] for k in FITS}
DU = {k: UFITS[k]['deviance'] for k in UFITS}
assert D['age x obese'] < 1e-9
show('D null', D['null'], 2, near='Intercept only')
show('D age', D['age'], 2, near='age')
show('D age+obese', D['age + obese'], 2, near='obesity')
show('X2 age+obese', FITS['age + obese']['pearson'], 2, near='Pearson')
show('X2 age', FITS['age']['pearson'], 2, near='Pearson')
show('X2 null', FITS['null']['pearson'], 2, near='Pearson')
for k in UDES:
    show(f'D01 {k}', DU[k], 2, near='0/1')
# differences agree
for a, b in [('null', 'age'), ('age', 'age + obese'), ('age + obese', 'age x obese')]:
    assert abs((D[a] - D[b]) - (DU[a] - DU[b])) < 1e-7
show('drop age', D['null'] - D['age'], 2, near='age')
show('drop obese', D['age'] - D['age + obese'], 2, near='obesity')
show('p gof', gc.chi2_sf(D['age + obese'], 2), 3, near='2 degrees of freedom')
show('p gof pearson', gc.chi2_sf(FITS['age + obese']['pearson'], 2), 3, near='Pearson')
# saturated log-likelihood difference between the two forms: the binomial coefficients
lsat_g = gc.Binomial.loglik(S / M, S / M, M)
show('l null grouped', FITS['null']['loglik'], 2, near='saturated')
show('l null 01', UFITS['null']['loglik'], 2, near='saturated')
lcoef = float(math.fsum(special.gammaln(M + 1) - special.gammaln(S + 1) - special.gammaln(M - S + 1)))
assert abs((FITS['null']['loglik'] - UFITS['null']['loglik']) - lcoef) < 1e-6
show('binomial coefficients', lcoef, 2, near='Summed over the six rows')

print('\n2. Residuals of the age + obese model')
f = FITS['age + obese']
mu = f['mu']
fitted = M * mu
dres = np.sign(S / M - mu) * np.sqrt(M * gc.Binomial.unit_deviance(S / M, mu))
pres = (S - M * mu) / np.sqrt(M * mu * (1 - mu))
assert abs(math.fsum(dres ** 2) - D['age + obese']) < 1e-9
assert abs(math.fsum(pres ** 2) - f['pearson']) < 1e-9
for i in range(6):
    print(f'  cell {i}: obs {S[i]:.0f}/{M[i]:.0f} fitted {fitted[i]:.2f} pearson {pres[i]:.3f} deviance {dres[i]:.3f}')
    show(f'fitted {i}', fitted[i], 1, near='|')
    show(f'pearson {i}', pres[i], 2, near='|')
    show(f'devres {i}', dres[i], 2, near='|')
# the hat values of the six rows (leverage), sum = 4
W = f['W']
Xg = DESIGNS['age + obese']
H = (Xg * np.sqrt(W)[:, None]) @ f['cov'] @ (Xg * np.sqrt(W)[:, None]).T
h = np.diag(H)
assert abs(h.sum() - 4) < 1e-9
std_pres = pres / np.sqrt(1 - h)
for i in range(6):
    show(f'leverage {i}', h[i], 2, near='|')
print('  standardized Pearson residuals', np.round(std_pres, 3))
show('std pearson young obese', std_pres[1], 2, near='standardized')
show('std pearson middle', std_pres[3], 2, near='standardized')
show('std pearson oldest', std_pres[4], 2, near='standardized')
# Pearson's statistic is the score statistic of the saturating extension
assert abs(gc.score_stat(DESIGNS['age + obese'], DESIGNS['age x obese'], S / M, 'binomial', w=M)
           - FITS['age + obese']['pearson']) < 1e-8
show('share obese', OB.mean() * 100, 0, near='adults)')

print('\n3. Tests for obesity given age')
b = f['beta']
se = f['se']
w_stat = (b[3] / se[3]) ** 2
lr_stat = D['age'] - D['age + obese']
sc_stat = gc.score_stat(DESIGNS['age'], DESIGNS['age + obese'], S / M, 'binomial', w=M)
show('beta obese', b[3], 4, near='obesity')
show('se obese', se[3], 4, near='standard error')
show('OR', math.exp(b[3]), 3, near='odds ratio')
show('Wald', w_stat, 2, near='Wald')
show('LR', lr_stat, 2, near='likelihood ratio')
show('score', sc_stat, 2, near=['score', 'Score'])
# Mantel-Haenszel: strata = age groups; exposure = obese; outcome = diabetes
num = 0.0
v_mh = 0.0
v_sc = 0.0
for g in range(3):
    a_, n1 = S[2 * g + 1], M[2 * g + 1]
    c_, n0 = S[2 * g], M[2 * g]
    nk = n1 + n0
    m1 = a_ + c_
    m0 = nk - m1
    E = n1 * m1 / nk
    num += a_ - E
    v_mh += n1 * n0 * m1 * m0 / (nk ** 2 * (nk - 1))
    v_sc += n1 * n0 * m1 * m0 / nk ** 3
z_mh = num / math.sqrt(v_mh)
assert abs(num ** 2 / v_sc - sc_stat) < 1e-8, (num ** 2 / v_sc, sc_stat)
show('z_MH', z_mh, 2, near='Mantel')
show('z_MH^2', z_mh ** 2, 2, near='Mantel')
show('num MH', num, 2, near='numerator')
show('ratio of variances', v_mh / v_sc, 5, near='ratio')
# Wald interval for the odds ratio, profile likelihood interval
wl = (math.exp(b[3] - Z975 * se[3]), math.exp(b[3] + Z975 * se[3]))


def profile_dev(beta_ob):
    X = DESIGNS['age']
    fo = gc.fit(X, S / M, 'binomial', w=M, offset=beta_ob * ob)
    return fo['deviance']


lo = optimize.brentq(lambda t: profile_dev(t) - D['age + obese'] - CHI1, b[3] - 1, b[3])
hi = optimize.brentq(lambda t: profile_dev(t) - D['age + obese'] - CHI1, b[3], b[3] + 1)
show('Wald OR lo', wl[0], 3, near='Wald')
show('Wald OR hi', wl[1], 3, near='Wald')
show('prof OR lo', math.exp(lo), 3, near='profile')
show('prof OR hi', math.exp(hi), 3, near='profile')
show('chi1 95', CHI1, 4, near='3.84')

print('\n4. Deviance of 0/1 data from fitted values alone')
AGE = adults.age.to_numpy(float)
BMI = adults.bmi.to_numpy(float)
for name, X in [('age', np.c_[ONE, AGE]), ('age + bmi', np.c_[ONE, AGE, BMI])]:
    fu = gc.fit(X, DI, 'binomial')
    m_ = fu['mu']
    from_mu = -2 * math.fsum(special.xlogy(m_, m_) + special.xlogy(1 - m_, 1 - m_))
    assert abs(from_mu - fu['deviance']) < 1e-6
    print(f'  {name}: D = {fu["deviance"]:.4f}, from fitted values {from_mu:.4f}')
    if name == 'age + bmi':
        show(f'D01 {name}', fu['deviance'], 2, near='BMI')
        show('beta age', fu['beta'][1], 4, near='BMI')
        show('beta bmi', fu['beta'][2], 4, near='BMI')
        show('df', N - 3, 0, near='degrees of freedom')
# Simulated responses from the fitted age + bmi model give deviances near the observed one, whatever
# the fit: the deviance tracks the fitted values, not the agreement with the data.
fu = gc.fit(np.c_[ONE, AGE, BMI], DI, 'binomial')
rng = np.random.default_rng(20261118)
sim_dev = []
for r in range(1000):
    ys = (rng.random(N) < fu['mu']).astype(float)
    sim_dev.append(gc.fit(np.c_[ONE, AGE, BMI], ys, 'binomial')['deviance'])
md, q1, q3 = gc.median_iqr(sim_dev)
show('sim dev median', md, 1, near='simulated')
show('sim dev q1', q1, 1, near='simulated')
show('sim dev q3', q3, 1, near='simulated')
sd_sim = float(np.std(sim_dev, ddof=1))
show('sim dev sd', sd_sim, 1, near='simulated')

print('\n5. Separation')
CELLX = DESIGNS['age + obese']


_SEP_CACHE = {}


def cell_separated(s, m):
    """separation check for the age + obese model on cell counts: one row per cell with successes
    (sign +1) and one per cell with failures (sign -1). The answer depends only on which cells have
    successes and which have failures, so it is cached by that pattern."""
    key = tuple(bool(v) for v in s > 0) + tuple(bool(v) for v in (m - s) > 0)
    if key not in _SEP_CACHE:
        _SEP_CACHE[key] = _cell_separated(s, m)
    return _SEP_CACHE[key]


def _cell_separated(s, m):
    rows, ys = [], []
    for c in range(6):
        if s[c] > 0:
            rows.append(CELLX[c]); ys.append(1.0)
        if m[c] - s[c] > 0:
            rows.append(CELLX[c]); ys.append(0.0)
    X = np.array(rows)
    if np.linalg.matrix_rank(X) < 4:
        return None                       # design not of full rank (an empty cell pattern)
    return gc.separated(X, np.array(ys))[0]


NS = [50, 100, 200, 400, 800]
share = {n: [] for n in NS}
share_young = {n: [] for n in NS}
for n in NS:
    for seed in range(1, 31):
        rng = np.random.default_rng(20261118 + seed)
        cnt = cnt_young = tot = 0
        for r in range(1000):
            idx = rng.choice(N, n, replace=False)
            s, m = grouped(CELL[idx], DI[idx])
            sep = cell_separated(s, m)
            if sep is None:
                sep = True
            tot += 1
            cnt += sep
            cnt_young += (s[0] + s[1] == 0)
        share[n].append(cnt / tot)
        share_young[n].append(cnt_young / tot)
for n in NS:
    md, q1, q3 = gc.median_iqr(share[n])
    my, _, _ = gc.median_iqr(share_young[n])
    print(f'  n={n}: separated median {md:.3f} IQR ({q1:.3f}, {q3:.3f}); no young case {my:.3f}')
    show(f'sep {n}', md, 3, near='|')
    show(f'sep {n} q1', q1, 3, near='|')
    show(f'sep {n} q3', q3, 3, near='|')
    show(f'young {n}', my, 3, near='|')
# exact probability that a sample of n has no case among the young (hypergeometric)
young = int((AG == 0).sum())
young_cases = 34
for n in NS:
    p0 = math.exp(special.gammaln(N - young_cases + 1) - special.gammaln(N - young_cases - n + 1)
                  - special.gammaln(N + 1) + special.gammaln(N - n + 1))
    print(f'  P(no young case | n={n}) = {p0:.4f}')
    show(f'P no young case {n}', p0, 3, near='|')

# one separated sample in detail: the first seed at n = 100 whose sample has no young case
rng = np.random.default_rng(20261118 + 1)
for r in range(1000):
    idx = rng.choice(N, 100, replace=False)
    s, m = grouped(CELL[idx], DI[idx])
    if s[0] + s[1] == 0:
        break
EX_R = r + 1
print(f'  example: sample {EX_R} of seed 1, cells {s.astype(int)} / {m.astype(int)}')
EXS, EXM = s.copy(), m.copy()
for c in range(6):
    show(f'ex s{c}', EXS[c], 0, near='Their six rows are')
    show(f'ex m{c}', EXM[c], 0, near='Their six rows are')
show('ex sample number', EX_R, 0, near='sample')
assert cell_separated(EXS, EXM)
# scoring iterates on the six cells: deviance and coefficients after 5, 10, 25 iterations
trace = []
for it in [5, 10, 25]:
    fe = gc.fit(CELLX, EXS / EXM, 'binomial', w=EXM, maxit=it, tol=0)
    trace.append(fe)
    print(f'  {it} iterations: D={fe["deviance"]:.6f} beta={np.round(fe["beta"], 3)} se={np.round(fe["se"], 1)}')
    show(f'iter {it} intercept', fe['beta'][0], 2, near='|')
    show(f'iter {it} age1', fe['beta'][1], 2, near='|')
    show(f'iter {it} se0', fe['se'][0], 1, near='|')
    show(f'iter {it} dev', fe['deviance'], 4, near='|')
# limit: the young cells fitted exactly (probability 0); the rest fitted by age 40-59, 60+, obese
keep = np.array([False, False, True, True, True, True])
fl = gc.fit(np.c_[a1, a2, ob][keep], (EXS / EXM)[keep], 'binomial', w=EXM[keep])
dev_limit = fl['deviance']
show('limit deviance', dev_limit, 4, near='limit')
assert abs(trace[-1]['deviance'] - dev_limit) < 1e-6
# LR test for age (age + obese vs obese) in the separated sample, and Wald for the 40-59 coefficient
f_ob = gc.fit(np.c_[one, ob], EXS / EXM, 'binomial', w=EXM)
lr_age = f_ob['deviance'] - dev_limit
show('LR age ex', lr_age, 2, near='likelihood ratio')
wz = trace[-1]['beta'][1] / trace[-1]['se'][1]
show('Wald z age1 at 25', wz, 4, near='Wald')
# Firth's estimate on the 100 individuals
rows = []
ys = []
for c in range(6):
    rows += [CELLX[c]] * int(EXM[c])
    ys += [1.0] * int(EXS[c]) + [0.0] * int(EXM[c] - EXS[c])
Xi, yi = np.array(rows), np.array(ys)
ff = gc.firth_logistic(Xi, yi)
print('  Firth', np.round(ff['beta'], 3), np.round(ff['se'], 3))
for j, nm in enumerate(['b0', 'b1', 'b2', 'b3']):
    show(f'firth {nm}', ff['beta'][j], 2, near='Firth')
show('firth OR obese', math.exp(ff['beta'][3]), 2, near='Firth')
# Firth check: penalized score is zero
mu_f = special.expit(Xi @ ff['beta'])
Wf = mu_f * (1 - mu_f)
inv = np.linalg.inv((Xi.T * Wf) @ Xi)
hf = np.einsum('ij,jk,ik->i', Xi * np.sqrt(Wf)[:, None], inv, Xi * np.sqrt(Wf)[:, None])
assert np.max(np.abs(Xi.T @ (yi - mu_f + hf * (0.5 - mu_f)))) < 1e-8
# full-data MLE vs Firth vs the population: the age 40-59 log odds ratio
show('pop beta age1', FITS['age + obese']['beta'][1], 2, near='population')
# profile likelihood limit for the 40-59 coefficient in the separated sample: lower limit finite, upper
# limit infinite. Profile: fix b1, maximize over the rest (in the limit the young cells fitted at 0, so
# the profile deviance in b1 is a decreasing function that levels off).


def prof_b1(b1v):
    # maximize over (b0, b2, b3) with b1 fixed: offset b1*a1
    fo = gc.fit(np.c_[one, a2, ob], EXS / EXM, 'binomial', w=EXM, offset=b1v * a1, maxit=400, tol=1e-14)
    return fo['deviance']


pl_vals = [(t, prof_b1(t)) for t in [0.0, 1.0, 2.0, 4.0, 8.0]]
for t, dv in pl_vals:
    print(f'  profile deviance at b1={t}: {dv:.4f} (excess {dv - dev_limit:.4f})')
lo_b1 = optimize.brentq(lambda t: prof_b1(t) - dev_limit - CHI1, -2.0, 6.0)
show('profile lower b1', lo_b1, 2, near='profile')
show('profile lower OR', math.exp(lo_b1), 2, near='profile')
assert prof_b1(12.0) - dev_limit < CHI1

print('\n6. Sizes of the three tests of obesity when it has no effect')
P_AGE = np.array([34 / 1680, 209 / 1557, 534 / 1870])
assert [int((AG == g).sum()) for g in range(3)] == [1680, 1557, 1870]
sizes = {}
for n in [200, 500]:
    res = {'LR': [], 'Wald': [], 'score': [], 'dropped': []}
    for seed in range(1, 31):
        rng = np.random.default_rng(20261119 + seed)
        rej = {'LR': 0, 'Wald': 0, 'score': 0}
        used = dropped = 0
        while used < 1000:
            idx = rng.choice(N, n, replace=False)
            yv = (rng.random(n) < P_AGE[AG[idx]]).astype(float)
            s, m = grouped(CELL[idx], yv)
            sep = cell_separated(s, m)
            sa = np.array([s[0] + s[1], s[2] + s[3], s[4] + s[5]])
            ma = np.array([m[0] + m[1], m[2] + m[3], m[4] + m[5]])
            if sep is None or sep or (sa == 0).any() or (sa == ma).any():
                dropped += 1
                continue
            f1 = gfit(DESIGNS['age + obese'], s, m)
            f0 = gfit(DESIGNS['age'], s, m)
            lr = f0['deviance'] - f1['deviance']
            wd = (f1['beta'][3] / f1['se'][3]) ** 2
            sc = gc.score_stat(DESIGNS['age'], DESIGNS['age + obese'], s / m, 'binomial', w=m)
            rej['LR'] += lr > CHI1
            rej['Wald'] += wd > CHI1
            rej['score'] += sc > CHI1
            used += 1
        for k in rej:
            res[k].append(rej[k] / used)
        res['dropped'].append(dropped / (dropped + used))
    sizes[n] = res
    for k in ['LR', 'Wald', 'score', 'dropped']:
        md, q1, q3 = gc.median_iqr(res[k])
        print(f'  n={n} {k}: median {md:.4f} IQR ({q1:.4f}, {q3:.4f})')
        show(f'size {n} {k}', md, 3, near='|')
        if k != 'dropped':
            show(f'size {n} {k} q1', q1, 3, near='|')
            show(f'size {n} {k} q3', q3, 3, near='|')

print('\n7. Worked problems')
# Problem 1: Poisson deviance of a single count against its fitted mean, and the normal deviance = RSS.
# The unit deviances on the page are derived in the text; here the numbers of the problems.
# Problem 1: two Poisson counts 30 and 50 with equal exposure; deviance of the common-rate model.
y1, y2 = 30.0, 50.0
mu_ = (y1 + y2) / 2
dev_p = 2 * (y1 * math.log(y1 / mu_) + y2 * math.log(y2 / mu_))
x2_p = (y1 - mu_) ** 2 / mu_ + (y2 - mu_) ** 2 / mu_
show('P1 deviance', dev_p, 3, section='Worked problems')
show('P1 X2', x2_p, 3, section='Worked problems')
show('P1 term below', 2 * (y1 * math.log(y1 / mu_) + (mu_ - y1)), 3, section='Worked problems')
show('P1 term above', 2 * (y2 * math.log(y2 / mu_) - (y2 - mu_)), 3, section='Worked problems')
show('P1 p dev', gc.chi2_sf(dev_p, 1), 4, section='Worked problems')
show('P1 p X2', gc.chi2_sf(x2_p, 1), 4, section='Worked problems')
# Problem 2: complete separation with four points x = -2, -1 | 1, 2: no MLE; and with one overlap.
xs = np.array([-2.0, -1.0, 1.0, 2.0])
ysp = np.array([0.0, 0.0, 1.0, 1.0])
assert gc.separated(np.c_[np.ones(4), xs], ysp)[0]
ys2 = np.array([0.0, 1.0, 0.0, 1.0])     # overlap: x = -1 has y = 1 and x = 1 has y = 0
assert not gc.separated(np.c_[np.ones(4), xs], ys2)[0]
fp = gc.fit(np.c_[np.ones(4), xs], ys2, 'binomial')
print('  P2 overlap fit', fp['beta'], fp['loglik'])
show('P2 slope', fp['beta'][1], 4, section='Worked problems')
show('P2 loglik', fp['loglik'], 4, section='Worked problems')
# closed form check: the score equations with intercept 0 by symmetry: sum x_i (y_i - expit(b x_i)) = 0
g = lambda bb: (-2) * (0 - special.expit(-2 * bb)) + (-1) * (1 - special.expit(-bb)) + 1 * (0 - special.expit(bb)) + 2 * (1 - special.expit(2 * bb))
assert abs(g(fp['beta'][1])) < 1e-9 and abs(fp['beta'][0]) < 1e-9
assert abs(special.expit(2 * fp['beta'][1]) + 0.5 * special.expit(fp['beta'][1]) - 1) < 1e-9
# Problem 3: score test for obesity from the three age-group tables by hand (the num and v_sc above)
show('P3 sum a', S[1] + S[3] + S[5], 0, section='Worked problems')
Es = [M[2 * g_ + 1] * (S[2 * g_] + S[2 * g_ + 1]) / (M[2 * g_] + M[2 * g_ + 1]) for g_ in range(3)]
for g_ in range(3):
    show(f'P3 E{g_}', Es[g_], 2, section='Worked problems')
Vs = []
for g_ in range(3):
    n1, n0 = M[2 * g_ + 1], M[2 * g_]
    m1 = S[2 * g_] + S[2 * g_ + 1]
    nk = n1 + n0
    Vs.append(n1 * n0 * m1 * (nk - m1) / nk ** 3)
    show(f'P3 V{g_}', Vs[-1], 2, section='Worked problems')
show('P3 sum E', math.fsum(Es), 2, section='Worked problems')
show('P3 sum V', math.fsum(Vs), 2, section='Worked problems')
show('P3 score', sc_stat, 2, section='Worked problems')
page.done()
