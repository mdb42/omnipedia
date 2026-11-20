"""Numbers for the library article `life-tables` (Life Tables), statistics collection, unit Survival Analysis.

Needs NumPy and pandas (system Python 3.13); about 30 seconds (the simulation of part 6 dominates). Data from
survdata.py and ratedata.py (downloaded once, hash-checked): U.S. deaths of 2019 by single year of age from CDC
WONDER, the WONDER populations (single years 0-84 and the 85-and-over group), the 2019 and 2020 deaths and
populations in the 11 NCHS age groups, and Table 1 of the NCHS life table for 2019 (Arias and Xu, 2022). Run from
the repository root:

    python tools/experiments/statistics/life-tables.py [--draft]

Sections:
1. Rate to probability: q under uniform deaths and under a constant hazard, their gap, for single years and for
   ten-year intervals; the a_x that the NCHS complete table implies for the ten-year intervals.
2. A complete period life table for 2019 from WONDER (ages 0-84 single years, 85 and over open), with deaths of
   unstated age distributed as NCHS does; q0 by the rate and by NCHS's birth-cohort formula.
3. Comparison with NCHS Table 1, and a decomposition of the difference in e0 (infancy, the open interval, the rest).
4. The open interval: 1/M_85 against NCHS's e_85; the population that NCHS's rates imply for ages 85 and over.
5. The abridged table on the 11 groups, three conversions; 2019 against 2020 (period); a hypothetical cohort.
6. Precision: Chiang's variance of e_x with and without the last interval, for the U.S.; simulated small
   populations (30 seeds, 2,000 tables each): spread of e0 against the delta-method standard error, coverage.
7. Worked problems.
"""
import math
import os
import sys
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
from pagecheck import Page  # noqa: E402
import survdata as sv  # noqa: E402
import ratedata as rd  # noqa: E402

page = Page('life-tables', allow_missing=('--draft' in sys.argv))
show, text = page.show, page.text
fs = math.fsum


def median_iqr(v):
    v = np.sort(np.asarray(v, float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))


# ------------------------------------------------------------------ the life table machinery
def life_table(q, n, a, closing_e=None, radix=100_000.0):
    """q, n, a for intervals 0..w-1, and the open interval's e_w (= 1/M_w).
    Returns dict of arrays l, d, L, T, e (length w+1, the last for the open interval)."""
    w = len(q)
    l = np.empty(w + 1)
    l[0] = radix
    for i in range(w):
        l[i + 1] = l[i] * (1 - q[i])
    d = np.empty(w + 1)
    d[:w] = l[:w] - l[1:]
    d[w] = l[w]
    L = np.empty(w + 1)
    L[:w] = n * l[1:] + a * d[:w]
    L[w] = l[w] * closing_e
    T = np.array([fs(L[i:]) for i in range(w + 1)])
    return dict(l=l, d=d, L=L, T=T, e=T / l)


def q_udd(m, n):
    return n * m / (1 + n * m / 2)


def q_const(m, n):
    return 1 - np.exp(-n * m)


def q_from_a(m, n, a):
    return n * m / (1 + (n - a) * m)


# ------------------------------------------------------------------ 1. rate to probability
print('=== 1. rate to probability ===')
# Gap between the two conversions for x = nm: 2x/(2+x) - (1 - e^-x), about x^3/12
for x in (0.01, 0.1, 0.5, 1.0):
    gap = 2 * x / (2 + x) - (1 - math.exp(-x))
    print(f'  x={x}: udd {2 * x / (2 + x):.6f}, const {1 - math.exp(-x):.6f}, gap {gap:.2e}, x^3/12 {x ** 3 / 12:.2e}')
x = 0.1
show('gap at x=0.1 (x1e5)', (2 * x / (2 + x) - (1 - math.exp(-x))) * 1e5, 1, near='0.1')
x = 1.0
show('udd at x=1', 2 / 3, 4, near='z = 1')
show('const at x=1', 1 - math.exp(-1), 4, near='z = 1')
# a under constant hazard: a = 1/mu - n e^{-n mu}/(1 - e^{-n mu})
def a_const(mu, n):
    return 1 / mu - n * math.exp(-n * mu) / (1 - math.exp(-n * mu))


# ------------------------------------------------------------------ 2. complete table 2019
print('=== 2. complete period life table, 2019 ===')
W = sv.us_deaths_single_2019()
U19 = rd.us_deaths_by_age([2019, 2020])
D_all = W['deaths']                       # 0..99, 100+ (index 100)
ns = W['not_stated']
total = fs(D_all) + ns
assert total == 2_854_838
Fadj = F(int(total), int(total - ns))
show('F', Fadj, 5, near='F =')
text('total deaths', f'{int(total):,}', near='not stated')
text('not stated', f'{ns}', near='not stated')
D = D_all * float(Fadj)
P = W['pops']                             # 0..84
P85 = U19[2019][1][-1]
assert P85 == 6_604_958
D85 = fs(D[85:])
text('P85', f'{int(P85):,}', near='85 and over')
show('D85 raw', fs(D_all[85:]), 0, near='85 and over')
m = D[:85] / P
M85 = D85 / P85
show('M85 per 1000', M85 * 1000, 1, near='85 and over')
show('1/M85', 1 / M85, 2, near='1/M')

# infant q0
show('m0', D_all[0] / P[0], 6, near='m_0')
B19, B18, f = 3_747_540, 3_791_712, 0.127          # NVSR 70(19), Table III
q0_nchs_formula = D[0] * (1 - f) / B19 + D[0] * f / B18
show('q0 birth cohort', q0_nchs_formula, 6, near='births')
q0_rate = m[0] / (1 + 0.5 * m[0])
show('q0 a=1/2', q0_rate, 6, near='m_0')

NCHS = sv.nchs_life_table_2019()
show('NCHS q0', NCHS['q'][0], 6, near='0.127')
show('NCHS e0', NCHS['e'][0], 3, near='78.8')
q = m / (1 + 0.5 * m)
q[0] = q0_nchs_formula
a = np.full(85, 0.5)
a[0] = f                                   # NCHS L0 = f l0 + (1-f) l1  <=>  a0 = f
ours = life_table(q, np.ones(85), a, closing_e=1 / M85)
show('our e0', ours['e'][0], 2, near='e_0')
for age in (1, 5, 15, 25, 35, 45, 55, 65, 75, 85):
    print(f'  age {age}: l ours {ours["l"][age]:,.0f} NCHS {NCHS["l"][age]:,.0f}; e ours {ours["e"][age]:.2f} NCHS {NCHS["e"][age]:.2f}')
ROWS = (1, 25, 45, 65, 75, 85)
for age in ROWS:
    show(f'l{age} ours', ours['l'][age], 0, section='The 2019 table against the published one')
    show(f'l{age} NCHS', NCHS['l'][age], 0, section='The 2019 table against the published one')
    show(f'e{age} ours', ours['e'][age], 2, section='The 2019 table against the published one')
    show(f'e{age} NCHS', NCHS['e'][age], 2, section='The 2019 table against the published one')

# ------------------------------------------------------------------ 3. decomposition of the e0 gap
print('=== 3. decomposition ===')
gap = ours['e'][0] - NCHS['e'][0]
show('gap e0', gap, 2, near='0.39 of the')
# (a) q0 by a = 1/2 instead of births
alt = q.copy(); alt[0] = q0_rate
a2 = a.copy(); a2[0] = 0.5
t_a = life_table(alt, np.ones(85), a2, closing_e=1 / M85)
show('e0 with q0 from rate', t_a['e'][0], 3, near='a_0 = 1/2')
show('our e0 3dp', ours['e'][0], 3, near='a_0 = 1/2')
# (b) close with NCHS's e85 instead of 1/M85
t_b = life_table(q, np.ones(85), a, closing_e=NCHS['e'][85])
show('e0 with NCHS e85', t_b['e'][0], 2, near='closing')
show('NCHS e85', NCHS['e'][85], 2, near='6.67')
show('contribution of the open interval', ours['e'][0] - t_b['e'][0], 2, near='closing')
# (c) NCHS q for 0..84 with our closing
t_c = life_table(NCHS['q'][:85], np.ones(85), a, closing_e=1 / M85)
show('e0 NCHS q with our closing', t_c['e'][0], 2, near='Ages below 85')
show('contribution of ages below 85', ours['e'][0] - t_c['e'][0], 2, near='Ages below 85')
# identity: e_0 difference from the closing = l85/l0 * (e85 difference) with the same q below 85
show('l85/l0 ours', ours['l'][85] / 1e5, 4, near='closing')
# ages below 85 where q differs most: ratio of our q to NCHS q at 66-84 vs 25-64
r = q[:85] / NCHS['q'][:85]
show('ratio q 70-84 mean', np.mean(r[70:85]), 3, near='Medicare')
show('ratio q 30-64 mean', np.mean(r[30:65]), 3, near='Medicare')
show('ratio q 1-29 mean', np.mean(r[1:30]), 3, near='Medicare')

# ------------------------------------------------------------------ 4. the open interval
print('=== 4. the open interval ===')
# NCHS's single-year death rates at 85..99 and 100+: m_x = d_x / L_x
m_nchs = NCHS['d'] / NCHS['L']
# stationary rate at 85+: l85 / T85
show('NCHS m85+ stationary', NCHS['l'][85] / NCHS['T'][85] * 1000, 1, near='stationary')
# population implied by NCHS rates and WONDER deaths, ages 85..100+
P_impl = D[85:] / m_nchs[85:]
show('implied pop 85+', fs(P_impl), 0, near='implied')
show('ratio census/implied', P85 / fs(P_impl), 3, near='implied')
# mean age of implied population vs stationary population at 85+ (both 85..100+, ages + 0.5)
ages = np.arange(85, 101) + 0.5
mean_impl = fs(P_impl * ages) / fs(P_impl)
mean_stat = fs(NCHS['L'][85:] * ages) / fs(NCHS['L'][85:])
show('mean age implied', mean_impl, 1, near='mean age')
show('mean age stationary', mean_stat, 1, near='mean age')
# observed rate with implied population = sum D / sum P_impl
show('M85 with implied pop', fs(D[85:]) / fs(P_impl) * 1000, 1, near='implied')

# ------------------------------------------------------------------ 5. abridged table, conversions, period vs cohort
print('=== 5. abridged ===')
nA = np.array([1, 4, 10, 10, 10, 10, 10, 10, 10, 10], float)
starts = np.array([0, 1, 5, 15, 25, 35, 45, 55, 65, 75])
d19, p19, ns19 = U19[2019]
assert ns19 == ns
dA = d19 * float(Fadj)
mA = dA[:10] / p19[:10]
M85A = dA[10] / p19[10]
assert abs(M85A - M85) < 1e-15
# a_x implied by NCHS complete table for the abridged intervals
aN = np.empty(10)
for i, (s, n) in enumerate(zip(starts, nA)):
    s, n = int(s), int(n)
    Lsum = fs(NCHS['L'][s:s + n])
    aN[i] = (Lsum - n * NCHS['l'][s + n]) / (NCHS['l'][s] - NCHS['l'][s + n])
# a_x implied by OUR complete table of part 2 for the same intervals
aO = np.empty(10)
for i, (s_, n_) in enumerate(zip(starts, nA)):
    s_, n_ = int(s_), int(n_)
    if s_ + n_ <= 85:
        aO[i] = (fs(ours['L'][s_:s_ + n_]) - n_ * ours['l'][s_ + n_]) / (ours['l'][s_] - ours['l'][s_ + n_])
show('a_ours 75-85', aO[9], 2, near='a_{75}')
# the table's own m for each interval (d/L, stationary weights) against the observed M (population weights)
mT = np.empty(10)
for i, (s_, n_) in enumerate(zip(starts, nA)):
    s_, n_ = int(s_), int(n_)
    mT[i] = (ours['l'][s_] - ours['l'][s_ + n_]) / fs(ours['L'][s_:s_ + n_])
    print(f'  [{s_},{s_ + n_}) table m {mT[i]:.6f} observed M {mA[i]:.6f} ratio {mA[i] / mT[i]:.4f}')
show('table m 75-85', mT[9], 5, near='stationary')
show('ratio M/m 75-85', mA[9] / mT[9], 3, near='stationary')
show('ratio M/m 65-75', mA[8] / mT[8], 3, near='stationary')
qq = np.array([q_from_a(mT[i], nA[i], aO[i]) for i in range(10)]); qq[0] = q0_nchs_formula
aa = aO.copy(); aa[0] = f
t_check = life_table(qq, nA, aa, closing_e=1 / M85)
assert abs(t_check['e'][0] - ours['e'][0]) < 1e-6, (t_check['e'][0], ours['e'][0])
for i in range(10):
    print(f'  [{starts[i]},{starts[i] + nA[i]:.0f}) m {mA[i]:.6f} q_udd {q_udd(mA[i], nA[i]):.6f} '
          f'q_const {q_const(mA[i], nA[i]):.6f} a_NCHS {aN[i]:.3f} a_const {a_const(mA[i], nA[i]):.3f}')
show('a_NCHS 75-85', aN[9], 2, near='a_{75}')
show('a_NCHS 15-25', aN[3], 2, near='a_{15}')
show('a_NCHS 45-55', aN[6], 2, near='a_{45}')
show('a_const 75-85', a_const(mA[9], 10), 2, near='a_{75}')
show('q udd 75-85', q_udd(mA[9], 10), 4, section='Worked problems')
show('q const 75-85', q_const(mA[9], 10), 4, section='Worked problems')
show('m 75-85', mA[9], 5, section='Worked problems')
show('q NCHS 75-85', 1 - NCHS['l'][85] / NCHS['l'][75], 4, section='Worked problems')
show('q with a NCHS 75-85', q_from_a(mA[9], 10, aN[9]), 4, section='Worked problems')
qA0 = q0_nchs_formula
res = {}
for name, conv in (('udd', lambda i: q_udd(mA[i], nA[i])), ('const', lambda i: q_const(mA[i], nA[i])),
                   ('nchs_a', lambda i: q_from_a(mA[i], nA[i], aN[i])), ('ours_a', lambda i: q_from_a(mA[i], nA[i], aO[i]))):
    qq = np.array([conv(i) for i in range(10)])
    qq[0] = qA0
    aa = {'udd': nA / 2, 'const': np.array([a_const(mA[i], nA[i]) for i in range(10)]),
          'nchs_a': aN.copy(), 'ours_a': aO.copy()}[name]
    aa = np.asarray(aa, float); aa[0] = f
    t = life_table(qq, nA, aa, closing_e=1 / M85)
    res[name] = t
    print(f'  {name}: e0 {t["e"][0]:.3f} l85 {t["l"][10]:.0f} e65 {t["e"][8]:.3f}')
show('abridged e0 udd', res['udd']['e'][0], 2, near='uniform')
show('abridged e0 const', res['const']['e'][0], 2, near='constant hazard')
show('abridged e0 nchs a', res['nchs_a']['e'][0], 2, near='a_x')
show('abridged e0 ours a', res['ours_a']['e'][0], 2, near='a_x')
show('abridged l85 udd', res['udd']['l'][10], 0, near='uniform')
show('abridged l85 const', res['const']['l'][10], 0, near='constant hazard')

# 2020 period table, same abridged method (udd), deaths not adjusted for unknown age difference
d20, p20, ns20 = U19[2020]
F20 = (fs(d20) + ns20) / fs(d20)
m20 = d20 * F20 / p20
qq = np.array([q_udd(m20[i], nA[i]) for i in range(10)])
# infant q0 for 2020 by a=0.1? use the 2019 ratio q0/m0 to keep the comparison like for like
qq[0] = m20[0] * (qA0 / mA[0])
qq19 = np.array([q_udd(mA[i], nA[i]) for i in range(10)]); qq19[0] = qA0
aa = nA / 2; aa = aa.astype(float); aa[0] = f
t20 = life_table(qq, nA, aa, closing_e=1 / m20[10])
show('e0 2020 abridged', t20['e'][0], 2, near='2020')
show('drop 2019-2020', res['udd']['e'][0] - t20['e'][0], 2, near='2020')

# hypothetical cohort: all death rates fall 1% per year (complete table of part 2)
print('=== cohort under 1% yearly decline ===')
def cohort_e0(decline, base_m, base_q0, base_M85):
    # cohort born 2019 meets age x in year 2019 + x: rates times (1 - decline)^x
    mm = base_m * (1 - decline) ** np.arange(85)
    qq = mm / (1 + 0.5 * mm)
    qq[0] = base_q0
    # the open group's rate, like every other, is the 2019 rate times (1 - decline)^85, so the cohort's
    # e85 = 1/(M85 (1-decline)^85); the page also gives the figure with the 2019 open rate kept
    return life_table(qq, np.ones(85), a, closing_e=1 / (base_M85 * (1 - decline) ** 85))['e'][0]
coh = cohort_e0(0.01, m, q0_nchs_formula, M85)
show('cohort e0 1%', coh, 1, near='1 percent')
show('period e0', ours['e'][0], 1, near='1 percent')

# ------------------------------------------------------------------ 6. precision
print('=== 6. Chiang variance ===')
def chiang_var(lt, q, n, a_frac, Dcount, M_w=None, D_w=None, alpha=0):
    """Chiang (1967), eq. (17): sum over i = alpha..w-1 of (l_i/l_alpha)^2 [e_{i+1} + (1 - a_i) n_i]^2 S^2_q,
    S^2_q = q^2 (1 - q)/D (eq. 10); optional last-interval term (l_w/l_alpha)^2 Var(1/M_w), Var = 1/(M^2 D)."""
    l, e = lt['l'], lt['e']
    w = len(q)
    v = 0.0
    terms = []
    for i in range(alpha, w):
        s2 = q[i] ** 2 * (1 - q[i]) / Dcount[i] if Dcount[i] > 0 else 0.0
        terms.append((l[i] / l[alpha]) ** 2 * (e[i + 1] + (1 - a_frac[i]) * n[i]) ** 2 * s2)
    last = 0.0
    if M_w is not None:
        last = (l[w] / l[alpha]) ** 2 / (M_w ** 2 * D_w)
    return fs(terms), last


aF = a.copy()                    # fractions of a 1-year interval
v_main, v_last = chiang_var(ours, q, np.ones(85), aF, D[:85], M85, D85)
show('US SE e0 Chiang', math.sqrt(v_main), 4, near='Chiang')
show('US SE e0 with last', math.sqrt(v_main + v_last), 4, near='last interval')
# Note: q0 from births: its D is the infant deaths; fine as an approximation.

# small population: the U.S. 2019 age structure scaled to N people, deaths Poisson(m_x P_x)
N_SMALL = 50_000
scale = N_SMALL / (fs(P) + P85)
Ps = np.round(P * scale)
P85s = round(P85 * scale)
show('small pop total', fs(Ps) + P85s, 0, near='people')
exp_deaths = fs(m * Ps) + M85 * P85s
show('expected deaths small', exp_deaths, 0, near='deaths a year')


def build_small(Dsim, D85sim):
    mm = np.where(Ps > 0, Dsim / Ps, 0.0)
    qq = mm / (1 + 0.5 * mm)
    aa = np.full(85, 0.5)
    t = life_table(qq, np.ones(85), aa, closing_e=Ps.sum() * 0 + P85s / D85sim)
    v1, v2 = chiang_var(t, qq, np.ones(85), aa, Dsim, D85sim / P85s, D85sim)
    return t['e'][0], math.sqrt(v1), math.sqrt(v1 + v2)


true_small = life_table(m / (1 + 0.5 * m), np.ones(85), np.full(85, 0.5), closing_e=1 / M85)['e'][0]
show('true e0 small (a=1/2 everywhere)', true_small, 2, near='true value')
REPS = 2000
sd_ratio, sd_ratio_full, cov_main, cov_full, sds, ses = [], [], [], [], [], []
for s in range(30):
    rng = np.random.default_rng(20_261_119 + s)
    e0s, se1, se2 = [], [], []
    for _ in range(REPS):
        Ds = rng.poisson(m * Ps).astype(float)
        D85s = float(rng.poisson(M85 * P85s))
        e, s1, s2 = build_small(Ds, D85s)
        e0s.append(e); se1.append(s1); se2.append(s2)
    e0s, se1, se2 = np.array(e0s), np.array(se1), np.array(se2)
    sd = float(np.std(e0s, ddof=1))
    sds.append(sd); ses.append(float(np.median(se2)))
    sd_ratio.append(float(np.median(se1)) / sd)
    sd_ratio_full.append(float(np.median(se2)) / sd)
    cov_main.append(float(np.mean(np.abs(e0s - true_small) <= 1.96 * se1)))
    cov_full.append(float(np.mean(np.abs(e0s - true_small) <= 1.96 * se2)))
for name, v, k in (('sd e0', sds, 3), ('median SE full', ses, 3), ('ratio SE(no last)/sd', sd_ratio, 3),
                   ('ratio SE(full)/sd', sd_ratio_full, 3), ('coverage no last', cov_main, 3),
                   ('coverage full', cov_full, 3)):
    med, lo, hi = median_iqr(v)
    print(f'  {name}: median {med:.4f} IQR {lo:.4f}-{hi:.4f}')
    show(f'{name} median', med, k, section='How precise is a life expectancy?')
    show(f'{name} q1', lo, k, section='How precise is a life expectancy?')
    show(f'{name} q3', hi, k, section='How precise is a life expectancy?')

# ------------------------------------------------------------------ 7. worked problems
print('=== 7. worked problems ===')
# Problem: a three-interval toy table, exact
# intervals [0,1), [1,5), 5+ with m = 1/100, 1/400, open M = 1/20; a0 = 1/10, a1 = 2
m0, m1, Mw = F(1, 100), F(1, 400), F(1, 20)
q0t = m0 / (1 + (1 - F(1, 10)) * m0)
q1t = 4 * m1 / (1 + (4 - 2) * m1)
l0 = F(100000); l1 = l0 * (1 - q0t); l5 = l1 * (1 - q1t)
L0 = l1 + F(1, 10) * (l0 - l1); L1 = 4 * l5 + 2 * (l1 - l5); L5 = l5 / Mw
T0 = L0 + L1 + L5
e0t = T0 / l0
print('  toy:', q0t, q1t, float(l1), float(l5), float(e0t))
show('toy q0', q0t, 6, section='Worked problems')
show('toy q1', q1t, 6, section='Worked problems')
show('toy l1', l1, 1, section='Worked problems')
show('toy l5', l5, 1, section='Worked problems')
show('toy L0', L0, 1, section='Worked problems')
show('toy L1', L1, 1, section='Worked problems')
show('toy L5', L5, 1, section='Worked problems')
show('toy e0', e0t, 3, section='Worked problems')
# check m = d/L holds in the toy table
assert (l0 - l1) / L0 == m0 and (l1 - l5) / L1 == m1

# Problem: SE of e85 for the U.S. and for a population with 500 deaths at 85+
show('SE e85 US (years)', math.sqrt(1 / (M85 ** 2 * D85)), 4, section='Worked problems')
show('SE e85 500 deaths', math.sqrt(1 / (M85 ** 2 * 500)), 2, section='Worked problems')
show('e85', 1 / M85, 2, section='Worked problems')

# ------------------------------------------------------------------ further statements on the page
print('=== further checks ===')
assert m[84] < 0.08
show('NCHS m84/m75', m_nchs[84] / m_nchs[75], 2, near='2.59 times')
show('l85 ratio pct', (ours['l'][85] / NCHS['l'][85] - 1) * 100, 1, near='percent more survivors')
gaps = {age: ours['e'][age] - NCHS['e'][age] for age in (0, 1, 5, 15, 25, 35, 45, 55, 65, 75, 85)}
print('  gaps', {k: round(v, 3) for k, v in gaps.items()})
assert all(0.465 <= gaps[a] < 0.515 for a in (0, 1, 5, 15, 25, 35, 45, 55))
show('gap 65', gaps[65], 2, near='0.56 at 65')
show('gap 85', gaps[85], 2, near='0.89 at 85')
# WONDER's 85+ rate lies below NCHS single-year rates from age 89 on, above them at 85-88
assert all(m_nchs[x] < M85 for x in range(85, 89)) and all(m_nchs[x] > M85 for x in range(89, 101))
# 2020 against 2019: rates rose in every group from 5-14 on, by 2 to 25 percent; fell under 5
r20 = (U19[2020][0] / U19[2020][1]) / (U19[2019][0] / U19[2019][1])
assert r20[0] < 1 and r20[1] < 1 and all(1.02 <= x <= 1.25 for x in r20[2:]), r20
# q0 ratio about 1 percent
assert 1.005 < q0_nchs_formula / q0_rate < 1.015
show('toy T0', T0, 1, section='Worked problems')

# review fixes: cohort closing, the simulation's summary numbers
show('cohort e85', 1 / (M85 * 0.99 ** 85), 1, near='more years')
mm_c = m * 0.99 ** np.arange(85)
qq_c = mm_c / (1 + 0.5 * mm_c); qq_c[0] = q0_nchs_formula
coh_keep = life_table(qq_c, np.ones(85), a, closing_e=1 / M85)['e'][0]
show('cohort e0 with 2019 open rate', coh_keep, 1, near='cohort figure would be')
show('a_const at observed rate', a_const(mA[9], 10), 2, near='observed 2019 rate')
show('observed rate 75-84', mA[9], 5, near='observed 2019 rate')
rel = 1 - median_iqr(sd_ratio)[0] / median_iqr(sd_ratio_full)[0]
assert 0.075 <= rel < 0.085, rel
cov_drop = median_iqr(cov_full)[0] - median_iqr(cov_main)[0]
assert 0.0245 <= cov_drop < 0.0255, cov_drop
show('share reaching 85', ours['l'][85] / 1e5, 2, near="newborns reach 85")

import json
json.dump({'m_ours': list(m), 'M85': M85, 'm_nchs': list(m_nchs), 'l_ours': list(ours['l']), 'l_nchs': list(NCHS['l']),
           'q_ours': list(q), 'q_nchs': list(NCHS['q'])},
          open(os.path.join(HERE, 'data', 'life-tables.json'), 'w'), indent=0)
page.done()
