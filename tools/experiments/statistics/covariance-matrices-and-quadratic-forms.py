"""Numbers for the library article covariance-matrices-and-quadratic-forms (Covariance Matrices and
Quadratic Forms).

Needs the system Python (pandas through mvdata.py and ../applied-statistics/descdata.py; NumPy, SciPy).
No new downloads.

1. The 5,161 adults with systolic and diastolic pressure, height and weight (mvdata.four_measures),
   treated as a sample: mean vector, sample covariance matrix S (divisor n - 1), correlation matrix,
   eigenvalues and eigenvectors of both, trace and determinant.
2. Mahalanobis distances d_i^2 from the sample mean under S: average (exactly p(n - 1)/n), average of
   d_i^4 against p(p + 2), shares beyond the chi-squared(4) quantiles 0.5, 0.9, 0.975, 0.999; the same
   after taking logarithms of systolic pressure and weight; the same summaries for 30 samples of 5,161
   from the normal distribution with the adults' mean and S (seeds 1 to 30, median and IQR); the adults
   with the largest distances; adults within 2 SD on every measure but beyond the 0.975 contour; the
   invariance of d^2 to a change of units.
3. Sampling experiment: samples of n = 10 drawn with replacement from the 5,161 adults, and from the
   normal distribution with the same mean and covariance (divisor N), 10,000 samples per seed, seeds
   1 to 30: mean of S, variance of S_jj and S_jk against the normal-theory formulas and the exact
   formula for any population, correlation of the sample mean of weight with its sample variance.
4. The two correlated readings: X^T X for two standardized readings (4,730 adults), its mean,
   variance and tail at the chi-squared(2) 0.95 quantile.
Worked problems 1 to 4 (equicorrelation; a Mahalanobis distance by hand; the sum of squares of two
correlated readings, section 4 above; an interval for the variance of pulse pressure with its coverage,
seeds 1 to 30 x 10,000). Every shown number is asserted against the page (pagecheck.Page).
Writes data/covariance-matrices-and-quadratic-forms.json for the figure.

Run: python tools/experiments/statistics/covariance-matrices-and-quadratic-forms.py   (about 1 min)
     add --draft to print the values before the article exists.
"""
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import integrate, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mvdata as mv  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('covariance-matrices-and-quadratic-forms', allow_missing='--draft' in sys.argv)
show, text = page.show, page.text
SEEDS = range(1, 31)
WP = 'Worked problems'
NAMES = ['systolic', 'diastolic', 'height', 'weight']


def mqi(values):
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    return med, q1, q3


def pskew(v):
    d = np.asarray(v, dtype=float) - np.mean(v)
    return np.mean(d ** 3) / np.mean(d ** 2) ** 1.5


QS = (F(1, 2), F(9, 10), F(39, 40), F(999, 1000))
QLAB = ('50', '90', '975', '999')

# ---- 1. the four measures --------------------------------------------------------------------------
print('== 1. four measures')
df = mv.four_measures()
X = df[['sbp', 'dbp', 'height', 'weight']].to_numpy(dtype=float)
n, p = X.shape
xbar = X.mean(axis=0)
S = np.cov(X.T)
sd = np.sqrt(np.diag(S))
Rm = S / np.outer(sd, sd)
text('n', f'{n:,}')
for j in range(p):
    show(f'mean {NAMES[j]}', xbar[j], 2, section='Which matrices are covariance matrices')
for j in range(p):
    for k in range(j, p):
        show(f'S {j}{k}', S[j, k], 2, section='Which matrices are covariance matrices')
for j in range(p):
    for k in range(j + 1, p):
        show(f'R {j}{k}', Rm[j, k], 3, section='Which matrices are covariance matrices')

ev, Q = np.linalg.eigh(S)
ev, Q = ev[::-1], Q[:, ::-1] * np.sign(Q[:, ::-1].sum(axis=0))
SPEC = 'The spectral decomposition'
for j in range(p):
    show(f'eig S {j + 1}', ev[j], 2, section=SPEC)
for j in range(2):
    for k in range(p):
        show(f'q{j + 1} entry {k}', Q[k, j], 3, section=SPEC)
show('trace S', np.trace(S), 2, section=SPEC)
show('share of first eigenvalue', ev[0] / np.trace(S) * 100, 1, section=SPEC)
assert abs(np.trace(S) - ev.sum()) < 1e-9 and abs(np.linalg.det(S) - np.prod(ev)) < 1e-3 * np.prod(ev)
evR, QR = np.linalg.eigh(Rm)
evR, QR = evR[::-1], QR[:, ::-1] * np.sign(QR[:, ::-1].sum(axis=0))
for j in range(p):
    show(f'eig R {j + 1}', evR[j], 3, section=SPEC)
print('  eigenvectors of R:\n', np.round(QR, 3))
print('  eigenvectors of S:\n', np.round(Q, 3))
sqrtS = Q @ np.diag(np.sqrt(ev)) @ Q.T
assert np.allclose(sqrtS @ sqrtS, S) and np.allclose(sqrtS, sqrtS.T)

# ---- 2. Mahalanobis distances ----------------------------------------------------------------------
print('== 2. Mahalanobis distances')
MAH = 'Back to the adults'
d2 = mv.mahalanobis_sq(X, xbar, S)
avg = math.fsum(d2) / n
assert abs(avg - p * (n - 1) / n) < 1e-9
show('average d2', F(p * (n - 1), n), 4, section=MAH)
show('average d4', math.fsum(d2 ** 2) / n, 2, section=MAH)
cuts = {lab: stats.chi2.ppf(float(q), p) for q, lab in zip(QS, QLAB)}
for lab in QLAB:
    show(f'chi2_4 quantile {lab}', cuts[lab], 3, section=MAH)
    show(f'share beyond {lab}', F(int((d2 > cuts[lab]).sum()), n) * 100, 2 if lab == '999' else 1, section=MAH)
show('count beyond 999', int((d2 > cuts['999']).sum()), 0, section=MAH)

L = X.copy()
L[:, 0], L[:, 3] = np.log(L[:, 0]), np.log(L[:, 3])
ld2 = mv.mahalanobis_sq(L, L.mean(axis=0), np.cov(L.T))
for lab in QLAB:
    show(f'log share beyond {lab}', F(int((ld2 > cuts[lab]).sum()), n) * 100, 2 if lab == '999' else 1, section=MAH)
show('log average d4', math.fsum(ld2 ** 2) / n, 2, section=MAH)
ex_raw = float(F(int((d2 > cuts['999']).sum()), n)) - 0.001
ex_log = float(F(int((ld2 > cuts['999']).sum()), n)) - 0.001
assert ex_log < ex_raw / 2
assert 10.5 < float(F(int((d2 > cuts['999']).sum()), n)) / 0.001 < 11   # 'nearly eleven times the normal share'
show('skew log sbp', pskew(L[:, 0]), 2, section=MAH)
show('skew log weight', pskew(L[:, 3]), 2, section=MAH)
show('skew sbp', pskew(X[:, 0]), 2, section=MAH)
show('skew weight', pskew(X[:, 3]), 2, section=MAH)

sim = {lab: [] for lab in QLAB}
sim_d4 = []
Lc = np.linalg.cholesky(S)
sim_sorted = []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    W = xbar + rng.standard_normal((n, p)) @ Lc.T
    wd2 = mv.mahalanobis_sq(W, W.mean(axis=0), np.cov(W.T))
    for lab in QLAB:
        sim[lab].append(float(np.mean(wd2 > cuts[lab])) * 100)
    sim_d4.append(math.fsum(wd2 ** 2) / n)
    sim_sorted.append(np.sort(wd2))
for lab in QLAB:
    med, q1, q3 = mqi(sim[lab])
    places = 2 if lab == '999' else 1
    text(f'sim share {lab}', f'{med:.{places}f} ({q1:.{places}f} to {q3:.{places}f})')
med, q1, q3 = mqi(sim_d4)
text('sim d4', f'{med:.2f} ({q1:.2f} to {q3:.2f})')

order = np.argsort(-d2)
Z = (X - xbar) / sd
top = []
for i in order[:4]:
    top.append(dict(d2=float(d2[i]), x=X[i].tolist(), z=Z[i].tolist(), age=int(df.age[i]), sex=int(df.sex[i])))
    print('  top', round(d2[i], 1), np.round(X[i], 1), np.round(Z[i], 2), int(df.age[i]))
show('top d2', d2[order[0]], 1, section=MAH)
show('top weight', X[order[0], 3], 1, section=MAH)
show('top weight z', Z[order[0], 3], 2, section=MAH)
for k in (2, 3):
    show(f'rank {k + 1} dbp', X[order[k], 1], 0, section=MAH)
ordinary = np.all(np.abs(Z) < 2, axis=1)
show('ordinary and beyond 999', int((ordinary & (d2 > cuts['999'])).sum()), 0, near='within 2 standard deviations')
show('ordinary and beyond 975', int((ordinary & (d2 > cuts['975'])).sum()), 0, near='within 2 standard deviations')
cand = np.where(ordinary & (d2 > cuts['975']))[0]
ex = cand[np.argmax(d2[cand])]
print('  example', d2[ex], X[ex], Z[ex])
show('example d2', d2[ex], 2, section=MAH)
for j in range(p):
    show(f'example value {j}', X[ex, j], 1, section=MAH)
    show(f'example z {j}', Z[ex, j], 2, section=MAH)

# units: height in metres instead of cm changes Euclidean distances but not d^2
Cm = np.diag([1, 1, 0.01, 1])
Xm = X @ Cm.T
d2m = mv.mahalanobis_sq(Xm, Xm.mean(axis=0), np.cov(Xm.T))
assert np.allclose(d2, d2m)

# ---- 3. sampling experiment ------------------------------------------------------------------------
print('== 3. samples of ten')
SAMP = 'What normality adds'
m_pop, S_pop = mv.pop_moments(X)
nn, REPS = 10, 10000
w = 3                                               # weight
Dw = X[:, w] - m_pop[w]
mu3 = np.mean(Dw ** 3)
mu4 = np.mean(Dw ** 4)
s2w = S_pop[w, w]
var_exact = (mu4 - (nn - 3) / (nn - 1) * s2w ** 2) / nn
var_normal = 2 * s2w ** 2 / (nn - 1)
corr_exact = (mu3 / nn) / math.sqrt(s2w / nn * var_exact)
cov_sd = S_pop[0, 1]
var12_normal = (S_pop[0, 1] ** 2 + S_pop[0, 0] * S_pop[1, 1]) / (nn - 1)
show('pop var weight', s2w, 2, section=SAMP)
show('pop cov sbp dbp', cov_sd, 2, section=SAMP)
show('kurtosis weight', mu4 / s2w ** 2, 2, section=SAMP)
show('skewness weight', mu3 / s2w ** 1.5, 2, section=SAMP)
show('var S_ww exact', var_exact, 0, section=SAMP)
show('var S_ww normal', var_normal, 0, section=SAMP)
show('corr exact', corr_exact, 3, section=SAMP)
show('var S_12 normal', var12_normal, 0, section=SAMP)
Lp = np.linalg.cholesky(S_pop)
res = {k: [] for k in ('meanSww', 'meanS12', 'varSww', 'varS12', 'corr',
                       'n_meanSww', 'n_meanS12', 'n_varSww', 'n_varS12', 'n_corr')}


def sample_stats(samples):
    xb = samples.mean(axis=1)
    dev = samples - xb[:, None, :]
    Ss = np.einsum('rij,rik->rjk', dev, dev) / (nn - 1)
    sww, s12 = Ss[:, w, w], Ss[:, 0, 1]
    return sww.mean(), s12.mean(), sww.var(ddof=1), s12.var(ddof=1), np.corrcoef(xb[:, w], sww)[0, 1]


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(REPS, nn))
    for k, v in zip(('meanSww', 'meanS12', 'varSww', 'varS12', 'corr'), sample_stats(X[idx])):
        res[k].append(v)
    G = m_pop + rng.standard_normal((REPS, nn, p)) @ Lp.T
    for k, v in zip(('n_meanSww', 'n_meanS12', 'n_varSww', 'n_varS12', 'n_corr'), sample_stats(G)):
        res[k].append(v)
med_ratio = np.median(res['varSww']) / var_normal
show('ratio var Sww to normal', var_exact / var_normal, 1, near='times the normal-theory value')
assert abs(med_ratio - var_exact / var_normal) < 0.1
show('excess var S12 percent', (np.median(res['varS12']) / var12_normal - 1) * 100, 0, near='larger by about')
show('corr rounded', np.median(res['corr']), 2, near='have correlation')
fmt = dict(meanSww=1, meanS12=1, varSww=0, varS12=0, corr=3)
for k in list(res):
    med, q1, q3 = mqi(res[k])
    places = fmt[k.replace('n_', '')]
    text(f'sampling {k}', f'{med:,.{places}f} ({q1:,.{places}f} to {q3:,.{places}f})')

# ---- 4. two correlated readings ---------------------------------------------------------------------
print('== 4. two readings')
Rd = mv.three_readings()
mR, SR = mv.pop_moments(Rd)
r12 = SR[0, 1] / math.sqrt(SR[0, 0] * SR[1, 1])
show('corr r1 r2', r12, 3, section=WP)
c95 = stats.chi2.ppf(0.95, 2)
show('chi2_2 0.95', c95, 3, section=WP)
lam1, lam2 = 1 + r12, 1 - r12
show('lambda1', lam1, 3, section=WP)
show('lambda2', lam2, 3, section=WP)
show('variance of the wrong form', 4 * (1 + r12 ** 2), 3, section=WP)


def tail(c):
    # P(lam1 U1^2 + lam2 U2^2 > c): condition on U2^2 = v
    f = lambda v: stats.chi2.sf((c - lam2 * v) / lam1, 1) * stats.chi2.pdf(v, 1) if lam2 * v < c else stats.chi2.pdf(v, 1)
    a = integrate.quad(f, 0, c / lam2, limit=200, points=[c / lam2 * 0.5])[0]
    return a + stats.chi2.sf(c / lam2, 1)


tl = tail(c95)
rng = np.random.default_rng(12345)
U = rng.standard_normal((2_000_000, 2))
assert abs(tl - np.mean(lam1 * U[:, 0] ** 2 + lam2 * U[:, 1] ** 2 > c95)) < 0.001
show('tail of the wrong form', tl * 100, 1, section=WP)
Zr = (Rd[:, :2] - mR[:2]) / np.sqrt(np.diag(SR)[:2])
wrong = np.sum(Zr ** 2, axis=1)
right = mv.mahalanobis_sq(Rd[:, :2], mR[:2], SR[:2, :2])
show('data share wrong > c', F(int((wrong > c95).sum()), len(Rd)) * 100, 1, section=WP)
show('data share right > c', F(int((right > c95).sum()), len(Rd)) * 100, 1, section=WP)

# ---- worked problems -------------------------------------------------------------------------------
print('== Worked problems')
# Problem 1: equicorrelation; three correlations of -0.6
a = np.ones(3)
Rbad = np.full((3, 3), -0.6) + 1.6 * np.eye(3)
assert abs(a @ Rbad @ a - (-0.6)) < 1e-12
show('min eigen of bad matrix', np.linalg.eigvalsh(Rbad)[0], 1, section=WP)

# Problem 2: a Mahalanobis distance by hand (systolic 150, diastolic 60) with the population moments
bp = mv.bp_pairs()[['sbp', 'dbp']].to_numpy(dtype=float)
mb, Sb = mv.pop_moments(bp)
show('mean sbp 5232', mb[0], 2, section=WP)
show('mean dbp 5232', mb[1], 2, section=WP)
show('s11', Sb[0, 0], 2, section=WP)
show('s12', Sb[0, 1], 2, section=WP)
show('s22', Sb[1, 1], 2, section=WP)
show('pp variance in 5232', Sb[0, 0] + Sb[1, 1] - 2 * Sb[0, 1], 2, section=WP)
xv = np.array([150.0, 60.0])
dlt = xv - mb
detb = np.linalg.det(Sb)
dd2 = dlt @ np.linalg.solve(Sb, dlt)
show('det 2x2', detb, 1, section=WP)
show('dev sbp', dlt[0], 2, section=WP)
show('dev dbp', dlt[1], 2, section=WP)
show('z sbp', dlt[0] / math.sqrt(Sb[0, 0]), 2, section=WP)
show('z dbp', dlt[1] / math.sqrt(Sb[1, 1]), 2, section=WP)
show('sum of squared z', (dlt[0] ** 2 / Sb[0, 0] + dlt[1] ** 2 / Sb[1, 1]), 2, section=WP)
show('d2 by hand', dd2, 2, section=WP)
show('tail exp(-d2/2)', math.exp(-dd2 / 2) * 100, 2, section=WP)
bd2 = mv.mahalanobis_sq(bp, mb, Sb)
show('share of adults at least as far', F(int((bd2 >= dd2).sum()), len(bp)) * 100, 2, section=WP)

# Problem 4: interval for the variance of pulse pressure from 10 adults; coverage
pp_pop = X[:, 0] - X[:, 1]
true_var = float(np.mean((pp_pop - pp_pop.mean()) ** 2))
rng = np.random.default_rng(2026)
pick = rng.choice(n, size=10, replace=False)
spp = X[pick, 0] - X[pick, 1]
v10 = spp.var(ddof=1)
lo_q, hi_q = stats.chi2.ppf([0.025, 0.975], 9)
show('sample var pp', v10, 2, section=WP)
show('chi2_9 0.025', lo_q, 4, section=WP)
show('chi2_9 0.975', hi_q, 4, section=WP)
show('interval lo', 9 * v10 / hi_q, 1, section=WP)
show('interval hi', 9 * v10 / lo_q, 1, section=WP)
show('true var pp', true_var, 2, section=WP)
# the pulse pressures are exact thirds; the page shows them as mixed numbers
assert np.all(np.abs(X[:, :2] * 3 - np.round(X[:, :2] * 3)) < 1e-9)   # every adult's pressures are whole thirds
thirds = [F(round(v * 3), 3) for v in spp]
assert all(abs(float(t) - v) < 1e-9 for t, v in zip(thirds, spp))


def mixed(t):
    w, r = divmod(t.numerator, t.denominator)
    return f'{w}' if r == 0 else f'${w}\\tfrac{r}{t.denominator}$'


text('pp sample', ', '.join(mixed(t) for t in thirds[:-1]) + ' and ' + mixed(thirds[-1]))
tm = sum(thirds) / 10
v_exact = sum((t - tm) ** 2 for t in thirds) / 9
assert abs(float(v_exact) - v10) < 1e-9
# the interval recomputes from the shown values
assert f'{9 * 515.36 / round(hi_q, 4):.1f}' == f'{9 * v10 / hi_q:.1f}'
assert f'{9 * 515.36 / round(lo_q, 4):,.1f}' == f'{9 * v10 / lo_q:,.1f}'
cov_pp, cov_norm = [], []
for seed in SEEDS:
    rg = np.random.default_rng(seed)
    idx = rg.integers(0, n, size=(REPS, 10))
    v = (X[idx, 0] - X[idx, 1]).var(axis=1, ddof=1)
    cov_pp.append(float(np.mean((9 * v / hi_q <= true_var) & (true_var <= 9 * v / lo_q))))
    g = rg.normal(0.0, math.sqrt(true_var), size=(REPS, 10)).var(axis=1, ddof=1)
    cov_norm.append(float(np.mean((9 * g / hi_q <= true_var) & (true_var <= 9 * g / lo_q))))
med, q1, q3 = mqi(cov_pp)
text('coverage pp', f'{med * 100:.1f}% (interquartile range {q1 * 100:.1f}% to {q3 * 100:.1f}%)')
med, q1, q3 = mqi(cov_norm)
text('coverage normal', f'{med * 100:.1f}% ({q1 * 100:.1f}% to {q3 * 100:.1f}%)')
show('skew pp', pskew(pp_pop), 2, section=WP)
show('kurtosis pp', np.mean((pp_pop - pp_pop.mean()) ** 4) / true_var ** 2, 2, section=WP)

# where the sorted distances sit against the band of normal samples (every fifth rank)
qq = stats.chi2.ppf((np.arange(1, n + 1) - 0.5) / n, p)[::5]
band_lo = np.percentile(np.array(sim_sorted), 2.5, axis=0)[::5]
band_hi = np.percentile(np.array(sim_sorted), 97.5, axis=0)[::5]
for name, dd in (('raw', np.sort(d2)[::5]), ('log', np.sort(ld2)[::5])):
    below = float(np.mean(dd < band_lo))
    last_inside = np.where(~(dd > band_hi))[0].max()
    print(f'  {name}: below the band at {below:.1%} of plotted ranks; above it for good from d2 = {dd[last_inside + 1]:.2f}')
    if name == 'raw':
        show('share of ranks below band', below * 100, 0, near='of the plotted ranks')
    assert 7.5 < dd[last_inside + 1] < 9
out = dict(cuts=cuts, d2=np.round(np.sort(d2), 4).tolist(), logd2=np.round(np.sort(ld2), 4).tolist(),
           sim_lo=np.round(np.percentile(np.array(sim_sorted), 2.5, axis=0)[::5], 4).tolist(),
           sim_hi=np.round(np.percentile(np.array(sim_sorted), 97.5, axis=0)[::5], 4).tolist(), p=p, n=n)
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'covariance-matrices-and-quadratic-forms.json').write_text(json.dumps(out), encoding='utf-8')
print('wrote data/covariance-matrices-and-quadratic-forms.json')
page.done()
