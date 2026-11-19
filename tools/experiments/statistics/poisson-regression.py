"""Numbers for the library article poisson-regression (Statistics / Generalized Linear Models).

Needs the system Python (NumPy, SciPy, pandas for the Census file). A few seconds once the data are cached.

Data
- U.S. resident deaths and populations by the 11 NCHS age groups, 1999-2020, all causes, from CDC WONDER
  (Underlying Cause of Death, database D76), through ../applied-statistics/ratedata.us_deaths_by_age(), which
  checks the parsed table by SHA-256. Deaths with age not stated are left out of the age groups.
- The four states of indirect-standardization-and-the-standardized-mortality-ratio: deaths in 2021 (Murphy et
  al., 2024, Table 17) and expected deaths at the 2021 U.S. age-specific rates applied to the Census Vintage 2021
  populations, computed exactly as ../applied-statistics/direct-and-indirect-standardization.py computes them.

What is computed
1. The crude rate of 2013 as the intercept of a Poisson model with offset; its standard error.
2. 2007 against 2013 by age: the age-specific ratios, the multiplicative model (age + year) fitted by scoring
   and by Breslow and Day's alternating equations (first cycle = pooled-standard SMR; Mantel-Haenszel), the
   weights that make the MLE an average of the age-specific ratios, the profile = conditional binomial
   likelihood, the deviance of the model, and the standardized ratios it is compared with.
3. 1999-2019: a common log-linear trend and age-specific trends, their deviances; 2020 against the expected
   deaths from each trend model.
4. The four states: SMRs as maximum likelihood estimates with offset ln E; score and likelihood ratio tests.
5. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/poisson-regression.py [--draft]
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import ratedata as rd  # noqa: E402
import glmcount as gc  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('poisson-regression', allow_missing='--draft' in sys.argv)
show = page.show
Z975 = stats.norm.ppf(0.975)
U = rd.us_deaths_by_age(range(1999, 2021))
AGES = rd.AGES
I11 = np.eye(11)

print('1. The crude rate as a model')
d13, n13, ns13 = U[2013]
d07, n07, ns07 = U[2007]
D13, N13 = d13.sum(), n13.sum()
f0 = gc.fit(np.ones((1, 1)), np.array([D13]), 'poisson', offset=np.log([N13]))
rate = math.exp(f0['beta'][0])
assert abs(rate - D13 / N13) < 1e-15
show('deaths 2013', D13, 0, near='2013')
show('pop 2013', N13, 0, near='2013')
show('rate 2013', rate * 1e5, 1, near='100,000')
show('se log rate', f0['se'][0], 6, near='standard error')
assert abs(f0['se'][0] - 1 / math.sqrt(D13)) < 1e-12
show('deaths 2007', d07.sum(), 0, near='2007')
show('rate 2007', d07.sum() / n07.sum() * 1e5, 1, near='2007')
show('crude ratio', (D13 / N13) / (d07.sum() / n07.sum()), 4, near='Crude')

print('\n2. 2007 against 2013')
r07, r13 = d07 / n07, d13 / n13
ratio = r13 / r07
for j in range(11):
    print(f'  {AGES[j]:>6}: 2007 {r07[j]*1e5:9.1f} 2013 {r13[j]*1e5:9.1f} ratio {ratio[j]:.3f}')
    show(f'ratio {AGES[j]}', ratio[j], 3, near='|')
    show(f'r07 {AGES[j]}', r07[j] * 1e5, 1, near='|')
    show(f'r13 {AGES[j]}', r13[j] * 1e5, 1, near='|')
y = np.r_[d07, d13]
n = np.r_[n07, n13]
yr = np.r_[np.zeros(11), np.ones(11)]
A = np.tile(I11, (2, 1))
fm = gc.fit(np.c_[A, yr], y, 'poisson', offset=np.log(n))
psi = math.exp(fm['beta'][-1])
se = fm['se'][-1]
print(f'  psi-hat {psi:.6f}, se(log) {se:.6f}, deviance {fm["deviance"]:.2f} on 10 df, X2 {fm["pearson"]:.2f}')
show('psi', psi, 4, near='rate ratio')
show('se log psi', se, 5, near='standard error')
show('psi lo', psi * math.exp(-Z975 * se), 4, near='interval')
show('psi hi', psi * math.exp(Z975 * se), 4, near='interval')
show('dev 2 years', fm['deviance'], 1, near='deviance')
show('X2 2 years', fm['pearson'], 1, near='Pearson')
show('dev per df', fm['deviance'] / 10, 1, near='deviance')
# fitted totals equal observed totals by year and by age
mu = fm['mu']
assert abs(mu[:11].sum() - d07.sum()) < 1e-4 and abs(mu[11:].sum() - d13.sum()) < 1e-4
assert np.allclose(mu[:11] + mu[11:], d07 + d13, rtol=1e-10)
# Breslow and Day's alternating equations, with a factor psi_k for each year (both start at 1):
# theta_j = D_j / (n07_j psi_07 + n13_j psi_13), then psi_k = O_k / sum_j n_kj theta_j; report psi_13 / psi_07.
Dj = d07 + d13
p07, p13 = 1.0, 1.0
trace = []
for it in range(200):
    theta = Dj / (n07 * p07 + n13 * p13)
    p07, p13 = d07.sum() / (n07 * theta).sum(), d13.sum() / (n13 * theta).sum()
    trace.append(p13 / p07)
print('  alternating ratios', [f'{t:.6f}' for t in trace[:4]])
assert abs(trace[-1] - psi) < 1e-9
show('iter 1', trace[0], 6, near='first')
show('iter 2', trace[1], 6, near='second')
pooled = Dj / (n07 + n13)
smr13_pooled = d13.sum() / (n13 * pooled).sum()
smr07_pooled = d07.sum() / (n07 * pooled).sum()
assert abs(smr13_pooled / smr07_pooled - trace[0]) < 1e-12
show('SMR13 pooled', smr13_pooled, 4, near='first cycle')
show('SMR07 pooled', smr07_pooled, 4, near='first cycle')
# Mantel-Haenszel rate ratio
Nj = n07 + n13
mh = (d13 * n07 / Nj).sum() / (d07 * n13 / Nj).sum()
show('MH', mh, 4, near='Mantel')
# one Newton step on the weighted-average equation from psi = 1 gives MH? The equation
# sum_j (d13 n07 - psi d07 n13) / (n07 + psi n13) = 0 at psi = 1 in the denominator gives MH exactly.
psi_check = (d13 * n07 / (n07 + 1.0 * n13)).sum() / (d07 * n13 / (n07 + 1.0 * n13)).sum()
assert abs(psi_check - mh) < 1e-15
# weighted average representation at the MLE
wts = d07 * n13 / (n07 + psi * n13)
assert abs((wts * ratio).sum() / wts.sum() - psi) < 1e-10
share = wts / wts.sum()
for j in range(11):
    show(f'weight {AGES[j]}', share[j], 3, near='|')
show('weight 65+', share[8:].sum(), 3, near='65')
# SMR with 2007 as standard, and its relation to the CMF with 2013 population weights
smr13_std07 = d13.sum() / (n13 * r07).sum()
show('SMR13 std07', smr13_std07, 4, near='2007')
w2000 = rd.STD2000 / rd.STD2000.sum()
cmf = (w2000 * r13).sum() / (w2000 * r07).sum()
show('CMF 2000', cmf, 4, near='2000')
# the 2000-standard ratio is 0.944 on direct-and-indirect-standardization
assert f'{cmf:.3f}' == '0.944'
# the SMR with 2007 as standard equals the CMF that uses 2013's population as the weights
cmf13w = (n13 * r13).sum() / (n13 * r07).sum()
assert abs(cmf13w - smr13_std07) < 1e-15
# profile likelihood in psi = conditional binomial likelihood (up to a constant): check at three values


def profile_ll(p_):
    th = Dj / (n07 + p_ * n13)
    m07 = n07 * th
    m13 = p_ * n13 * th
    return math.fsum(special.xlogy(d07, m07) - m07 + special.xlogy(d13, m13) - m13)


def cond_ll(p_):
    pi = p_ * n13 / (n07 + p_ * n13)
    return math.fsum(special.xlogy(d13, pi) + special.xlogy(d07, 1 - pi))


diffs = [profile_ll(p_) - cond_ll(p_) for p_ in (0.9, psi, 1.0)]
assert max(diffs) - min(diffs) < 1e-6 * abs(diffs[0])
# age x year interaction: the saturated model; the LR test of a common ratio is the deviance itself
show('df interaction', 10, 0, near='degrees of freedom')

print('\n3. Trends, 1999-2019, and 2020')
years = list(range(1999, 2020))
Y = np.concatenate([U[t][0] for t in years])
P = np.concatenate([U[t][1] for t in years])
T = np.repeat(np.array(years, float) - 2009, 11)
AA = np.tile(I11, (len(years), 1))
ncell = len(Y)
show('cells', ncell, 0, near='cells')
f_age = gc.fit(AA, Y, 'poisson', offset=np.log(P))
f_lin = gc.fit(np.c_[AA, T], Y, 'poisson', offset=np.log(P))
f_age_lin = gc.fit(np.c_[AA, AA * T[:, None]], Y, 'poisson', offset=np.log(P))
f_age_quad = gc.fit(np.c_[AA, AA * T[:, None], AA * (T ** 2)[:, None]], Y, 'poisson', offset=np.log(P))
f_sat_year = gc.fit(np.c_[AA, np.repeat(np.eye(len(years))[:, 1:], 11, axis=0)], Y, 'poisson', offset=np.log(P))
table = [('age', f_age, 11), ('age + year', f_lin, 12), ('age x year', f_age_lin, 22),
         ('age x (year + year^2)', f_age_quad, 33), ('age + each year', f_sat_year, 31)]
for nm, f_, p_ in table:
    print(f'  {nm:24s} p={p_} D={f_["deviance"]:.1f} df={ncell - p_} X2={f_["pearson"]:.1f} phi={f_["pearson"]/(ncell-p_):.1f}')
    show(f'D {nm}', f_['deviance'], 0, near='|')
    show(f'df {nm}', ncell - p_, 0, near='|')
    show(f'phi {nm}', f_['pearson'] / (ncell - p_), 1, near='|')
b_lin = f_lin['beta'][-1]
show('annual ratio', math.exp(b_lin), 5, near='year')
show('annual pct', -(math.exp(b_lin) - 1) * 100, 2, near='per cent')
show('se trend', f_lin['se'][-1], 6, near='standard error')
phi_lin = f_lin['pearson'] / (ncell - 12)
show('inflation common trend', math.sqrt(phi_lin), 1, near='inflate by')
phi_quad = f_age_quad['pearson'] / (ncell - 33)
show('inflation quadratic', math.sqrt(phi_quad), 1, near='grows by the factor')
quad = f_age_quad['beta'][22:]
assert int((quad > 0).sum()) == 9 and set(np.flatnonzero(quad < 0)) == {0, 6}   # under 1 and 45-54
show('positive quadratic', int((quad > 0).sum()), 0, near='quadratic coefficient is positive')
ar = np.exp(f_age_lin['beta'][11:])
for j in range(11):
    show(f'age trend {AGES[j]}', (ar[j] - 1) * 100, 2, near='|')
# 2020
d20, n20, _ = U[2020]
T20 = 2020 - 2009
e_lin = n20 * np.exp(f_age_lin['beta'][:11] + f_age_lin['beta'][11:] * T20)
e_quad = n20 * np.exp(f_age_quad['beta'][:11] + f_age_quad['beta'][11:22] * T20 + f_age_quad['beta'][22:] * T20 ** 2)
show('deaths 2020', d20.sum(), 0, near='2020')
show('expected 2020 lin', e_lin.sum(), 0, near='2020')
show('expected 2020 quad', e_quad.sum(), 0, near='2020')
show('O/E lin', d20.sum() / e_lin.sum(), 3, near='2020')
show('O/E quad', d20.sum() / e_quad.sum(), 3, near='2020')
show('excess lin', d20.sum() - e_lin.sum(), 0, near='2020')
show('excess quad', d20.sum() - e_quad.sum(), 0, near='2020')
show('deaths 2019', U[2019][0].sum(), 0, near='2019')
# 2019 fitted by the two models (within the data), to show both fit the last year
e19_lin = f_age_lin['mu'][-11:].sum()
e19_quad = f_age_quad['mu'][-11:].sum()
show('fitted 2019 lin', e19_lin, 0, near='2019')
show('fitted 2019 quad', e19_quad, 0, near='2019')

print('\n4. The four states: SMRs as maximum likelihood estimates')
pus = rd.group_ages(rd.us_population_2021())
R = rd.US2021_DEATHS / pus
STATES = ['Maine', 'Alaska', 'Florida', 'Utah']
O = np.array([rd.STATES_2021[s]['deaths'] for s in STATES], float)
E = np.array([(rd.group_ages(rd.state_population_2021(s)) * R).sum() for s in STATES])
fs = gc.fit(np.eye(4), O, 'poisson', offset=np.log(E))
for i, s in enumerate(STATES):
    smr = math.exp(fs['beta'][i])
    assert abs(smr - O[i] / E[i]) < 1e-12
    assert abs(fs['se'][i] - 1 / math.sqrt(O[i])) < 1e-12
    sc = (O[i] - E[i]) ** 2 / E[i]
    lr = 2 * (O[i] * math.log(O[i] / E[i]) - (O[i] - E[i]))
    wd = (math.log(O[i] / E[i]) * math.sqrt(O[i])) ** 2
    print(f'  {s}: O {O[i]:.0f} E {E[i]:.1f} SMR {smr:.4f} score {sc:.2f} LR {lr:.2f} Wald(log) {wd:.2f}')
    show(f'E {s}', E[i], 1, near='|')
    show(f'SMR {s}', smr, 4, near='|')
    pl = 3 if s == 'Maine' else 2
    show(f'score {s}', sc, pl, near='|')
    show(f'LR {s}', lr, pl, near='|')
    show(f'Wald {s}', wd, pl, near='|')
# one common SMR for Maine and Alaska vs separate: LR statistic
fc = gc.fit(np.ones((2, 1)), O[:2], 'poisson', offset=np.log(E[:2]))
lr_ma = fc['deviance']
show('common SMR Maine Alaska', math.exp(fc['beta'][0]), 4, near='common')
show('LR Maine Alaska', lr_ma, 2, near='common')
show('p Maine Alaska', gc.chi2_sf(lr_ma, 1), 4, near='common')

print('\n5. Worked problems')
# Problem 1: 12 deaths against 7.5 expected
o, e = 12.0, 7.5
show('P1 smr', o / e, 2, section='Worked problems')
show('P1 score', (o - e) ** 2 / e, 3, section='Worked problems')
show('P1 p score', gc.chi2_sf((o - e) ** 2 / e, 1), 4, section='Worked problems')
lr1 = 2 * (o * math.log(o / e) - (o - e))
show('P1 LR', lr1, 3, section='Worked problems')
show('P1 p LR', gc.chi2_sf(lr1, 1), 4, section='Worked problems')
show('P1 log smr', math.log(o / e), 4, section='Worked problems')
w1 = math.log(o / e) ** 2 * o
show('P1 Wald', w1, 3, section='Worked problems')
show('P1 p Wald', gc.chi2_sf(w1, 1), 4, section='Worked problems')
# likelihood ratio interval for the SMR: 2[o ln(o/(e t)) - (o - e t)] = 3.8415
g = lambda t: 2 * (o * math.log(o / (e * t)) - (o - e * t)) - stats.chi2.ppf(0.95, 1)
lo1 = optimize.brentq(g, 0.1, o / e)
hi1 = optimize.brentq(g, o / e, 10)
show('P1 LR lo', lo1, 3, section='Worked problems')
show('P1 LR hi', hi1, 3, section='Worked problems')
# exact interval from indirect-standardization: (0.827, 2.795)
ex_lo = rd.poisson_ci(12)[0] / e
ex_hi = rd.poisson_ci(12)[1] / e
show('P1 exact lo', ex_lo, 3, section='Worked problems')
show('P1 exact hi', ex_hi, 3, section='Worked problems')
# Problem 2: Breslow and Day's Example 3.10: 5 deaths in 7,300 person-years, 14 in 5,500
O1, N1, O2_, N2 = 5, 7300.0, 14, 5500.0
psi2 = (O2_ / N2) / (O1 / N1)
show('P2 psi', psi2, 2, section='Worked problems')
show('P2 psi 3', psi2, 3, section='Worked problems')
tot = O1 + O2_
# exact Clopper-Pearson limits for pi = psi N2 / (N1 + psi N2), then psi = pi N1 / ((1 - pi) N2)
pl = stats.beta.ppf(0.025, O2_, tot - O2_ + 1)
pu = stats.beta.ppf(0.975, O2_ + 1, tot - O2_)
to_psi = lambda p_: p_ * N1 / ((1 - p_) * N2)
show('P2 pi hat', O2_ / tot, 4, section='Worked problems')
show('P2 pi lo', pl, 4, section='Worked problems')
show('P2 pi hi', pu, 4, section='Worked problems')
show('P2 exact lo', to_psi(pl), 2, section='Worked problems')
show('P2 exact hi', to_psi(pu), 1, section='Worked problems')
# the Wald interval on the log scale: se = sqrt(1/O1 + 1/O2)
se2 = math.sqrt(1 / O1 + 1 / O2_)
show('P2 se', se2, 4, section='Worked problems')
show('P2 wald lo', psi2 * math.exp(-Z975 * se2), 2, section='Worked problems')
show('P2 wald hi', psi2 * math.exp(Z975 * se2), 2, section='Worked problems')
# Problem 3: the two oldest age groups, 2007 and 2013: MLE by the alternating equations, MH
sub = [9, 10]
a07, a13, m07, m13 = d07[sub], d13[sub], n07[sub], n13[sub]
q07, q13 = 1.0, 1.0
its = []
for k in range(50):
    th = (a07 + a13) / (m07 * q07 + m13 * q13)
    q07, q13 = a07.sum() / (m07 * th).sum(), a13.sum() / (m13 * th).sum()
    its.append(q13 / q07)
psi3 = its[-1]
th1 = (a07 + a13) / (m07 + m13)
show('P3 pooled rate 75-84', th1[0] * 1e5, 1, section='Worked problems')
show('P3 pooled rate 85+', th1[1] * 1e5, 1, section='Worked problems')
show('P3 E07', (m07 * th1).sum(), 0, section='Worked problems')
show('P3 E13', (m13 * th1).sum(), 0, section='Worked problems')
f3 = gc.fit(np.c_[np.tile(np.eye(2), (2, 1)), np.r_[0, 0, 1, 1]], np.r_[a07, a13], 'poisson', offset=np.log(np.r_[m07, m13]))
assert abs(math.exp(f3['beta'][-1]) - psi3) < 1e-10
mh3 = (a13 * m07 / (m07 + m13)).sum() / (a07 * m13 / (m07 + m13)).sum()
for j in sub:
    show(f'P3 d07 {AGES[j]}', d07[j], 0, section='Worked problems')
    show(f'P3 d13 {AGES[j]}', d13[j], 0, section='Worked problems')
    show(f'P3 n07 {AGES[j]}', n07[j], 0, section='Worked problems')
    show(f'P3 n13 {AGES[j]}', n13[j], 0, section='Worked problems')
show('P3 iter1', its[0], 5, section='Worked problems')
show('P3 iter2', its[1], 5, section='Worked problems')
show('P3 psi', psi3, 5, section='Worked problems')
show('P3 MH', mh3, 5, section='Worked problems')
w3 = a07 * m13 / (m07 + psi3 * m13)
show('P3 deviance', f3['deviance'], 1, section='Worked problems')
show('P3 weight 75-84', w3[0] / w3.sum(), 3, section='Worked problems')
show('P3 ratio 75-84', ratio[9], 4, section='Worked problems')
show('P3 ratio 85+', ratio[10], 4, section='Worked problems')
show('P3 weight 85+', w3[1] / w3.sum(), 3, section='Worked problems')
page.done()
