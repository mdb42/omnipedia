"""Numbers for the library article monte-carlo-integration-and-importance-sampling
(Statistics / Probability Theory).

The running problem. Draw ten adults independently, with replacement, from the 5,247 adults of NHANES
2017-2018 with a systolic reading (statdata.nhanes_sbp), and let Xbar be their mean systolic pressure.
Targets: theta_140 = P(Xbar >= 140) and theta_160 = P(Xbar >= 160). Every pressure is a multiple of 1/3
mm Hg, so the distribution of the sum of the ten is computed EXACTLY by convolving integer counts
(Python integers; probabilities as Fractions). Every exact variance of the article (plain Monte Carlo,
control variate, stratification, importance sampling under exponential tilting and under a defensive
mixture) is a function of that sum or of the age-group sums and is computed from these exact
distributions (exponentials in floating point, summed with math.fsum).

Seeded experiments (30 seeds s = 0..29; numpy.random.default_rng(BASE + s)), n = 10,000 simulated groups
of ten per seed and method:
  131_000_000 + s  plain Monte Carlo of theta_140 (and its 95% CLT interval)
  131_010_000 + s  antithetic pairs (5,000 pairs) by inversion of the empirical quantile function
  131_020_000 + s  control variate Xbar with estimated coefficient
  131_030_000 + s  stratified by the number of adults aged 60 or over (proportional allocation)
  131_031_000 + s  the same strata, Neyman allocation
  131_040_000 + s  plain Monte Carlo of theta_160
  131_050_000 + s  importance sampling of theta_160, every draw exponentially tilted to mean 160
                   (ordinary and self-normalized estimates, weight diagnostics)
  131_060_000 + s  defensive mixture: each group from the nominal with probability 1/2, else tilted
  131_070_000 + s  30 resampled populations of 5,247 adults (sampling error of theta_140, computed exactly)
  131_090_000      one run of 1,000,000 antithetic pairs for the correlations (monotone and two-sided events)
  131_095_000, 131_096_000  checks of worked problems 1 and 2 (not shown)
  131_097_000      200,000 sets of 30 normal values: the sampling distribution of an interquartile range (problem 4)
Medians and quartiles over seeds are numpy.percentile's linear interpolation; shares of counts are exact
Fractions, rounded half up (pagecheck.fmt).

Exact small cases for the worked problems: the integral of e^x on [0, 1] with antithetics; the normal
tail P(Z > 4) with a shifted normal proposal; self-normalized importance sampling on a two-point
distribution, enumerated in fractions; reading a median and interquartile range of 30 seeds (binomial
order-statistic coverage in fractions).

Writes data/monte-carlo-integration-and-importance-sampling.json for the figure script and checks that
every number shown on the page is there (pagecheck.Page).

Needs the system Python (pandas for the NHANES files through ../applied-statistics/statdata.py; NumPy).
About 2 minutes. Run from the repository root:
    python tools/experiments/statistics/monte-carlo-integration-and-importance-sampling.py
"""
import json
import math
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import statdata as sd  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

SLUG = 'monte-carlo-integration-and-importance-sampling'
DRAFT = '--draft' in sys.argv
page = Page(SLUG, allow_missing=DRAFT)
fs = math.fsum
T0 = time.time()
OUT = {}

G = 10                      # adults per simulated group
NREP = 10_000               # simulated groups per seed and method
SEEDS = range(30)
Z975 = 1.959963984540054    # Phi^{-1}(0.975), checked below
assert abs(sd.z(0.975) - Z975) < 1e-12


def show(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def med_iqr(vals):
    """Median, first and third quartile; exact if all values are Fractions."""
    if all(isinstance(v, Fr) for v in vals):
        c = sorted(vals)

        def q(k):
            pos = (len(c) - 1) * Fr(k, 4)
            lo = math.floor(pos)
            hi = min(lo + 1, len(c) - 1)
            return c[lo] + (pos - lo) * (c[hi] - c[lo])
        return q(2), q(1), q(3)
    q1, m, q3 = np.percentile(np.asarray(vals, dtype=float), [25, 50, 75])
    return m, q1, q3


# ---------------------------------------------------------------------------------------------
# Data and exact distributions
x, age = sd.nhanes_sbp()
N = len(x)
y3 = np.round(3 * x).astype(np.int64)
assert np.allclose(3 * x, y3, atol=1e-9)
x = y3 / 3.0                                  # the exact thirds
MU = Fr(int(y3.sum()), 3 * N)
SIG2 = Fr(int((y3.astype(object) ** 2).sum()), 9 * N) - MU ** 2
C140, C160 = 3 * G * 140, 3 * G * 160         # thresholds on the sum of 3x over ten adults


def conv_power(counts, k):
    d = np.array([1], dtype=object)
    for _ in range(k):
        d = np.convolve(d, counts)
    return d


cnt = np.bincount(y3).astype(object)
D = conv_power(cnt, G)
TOT = N ** G
assert int(D.sum()) == TOT
th140 = Fr(int(D[C140:].sum()), TOT)
th160 = Fr(int(D[C160:].sum()), TOT)
P = np.array([float(Fr(int(c), TOT)) for c in D])
S = np.arange(len(D)) / 3.0                   # sum of the ten pressures, mm Hg
A140 = np.arange(len(D)) >= C140
A160 = np.arange(len(D)) >= C160
print(f'data and convolution: {time.time() - T0:.1f} s')

show('N', N, 0, near='5,247 adults')
show('mu', MU, 2, near='mean')
show('sigma2', SIG2, 2, near='variance')
show('theta140', th140, 4, near='theta_{140}')
show('theta160 x1e6', th160 * 10 ** 6, 2, near='10^{-6}')
OUT['theta140'] = float(th140)
OUT['theta160'] = float(th160)

# ---------------------------------------------------------------------------------------------
# Plain Monte Carlo of theta_140
v140 = th140 * (1 - th140)                    # variance of one indicator
sd_plain = math.sqrt(v140 / NREP)
show('sd plain', sd_plain, 5, near='standard deviation')
est_plain, cover_plain = [], 0
for s in SEEDS:
    rng = np.random.default_rng(131_000_000 + s)
    idx = rng.integers(0, N, size=(NREP, G))
    hit = y3[idx].sum(axis=1) >= C140
    k = int(hit.sum())
    est = Fr(k, NREP)
    est_plain.append(est)
    se = math.sqrt(float(est) * (1 - float(est)) / (NREP - 1))   # s / sqrt(n), s with divisor n - 1
    lo, hi = float(est) - Z975 * se, float(est) + Z975 * se
    cover_plain += lo <= float(th140) <= hi
    if s == 0:
        show('seed0 estimate', est, 4, near='seed 0')
        show('seed0 lo', lo, 4, near='Seed 0')
        show('seed0 hi', hi, 4, near='Seed 0')
    if s == 1:
        show('seed1 estimate', est, 4, near='seed 1')
m, q1, q3 = med_iqr(est_plain)
show('plain med', m, 4, near='plain')
show('plain q1', q1, 4, near='plain')
show('plain q3', q3, 4, near='plain')
show('plain cover', cover_plain, 0, near='intervals covered')
show('plain iqr', q3 - q1, 5, near='interquartile range')
show('1.349 sd', 1.3489795003921634 * sd_plain, 5, near='1.349')
assert abs(2 * sd.z(0.75) - 1.3489795003921634) < 1e-12
show('z75', sd.z(0.75), 3, near='quartiles are')
show('expected covered', 0.95 * 30, 1, near='expected of intervals')
show('rel sd of sd', 1 / math.sqrt(2 * 30), 3, near='relative standard deviation')
OUT['est_plain'] = [float(v) for v in est_plain]

# sample size for 1% relative error (plain) and for 10% relative error
def n_needed(relvar, eps):
    return Z975 ** 2 * relvar / eps ** 2
rv140 = float((1 - th140) / th140)
show('rv140', rv140, 2, near='relative variance')
show('n for 1% (140)', round(n_needed(rv140, 0.01)), 0, near='1%')

# ---------------------------------------------------------------------------------------------
# Antithetic sampling (inversion of the empirical quantile function)
ys = np.sort(y3)


def q_low(u):          # u in [0, 1): Q(u) = ys[floor(u N)]
    return ys[np.minimum((u * N).astype(np.int64), N - 1)]


def q_high(v):         # v in (0, 1]: Q(v) = ys[ceil(v N) - 1]
    return ys[np.maximum(np.ceil(v * N).astype(np.int64) - 1, 0)]


rng = np.random.default_rng(131_090_000)
BIG = 1_000_000
f1, f2, g1, g2 = [], [], [], []
for chunk in range(10):
    U = rng.random((BIG // 10, G))
    s1 = q_low(U).sum(axis=1)
    s2 = q_high(1 - U).sum(axis=1)
    f1.append(s1 >= C140); f2.append(s2 >= C140)
    g1.append(np.abs(s1 - 30 * MU.numerator / MU.denominator) >= 300)
    g2.append(np.abs(s2 - 30 * MU.numerator / MU.denominator) >= 300)
f1, f2, g1, g2 = (np.concatenate(v).astype(float) for v in (f1, f2, g1, g2))
rho_anti = float(np.corrcoef(f1, f2)[0, 1])
rho_two = float(np.corrcoef(g1, g2)[0, 1])
two = Fr(int(sum(D[s] for s in range(len(D)) if abs(Fr(s, 30) - MU) >= 10)), TOT)
show('rho anti', rho_anti, 3, near='correlation')
show('1+rho anti', 1 + rho_anti, 3, near='factor')
show('two-sided theta', two, 4, near='10 mm Hg')
show('rho two', rho_two, 3, near='10 mm Hg')
show('1+rho two', 1 + rho_two, 2, near='multiplies the variance by')
est_anti = []
for s in SEEDS:
    rng = np.random.default_rng(131_010_000 + s)
    U = rng.random((NREP // 2, G))
    k = int((q_low(U).sum(axis=1) >= C140).sum() + (q_high(1 - U).sum(axis=1) >= C140).sum())
    est_anti.append(Fr(k, NREP))
m, q1, q3 = med_iqr(est_anti)
show('anti med', m, 4, near='antithetic')
show('anti q1', q1, 4, near='antithetic')
show('anti q3', q3, 4, near='antithetic')
OUT['est_anti'] = [float(v) for v in est_anti]

# ---------------------------------------------------------------------------------------------
# Control variate: the group mean, E[Xbar] = mu known
EXA = Fr(int(sum(D[s] * s for s in range(C140, len(D)))), TOT * 30)    # E[Xbar 1_A]
cov = EXA - MU * th140
varxb = SIG2 / G
beta = cov / varxb
rho_cv = float(cov) / math.sqrt(float(varxb * v140))
show('cov', cov, 4, near='Cov')
show('var xbar', varxb, 2, near='/10')
show('beta', beta, 5, near='beta')
show('rho cv', rho_cv, 3, near='rho')
show('1-rho2', 1 - rho_cv ** 2, 3, near='1 - \\rho^2')
est_cv = []
for s in SEEDS:
    rng = np.random.default_rng(131_020_000 + s)
    idx = rng.integers(0, N, size=(NREP, G))
    ss = y3[idx].sum(axis=1)
    f = (ss >= C140).astype(float)
    h = ss / 30.0
    hc = h - h.mean()
    b = fs(hc * (f - f.mean())) / fs(hc * hc)
    est_cv.append(f.mean() - b * (h.mean() - float(MU)))
m, q1, q3 = med_iqr(est_cv)
show('cv med', m, 4, near='control variate')
show('cv q1', q1, 4, near='control variate')
show('cv q3', q3, 4, near='control variate')
OUT['est_cv'] = [float(v) for v in est_cv]

# ---------------------------------------------------------------------------------------------
# Stratification by L = number of adults aged 60 or over among the ten
old = age >= 60
No, Ny = int(old.sum()), int((~old).sum())
show('n old', No, 0, near='aged 60')
a = Fr(No, N)
co = np.bincount(y3[old], minlength=int(y3.max()) + 1).astype(object)
cy = np.bincount(y3[~old], minlength=int(y3.max()) + 1).astype(object)
Po, Py = [np.array([1], dtype=object)], [np.array([1], dtype=object)]
for _ in range(G):
    Po.append(np.convolve(Po[-1], co))
    Py.append(np.convolve(Py[-1], cy))
pi = [math.comb(G, j) * a ** j * (1 - a) ** (G - j) for j in range(G + 1)]
thj = []
for j in range(G + 1):
    d = np.convolve(Po[j], Py[G - j])
    thj.append(Fr(int(d[C140:].sum()), No ** j * Ny ** (G - j)))
assert sum(p * t for p, t in zip(pi, thj)) == th140
within = sum(p * t * (1 - t) for p, t in zip(pi, thj))
between = sum(p * (t - th140) ** 2 for p, t in zip(pi, thj))
assert within + between == v140
show('theta_0', thj[0], 4, near='none of the ten')
show('theta_5', thj[5], 4, near='five')
show('theta_10', thj[10], 4, near='all ten')
show('pi_0', pi[0], 4, near='none of the ten')
show('v140', v140, 5, near='variance of one indicator')
show('within', within, 5, near='within')
show('between', between, 5, near='between')
show('within ratio', within / v140, 3, near='within')
sig_j = [math.sqrt(float(t * (1 - t))) for t in thj]


def allocate(weights, total):
    """Integer allocation proportional to weights, by largest remainder, then raised to at least 2."""
    w = [Fr(v) if not isinstance(v, float) else Fr(v) for v in weights]
    tot = sum(w)
    raw = [total * v / tot for v in w]
    base = [math.floor(r) for r in raw]
    rem = total - sum(base)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - base[i], reverse=True)
    for i in order[:rem]:
        base[i] += 1
    return [max(2, b) for b in base]


n_prop = allocate(pi, NREP)
n_ney = allocate([float(p) * s for p, s in zip(pi, sig_j)], NREP)
var_prop = fs(float(p * p * t * (1 - t)) / nj for p, t, nj in zip(pi, thj, n_prop))
var_ney = fs(float(p * p * t * (1 - t)) / nj for p, t, nj in zip(pi, thj, n_ney))
show('n prop total', sum(n_prop), 0, near='Proportional allocation, rounded')
show('n ney total', sum(n_ney), 0, near='Neyman')
show('n ney 10', n_ney[10], 0, near='Neyman')
show('prop var ratio', var_prop / (float(v140) / NREP), 3, near='proportional')
show('ney var ratio', var_ney / (float(v140) / NREP), 3, near='Neyman')
ney_lim = fs(float(p) * s for p, s in zip(pi, sig_j)) ** 2 / float(v140)
show('ney limit ratio', ney_lim, 3, near='Neyman')
old_idx, young_idx = np.flatnonzero(old), np.flatnonzero(~old)


def stratified(rng, alloc):
    est = []
    for j in range(G + 1):
        nj = alloc[j]
        so = y3[old_idx[rng.integers(0, No, size=(nj, j))]].sum(axis=1) if j else np.zeros(nj, np.int64)
        sy = y3[young_idx[rng.integers(0, Ny, size=(nj, G - j))]].sum(axis=1) if j < G else np.zeros(nj, np.int64)
        est.append(pi[j] * Fr(int(((so + sy) >= C140).sum()), nj))
    return sum(est)


est_prop = [stratified(np.random.default_rng(131_030_000 + s), n_prop) for s in SEEDS]
est_ney = [stratified(np.random.default_rng(131_031_000 + s), n_ney) for s in SEEDS]
for lab, vals in (('prop', est_prop), ('neyman', est_ney)):
    m, q1, q3 = med_iqr(vals)
    nm = 'proportional' if lab == 'prop' else 'Neyman'
    show(lab + ' med', m, 4, near=nm)
    show(lab + ' q1', q1, 4, near=nm)
    show(lab + ' q3', q3, 4, near=nm)
OUT['est_prop'] = [float(v) for v in est_prop]
OUT['est_ney'] = [float(v) for v in est_ney]

# sample-SD over seeds, per method (spread check against the exact standard deviations)
for lab, vals, exact_var in (('plain', est_plain, float(v140) / NREP), ('anti', est_anti, None),
                             ('cv', est_cv, None), ('prop', est_prop, var_prop), ('ney', est_ney, var_ney)):
    sdv = float(np.std(np.asarray(vals, dtype=float), ddof=1))
    print(f'  spread over seeds {lab}: sd {sdv:.6f}' + (f' exact {math.sqrt(exact_var):.6f}' if exact_var else ''))
    OUT['sd_' + lab] = sdv

# ---------------------------------------------------------------------------------------------
# Sampling error of theta_140: resampled populations
boot = []
for s in SEEDS:
    rng = np.random.default_rng(131_070_000 + s)
    yb = y3[rng.integers(0, N, size=N)]
    db = conv_power(np.bincount(yb).astype(object), G)
    boot.append(Fr(int(db[C140:].sum()), TOT))
m, q1, q3 = med_iqr(boot)
show('boot med', m, 4, near='resampled')
show('boot q1', q1, 4, near='resampled')
show('boot q3', q3, 4, near='resampled')
sd_boot = float(np.std(np.asarray(boot, dtype=float), ddof=1))
show('boot sd', sd_boot, 4, near='resampled')
OUT['boot'] = [float(v) for v in boot]

# reading 30 seeds: order-statistic coverage for the median of the estimator's distribution
cov_10_21 = Fr(sum(math.comb(30, i) for i in range(10, 21)), 2 ** 30)
lo_iqr = Fr(sum(math.comb(30, i) for i in range(9, 22)), 2 ** 30)
hi_iqr = Fr(sum(math.comb(30, i) for i in range(8, 23)), 2 ** 30)
show('cov 10-21', cov_10_21, 3, near='10th')
show('iqr cover lo', lo_iqr, 3, near='quartiles')
show('iqr cover hi', hi_iqr, 3, near='quartiles')

# ---------------------------------------------------------------------------------------------
# Rare event theta_160: plain Monte Carlo
p_zero = (1 - float(th160)) ** NREP
show('p zero events', p_zero, 3, near='no group')
show('expected count', float(th160) * NREP, 3, near='expects')
zero_seeds = 0
est_rare_plain = []
for s in SEEDS:
    rng = np.random.default_rng(131_040_000 + s)
    idx = rng.integers(0, N, size=(NREP, G))
    k = int((y3[idx].sum(axis=1) >= C160).sum())
    zero_seeds += k == 0
    est_rare_plain.append(Fr(k, NREP))
show('zero seeds', zero_seeds, 0, near='seeds')
rv160 = float((1 - th160) / th160)
show('rv160', rv160, 0, near='relative variance')
show('n for 10% plain', n_needed(rv160, 0.1) / 1e6, 1, near='million')

# ---------------------------------------------------------------------------------------------
# Exponential tilting
xmax = float(x.max())


def logM(t):
    """ln of M(t) = mean of e^{t x} over the 5,247 pressures."""
    return t * xmax + math.log(fs(np.exp(t * (x - xmax))) / N)


def tilt_mean(t):
    e = np.exp(t * (x - xmax))
    return fs(e * x) / fs(e)


def solve_t(target):
    lo, hi = -1.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if tilt_mean(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def is_second(t, mask):
    """E_p[w 1_A] = E_q[(w 1_A)^2] for the tilted proposal, w = M(t)^G e^{-t S}."""
    lw = G * logM(t) - t * S
    return fs(P[mask] * np.exp(lw[mask]))


def is_relvar(t, mask, theta):
    return is_second(t, mask) / theta ** 2 - 1


t160 = solve_t(160.0)
OUT['t160'] = t160
show('t160', t160, 4, near='tilted mean is 160')
rv_is = is_relvar(t160, A160, float(th160))
show('rv IS', rv_is, 2, near='relative variance')
show('gain IS', rv160 / rv_is, 0, near='times')
show('n for 10% IS', n_needed(rv_is, 0.1), 0, near='10%')
show('rel se IS', math.sqrt(rv_is / NREP), 3, near='relative standard error')
chern = math.exp(G * logM(t160) - t160 * 160 * G)
show('chernoff x1e4', chern * 1e4, 2, near='Chernoff')
bound_rv = chern / float(th160) - 1
assert round(chern / float(th160)) == 13       # 'thirteen times the true'
show('bound rv', bound_rv, 1, near='bound')
Ew_p = math.exp(G * (logM(t160) + logM(-t160)))                  # E_q[w^2] = E_p[w]
show('E_q w^2', Ew_p, 0, near='E_q')
show('popESS', NREP / Ew_p, 2, near='effective sample size')
snis_relbias = (float(th160) * Ew_p - is_second(t160, A160)) / (NREP * float(th160))
show('snis approx relbias', snis_relbias, 2, near='expansion')
# curve for the figure: relative variance against the tilted mean
curve = []
for mval in np.arange(126.5, 190.01, 0.5):
    t = solve_t(float(mval))
    curve.append((float(mval), is_relvar(t, A160, float(th160))))
best = min(curve, key=lambda c: c[1])
show('best tilt mean', best[0], 1, near='smallest')
show('best rv', best[1], 2, near='smallest')
OUT['curve'] = curve
# zero-variance check: q* = p( . | A) has w 1_A = theta exactly (reported in text, no number)

# defensive mixture q = (p + q_t)/2 on whole groups
LS = np.exp(t160 * S - G * logM(t160))              # q_t / p as a function of the sum
w_mix = 1 / (0.5 + 0.5 * LS)
rv_mix = fs(P[A160] * w_mix[A160]) / float(th160) ** 2 - 1
Ew_mix = fs(P * w_mix)
show('rv mix', rv_mix, 2, near='mixture')
show('E_q w^2 mix', Ew_mix, 3, near='mixture')
show('popESS mix', NREP / Ew_mix, 0, near='mixture')
OUT['rv_mix'] = rv_mix
OUT['rv_plain160'] = rv160

# seeded importance sampling runs
qprob = np.exp(t160 * (x - xmax))
qprob /= qprob.sum()
cdf = np.cumsum(qprob)
cdf[-1] = 1.0
res_is, res_sn, wbar, kish, cover_is, inA = [], [], [], [], 0, []
for s in SEEDS:
    rng = np.random.default_rng(131_050_000 + s)
    idx = np.searchsorted(cdf, rng.random((NREP, G)), side='right')
    ss = y3[idx].sum(axis=1)
    lw = G * logM(t160) - t160 * ss / 3.0
    w = np.exp(lw)
    f = (ss >= C160).astype(float)
    est = fs(w * f) / NREP
    se = math.sqrt(fs((w * f - est) ** 2) / (NREP - 1) / NREP)
    cover_is += est - Z975 * se <= float(th160) <= est + Z975 * se
    res_is.append(est)
    res_sn.append(fs(w * f) / fs(w))
    wbar.append(fs(w) / NREP)
    kish.append(fs(w) ** 2 / fs(w * w))
    inA.append(f.mean())
for lab, vals, k in (('IS', res_is, 1e6), ('SNIS', res_sn, 1e6)):
    m, q1, q3 = med_iqr(vals)
    anchor = 'importance sampling estimates had median' if lab == 'IS' else 'self-normalized estimates with median'
    show(lab + ' med', m * k, 2, near=anchor)
    show(lab + ' q1', q1 * k, 2, near=anchor)
    show(lab + ' q3', q3 * k, 2, near=anchor)
show('IS cover', cover_is, 0, near='intervals')
m, q1, q3 = med_iqr(wbar)
show('wbar med', m, 3, near='mean weight')
show('wbar q1', q1, 3, near='mean weight')
show('wbar q3', q3, 3, near='mean weight')
m, q1, q3 = med_iqr(kish)
show('kish med', m, 0, near='Kish')
show('share in A med', med_iqr(inA)[0], 3, near='share')
OUT['est_is'] = res_is
OUT['est_snis'] = res_sn

res_mix, res_mixsn, kish_mix = [], [], []
for s in SEEDS:
    rng = np.random.default_rng(131_060_000 + s)
    from_q = rng.random(NREP) < 0.5
    u = rng.random((NREP, G))
    idx = np.where(from_q[:, None], np.searchsorted(cdf, u, side='right'), np.minimum((u * N).astype(np.int64), N - 1))
    ss = y3[idx].sum(axis=1)
    w = 1 / (0.5 + 0.5 * np.exp(t160 * ss / 3.0 - G * logM(t160)))
    f = (ss >= C160).astype(float)
    res_mix.append(fs(w * f) / NREP)
    res_mixsn.append(fs(w * f) / fs(w))
    kish_mix.append(fs(w) ** 2 / fs(w * w))
for lab, vals in (('mix', res_mix), ('mix SN', res_mixsn)):
    m, q1, q3 = med_iqr(vals)
    show(lab + ' med', m * 1e6, 2, near='mixture')
    show(lab + ' q1', q1 * 1e6, 2, near='mixture')
    show(lab + ' q3', q3 * 1e6, 2, near='mixture')
show('kish mix med', med_iqr(kish_mix)[0], 0, near='mixture')
OUT['est_mix'] = res_mix

# elicitation probabilities estimated by K samples per prompt (estimating-rare-event-rates; Jones et al. K = 100)
pz = 0.999 ** 100
show('K100 p=0.001 zero', pz, 3, near='0.001')
show('K100 relse', math.sqrt((1 - 0.001) / (100 * 0.001)), 2, near='0.001')
pE = 0.0002037
show('K for letter E', n_needed((1 - pE) / pE, 0.1) / 1e6, 2, near='letter E')

# ---------------------------------------------------------------------------------------------
# Worked problems
# (1) integral of e^x on [0, 1]: plain and antithetic variances (closed forms)
e = math.e
var_plain_e = (e * e - 1) / 2 - (e - 1) ** 2
var_anti_e = ((e * e - 1) / 2 + e) / 2 - (e - 1) ** 2          # Var((e^U + e^{1-U})/2)
cov_e = e - (e - 1) ** 2
show('wp1 var plain', var_plain_e, 4, section='Worked problems')
show('wp1 cov', cov_e, 4, section='Worked problems')
show('wp1 rho', cov_e / var_plain_e, 4, section='Worked problems')
show('wp1 var pair', var_anti_e, 5, section='Worked problems')
show('wp1 two plain', var_plain_e / 2, 4, section='Worked problems')
show('wp1 ratio', var_plain_e / (2 * var_anti_e), 1, section='Worked problems')
show('wp1 e-1', e - 1, 4, section='Worked problems')
# check by a seeded simulation (not shown): 30 seeds would agree; assert the algebra numerically
rng = np.random.default_rng(131_095_000)
U = rng.random(2_000_000)
assert abs(np.var((np.exp(U) + np.exp(1 - U)) / 2) - var_anti_e) < 2e-5
assert abs(np.var(np.exp(U)) - var_plain_e) < 2e-3

# (2) normal tail P(Z > 4), proposal N(mu, 1): relative variance e^{mu^2} Phi(-(4+mu)) / Phi(-4)^2 - 1
def Phi(z):
    """Standard normal distribution function by erfc, accurate far into the lower tail."""
    return math.erfc(-z / math.sqrt(2)) / 2


tail4 = Phi(-4.0)
show('wp2 tail x1e5', tail4 * 1e5, 3, section='Worked problems')
rv_plain_z = (1 - tail4) / tail4
show('wp2 plain rv', rv_plain_z, 0, section='Worked problems')


def rv_shift(mu_):
    return math.exp(mu_ ** 2) * Phi(-(4 + mu_)) / tail4 ** 2 - 1


show('wp2 rv mu=4', rv_shift(4.0), 2, section='Worked problems')
grid = np.arange(3.5, 5.0001, 0.0001)
mbest = float(grid[np.argmin([rv_shift(float(g)) for g in grid])])
show('wp2 best mu', mbest, 2, section='Worked problems')
show('wp2 rv best', rv_shift(mbest), 2, section='Worked problems')
show('wp2 rv mu=6', rv_shift(6.0), 1, section='Worked problems')
show('wp2 n plain', n_needed(rv_plain_z, 0.01) / 1e9, 1, section='Worked problems')
show('wp2 n IS', n_needed(rv_shift(4.0), 0.01), 0, section='Worked problems')
rng = np.random.default_rng(131_096_000)
Zs = rng.normal(4.0, 1.0, 1_000_000)
wz = np.exp(-4.0 * Zs + 8.0) * (Zs > 4)
assert abs(wz.mean() / tail4 - 1) < 0.01

# (3) self-normalized importance sampling on a two-point distribution, n = 2, exact
p_ = {0: Fr(1, 2), 1: Fr(1, 2)}
q_ = {0: Fr(1, 4), 1: Fr(3, 4)}
w_ = {k: p_[k] / q_[k] for k in p_}
E_sn = Fr(0)
E_is = Fr(0)
for a1 in (0, 1):
    for a2 in (0, 1):
        pr = q_[a1] * q_[a2]
        E_sn += pr * (w_[a1] * a1 + w_[a2] * a2) / (w_[a1] + w_[a2])
        E_is += pr * (w_[a1] * a1 + w_[a2] * a2) / 2
assert E_is == Fr(1, 2)
show('wp3 E_sn', E_sn, 5, section='Worked problems')
show('wp3 bias', E_sn - Fr(1, 2), 5, section='Worked problems')
approx = -sum(q_[k] * w_[k] ** 2 * (k - Fr(1, 2)) for k in (0, 1)) / 2
show('wp3 approx', approx, 4, section='Worked problems')
page.text('wp3 E_sn frac', '21/32', section='Worked problems')
page.text('wp3 bias frac', '5/32', section='Worked problems')
page.text('wp3 approx frac', '1/6', section='Worked problems')

# (4) reading a median and IQR (laws-of-large-numbers, blood pressures, n = 100, 1,000 sequences)
p_norm = 0.3203
sd_share = math.sqrt(p_norm * (1 - p_norm) / 1000)
show('wp4 sd', sd_share, 4, section='Worked problems')
show('wp4 iqr pred', 1.3489795003921634 * sd_share, 4, section='Worked problems')
show('wp4 iqr obs', Fr(3305 - 3080, 10000), 4, section='Worked problems')
# sampling distribution of the IQR of 30 normal values with that SD (numpy linear percentiles), seeded
rng = np.random.default_rng(131_097_000)
iqr_sets = []
for _ in range(20):
    zz = rng.normal(0.0, sd_share, size=(10_000, 30))
    q1v, q3v = np.percentile(zz, [25, 75], axis=1)
    iqr_sets.append(q3v - q1v)
iqr_sets = np.concatenate(iqr_sets)
show('wp4 iqr sim median', float(np.median(iqr_sets)), 4, section='Worked problems')
show('wp4 P(iqr>=0.0225)', Fr(int((iqr_sets >= 0.0225).sum()), iqr_sets.size), 2, section='Worked problems')
show('wp4 sets', iqr_sets.size, 0, section='Worked problems')
show('wp4 cov 10-21', cov_10_21, 3, section='Worked problems')
show('wp4 iqr lo', lo_iqr, 3, section='Worked problems')
show('wp4 iqr hi', hi_iqr, 3, section='Worked problems')

# review additions (2026-11-23)
show('z0975', Z975, 5, near='z_{0.975} =')
show('wp1 even share', (1 + rho_anti) / 2, 3, section='Worked problems')
show('wp1 two-sided even share', (1 + rho_two) / 2, 2, section='Worked problems')
show('sd ratio ney', Fr(100) * (1 - Fr(math.sqrt(var_ney / (float(v140) / NREP)))), 0, near='exact standard deviation')
show('ratio noise', math.sqrt(2) / math.sqrt(2 * 30), 2, near='two independent ones')
snis_over = med_iqr(res_sn)[0] / float(th160) - 1
show('snis over pct', 100 * snis_over, 0, near='too high by about')
show('chernoff guarantee', rv160 / bound_rv, 0, near='guaranteed at least')

DATA = HERE / 'data'
DATA.mkdir(exist_ok=True)
(DATA / f'{SLUG}.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
print(f'wrote data/{SLUG}.json; total {time.time() - T0:.1f} s')
page.done()
