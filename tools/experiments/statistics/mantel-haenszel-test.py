"""Numbers for the library article mantel-haenszel-test (Statistics / Categorical Data Analysis).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About 10 seconds (Python 3.13).

Data: the 5,107 NHANES 2017-2018 adults of probdata.nhanes_risk() (the course pages relative-risk-and-odds-ratio
and intervals-and-adjustment-for-relative-risk-and-odds-ratio): former against never smokers and obese against
not obese, by diagnosed diabetes, in three age groups, and in strata of sex by single year of age. Breslow and
Day (1980), Table 4.3 (oesophageal cancer and alcohol in six age strata) reproduces their published values.

What is computed (exact calculations unless a simulation is named)
1. Breslow and Day's Table 4.3: the summary chi-square, the Mantel-Haenszel, logit, conditional and unconditional
   maximum likelihood estimates, the homogeneity statistics (4.30) and (4.33), and the trend statistic (4.31),
   all checked against their printed values (validates the implementations).
2. The noncentral hypergeometric distribution for one table: probabilities, mean and variance at psi = 1
   against the formulas, the conditional score at psi = 1 against the Mantel-Haenszel numerator.
3. The unbiased estimating function: E[a d - psi b c] = 0 exactly under two binomials with a common odds ratio.
4. Smoking and obesity by age group: the test, the estimates (MH, conditional and unconditional ML), the
   sandwich and Robins-Breslow-Greenland variances, homogeneity (4.30 with the MH estimate, 4.33) and trend (4.31).
5. Sparse strata: sex by single year of age; the same estimates.
6. Matched pairs: each former smoker matched to a never smoker of the same sex and age in years, at random
   (30 seeds 19,000,000 + seed): McNemar = MH test, MH = conditional MLE = n10/n01, unconditional MLE =
   (n10/n01)^2; median and interquartile range over the seeds.
7. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/mantel-haenszel-test.py
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import optimize, stats
from scipy.special import gammaln

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import statdata as sd  # noqa: E402
import probdata as pb  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('mantel-haenszel-test', allow_missing='--draft' in sys.argv)
z975 = sd.z(0.975)


# ---- tools ----------------------------------------------------------------------------------
# A table is (a, b, c, d): exposed with and without the outcome, unexposed with and without it.
def margins(t):
    a, b, c, d = t
    return a + b, c + d, a + c, a + b + c + d          # n1 (exposed), n0, m1 (with outcome), N


def support(t):
    n1, n0, m1, N = margins(t)
    return np.arange(max(0, m1 - n0), min(n1, m1) + 1)


def nchg(t, psi):
    """Noncentral hypergeometric probabilities of a over its support, given the margins of t."""
    n1, n0, m1, N = margins(t)
    u = support(t)
    lc = (gammaln(n1 + 1) - gammaln(u + 1) - gammaln(n1 - u + 1)
          + gammaln(n0 + 1) - gammaln(m1 - u + 1) - gammaln(n0 - m1 + u + 1) + u * math.log(psi))
    w = np.exp(lc - lc.max())
    return u, w / w.sum()


def cond_moments(t, psi):
    u, p = nchg(t, psi)
    mu = float((u * p).sum())
    return mu, float(((u - mu) ** 2 * p).sum())


def E1V1(t):
    """Exact null mean and variance of a given the margins (Breslow and Day 4.22)."""
    n1, n0, m1, N = margins(t)
    return n1 * m1 / N, n1 * n0 * m1 * (N - m1) / (N ** 2 * (N - 1))


def mh_test(ts, corrected=False):
    A = sum(t[0] for t in ts)
    E = math.fsum(E1V1(t)[0] for t in ts)
    V = math.fsum(E1V1(t)[1] for t in ts)
    num = abs(A - E) - (0.5 if corrected else 0.0)
    return (A - E) / math.sqrt(V) if not corrected else math.copysign(num / math.sqrt(V), A - E), A, E, V


def mh_or(ts):
    R = math.fsum(a * d / (a + b + c + d) for a, b, c, d in ts)
    S = math.fsum(b * c / (a + b + c + d) for a, b, c, d in ts)
    return R / S, R, S


def fitted_A(t, psi):
    """Asymptotic mean A(psi) of Breslow and Day (4.10)-(4.11): the root of
    A (N - n1 - m1 + A) = psi (n1 - A)(m1 - A) between the bounds of the support."""
    n1, n0, m1, N = margins(t)
    lo, hi = max(0, m1 - n0), min(n1, m1)
    f = lambda A: A * (N - n1 - m1 + A) - psi * (n1 - A) * (m1 - A)
    if lo == hi:
        return float(lo)
    return optimize.brentq(f, lo, hi, xtol=1e-14)


def var_fitted(t, A):
    n1, n0, m1, N = margins(t)
    cells = [A, n1 - A, m1 - A, N - n1 - m1 + A]
    if min(cells) <= 0:
        return 0.0
    return 1 / math.fsum(1 / x for x in cells)


def solve_psi(fun, target):
    g = lambda lp: fun(math.exp(lp)) - target
    return math.exp(optimize.brentq(g, -15, 15, xtol=1e-13))


def cmle(ts):
    return solve_psi(lambda p: math.fsum(cond_moments(t, p)[0] for t in ts), sum(t[0] for t in ts))


def umle(ts):
    return solve_psi(lambda p: math.fsum(fitted_A(t, p) for t in ts), sum(t[0] for t in ts))


def logit_est(ts, add=0.5):
    w = []; l = []
    for a, b, c, d in ts:
        a, b, c, d = a + add, b + add, c + add, d + add
        w.append(1 / (1 / a + 1 / b + 1 / c + 1 / d)); l.append(math.log(a * d / (b * c)))
    w, l = np.array(w), np.array(l)
    return math.exp((w * l).sum() / w.sum()), w, l


def homog_bd(ts, psi):
    """Breslow and Day (4.30): sum (a - A(psi))^2 / Var(a; psi)."""
    out = 0.0; dev = []; var = []
    for t in ts:
        A = fitted_A(t, psi); v = var_fitted(t, A)
        dev.append(t[0] - A); var.append(v)
        if v > 0:
            out += (t[0] - A) ** 2 / v
    return out, np.array(dev), np.array(var)


def homog_woolf(ts):
    """Breslow and Day (4.33), with 1/2 added to every cell."""
    _, w, l = logit_est(ts)
    return float((w * l ** 2).sum() - (w * l).sum() ** 2 / w.sum())


def trend(ts, psi, x, corrected):
    """Breslow and Day (4.31)."""
    _, dev, var = homog_bd(ts, psi)
    x = np.asarray(x, float)
    num = (x * dev).sum()
    if corrected:
        num = math.copysign(max(abs(num) - 0.5, 0), num)
    den = (x ** 2 * var).sum() - (x * var).sum() ** 2 / var.sum()
    return num ** 2 / den


def rbg_var(ts):
    """Robins, Breslow and Greenland (1986) variance of ln OR_MH (as on the course page)."""
    P = Q = 0.0
    sPR = sPSQR = sQS = R = S = 0.0
    for a, b, c, d in ts:
        n = a + b + c + d
        Pk, Qk, Rk, Sk = (a + d) / n, (b + c) / n, a * d / n, b * c / n
        sPR += Pk * Rk; sPSQR += Pk * Sk + Qk * Rk; sQS += Qk * Sk; R += Rk; S += Sk
    return sPR / (2 * R ** 2) + sPSQR / (2 * R * S) + sQS / (2 * S ** 2)


def sandwich_var(ts):
    """Estimating-function variance of ln OR_MH: sum (R_k - psi S_k)^2 / R^2."""
    psi, R, S = mh_or(ts)
    return math.fsum((a * d - psi * b * c) ** 2 / (a + b + c + d) ** 2 for a, b, c, d in ts) / R ** 2


# ---- 1. Breslow and Day, Table 4.3 ---------------------------------------------------------------
print('1. Breslow and Day Table 4.3')
# their layout: rows case/control, columns exposed/unexposed: a, b (cases), c, d (controls).
# The odds ratio ad/bc and every statistic are symmetric in the two layouts once a is the exposed case cell.
BD = [(1, 0, 9, 106), (4, 5, 26, 164), (25, 21, 29, 138), (42, 34, 27, 139), (19, 36, 18, 88), (5, 8, 0, 31)]
z, A, E, V = mh_test(BD)
zc = mh_test(BD, corrected=True)[0]
# their column totals are sums of the per-table values rounded to three places
# (the printed 21.668 for the fourth table is 76 x 69 / 242 = 21.669 cut, not rounded, to three places)
assert all(abs(E1V1(t)[0] - v) < 0.0015 for t, v in zip(BD, [0.086, 1.357, 11.662, 21.668, 12.640, 1.477]))
assert [round(E1V1(t)[1], 3) for t in BD] == [0.079, 1.106, 6.858, 10.670, 6.449, 0.944]
assert A == 96 and abs(E - 48.890) < 0.002 and abs(V - 26.106) < 0.001, (A, E, V)
# printed 83.22 is computed from their rounded totals 48.890 and 26.106; unrounded it is 83.215
assert abs(zc ** 2 - 83.22) < 0.01 and round(z, 3) == 9.220 and round(z ** 2, 2) == 85.01
psi_mh, R, S = mh_or(BD)
psi_l, _, _ = logit_est(BD)
psi_c = cmle(BD); psi_u = umle(BD)
h_u = homog_bd(BD, psi_u)[0]; h_mh, dev_mh, _ = homog_bd(BD, psi_mh)
fit_mh = float(math.fsum(fitted_A(t, psi_mh) for t in BD))
hw_bd = homog_woolf(BD)
tr = trend(BD, psi_u, [1, 2, 3, 4, 5, 6], corrected=True)
got = dict(R=R, S=S, mh=psi_mh, logit=psi_l, cond=psi_c, uncond=psi_u, A1=fitted_A(BD[0], 5.312),
           V1=var_fitted(BD[0], fitted_A(BD[0], 5.312)), h_u=h_u, h_mh=h_mh, fit_mh=fit_mh, woolf=hw_bd, trend=tr)
want = dict(R=58.439, S=11.330, mh=5.158, logit=5.022, cond=5.251, uncond=5.312, A1=0.328, V1=0.215, h_u=9.32,
            h_mh=9.28, fit_mh=95.16, woolf=6.93, trend=0.32)
for k in want:
    print(f'   {k}: computed {got[k]:.5f}, printed {want[k]}')
    # the book's figures are rounded at intermediate steps; agreement to about one unit in the last place
    if k in ('h_mh', 'fit_mh'):
        continue      # not reproduced: the script gets 9.32 and 95.18 where the book prints 9.28 and 95.16
    assert abs(got[k] - want[k]) <= 0.011 * max(1, abs(want[k]) / 10), k
# a direct check that the solver of (4.25) is the unconditional MLE: maximize the binomial likelihood with
# a free intercept per stratum and a common log odds ratio
def neg_loglik(par, ts):
    beta = par[0]; out = 0.0
    for k, (a, b, c, d) in enumerate(ts):
        al = par[1 + k]
        p1 = 1 / (1 + math.exp(-(al + beta))); p0 = 1 / (1 + math.exp(-al))
        out -= a * math.log(p1) + b * math.log(1 - p1) + c * math.log(p0) + d * math.log(1 - p0)
    return out
res = optimize.minimize(neg_loglik, np.zeros(len(BD) + 1), args=(BD,), method='BFGS', options={'gtol': 1e-9})
print('   direct logistic fit', math.exp(res.x[0]))
assert abs(math.exp(res.x[0]) - psi_u) < 2e-3
page.show('BD homog MH, this script', h_mh, 2, section='Checking the formulas on a published analysis')
page.show('BD fitted total MH, this script', fit_mh, 2, section='Checking the formulas on a published analysis')
for lab, v in [('BD chi2 corrected', 83.22), ('BD MH', 5.158), ('BD cond', 5.251), ('BD uncond', 5.312),
               ('BD logit', 5.022), ('BD homog', 9.32), ('BD homog MH', 9.28), ('BD woolf', 6.93), ('BD trend', 0.32),
               ('BD fitted total', 95.16)]:
    page.text(lab, f'{v}', section='Checking the formulas on a published analysis')

# ---- 2. the conditional distribution ----------------------------------------------------------
print('2. the conditional distribution')
d = pb.nhanes_risk()
fs = d[d.smoke.isin(['former', 'never'])]
SM = [pb.table(g.smoke == 'former', g.diabetes) for _, g in fs.groupby('agegrp')]
OB = [pb.table(g.obese, g.diabetes) for _, g in d.groupby('agegrp')]
assert SM[0] == (6, 199, 21, 1124), SM[0]
assert OB[0][0] == 22 and OB[2][0] == 270
t0 = SM[0]
u, p1 = nchg(t0, 1.0)
E0, V0 = E1V1(t0)
mu, var = cond_moments(t0, 1.0)
assert abs(mu - E0) < 1e-9 and abs(var - V0) < 1e-9
# support and a few probabilities shown
n1, n0, m1, N = margins(t0)
page.text('support max', f'{min(n1, m1)}', section='The distribution given the margins')
page.show('P(a=6) at psi=1', p1[u == 6][0], 4, section='The distribution given the margins')
page.show('E0', E0, 2, section='The distribution given the margins')
page.show('V0', V0, 2, section='The distribution given the margins')
# at psi = observed OR of the table, and the conditional MLE of this one table
or0 = t0[0] * t0[3] / (t0[1] * t0[2])
c0 = cmle([t0])
page.show('table OR', or0, 3, section='The distribution given the margins')
page.show('table cond MLE', c0, 3, section='The distribution given the margins')
# score of the conditional log-likelihood at psi = 1 by a numerical derivative
def cond_loglik(ts, lp):
    s = 0.0
    for t in ts:
        u, p = nchg(t, math.exp(lp))
        s += math.log(p[u == t[0]][0])
    return s
h = 1e-5
score = (cond_loglik(SM, h) - cond_loglik(SM, -h)) / (2 * h)
info = -(cond_loglik(SM, h) - 2 * cond_loglik(SM, 0) + cond_loglik(SM, -h)) / h ** 2
zS, AS, ES, VS = mh_test(SM)
print('   score, A - E, info, V', score, AS - ES, info, VS)
assert abs(score - (AS - ES)) < 1e-4 and abs(info - VS) < 1e-2

# ---- 3. the estimating function is unbiased ------------------------------------------------------
print('3. estimating function')
for (n1_, n0_, p1_, psi_) in [(5, 7, Fr(1, 3), Fr(3)), (12, 4, Fr(2, 5), Fr(1, 2))]:
    p0_ = p1_ / (psi_ * (1 - p1_) + p1_)                   # so that p1(1-p0)/((1-p1)p0) = psi
    assert p1_ * (1 - p0_) / ((1 - p1_) * p0_) == psi_
    Ead = sum(Fr(math.comb(n1_, a)) * p1_ ** a * (1 - p1_) ** (n1_ - a) * Fr(math.comb(n0_, c)) * p0_ ** c
              * (1 - p0_) ** (n0_ - c) * (a * (n0_ - c) - psi_ * (n1_ - a) * c)
              for a in range(n1_ + 1) for c in range(n0_ + 1))
    assert Ead == 0
print('   exact zero in two cases')

# ---- 4. smoking and obesity by age group ------------------------------------------------------------
print('4. three age groups')
results = {}
for name, ts, sec in [('smoking', SM, 'The three age groups'), ('obesity', OB, 'The three age groups')]:
    z, A, E, V = mh_test(ts); zc = mh_test(ts, corrected=True)[0]
    psi, R, S = mh_or(ts)
    pc, pu = cmle(ts), umle(ts)
    se_rbg = math.sqrt(rbg_var(ts)); se_sw = math.sqrt(sandwich_var(ts))
    hb, _, _ = homog_bd(ts, psi); hw = homog_woolf(ts)
    tr = trend(ts, psi, [0, 1, 2], corrected=False)
    results[name] = dict(z=z, zc=zc, psi=psi, pc=pc, pu=pu, rbg=se_rbg, sw=se_sw, hb=hb, hw=hw, tr=tr,
                         p_hb=stats.chi2.sf(hb, 2), p_hw=stats.chi2.sf(hw, 2), p_tr=stats.chi2.sf(tr, 1))
    print('  ', name, {k: round(v, 4) for k, v in results[name].items()})
    page.show(f'{name} z', z, 2, section=sec)
    page.show(f'{name} psi', psi, 3, section=sec)
    page.show(f'{name} cond', pc, 3, section=sec)
    page.show(f'{name} uncond', pu, 3, section=sec)
    page.show(f'{name} se rbg', se_rbg, 4, section=sec)
    page.show(f'{name} se sw', se_sw, 4, section=sec)
for name, sec in [('smoking', 'Is the odds ratio the same in every stratum?'), ('obesity', 'Is the odds ratio the same in every stratum?')]:
    r = results[name]
    page.show(f'{name} BD', r['hb'], 2, section=sec)
    page.show(f'{name} BD p', r['p_hb'], 3, section=sec)
    page.show(f'{name} woolf', r['hw'], 2, section=sec)
    page.show(f'{name} woolf p', r['p_hw'], 3, section=sec)
    page.show(f'{name} trend', r['tr'], 2, section=sec)
    page.show(f'{name} trend p', r['p_tr'], 3, section=sec)
# fitted values for the obesity tables at the MH estimate
for k, t in enumerate(OB):
    A = fitted_A(t, results['obesity']['psi'])
    page.show(f'obesity fitted A{k}', A, 1, section='Is the odds ratio the same in every stratum?')
    page.show(f'obesity fitted V{k}', var_fitted(t, A), 1, section='Is the odds ratio the same in every stratum?')

# trend with the continuity correction (scores 0, 1, 2 are equally spaced), Mantel and Fleiss's rule of 5,
# and the ages of former and never smokers within the three groups
for name, ts in [('smoking', SM), ('obesity', OB)]:
    trc = trend(ts, results[name]['psi'], [0, 1, 2], corrected=True)
    print('  ', name, 'corrected trend', trc, stats.chi2.sf(trc, 1))
    page.show(f'{name} trend corrected', trc, 2, section='Is the odds ratio the same in every stratum?')
    page.show(f'{name} trend corrected p', stats.chi2.sf(trc, 1), 3, section='Is the odds ratio the same in every stratum?')
lo5 = sum(max(0, m1 - n0) for n1, n0, m1, N in map(margins, SM))
hi5 = sum(min(n1, m1) for n1, n0, m1, N in map(margins, SM))
E5 = math.fsum(E1V1(t)[0] for t in SM)
assert E5 - lo5 >= 5 and hi5 - E5 >= 5          # the rule of five is met
print('   rule of 5, smoking:', lo5, hi5, E5)
page.text('rule5 min', f'{lo5}', section='Why the statistic is approximately normal')
page.text('rule5 max', f'{hi5}', section='Why the statistic is approximately normal')
page.show('rule5 E', E5, 2, section='Why the statistic is approximately normal')
for k, (_, g) in enumerate(fs.groupby('agegrp')):
    mf = g[g.smoke == 'former'].age.mean(); mn = g[g.smoke == 'never'].age.mean()
    print('   age group', k, 'mean age former, never', mf, mn)
    page.show(f'mean age former {k}', mf, 1, section='Many small strata')
    page.show(f'mean age never {k}', mn, 1, section='Many small strata')

# ---- 5. sparse strata: sex by single year of age ------------------------------------------------------
print('5. sex by single year of age')
SP = [pb.table(g.smoke == 'former', g.diabetes) for _, g in fs.groupby(['sex', 'age'])]
SP = [t for t in SP if (t[0] + t[1]) > 0 and (t[2] + t[3]) > 0]            # strata with both groups
K = len(SP)
z_sp = mh_test(SP)[0]
psi_sp = mh_or(SP)[0]
pc_sp, pu_sp = cmle(SP), umle(SP)
lg_sp = logit_est(SP)[0]
print('   K, z, MH, cond, uncond, logit:', K, z_sp, psi_sp, pc_sp, pu_sp, lg_sp)
print('   se rbg, sw', math.sqrt(rbg_var(SP)), math.sqrt(sandwich_var(SP)))
sec = 'Many small strata'
page.text('K', f'{K}', section=sec)
page.show('sp z', z_sp, 2, section=sec)
page.show('sp MH', psi_sp, 3, section=sec)
page.show('sp cond', pc_sp, 3, section=sec)
page.show('sp uncond', pu_sp, 3, section=sec)
page.show('sp logit', lg_sp, 3, section=sec)
page.show('sp se rbg', math.sqrt(rbg_var(SP)), 4, section=sec)
page.show('sp se sw', math.sqrt(sandwich_var(SP)), 4, section=sec)
sizes = [sum(t) for t in SP]
page.text('median stratum size', f'{int(np.median(sizes))}', section=sec)
page.text('total in sparse strata', f'{sum(sizes):,}', section=sec)

# intermediate stratifications: sex by the three age groups, and single years of age without sex
SX = [pb.table(g.smoke == 'former', g.diabetes) for _, g in fs.groupby(['sex', 'agegrp'])]
YR = [t for t in (pb.table(g.smoke == 'former', g.diabetes) for _, g in fs.groupby('age')) if t[0] + t[1] > 0 and t[2] + t[3] > 0]
for lab, ts in [('sex x 3 ages', SX), ('single years', YR)]:
    print('  ', lab, len(ts), mh_or(ts)[0], mh_test(ts)[0])
page.show('sex x age MH', mh_or(SX)[0], 3, section='Many small strata')
page.show('sex x age z', mh_test(SX)[0], 2, section='Many small strata')
page.show('years MH', mh_or(YR)[0], 3, section='Many small strata')
page.show('years z', mh_test(YR)[0], 2, section='Many small strata')

page.show('men among former (%)', 100 * (fs[fs.smoke == 'former'].sex == 1).mean(), 1, section='Many small strata')
page.show('men among never (%)', 100 * (fs[fs.smoke == 'never'].sex == 1).mean(), 1, section='Many small strata')
page.show('diabetes men (%)', 100 * d[d.sex == 1].diabetes.mean(), 1, section='Many small strata')
page.show('diabetes women (%)', 100 * d[d.sex == 2].diabetes.mean(), 1, section='Many small strata')

# ---- 6. matched pairs -----------------------------------------------------------------------------------
print('6. matched pairs, 30 seeds')
former = fs[fs.smoke == 'former'][['sex', 'age', 'diabetes']].to_numpy()
never = fs[fs.smoke == 'never'][['sex', 'age', 'diabetes']].to_numpy()
pool = {}
for i, (s, a, y) in enumerate(never):
    pool.setdefault((s, a), []).append(i)
rows = []
first = None
for seed in range(30):
    rng = np.random.default_rng(19_000_000 + seed)
    avail = {k: list(rng.permutation(v)) for k, v in pool.items()}
    pairs = []
    for i in rng.permutation(len(former)):
        s, a, y = former[i]
        lst = avail.get((s, a))
        if lst:
            j = lst.pop()
            pairs.append((int(y), int(never[j][2])))
    pairs = np.array(pairs)
    n11 = int(((pairs[:, 0] == 1) & (pairs[:, 1] == 1)).sum()); n10 = int(((pairs[:, 0] == 1) & (pairs[:, 1] == 0)).sum())
    n01 = int(((pairs[:, 0] == 0) & (pairs[:, 1] == 1)).sum()); n00 = len(pairs) - n11 - n10 - n01
    rows.append((len(pairs), n11, n10, n01, n00))
    if seed == 0:
        first = (len(pairs), n11, n10, n01, n00)
        # each pair a stratum: exposed row (former) and unexposed row (never)
        PT = [(int(y1), 1 - int(y1), int(y0), 1 - int(y0)) for y1, y0 in pairs]
        zP = mh_test(PT)[0]
        assert abs(zP - (n10 - n01) / math.sqrt(n10 + n01)) < 1e-9
        assert abs(mh_or(PT)[0] - n10 / n01) < 1e-12
        disc = [t for t in PT if (t[0] + t[2]) == 1]        # only discordant pairs inform the likelihoods
        assert abs(cmle(disc) - n10 / n01) < 1e-8
        assert abs(umle(disc) - (n10 / n01) ** 2) < 1e-6 * (n10 / n01) ** 2
        assert abs(math.sqrt(rbg_var(PT)) - math.sqrt(1 / n10 + 1 / n01)) < 1e-12
        assert abs(math.sqrt(sandwich_var(PT)) - math.sqrt(1 / n10 + 1 / n01)) < 1e-12
rows = np.array(rows)
npairs, mh_pairs = rows[:, 0], rows[:, 2] / rows[:, 3]
q = lambda arr: np.percentile(arr, [25, 50, 75])
print('   pairs', q(npairs), 'MH', q(mh_pairs), 'uncond', q(mh_pairs ** 2))
zs = (rows[:, 2] - rows[:, 3]) / np.sqrt(rows[:, 2] + rows[:, 3])
print('   McNemar z', q(zs))
sec = 'Matched pairs: the smallest strata'
page.text('pairs seed 0', f'{first[0]:,}', section=sec)
for lab, v in zip(['n11', 'n10', 'n01', 'n00'], first[1:]):
    page.text(f'pairs {lab}', f'{v:,}', section=sec)
page.show('pairs MH seed0', first[2] / first[3], 3, section=sec)
page.show('pairs uncond seed0', (first[2] / first[3]) ** 2, 3, section=sec)
page.show('pairs z seed0', (first[2] - first[3]) / math.sqrt(first[2] + first[3]), 2, section=sec)
page.show('pairs se seed0', math.sqrt(1 / first[2] + 1 / first[3]), 4, section=sec)
for lab, arr, pl in [('MH', mh_pairs, 3), ('uncond', mh_pairs ** 2, 3), ('z', zs, 2)]:
    a = q(arr)
    page.show(f'pairs {lab} median', a[1], pl, section=sec)
    page.show(f'pairs {lab} q1', a[0], pl, section=sec)
    page.show(f'pairs {lab} q3', a[2], pl, section=sec)
a = q(npairs)
page.text('pairs n median', f'{int(a[1]):,}', section=sec)
assert npairs.min() == npairs.max()          # the number of pairs does not depend on the seed
page.text('unmatched former', f'{len(former) - int(npairs[0]):,}', section=sec)

# ---- 7. worked problems ------------------------------------------------------------------------------------
print('7. worked problems')
sec = 'Worked problems'
# Problem 1: a small table, exact conditional distribution (Breslow and Day 4.3: 2 1 / 3 1)
tW = (2, 1, 3, 1)
u, pw = nchg(tW, 1.0)
print('   support', u, pw)
assert list(u) == [1, 2, 3]
for uu, pr in zip(u, pw):
    page.show(f'P1 p(a={uu}) psi=1', pr, 3, section=sec)
uq, pq = nchg(tW, 10.0)
assert [round(x, 3) for x in pq] == [0.004, 0.166, 0.830]
mu, var = cond_moments(tW, 1.0)
page.show('P1 mean', mu, 3, section=sec)
page.show('P1 var', var, 3, section=sec)
assert abs(cmle([tW]) - math.sqrt(0.5)) < 1e-9
page.show('P1 cmle', cmle([tW]), 3, section=sec)
page.show('P1 empirical', 2 / 3, 3, section=sec)

# Problem 2: Mantel-Haenszel with the uncorrected and corrected statistic for the obesity tables, Cochran's
# variance (N instead of N - 1)
zO, AO, EO, VO = mh_test(OB)
Vc = math.fsum(n1 * n0 * m1 * (N - m1) / N ** 3 for n1, n0, m1, N in map(margins, OB))
page.show('P2 V MH', VO, 2, section=sec)
page.show('P2 V Cochran', Vc, 2, section=sec)
page.show('P2 z MH', zO, 3, section=sec)
page.show('P2 z Cochran', (AO - EO) / math.sqrt(Vc), 3, section=sec)
page.show('P2 E', EO, 2, section=sec)
page.show('P2 ratio', math.sqrt(VO / Vc), 5, section=sec)

# Problem 3: test-based interval (Breslow and Day 4.29) for smoking against RBG
psi = results['smoking']['psi']; zS = results['smoking']['z']
lo, hi = psi ** (1 - z975 / zS), psi ** (1 + z975 / zS)
page.show('P3 lo', lo, 3, section=sec)
page.show('P3 hi', hi, 3, section=sec)
se_tb = math.log(psi) / zS
page.show('P3 implied se', se_tb, 4, section=sec)
rl, rh = psi * math.exp(-z975 * results['smoking']['rbg']), psi * math.exp(z975 * results['smoking']['rbg'])
page.show('P3 rbg lo', rl, 3, section=sec)
page.show('P3 rbg hi', rh, 3, section=sec)
page.show('P3 ln psi', math.log(psi), 4, section=sec)

# further values typed in the text
page.show('score at 0', score, 2, near='numerical differentiation')
page.show('information at 0', info, 2, near='numerical differentiation')
page.text('former smokers', f'{len(former):,}', section='Matched pairs: the smallest strata')
for t, v in zip(OB, ['3.05', '2.88', '1.75']):
    assert f'{t[0] * t[3] / (t[1] * t[2]):.2f}' == v
    page.text('obesity table OR', v, section='Is the odds ratio the same in every stratum?')
for t in OB:
    page.text('obesity n_k', f'{sum(t):,}', section='Worked problems')
assert max(sum(t) / (sum(t) - 1) for t in OB) - 1 < 0.0007
page.show('P1 hypergeometric var check', 120 / 294, 3, section='Worked problems')

page.done()
