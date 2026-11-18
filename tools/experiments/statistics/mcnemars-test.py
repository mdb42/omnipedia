"""Numbers for the library article mcnemars-test (Statistics / Categorical Data Analysis).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loader). About 10 to 60 seconds (Python 3.13).

Data: the NHANES 2017-2018 adults of statdata.nhanes_adults() with a first and a third systolic reading
(4,782 adults, as on the course pages sign-and-signed-rank-tests and paired-samples-t-test), each reading
classified as 130 mm Hg or more ("high") or not. Four systolic bands (<120, 120-129, 130-139, >=140) for
the symmetry test. Published examples: Fagerland, Lydersen and Laake (2013), Tables 1, 2 and 6.

What is computed (exact binomial and multinomial calculations unless a simulation is named)
1. The paired table, the marginal shares, the McNemar statistics (asymptotic, continuity-corrected, exact
   conditional, mid-p), the unpaired pooled z on the same counts, the interval for the difference and for
   the conditional odds ratio; the variance of the difference of dependent proportions.
2. Fagerland et al.'s two examples: the four p-values of their Table 6 reproduced.
3. Exact rejection rates under the null hypothesis (sum over the number of discordant pairs) for the four
   tests, and exact power; the approximate sample size formula against exact power.
4. Simulation: 30 seeds 18,000,000 + seed, one sample of 1,000 adults each, drawn without replacement from
   the 4,782: McNemar z and the unpaired z, median and interquartile range.
5. The symmetry test on the four bands (sum of McNemar statistics over the six pairs of bands).
6. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/mcnemars-test.py
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('mcnemars-test', allow_missing='--draft' in sys.argv)
Phi = sd.N01.cdf
z975 = sd.z(0.975)


def binom_pmf(k, n):
    """P(X = k) for X ~ Binomial(n, 1/2), exact Fraction."""
    return Fr(math.comb(n, k), 2 ** n)


def mcnemar_all(n12, n21):
    """Two-sided p-values: asymptotic, continuity corrected, exact conditional, mid-p (Fagerland et al. 2013)."""
    m = n12 + n21
    zz = (n12 - n21) / math.sqrt(m)
    p_asy = 2 * (1 - Phi(abs(zz)))
    zc = max(abs(n12 - n21) - 1, 0) / math.sqrt(m)
    p_cc = 2 * (1 - Phi(zc))
    lo = min(n12, n21)
    one = sum(binom_pmf(x, m) for x in range(lo + 1))
    p_ex = min(Fr(1), 2 * one)
    if n12 == n21:
        p_mid = 1 - binom_pmf(n12, m) / 2
    else:
        p_mid = 2 * one - binom_pmf(n12, m)
    return zz, p_asy, zc, p_cc, p_ex, p_mid


# ---- 1. the paired table ------------------------------------------------------------------
d = sd.nhanes_adults()
b = d.dropna(subset=['sbp1', 'sbp3']).reset_index(drop=True)
N = len(b)
x1 = (b.sbp1.to_numpy() >= 130).astype(int)
x3 = (b.sbp3.to_numpy() >= 130).astype(int)
n11 = int(((x1 == 1) & (x3 == 1)).sum()); n12 = int(((x1 == 1) & (x3 == 0)).sum())
n21 = int(((x1 == 0) & (x3 == 1)).sum()); n22 = int(((x1 == 0) & (x3 == 0)).sum())
assert n11 + n12 + n21 + n22 == N
print('1. paired table')
page.text('N', f'{N:,}', near='4,782')
for lab, v in [('n11', n11), ('n12', n12), ('n21', n21), ('n22', n22)]:
    page.text(lab, f'{v:,}', section='The paired table')
p1 = Fr(n11 + n12, N); p3 = Fr(n11 + n21, N)
page.show('share high, reading 1 (%)', 100 * p1, 1, near='first reading')
page.show('share high, reading 3 (%)', 100 * p3, 1, near='third')
page.text('n1+', f'{n11 + n12:,}', section='The paired table')
page.text('n+1', f'{n11 + n21:,}', section='The paired table')
diff = p1 - p3
page.show('difference (points)', 100 * diff, 2, section='The paired table')
m = n12 + n21
page.text('discordant', f'{m}', section='The paired table')
zz, p_asy, zc, p_cc, p_ex, p_mid = mcnemar_all(n12, n21)
print('   z, p_asy, zc, p_cc, p_ex, p_mid', zz, p_asy, zc, p_cc, float(p_ex), float(p_mid))
page.show('McNemar z', zz, 2, section='The test')
page.show('McNemar chi2', zz ** 2, 2, near='chi')
page.show('p asymptotic', p_asy, 4, section='The test')
page.show('p corrected', p_cc, 4, section='The test')
page.show('p exact', p_ex, 4, section='The test')
page.show('p mid', p_mid, 4, section='The test')

# unpaired analysis of the same counts (two "samples" of N each)
pp = Fr(2 * n11 + n12 + n21, 2 * N)
se_un = math.sqrt(float(pp * (1 - pp)) * 2 / N)
z_un = float(diff) / se_un
p_un = 2 * (1 - Phi(abs(z_un)))
page.show('unpaired z', z_un, 2, section='Analyzing the pairs as two samples')
page.show('unpaired p', p_un, 2, section='Analyzing the pairs as two samples')
page.show('pooled share', 100 * pp, 1, section='Analyzing the pairs as two samples')

# variances of the difference
pi12, pi21 = Fr(n12, N), Fr(n21, N)
var_pair = (pi12 + pi21 - (pi12 - pi21) ** 2) / N           # multinomial variance of (n12 - n21)/N
var_ind = (p1 * (1 - p1) + p3 * (1 - p3)) / N                # if the two readings were independent samples
cov_term = (Fr(n11, N) * Fr(n22, N) - pi12 * pi21)
assert var_pair == var_ind - 2 * cov_term / N               # the identity proved on the page
page.show('SE paired (points)', 100 * math.sqrt(var_pair), 3, section='Analyzing the pairs as two samples')
page.show('SE independent (points)', 100 * math.sqrt(var_ind), 3, section='Analyzing the pairs as two samples')
page.show('variance ratio', var_ind / var_pair, 1, section='Analyzing the pairs as two samples')
# correlation of the two indicators
r = float(cov_term) / math.sqrt(float(p1 * (1 - p1) * p3 * (1 - p3)))
page.show('phi correlation', r, 3, section='Analyzing the pairs as two samples')

# Wald interval for the difference, conditional odds ratio with exact (Clopper-Pearson) interval
se_d = math.sqrt(float(m - Fr((n12 - n21) ** 2, N))) / N
lo, hi = float(diff) - z975 * se_d, float(diff) + z975 * se_d
page.show('CI diff lo', 100 * lo, 2, section='Estimating the difference')
page.show('CI diff hi', 100 * hi, 2, section='Estimating the difference')
page.show('SE diff', 100 * se_d, 3, section='Estimating the difference')
psi = n12 / n21
tl = stats.beta.ppf(0.025, n12, n21 + 1); tu = stats.beta.ppf(0.975, n12 + 1, n21)
page.show('cond OR', psi, 3, section='Estimating the difference')
page.show('theta hat', n12 / m, 3, section='Estimating the difference')
page.show('theta lo', tl, 3, section='Estimating the difference')
page.show('theta hi', tu, 3, section='Estimating the difference')
page.show('OR lo', tl / (1 - tl), 3, section='Estimating the difference')
page.show('OR hi', tu / (1 - tu), 3, section='Estimating the difference')

# ---- 2. Fagerland et al. (2013), Table 6 -----------------------------------------------------
print('2. Fagerland et al. Table 6')
for name, (a, bb, c, dd), want in [('Bentur', (1, 1, 7, 12), (0.0339, 0.0771, 0.0703, 0.0391)),
                                    ('Cavo', (59, 6, 16, 80), (0.0330, 0.0550, 0.0525, 0.0347))]:
    _, pa, _, pc, pe, pm = mcnemar_all(bb, c)
    got = (round(pa, 4), round(pc, 4), round(float(pe), 4), round(float(pm), 4))
    print('  ', name, got, want)
    assert got == want, (name, got, want)
page.text('Bentur asym', '0.0339'); page.text('Bentur exact', '0.0703'); page.text('Bentur mid', '0.0391')
page.text('Bentur cc', '0.0771')

# ---- 3. exact rejection rates and power ------------------------------------------------------
print('3. exact sizes')


def reject_table(mmax, alpha=0.05):
    """For each number of discordant pairs m and each x = n12, which tests reject at level alpha."""
    out = {0: np.zeros((1, 4), dtype=bool)}
    for mm in range(1, mmax + 1):
        x = np.arange(mm + 1)
        y = mm - x
        zz = np.abs(x - y) / math.sqrt(mm)
        pa = 2 * stats.norm.sf(zz)
        pc = 2 * stats.norm.sf(np.maximum(np.abs(x - y) - 1, 0) / math.sqrt(mm))
        one = stats.binom.cdf(np.minimum(x, y), mm, 0.5)
        pe = np.minimum(1.0, 2 * one)
        pmf = stats.binom.pmf(x, mm, 0.5)
        pm = np.where(x == y, 1 - pmf / 2, 2 * one - pmf)
        out[mm] = np.column_stack([pa < alpha, pc < alpha, pe < alpha, pm < alpha])
    return out


def rates(n, pi12, pi21, rt):
    """Exact probability of rejection for each test with n pairs and discordant cell probabilities."""
    delta = pi12 + pi21
    th = pi12 / delta
    pm_ = stats.binom.pmf(np.arange(n + 1), n, delta)
    tot = np.zeros(4)
    for mm in range(n + 1):
        if pm_[mm] < 1e-15:
            continue
        px = stats.binom.pmf(np.arange(mm + 1), mm, th)
        tot += pm_[mm] * (px[:, None] * rt[mm]).sum(axis=0)
    return tot


rt = reject_table(1200)
delta_pop = float(Fr(m, N))
page.show('discordant share (%)', 100 * delta_pop, 1, near='discordant')
size_rows = {}
for n in (25, 50, 100, 200, 500):
    rr = rates(n, delta_pop / 2, delta_pop / 2, rt)
    size_rows[n] = rr
    print(f'   n={n}: asym {rr[0]:.4f} cc {rr[1]:.4f} exact {rr[2]:.4f} mid {rr[3]:.4f}')
    for k, lab in enumerate(['asym', 'cc', 'exact', 'mid']):
        page.show(f'size n={n} {lab}', rr[k], 4, section='How the four versions behave')
# a balanced design with many discordant pairs
rr = rates(100, 0.25, 0.25, rt)
print('   n=100, delta=0.5:', rr)
for k, lab in enumerate(['asym', 'cc', 'exact', 'mid']):
    page.show(f'size delta .5 {lab}', rr[k], 4, section='How the four versions behave')

# power at the population's cell probabilities, and the sample size formula
print('3b. power')
pi12f, pi21f = float(pi12), float(pi21)
Delta = pi12f - pi21f
zb = sd.z(0.80)
n_formula = (z975 * math.sqrt(delta_pop) + zb * math.sqrt(delta_pop - Delta ** 2)) ** 2 / Delta ** 2
page.show('n formula', n_formula, 0, section='Power and the number of pairs')
n_req = math.ceil(n_formula)
pw = rates(n_req, pi12f, pi21f, reject_table(int(n_req * delta_pop * 1.6) + 60))
print('   n =', n_req, 'exact power asym, cc, exact, mid:', pw)
page.text('n required', f'{n_req:,}', section='Power and the number of pairs')
page.show('power asym', pw[0], 3, section='Power and the number of pairs')
page.show('power exact', pw[2], 3, section='Power and the number of pairs')
page.show('power mid', pw[3], 3, section='Power and the number of pairs')
# unpaired design with the same marginal shares: two independent samples of size n_u each
p1f, p3f = float(p1), float(p3)
pbar = (p1f + p3f) / 2
n_un = (z975 * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1f * (1 - p1f) + p3f * (1 - p3f))) ** 2 / Delta ** 2
page.text('n unpaired per group', f'{math.ceil(n_un):,}', section='Power and the number of pairs')

# ---- 4. simulation ----------------------------------------------------------------------------
print('4. simulation, 30 seeds')
zs, zus, rej_p, rej_u = [], [], 0, 0
for seed in range(30):
    rng = np.random.default_rng(18_000_000 + seed)
    idx = rng.choice(N, size=1000, replace=False)
    a1, a3 = x1[idx], x3[idx]
    s12 = int(((a1 == 1) & (a3 == 0)).sum()); s21 = int(((a1 == 0) & (a3 == 1)).sum())
    zp = (s12 - s21) / math.sqrt(s12 + s21)
    q1, q3 = a1.mean(), a3.mean(); qb = (q1 + q3) / 2
    zu = (q1 - q3) / math.sqrt(qb * (1 - qb) * 2 / 1000)
    zs.append(zp); zus.append(zu)
    rej_p += abs(zp) > z975; rej_u += abs(zu) > z975
zs, zus = np.array(zs), np.array(zus)
for lab, arr in [('z paired', zs), ('z unpaired', zus)]:
    q = np.percentile(arr, [25, 50, 75])
    print('  ', lab, q)
q = np.percentile(zs, [25, 50, 75])
page.show('sim z paired median', q[1], 2, section='Analyzing the pairs as two samples')
page.show('sim z paired q1', q[0], 2, section='Analyzing the pairs as two samples')
page.show('sim z paired q3', q[2], 2, section='Analyzing the pairs as two samples')
q = np.percentile(zus, [25, 50, 75])
page.show('sim z unpaired median', q[1], 2, section='Analyzing the pairs as two samples')
page.show('sim z unpaired q1', q[0], 2, section='Analyzing the pairs as two samples')
page.show('sim z unpaired q3', q[2], 2, section='Analyzing the pairs as two samples')
page.text('sim rejections paired', f'{rej_p}', section='Analyzing the pairs as two samples')
page.text('sim rejections unpaired', f'{rej_u}', section='Analyzing the pairs as two samples')
keep = zus != 0
assert (~keep).sum() == 1 and np.all(zs[~keep] == 0)        # one sample with equal shares: both statistics 0
rq = np.percentile(zs[keep] / zus[keep], [25, 50, 75])
print('   ratio paired/unpaired over', keep.sum(), 'samples:', rq)
page.text('samples with nonzero z', f'{int(keep.sum())}', section='Analyzing the pairs as two samples')
page.show('ratio median', rq[1], 2, section='Analyzing the pairs as two samples')
page.show('ratio q1', rq[0], 2, section='Analyzing the pairs as two samples')
page.show('ratio q3', rq[2], 2, section='Analyzing the pairs as two samples')
page.show('sqrt variance ratio', math.sqrt(var_ind / var_pair), 2, section='Analyzing the pairs as two samples')

# ---- 5. symmetry test on four bands ----------------------------------------------------------
print('5. symmetry')
band = lambda s: np.select([s < 120, s < 130, s < 140], [0, 1, 2], 3)
T = np.zeros((4, 4), dtype=int)
for i, j in zip(band(b.sbp1.to_numpy()), band(b.sbp3.to_numpy())):
    T[i, j] += 1
print(T)
for i in range(4):
    for j in range(4):
        page.text(f'T{i}{j}', f'{T[i, j]:,}', section='More than two categories: symmetry')
S = 0.0
for i in range(4):
    for j in range(i + 1, 4):
        if T[i, j] + T[j, i] > 0:
            S += (T[i, j] - T[j, i]) ** 2 / (T[i, j] + T[j, i])
p_sym = stats.chi2.sf(S, 6)
page.show('symmetry statistic', S, 2, section='More than two categories: symmetry')
page.show('symmetry p', p_sym, 4, section='More than two categories: symmetry')
# contributions of the adjacent-band pairs
for (i, j) in [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]:
    c = (T[i, j] - T[j, i]) ** 2 / (T[i, j] + T[j, i])
    page.show(f'contribution {i}{j}', c, 2, section='More than two categories: symmetry')
S4 = math.fsum((T[i, j] - T[j, i]) ** 2 / (T[i, j] + T[j, i]) for (i, j) in [(0, 1), (1, 2), (1, 3), (2, 3)])
print('   S4', S4, stats.chi2.sf(S4, 4))
page.show('S4', S4, 2, section='More than two categories: symmetry')
page.show('S4 p', stats.chi2.sf(S4, 4), 5, section='More than two categories: symmetry')
rowm = T.sum(axis=1); colm = T.sum(axis=0)
for k in range(4):
    page.text(f'row {k}', f'{rowm[k]:,}', section='More than two categories: symmetry')
    page.text(f'col {k}', f'{colm[k]:,}', section='More than two categories: symmetry')
# collapsing to >= 130 gives the 2 x 2 table above
assert T[2:, :2].sum() == n12 and T[:2, 2:].sum() == n21

# ---- 6. worked problems -------------------------------------------------------------------------
print('6. worked problems')
# Problem 1: Bentur et al. (1, 1, 7, 12): by hand
B12, B21 = 1, 7
_, pa, _, pc, pe, pm = mcnemar_all(B12, B21)
page.show('P1 z', (B12 - B21) / math.sqrt(8), 3, section='Worked problems')
page.text('P1 tail fraction', '9/256', section='Worked problems')
assert sum(binom_pmf(x, 8) for x in range(2)) == Fr(9, 256)
page.show('P1 exact', pe, 4, section='Worked problems')
page.text('P1 point', '8/256', section='Worked problems')
assert binom_pmf(1, 8) == Fr(8, 256)
page.show('P1 mid', pm, 4, section='Worked problems')
page.show('P1 cc z', 5 / math.sqrt(8), 3, section='Worked problems')
page.show('P1 cc p', pc, 4, section='Worked problems')
page.show('P1 asym p', pa, 4, section='Worked problems')

# Problem 2: a sample of 300 adults, seed 18,100,000
rng = np.random.default_rng(18_100_000)
idx = rng.choice(N, size=300, replace=False)
a1, a3 = x1[idx], x3[idx]
t11 = int(((a1 == 1) & (a3 == 1)).sum()); t12 = int(((a1 == 1) & (a3 == 0)).sum())
t21 = int(((a1 == 0) & (a3 == 1)).sum()); t22 = int(((a1 == 0) & (a3 == 0)).sum())
print('   sample of 300:', t11, t12, t21, t22)
for lab, v in [('P2 n11', t11), ('P2 n12', t12), ('P2 n21', t21), ('P2 n22', t22)]:
    page.text(lab, f'{v}', section='Worked problems')
zz2, pa2, zc2, pc2, pe2, pm2 = mcnemar_all(t12, t21)
print('   ', zz2, pa2, float(pe2), float(pm2))
page.show('P2 exact', pe2, 4, section='Worked problems')
page.show('P2 mid', pm2, 4, section='Worked problems')
page.show('P2 asym', pa2, 4, section='Worked problems')
page.show('P2 z', zz2, 3, section='Worked problems')
page.show('P2 point prob', binom_pmf(15, 30), 4, section='Worked problems')
se2 = math.sqrt(t12 + t21 - (t12 - t21) ** 2 / 300) / 300
page.show('P2 SE (points)', 100 * se2, 2, section='Worked problems')
page.show('P2 half-width (points)', 100 * z975 * se2, 2, section='Worked problems')
page.show('P2 n formula with the sample discordant share', (z975 * math.sqrt(30 / 300) + zb * math.sqrt(30 / 300 - Delta ** 2)) ** 2 / Delta ** 2, 0, section='Worked problems')
P2_store = (t11, t12, t21, t22)

# Problem 3: sample size for the reading-2-versus-3 comparison? (kept to the reading 1 vs 3 data)
# Problem 3: X^2 of goodness of fit on the discordant pairs equals McNemar's chi-square
X2 = (n12 - m / 2) ** 2 / (m / 2) + (n21 - m / 2) ** 2 / (m / 2)
assert abs(X2 - zz ** 2) < 1e-12
page.show('P3 X2', X2, 2, section='Worked problems')
page.show('P3 half', m / 2, 1, section='Worked problems')

# Problem 4: likelihood ratio statistic for symmetry of the discordant pairs
G2 = 2 * (n12 * math.log(n12 / (m / 2)) + n21 * math.log(n21 / (m / 2)))
page.show('P4 G2', G2, 2, section='Worked problems')
page.show('P4 p', stats.chi2.sf(G2, 1), 4, section='Worked problems')

# extra values typed in the text
page.text('concordant', f'{n11 + n22:,}', near='ignores')
page.text('n2+', f'{n21 + n22:,}', section='The paired table')
page.text('n+2', f'{n12 + n22:,}', section='The paired table')
page.show('difference', diff, 4, section='The paired table')
page.show('z corrected', zc, 2, section='The test')
assert round(N / m) == 12                                  # 'twelve times as large'
assert round(25 * delta_pop) == 2 and round(500 * delta_pop) == 42
assert T[1, 3] + T[3, 1] == 20 and T[3, 1] == 18 and T[0, 2] + T[2, 0] == 13 and T[0, 3] + T[3, 0] == 3
assert n12 - m // 2 == 27

page.done()
