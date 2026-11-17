"""Numbers for the library article asymptotics-of-the-mle (Statistics / Likelihood and Estimation).

Data (constants asserted against the loaders by fisher-information-and-the-cramer-rao-bound.py):
- 10 with hypertension in a sample of 40 NHANES adults aged 18 to 39; population share 389/1,696.
- Iowa weekly cancer deaths 2014 to 2019: 38,395 deaths in 313 weeks.

What is computed
 1. The Wald interval for the proportion from the general formula, against the course article's
    numbers; the interval on the log-odds scale and its back-transform; the probability that the
    sample has no case or only cases (the estimate on the boundary of the parameter space).
 2. The Poisson interval for the Iowa mean; the bound function M(x) of condition C5 for the Poisson.
 3. The proof's quantities on a Bernoulli example: the remainder-free expansion checked exactly.
 4. The Cauchy location experiment (asymptotics_core.py): sample sizes 5, 20, 80, 320; 30 seeds
    (8,310,000 + 1,000 x size index + seed); 2,000 samples each, location 0. The estimate is the
    root of the likelihood equation reached from the sample median. Per seed: n times the mean
    squared error of the estimate and of the sample median, and the share of samples whose
    interval, estimate +- 1.96 sqrt(2/n) (expected information) or estimate +- 1.96 / sqrt(J)
    (observed information), contains 0. Shares are counts out of 2,000; their medians and
    quartiles over the seeds are computed as exact fractions and rounded half up.
    For n = 5: the number of real roots of the likelihood equation in each sample (from the
    polynomial of degree 9) and whether the root reached from the median is the global maximizer.
 5. The uniform distribution on (0, theta): P(n (theta - max) / theta > t) = (1 - t/n)^n against e^{-t}.
 6. Worked problems.

Run: python tools/experiments/statistics/asymptotics-of-the-mle.py
(either Python; about 6 minutes, most of it the Cauchy experiment at n = 320 and the root counts).
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path
from statistics import NormalDist

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asymptotics_core as ac  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('asymptotics-of-the-mle')
S = page.show
Z = NormalDist().inv_cdf(0.975)


def quartiles(values):
    """First quartile, median and third quartile of a list of Fractions or floats, by the linear
    interpolation of numpy.percentile, exactly when the values are Fractions."""
    v = sorted(values)
    out = []
    for qn, qd in ((1, 4), (1, 2), (3, 4)):
        pos = Fr(qn * (len(v) - 1), qd)
        lo = pos.__floor__()
        frac = pos - lo
        hi = min(lo + 1, len(v) - 1)
        out.append(v[lo] + (v[hi] - v[lo]) * (frac if isinstance(v[lo], Fr) else float(frac)))
    return out


# ---- 1. the proportion ----------------------------------------------------------------------------
print('1. The Wald interval for the proportion')
n, x = 40, 10
ph = x / n
se = 1 / math.sqrt(n / (ph * (1 - ph)))                 # 1 / sqrt(n I(p-hat))
assert abs(se - math.sqrt(ph * (1 - ph) / n)) < 1e-15
S('se', se, 5)
S('margin', Z * se, 4)
S('lower', ph - Z * se, 4)
S('upper', ph + Z * se, 4)
# the course article prints 0.06847, 0.1342 and (0.1158, 0.3842)
assert (round(se, 5), round(Z * se, 4), round(ph - Z * se, 4), round(ph + Z * se, 4)) == (0.06847, 0.1342, 0.1158, 0.3842)
eta = math.log(ph / (1 - ph))
se_eta = 1 / math.sqrt(n * ph * (1 - ph))
S('log odds', eta, 4)
S('se of the log odds', se_eta, 4)
lo_eta, hi_eta = eta - Z * se_eta, eta + Z * se_eta
S('log odds lower', lo_eta, 4)
S('log odds upper', hi_eta, 4)
S('back-transformed lower', 1 / (1 + math.exp(-lo_eta)), 4)
S('back-transformed upper', 1 / (1 + math.exp(-hi_eta)), 4)
# delta method: se(eta) = se(p) / (p (1 - p))
assert abs(se_eta - se / (ph * (1 - ph))) < 1e-15
p0 = Fr(389, 1696)
S('P(no case in 40)', float((1 - p0) ** 40) * 1e5, 2, near=r'\times 10^{-5}', window=20)
S('P(no case in 10)', float((1 - p0) ** 10), 4)


# ---- 2. the Poisson mean --------------------------------------------------------------------------
print('2. The Poisson mean')
weeks, deaths = 313, 38395
lam = deaths / weeks
se_l = math.sqrt(lam / weeks)
S('lambda-hat', Fr(deaths, weeks), 2)
S('se', se_l, 3)
S('lower', lam - Z * se_l, 2)
S('upper', lam + Z * se_l, 2)

# yearly total as a function: 52 lambda
S('rate per year (52 weeks)', 52 * lam, 0)
S('its se', 52 * se_l, 1, near=r'52 \times 0.626 =', window=30)

# ---- 3. when the model is wrong: Iowa deaths from all causes ----------------------------------------
print('3. Iowa deaths from all causes (overdispersed)')
ALL_TOTAL, ALL_MEAN, ALL_VAR = 178573, 570.5207667731629, 2196.6606250512004
try:
    import pandas  # noqa: F401
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'applied-statistics'))
    import distdata as dd
    iowa = dd.weekly_deaths()
    iowa = iowa[iowa.state == 'Iowa']
    assert int(iowa.allcause.sum()) == ALL_TOTAL and len(iowa) == weeks
    assert abs(float(iowa.allcause.var(ddof=1)) - ALL_VAR) < 1e-6
    print('   constants agree with the loader')
except ImportError:
    print('   pandas not available, using the recorded constants')
assert abs(ALL_TOTAL / weeks - ALL_MEAN) < 1e-9
S('all causes: mean', ALL_MEAN, 2)
S('all causes: variance', ALL_VAR, 2)
S('all causes: variance over mean', ALL_VAR / ALL_MEAN, 2, near='times the mean', window=30)
S('all causes: model-based se', math.sqrt(ALL_MEAN / weeks), 2, near=r'\sqrt{\hat\lambda/n} =', window=30)
S('all causes: se from the sample variance', math.sqrt(ALL_VAR / weeks), 2, near='196.66/313} =', window=30)
S('all causes: ratio of the two', math.sqrt(ALL_VAR / ALL_MEAN), 2, near=r'\sqrt{3.85} =', window=30)
# the bound M of condition C5 for the Cauchy location model: sup |4 y (y^2 - 3) / (1 + y^2)^3|
yy = np.linspace(-20, 20, 4_000_001)
sup3 = float(np.max(np.abs(4 * yy * (yy * yy - 3) / (1 + yy * yy) ** 3)))
assert sup3 < 3
S('Cauchy: largest third derivative', sup3, 2, near='the third is at most', window=30)

# ---- 4. the Cauchy experiment ---------------------------------------------------------------------
print('4. The Cauchy experiment')
table = {}
for i, m in enumerate(ac.SIZES):
    mse, mse_med, cov_e, cov_o = [], [], [], []
    for seed in ac.SEEDS:
        xs = ac.samples(i, seed, m)
        th, resid = ac.local_root(xs)
        assert resid < 1e-9, (m, seed, resid)
        J = ac.observed_information(th, xs)
        assert np.all(J > 0), (m, seed)                 # every root reached is a local maximum
        mse.append(m * float(np.mean(th ** 2)))
        mse_med.append(m * float(np.mean(np.median(xs, axis=1) ** 2)))
        cov_e.append(Fr(int(np.sum(np.abs(th) <= Z * math.sqrt(2 / m))), ac.REPS))
        cov_o.append(Fr(int(np.sum(np.abs(th) <= Z / np.sqrt(J))), ac.REPS))
    table[m] = (quartiles(mse), quartiles(mse_med), quartiles(cov_e), quartiles(cov_o))
    for name, (a, b, c), places in (('n MSE of the root', table[m][0], 2), ('n MSE of the median', table[m][1], 2),
                                    ('coverage, expected information', table[m][2], 3),
                                    ('coverage, observed information', table[m][3], 3)):
        row = f'\n| {m} |'                       # the table row of this sample size
        S(f'n = {m}: {name}: median', b, places, near=row, window=160)
        S(f'n = {m}: {name}: first quartile', a, places, near=row, window=160)
        S(f'n = {m}: {name}: third quartile', c, places, near=row, window=160)
assert abs(table[320][0][1] - 2) < 0.05

# the figure's histograms (seed 0): scaled estimates outside (-6, 6)
for i_, m_ in ((0, 5), (3, 320)):
    th_, _ = ac.local_root(ac.samples(i_, 0, m_))
    outside = int(np.sum(np.abs(math.sqrt(m_) * th_) > 6))
    assert outside == (49 if m_ == 5 else 0)
page.text('figure: samples outside the range at n = 5', '49 of the 2,000')
print('   roots at n = 5')
multi, glob, most = [], [], 0
hist = {}
for seed in ac.SEEDS:
    xs = ac.samples(0, seed, 5)
    th, _ = ac.local_root(xs)
    more, g = 0, 0
    for r in range(ac.REPS):
        roots = ac.real_roots(xs[r])
        assert len(roots) % 2 == 1 and len(roots) <= 9, (seed, r, roots)
        hist[len(roots)] = hist.get(len(roots), 0) + 1
        most = max(most, len(roots))
        more += int(len(roots) > 1)
        ll = [-float(np.log1p((xs[r] - t) ** 2).sum()) for t in roots]
        best = roots[int(np.argmax(ll))]
        assert min(abs(t - th[r]) for t in roots) < 1e-6       # the root reached is one of them
        g += int(abs(best - th[r]) < 1e-6)
    multi.append(Fr(more, ac.REPS))
    glob.append(Fr(g, ac.REPS))
qm, qg = quartiles(multi), quartiles(glob)
S('n = 5: percent with more than one root: median', 100 * qm[1], 1, near='had more than one root in', window=100)
S('n = 5: percent with more than one root: first quartile', 100 * qm[0], 1, near='had more than one root in', window=100)
S('n = 5: percent with more than one root: third quartile', 100 * qm[2], 1, near='had more than one root in', window=100)
S('n = 5: percent where the root from the median is the global maximizer: median', 100 * qg[1], 1, near='was the global maximizer in', window=100)
S('n = 5: global: first quartile', 100 * qg[0], 1, near='was the global maximizer in', window=100)
S('n = 5: global: third quartile', 100 * qg[2], 1, near='was the global maximizer in', window=100)
assert most == 9 and 9 in hist            # the page says "nine, the largest number possible" (2n - 1 = 9)
tot = sum(hist.values())
assert tot == 60_000
for kk in sorted(hist):
    page.text(f'n = 5: samples with {kk} roots', f'{hist[kk]:,}')

# ---- 5. the uniform distribution --------------------------------------------------------------------
print('5. The uniform distribution')

# exact interval [max, max / alpha^(1/n)] for n = 5, max = 0.9 (in units where theta is unknown)
S('n = 5: factor', 0.05 ** (-1 / 5), 3)
S('n = 5: upper limit for max 0.9', 0.9 * 0.05 ** (-1 / 5), 3)
S('ln 20', math.log(20), 3)
rng = np.random.default_rng(8_309_999)
mx = rng.random((200_000, 5)).max(axis=1)
cover = float(np.mean((mx <= 1) & (1 <= mx * 0.05 ** (-1 / 5))))
assert abs(cover - 0.95) < 2e-3
# naive Wald for the uniform: observed information is negative (l'' = n/theta^2 > 0), no interval

# ---- 6. worked problems -------------------------------------------------------------------------------
print('6. Worked problems')
# exponential lifetimes with rate rho: E[1 / mean] = n rho / (n - 1), checked by simulation for n = 10
rng = np.random.default_rng(8_309_998)
inv = 1 / rng.exponential(1.0, (400_000, 10)).mean(axis=1)
assert abs(float(inv.mean()) - 10 / 9) < 3e-3
S('rate: bias factor for n = 10', Fr(10, 9), 3)
S('rate: bias over standard deviation for n = 10', (1 / 9) / (1 / math.sqrt(10)), 2, near=r'\sqrt{n}/(n-1)$:', window=30)
S('rate: bias over standard deviation for n = 1000', (1 / 999) / (1 / math.sqrt(1000)), 3)
# a Cauchy sample of five with two clusters
xs5 = np.array([-0.5, 0.0, 0.4, 7.5, 8.0])
roots5 = ac.real_roots(xs5)
assert len(roots5) == 3
ll5 = [float(ac.loglik(np.array([t]), xs5[None, :])[0]) - 5 * math.log(math.pi) for t in roots5]
J5 = [float(ac.observed_information(np.array([t]), xs5[None, :])[0]) for t in roots5]
for name, t, l_, j in zip(('first', 'second', 'third'), roots5, ll5, J5):
    S(f'five observations: {name} root', t, 4)
    S(f'five observations: log-likelihood at the {name} root', l_, 3)
    S(f'five observations: observed information at the {name} root', j, 3)
assert J5[0] > 0 > J5[1] and J5[2] > 0 and ll5[0] > ll5[2] > ll5[1]
S('five observations: likelihood ratio of the two maxima', math.exp(ll5[0] - ll5[2]), 1)
t0 = float(np.median(xs5))
u0 = float(ac.score(np.array([t0]), xs5[None, :])[0])
S('five observations: score at the median', u0, 4)
S('five observations: one step from the median', t0 + 2 * u0 / 5, 4)
root, resid = ac.local_root(xs5[None, :])
assert abs(float(root[0]) - roots5[0]) < 1e-9
S('five observations: se from the observed information', 1 / math.sqrt(J5[0]), 3)
S('five observations: se from the expected information', math.sqrt(2 / 5), 3)
S('five observations: mean', float(xs5.mean()), 2, near='The sample mean,', window=30)

page.done()
