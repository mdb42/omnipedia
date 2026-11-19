"""Numbers for the library article multivariate-normal-distribution (The Multivariate Normal Distribution).

Needs the system Python (pandas through mvdata.py and ../applied-statistics/descdata.py; NumPy, SciPy).
No new downloads: the NHANES 2017-2018 files are pinned by hash in applied-statistics/statdata.py and
descdata.py.

1. The 5,232 adults with systolic and diastolic pressure (mvdata.bp_pairs): population mean vector and
   covariance matrix (divisor N), correlation; moments of two linear combinations; the skewness of the
   projections on twelve directions; shares inside the 50%, 90% and 99% normal ellipses.
2. The conditional distribution of diastolic given systolic under the fitted normal: the line, the
   conditional standard deviation, the prediction at 150 mm Hg against the adults from 145 to 155; the
   ten-mm Hg bands; the same summaries for 30 samples of 5,232 from the fitted normal (seeds 1 to 30),
   median and interquartile range. Writes data/multivariate-normal-distribution.json for the figure.
3. Partial correlation of the two pressures given age from the precision matrix, and the correlation
   within three age groups.
4. The degenerate triple (systolic, diastolic, pulse pressure).
5. The uncorrelated-but-dependent pairs: P(|X| <= 1), and the cut point c with Phi(c) - c phi(c) = 3/4.
Worked problems 1 to 4. Every shown number is asserted against the page (pagecheck.Page).

Run: python tools/experiments/statistics/multivariate-normal-distribution.py   (about 10 s)
     add --draft to print the values before the article exists.
"""
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mvdata as mv  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('multivariate-normal-distribution', allow_missing='--draft' in sys.argv)
show, text = page.show, page.text
SEEDS = range(1, 31)
COND = 'Conditional distributions'


def mqi(values):
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    return med, q1, q3


def pskew(v):
    v = np.asarray(v, dtype=float)
    d = v - v.mean()
    return np.mean(d ** 3) / np.mean(d ** 2) ** 1.5


def direction(deg):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


# ---- 1. the pairs ---------------------------------------------------------------------------------
print('== 1. systolic and diastolic')
bp = mv.bp_pairs()
X = bp[['sbp', 'dbp']].to_numpy(dtype=float)
N = len(X)
mu, Sig = mv.pop_moments(X)
s1, s2 = math.sqrt(Sig[0, 0]), math.sqrt(Sig[1, 1])
rho = Sig[0, 1] / (s1 * s2)
text('N', f'{N:,}')
show('mean sbp', mu[0], 2, near='mean vector of (systolic, diastolic)')
show('mean dbp', mu[1], 2, near='mean vector of (systolic, diastolic)')
show('var sbp', Sig[0, 0], 2)
show('var dbp', Sig[1, 1], 2)
show('cov', Sig[0, 1], 2)
show('sd sbp', s1, 2)
show('sd dbp', s2, 2)
show('rho', rho, 3, near='correlation is')

# linear combinations: pulse pressure sbp - dbp and the average (sbp + dbp)/2
a_pp, a_av = np.array([1.0, -1.0]), np.array([0.5, 0.5])
show('mean pp', a_pp @ mu, 2, near='Their means are')
show('mean average', a_av @ mu, 2, near='Their means are')
show('var pp', a_pp @ Sig @ a_pp, 2)
show('var average', a_av @ Sig @ a_av, 2)

# skewness of projections on directions at 0, 15, ..., 165 degrees in standardized coordinates
Zs = (X - mu) / np.array([s1, s2])
angles = list(range(0, 180, 15))
sk = np.array([pskew(Zs @ direction(t)) for t in angles])
print('  skewness by angle:', dict(zip(angles, np.round(sk, 3))))
show('skew sbp alone', sk[0], 2, near='systolic pressure alone has skewness')
show('skew dbp alone', sk[6], 2, near='systolic pressure alone has skewness')
imax = int(np.argmax(np.abs(sk)))
assert angles[imax] == 150 and sk[imax] < 0
show('most skewed projection', sk[imax], 2, near='the most skewed projection has skewness')
show('its angle', angles[imax], 0, near='degrees; reversed in sign')
pp = X @ a_pp
show('skew of pulse pressure', pskew(pp), 2, near='whose own skewness is')

# ellipses
d2 = mv.mahalanobis_sq(X, mu, Sig)
inside = {}
for q, lab in ((F(1, 2), '50'), (F(9, 10), '90'), (F(99, 100), '99')):
    c = -2 * math.log(1 - float(q))
    inside[lab] = F(int((d2 <= c).sum()), N) * 100
    show(f'chi2_2 quantile {lab}', c, 3, near='So the ellipse holding probability')
    show(f'share inside {lab}', inside[lab], 1, near='The adults fill these ellipses unevenly')

# ---- 2. conditional distribution ------------------------------------------------------------------
print('== 2. diastolic given systolic')
b = Sig[0, 1] / Sig[0, 0]
a0 = mu[1] - b * mu[0]
csd = math.sqrt(Sig[1, 1] - Sig[0, 1] ** 2 / Sig[0, 0])
show('slope', b, 4, near='the slope is')
show('intercept', a0, 2, near='and the intercept')
show('conditional var', csd ** 2, 2, near='The conditional variance is')
show('conditional sd', csd, 2, near='a conditional standard deviation of')
show('rho^2 as percent', rho ** 2 * 100, 1, near='accounts for')
m150 = a0 + b * 150
p90 = 1 - stats.norm.cdf((90 - m150) / csd)
show('mean at 150', m150, 2, near='predicts a diastolic pressure normal with mean')
show('P(dbp >= 90 | 150)', p90 * 100, 1, near='so a probability of')
sel = (X[:, 0] >= 145) & (X[:, 0] < 155)
n150 = int(sel.sum())
show('adults 145-155', n150, 0, near='The NHANES data contain')
show('their mean sbp', X[sel, 0].mean(), 2, near='Their mean systolic is')
show('line at their mean sbp', a0 + b * X[sel, 0].mean(), 2, near='the line there gives')
show('their mean dbp', X[sel, 1].mean(), 2, near='Their mean diastolic is')
show('their sd dbp', X[sel, 1].std(ddof=1), 2, near='Their standard deviation is')
show('their share >= 90', F(int((X[sel, 1] >= 90).sum()), n150) * 100, 1, near='of them have a diastolic pressure of 90')

BINS = list(range(90, 180, 10))


def bin_summary(x, y):
    rows = []
    for lo in BINS:
        s = (x >= lo) & (x < lo + 10)
        rows.append((int(s.sum()), x[s].mean(), y[s].mean(), y[s].std(ddof=1)))
    return rows


def spread_ratio(x, y):
    r = y - (a0 + b * x)
    return r[x >= 150].std(ddof=1) / r[x < 110].std(ddof=1)


data_rows = bin_summary(X[:, 0], X[:, 1])
L = np.linalg.cholesky(Sig)
sim_sd = {lo: [] for lo in BINS}
sim_gap = {lo: [] for lo in BINS}
sim_ratio, sim_maxskew, sim_inside99 = [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    W = mu + rng.standard_normal((N, 2)) @ L.T
    for lo, row in zip(BINS, bin_summary(W[:, 0], W[:, 1])):
        sim_sd[lo].append(row[3])
        sim_gap[lo].append(row[2] - (a0 + b * row[1]))
    sim_ratio.append(spread_ratio(W[:, 0], W[:, 1]))
    ws = (W - mu) / np.array([s1, s2])
    sim_maxskew.append(max(abs(pskew(ws @ direction(t))) for t in angles))
    sim_inside99.append(float(np.mean(mv.mahalanobis_sq(W, mu, Sig) <= -2 * math.log(0.01))) * 100)

table = []
gaps = {}
print('  band  n  meanSBP  meanDBP  line  sdDBP  sim-sd median [IQR]')
for lo, (n_, xm, ym, ys) in zip(BINS, data_rows):
    med, q1, q3 = mqi(sim_sd[lo])
    line = a0 + b * xm
    print(f'  {lo}-{lo + 9}  {n_:5d}  {xm:7.2f}  {ym:6.2f}  {line:6.2f}  {ys:6.2f}  {med:6.2f} [{q1:.2f}, {q3:.2f}]')
    row = f'| {lo} to {lo + 9} | {n_:,} | {ym:.1f} | {line:.1f} | {ys:.1f} | {med:.1f} ({q1:.1f} to {q3:.1f}) |'
    text(f'table row {lo}', row)
    gap = ym - line
    g = np.array(sim_gap[lo])
    outside = gap < g.min() or gap > g.max()
    print(f'     gap {gap:+.2f}; normal samples min {g.min():+.2f} max {g.max():+.2f} -> outside {outside}')
    gaps[lo] = (gap, g.min(), g.max(), outside)
    table.append(dict(lo=lo, n=n_, mean_sbp=xm, mean_dbp=ym, line=line, sd=ys, sim_med=med, sim_q1=q1, sim_q3=q3))
    assert abs(ym - line) < 4
outside_bands = [lo for lo in BINS if gaps[lo][3]]
print('  bands with the data mean outside all 30 normal samples:', outside_bands)
assert outside_bands == [90, 100, 120, 130, 150, 160]
show('lowest band gap', abs(gaps[90][0]), 1, near='below the line, while')
show('lowest band normal max |gap|', max(abs(gaps[90][1]), abs(gaps[90][2])), 1, near='within')
show('first band sd', data_rows[0][3], 1, near='from 7.3 to about 15', section=COND)
med, q1, q3 = mqi(sim_ratio)
for lab, v in (('data', spread_ratio(X[:, 0], X[:, 1])), ('median', med), ('q1', q1), ('q3', q3)):
    show(f'spread ratio {lab}', v, 2, near='adults below 110')
    if lab in ('q1', 'q3'):
        show(f'spread ratio {lab} (experiment section)', v, 2, near='spread ratio between')
med, q1, q3 = mqi(sim_maxskew)
show('sim max |skew| median', med, 3, near='had a median of')
show('sim max |skew| q1', q1, 3, near='had a median of')
show('sim max |skew| q3', q3, 3, near='had a median of')
show('sim max |skew| q1 (experiment)', q1, 3, near='a largest skewness between')
show('sim max |skew| q3 (experiment)', q3, 3, near='a largest skewness between')
med, q1, q3 = mqi(sim_inside99)
for lab, v in (('median', med), ('q1', q1), ('q3', q3)):
    show(f'sim inside 99 {lab}', v, 1, near='share inside the 99% ellipse had a median')

# ---- 3. partial correlation given age ---------------------------------------------------------------
print('== 3. partial correlation given age')
Y3 = bp[['sbp', 'dbp', 'age']].to_numpy(dtype=float)
m3, S3 = mv.pop_moments(Y3)
K = np.linalg.inv(S3)
pc = -K[0, 1] / math.sqrt(K[0, 0] * K[1, 1])
B3 = S3[:2, 2:] @ np.linalg.inv(S3[2:, 2:])
C3 = S3[:2, :2] - B3 @ S3[2:, :2]
assert abs(pc - C3[0, 1] / math.sqrt(C3[0, 0] * C3[1, 1])) < 1e-12
show('partial corr', pc, 3, near=['partial correlation', 'here 0.498'])
show('slope sbp on age', B3[0, 0], 4, near='mm Hg per year')
show('slope dbp on age', B3[1, 0], 4, near='diastolic barely')
for a_lo, a_hi in ((18, 40), (40, 60), (60, 81)):
    s = (Y3[:, 2] >= a_lo) & (Y3[:, 2] < a_hi)
    text(f'n age {a_lo}', f'{int(s.sum()):,}')
    show(f'corr in age {a_lo}', np.corrcoef(Y3[s, 0], Y3[s, 1])[0, 1], 3, near='Example (a population mixed over age)')
    print(f'  ages {a_lo}-{a_hi - 1}: mean sbp {Y3[s, 0].mean():.2f}, mean dbp {Y3[s, 1].mean():.2f}, '
          f'sd dbp {Y3[s, 1].std(ddof=1):.2f}')
groups = [(Y3[:, 2] >= lo) & (Y3[:, 2] < hi) for lo, hi in ((18, 40), (40, 60), (60, 81))]
msbp = [Y3[s, 0].mean() for s in groups]
sdd = [Y3[s, 1].std(ddof=1) for s in groups]
cor = [np.corrcoef(Y3[s, 0], Y3[s, 1])[0, 1] for s in groups]
assert msbp[2] == max(msbp) and sdd[2] == max(sdd) and cor[2] == min(cor)
show('mean sbp oldest', msbp[2], 2, near='a mean systolic pressure of')
show('sd dbp oldest', sdd[2], 2, near='diastolic standard deviation of')
show('mean sbp youngest', msbp[0], 2, near='among the youngest group')
show('sd dbp youngest', sdd[0], 2, near='among the youngest group')
# fitted normal model of (sbp, dbp, age): within an age band the pair has covariance C3 + beta beta^T Var(age | band),
# with Var(age | band) the variance of the normal age distribution truncated to the band (exact, no simulation)
sa = math.sqrt(S3[2, 2])
fit_cor, fit_sd = [], []
for lo, hi in ((18, 40), (40, 60), (60, 81)):
    va = stats.truncnorm((lo - m3[2]) / sa, (hi - m3[2]) / sa, loc=m3[2], scale=sa).var()
    Cb = C3 + np.outer(B3[:, 0], B3[:, 0]) * va
    fit_cor.append(Cb[0, 1] / math.sqrt(Cb[0, 0] * Cb[1, 1]))
    fit_sd.append(math.sqrt(Cb[1, 1]))
print('  fitted-normal band correlations', np.round(fit_cor, 4), 'dbp sds', np.round(fit_sd, 3))
assert all(f'{c:.3f}' == '0.493' for c in fit_cor) and all(f'{v:.1f}' == '12.0' for v in fit_sd)
show('fitted band corr', fit_cor[0], 3, near='Under the fitted normal model')
show('fitted band dbp sd', fit_sd[0], 1, near='Under the fitted normal model')
print('  K =', K)

# ---- 4. degenerate triple ------------------------------------------------------------------------
print('== 4. degenerate triple')
T = np.column_stack([X[:, 0], X[:, 1], X[:, 0] - X[:, 1]])
_, ST = mv.pop_moments(T)
ev, evec = np.linalg.eigh(ST)
assert abs(ev[0]) < 1e-9 * ev[-1]
null = evec[:, 0] * np.sign(evec[0, 0])
assert np.allclose(null, np.array([1, -1, -1]) / math.sqrt(3), atol=1e-9)
assert abs(ST[2, 2] - a_pp @ Sig @ a_pp) < 1e-9
show('pp variance in corner', ST[2, 2], 2, near='in the corner')
show('eig 1', ev[2], 2, near='its eigenvalues are')
show('eig 2', ev[1], 2, near='its eigenvalues are')

# ---- 5. uncorrelated, normal margins, dependent ----------------------------------------------------
print('== 5. the dependent pairs')
p1 = stats.norm.cdf(1) - stats.norm.cdf(-1)
show('P(|X| <= 1)', p1, 3, near='P(|X| \\le 1)\\,P(|Y| > 1)')
show('P(|Y| > 1)', 1 - p1, 3, near='P(|X| \\le 1)\\,P(|Y| > 1)')
c = optimize.brentq(lambda t: stats.norm.cdf(t) - t * stats.norm.pdf(t) - 0.75, 1.0, 2.0, xtol=1e-14)
inner = integrate.quad(lambda t: t * t * stats.norm.pdf(t), -c, c)[0]
assert abs(2 * inner - 1) < 1e-10
show('c', c, 4, near='exactly one root')
show('E[X^2; |X| <= c]', inner, 4, near='and at it')
show('P(X + Y = 0)', 2 * (1 - stats.norm.cdf(c)), 4, near='P(X + Y = 0) = P(|X| > c)')

# ---- worked problems -------------------------------------------------------------------------------
print('== Worked problems')
WP = 'Worked problems'
# Problem 1: third reading given the first two (population of 4,730, divisor N)
R = mv.three_readings()
mR, SR = mv.pop_moments(R)
text('n three', f'{len(R):,}')
for i in range(3):
    show(f'reading mean {i + 1}', mR[i], 2, section=WP)
for i in range(3):
    for j in range(i, 3):
        show(f'Sigma readings {i + 1}{j + 1}', SR[i, j], 2, section=WP)
x12 = np.array([150.0, 146.0])
S11, s21 = SR[:2, :2], SR[2, :2]
w = np.linalg.solve(S11, s21)
cm = mR[2] + w @ (x12 - mR[:2])
cv = SR[2, 2] - s21 @ w
show('det', np.linalg.det(S11), 1, section=WP)
cR = SR / np.sqrt(np.outer(np.diag(SR), np.diag(SR)))
show('corr r1 r3', cR[0, 2], 3, section=WP)
show('corr r2 r3', cR[1, 2], 3, section=WP)
show('corr r1 r2', cR[0, 1], 3, section=WP)
show('coef r1', w[0], 4, section=WP)
show('coef r2', w[1], 4, section=WP)
show('cond mean r3', cm, 2, section=WP)
show('cond var r3', cv, 2, section=WP)
show('cond sd r3', math.sqrt(cv), 2, section=WP)
show('marginal sd r3', math.sqrt(SR[2, 2]), 2, section=WP)
show('share of variance removed', (1 - cv / SR[2, 2]) * 100, 0, near='removes about')
b2 = SR[2, 1] / SR[1, 1]
cm2 = mR[2] + b2 * (146 - mR[1])
show('coef on r2 alone', b2, 4, section=WP)
show('cond mean r3 | r2', cm2, 2, section=WP)
show('cond sd r3 | r2', math.sqrt(SR[2, 2] - SR[2, 1] ** 2 / SR[1, 1]), 2, section=WP)
show('shift from adding r1', cm - cm2, 1, near='moves the prediction up by')
selr = (np.abs(R[:, 0] - 150) <= 4) & (np.abs(R[:, 1] - 146) <= 4)
show('adults near (150, 146)', int(selr.sum()), 0, near='In the data,')
rm = R[selr].mean(axis=0)
show('their mean r1', rm[0], 2, section=WP)
show('their mean r2', rm[1], 2, section=WP)
plane = mR[2] + w @ (rm[:2] - mR[:2])
show('plane at their means', plane, 2, near='where the plane gives')
show('their mean r3', rm[2], 2, near='Their third readings average')
show('their sd r3', R[selr, 2].std(ddof=1), 2, near='with a standard deviation of')
assert abs(rm[2] - plane) < 0.5

# Problem 2: the two regression lines
g = Sig[0, 1] / Sig[1, 1]
show('slope sbp on dbp', g, 4, section=WP)
show('intercept sbp on dbp', mu[0] - g * mu[1], 2, section=WP)
show('cond sd sbp given dbp', math.sqrt(Sig[0, 0] * (1 - rho ** 2)), 2, section=WP)
show('reciprocal', 1 / g, 2, section=WP)
show('product of slopes', b * g, 4, section=WP)
z150 = (150 - mu[0]) / s1
zpred = (m150 - mu[1]) / s2
assert abs(zpred - rho * z150) < 1e-12
show('z of 150', z150, 3, section=WP)
show('z of predicted dbp', zpred, 3, section=WP)
show('back-prediction', mu[0] + g * (round(m150, 2) - mu[1]), 2, section=WP)

# Problem 3: the quadrant density 2 phi(x) phi(y) on xy > 0
show('2/pi', 2 / math.pi, 4, section=WP)
show('2/pi (two places)', 2 / math.pi, 2, near='an ordinary')

# ---- data for the figure ---------------------------------------------------------------------------
out = dict(mu=mu.tolist(), Sigma=Sig.tolist(), slope=b, intercept=a0, cond_sd=csd, bands=table,
           inside={k: float(v) for k, v in inside.items()})
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'multivariate-normal-distribution.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print('wrote data/multivariate-normal-distribution.json')

page.done()
