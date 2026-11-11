"""Numbers for the Library article "Inference for Proportions and Means" (inference-for-proportions-and-means).

Data: the 5,182 eligible NHANES 2017-2018 adults of psdata.population() (hypertension status,
systolic pressure, sex, age group) as a finite population to sample from, and the 5,247 adults
of statdata.nhanes_adults() for the first and third systolic readings (paired data).
Prints, for one seeded sample per question: one proportion (scipy binomtest and its intervals;
statsmodels proportions_ztest with and without prop_var, proportion_confint by method), the
exact size of each one-proportion test at n = 30; two proportions (statsmodels
proportions_ztest, test_proportions_2indep and confint_proportions_2indep with their defaults,
scipy chi2_contingency with and without Yates's correction, fisher_exact); one mean (scipy
ttest_1samp, statsmodels DescrStatsW, nan_policy); two means (scipy ttest_ind pooled and Welch,
statsmodels ttest_ind and CompareMeans); paired readings (ttest_rel against ttest_ind); and the
whole population's difference between men and women as a case of statistical against practical
significance. Requires statsmodels (numbers in the article: numpy 2.5.4, pandas 3.1.1,
scipy 1.18.1, statsmodels 0.15.0).
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import statsmodels
from scipy import stats
from statsmodels.stats.proportion import (confint_proportions_2indep, proportion_confint,
                                          proportions_ztest, test_proportions_2indep)
from statsmodels.stats.weightstats import CompareMeans, DescrStatsW, ttest_ind as sm_ttest_ind

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psdata as ps  # noqa: E402
import dsdata  # noqa: E402

print('numpy', np.__version__, 'pandas', pd.__version__, 'scipy', scipy.__version__, 'statsmodels', statsmodels.__version__)
out = {}
E = ps.population()

print('== one proportion: 80 adults aged 40-59 (seed 3), H0: p = 0.545')
mid = E[E.age_group == '40-59']
rng = np.random.default_rng(3)
s = mid.iloc[rng.choice(len(mid), 80, replace=False)]
x, n, p0 = int(s.htn.sum()), 80, 0.545
print(f'population share 40-59 {mid.htn.mean():.4f}; sample: {x} of {n}, phat {x / n:.4f}')
bt = stats.binomtest(x, n, p0)
print(f'binomtest exact p {bt.pvalue:.4f}')
cis = {}
for m in ('exact', 'wilson', 'wilsoncc'):
    ci = bt.proportion_ci(0.95, method=m)
    cis['scipy ' + m] = (ci.low, ci.high)
    print(f'  proportion_ci {m}: {ci.low:.4f} to {ci.high:.4f}')
z1, pz1 = proportions_ztest(x, n, value=p0)
z2, pz2 = proportions_ztest(x, n, value=p0, prop_var=p0)
print(f'proportions_ztest default (SE from phat): z {z1:.4f}, p {pz1:.4f}; prop_var=p0 (score): z {z2:.4f}, p {pz2:.4f}')
zs = (x / n - p0) / math.sqrt(p0 * (1 - p0) / n)
print(f'score z by hand {zs:.4f}')
for m in ('normal', 'wilson', 'agresti_coull', 'beta', 'jeffreys'):
    lo, hi = proportion_confint(x, n, alpha=0.05, method=m)
    cis['statsmodels ' + m] = (lo, hi)
    print(f'  proportion_confint {m}: {lo:.4f} to {hi:.4f} width {hi - lo:.4f}')
out['one_prop'] = {'x': x, 'n': n, 'p0': p0, 'cis': cis, 'truth': float(mid.htn.mean())}
# chi-squared goodness of fit equals the score test squared
chi = stats.chisquare([x, n - x], [n * p0, n * (1 - p0)])
print(f'chisquare statistic {chi.statistic:.4f} (= z^2 {zs ** 2:.4f}), p {chi.pvalue:.4f}')

print('== exact size of one-proportion tests, n = 30, p0 = 0.2, alpha = 0.05')
n30, q0 = 30, 0.2
pmf = stats.binom.pmf(np.arange(n30 + 1), n30, q0)
rej = {'Wald z (proportions_ztest default)': [], 'score z (prop_var=p0)': [], 'exact (binomtest)': []}
for k in range(n30 + 1):
    ph = k / n30
    se_w = math.sqrt(ph * (1 - ph) / n30) if 0 < k < n30 else 0.0
    zw = (ph - q0) / se_w if se_w > 0 else (np.inf if ph != q0 else 0.0)
    rej['Wald z (proportions_ztest default)'].append(2 * stats.norm.sf(abs(zw)) < 0.05)
    zsc = (ph - q0) / math.sqrt(q0 * (1 - q0) / n30)
    rej['score z (prop_var=p0)'].append(2 * stats.norm.sf(abs(zsc)) < 0.05)
    rej['exact (binomtest)'].append(stats.binomtest(k, n30, q0).pvalue < 0.05)
for kname, r in rej.items():
    r = np.array(r)
    print(f'  {kname}: size {pmf[r].sum():.4f}; rejects x in {[k for k in range(n30 + 1) if r[k]][:8]}...')
print('  check with statsmodels for x = 1:', proportions_ztest(1, 30, 0.2), 'x = 2', round(proportions_ztest(2, 30, 0.2)[1], 4))

print('== two proportions: 100 men and 100 women (seed 4)')
rng = np.random.default_rng(4)
mm = E[E.sex == 1]
ww = E[E.sex == 2]
sm = mm.iloc[rng.choice(len(mm), 100, replace=False)]
sw = ww.iloc[rng.choice(len(ww), 100, replace=False)]
x1, x2 = int(sm.htn.sum()), int(sw.htn.sum())
print(f'population: men {mm.htn.mean():.4f}, women {ww.htn.mean():.4f}; sample {x1}/100 and {x2}/100')
z, pz = proportions_ztest([x1, x2], [100, 100])
print(f'proportions_ztest (pooled): z {z:.4f}, p {pz:.4f}')
r2 = test_proportions_2indep(x1, 100, x2, 100)
print(f'test_proportions_2indep default (method {r2.method if hasattr(r2, "method") else "?"}): stat {r2.statistic:.4f}, p {r2.pvalue:.4f}')
r3 = test_proportions_2indep(x1, 100, x2, 100, method='score')
print(f'  method=score: stat {r3.statistic:.4f}, p {r3.pvalue:.4f}')
lo, hi = confint_proportions_2indep(x1, 100, x2, 100)
lw, hw = confint_proportions_2indep(x1, 100, x2, 100, method='wald')
print(f'confint_proportions_2indep default (newcomb) {lo:.4f} to {hi:.4f}; wald {lw:.4f} to {hw:.4f}; diff {(x1 - x2) / 100:.4f}')
tab = [[x1, 100 - x1], [x2, 100 - x2]]
c1 = stats.chi2_contingency(tab)
c0 = stats.chi2_contingency(tab, correction=False)
print(f'chi2_contingency default (Yates) stat {c1.statistic:.4f} p {c1.pvalue:.4f}; correction=False stat {c0.statistic:.4f} '
      f'p {c0.pvalue:.4f}; z^2 {z ** 2:.4f}')
fe = stats.fisher_exact(tab)
print(f'fisher_exact: odds ratio {fe.statistic:.4f}, p {fe.pvalue:.4f}')
out['two_prop'] = {'x1': x1, 'x2': x2}

print('== one mean: 40 adults (seed 6), H0: mu = 120')
rng = np.random.default_rng(6)
sx = E.sbp.to_numpy()[rng.choice(len(E), 40, replace=False)]
r = stats.ttest_1samp(sx, 120)
print(f'mean {sx.mean():.3f}, sd {sx.std(ddof=1):.3f}; t {r.statistic:.4f}, p {r.pvalue:.4f}, df {r.df}; CI',
      np.round(r.confidence_interval(), 3).tolist())
d = DescrStatsW(sx)
print('DescrStatsW ttest_mean', [round(float(v), 4) for v in d.ttest_mean(120)], 'tconfint', np.round(d.tconfint_mean(), 3).tolist())
sx_nan = np.append(sx, np.nan)
print('with one NaN: default p', stats.ttest_1samp(sx_nan, 120).pvalue, ' nan_policy=omit p',
      round(stats.ttest_1samp(sx_nan, 120, nan_policy='omit').pvalue, 4))
print('pandas Series mean with NaN', round(pd.Series(sx_nan).mean(), 3))

print('== two means: 12 adults 60+ against 36 aged 18-39 (seed 8)')
rng = np.random.default_rng(8)
old = E[E.age_group == '60+'].sbp.to_numpy()
yng = E[E.age_group == '18-39'].sbp.to_numpy()
a1 = old[rng.choice(len(old), 12, replace=False)]
a2 = yng[rng.choice(len(yng), 36, replace=False)]
print(f'population: 60+ {old.mean():.3f} (SD {old.std():.3f}), 18-39 {yng.mean():.3f} (SD {yng.std():.3f})')
print(f'sample means {a1.mean():.3f} and {a2.mean():.3f}; SDs {a1.std(ddof=1):.3f} and {a2.std(ddof=1):.3f}')
pooled = stats.ttest_ind(a1, a2)
welch = stats.ttest_ind(a1, a2, equal_var=False)
print(f'scipy default (pooled): t {pooled.statistic:.4f} df {pooled.df} p {pooled.pvalue:.6f} CI',
      np.round(pooled.confidence_interval(), 3).tolist())
print(f'scipy Welch: t {welch.statistic:.4f} df {welch.df:.3f} p {welch.pvalue:.6f} CI', np.round(welch.confidence_interval(), 3).tolist())
smr = sm_ttest_ind(a1, a2)
smw = sm_ttest_ind(a1, a2, usevar='unequal')
print('statsmodels ttest_ind default returns', len(smr), 'values:', [round(float(v), 4) for v in smr],
      ' unequal:', [round(float(v), 4) for v in smw])
cm = CompareMeans(DescrStatsW(a1), DescrStatsW(a2))
print('CompareMeans tconfint_diff pooled', np.round(cm.tconfint_diff(), 3).tolist(), 'unequal',
      np.round(cm.tconfint_diff(usevar='unequal'), 3).tolist())
print('ttest_ind_from_stats Welch p', round(stats.ttest_ind_from_stats(a1.mean(), a1.std(ddof=1), 12, a2.mean(), a2.std(ddof=1), 36,
                                                                       equal_var=False).pvalue, 6))
# Type I error of each under the null with these sizes and the population SDs: normal populations
sizes = {'pooled': [], 'welch': []}
for seed in ps.SEEDS:
    rg = np.random.default_rng(700 + seed)
    A = rg.normal(0, old.std(), (4000, 12))
    B = rg.normal(0, yng.std(), (4000, 36))
    sizes['pooled'].append((stats.ttest_ind(A, B, axis=1).pvalue < 0.05).mean())
    sizes['welch'].append((stats.ttest_ind(A, B, axis=1, equal_var=False).pvalue < 0.05).mean())
for k, v in sizes.items():
    print(f'  equal means, SDs {old.std():.1f} (n 12) and {yng.std():.1f} (n 36), normal: {k} rejects {ps.fmt(ps.median_iqr(v))}')

print('== paired readings: first and third systolic reading, 300 adults (seed 9)')
import statdata as sdd  # noqa: E402
ad = sdd.nhanes_adults()
both = ad[ad.sbp1.notna() & ad.sbp3.notna()].reset_index(drop=True)
print('adults with both readings', len(both), 'population mean difference r1 - r3', round((both.sbp1 - both.sbp3).mean(), 3))
rng = np.random.default_rng(9)
pp = both.iloc[rng.choice(len(both), 300, replace=False)]
r1, r2 = pp.sbp1.to_numpy(), pp.sbp3.to_numpy()
rel = stats.ttest_rel(r1, r2)
ind = stats.ttest_ind(r1, r2)
print(f'mean difference {np.mean(r1 - r2):.3f}, SD of differences {np.std(r1 - r2, ddof=1):.3f}; '
      f'correlation of readings {np.corrcoef(r1, r2)[0, 1]:.4f}')
print(f'ttest_rel t {rel.statistic:.4f} p {rel.pvalue:.4f} CI', np.round(rel.confidence_interval(), 3).tolist())
print(f'ttest_ind (pairing ignored) t {ind.statistic:.4f} p {ind.pvalue:.4f} CI', np.round(ind.confidence_interval(), 3).tolist(),
      f'SDs {r1.std(ddof=1):.3f} {r2.std(ddof=1):.3f}')
print('wilcoxon signed-rank p', round(stats.wilcoxon(r1 - r2).pvalue, 4), 'zero differences', int(np.sum(np.isclose(r1 - r2, 0))), 'of', len(r1))

print('== statistical against practical significance: all adults, men against women')
men, wom = E[E.sex == 1].sbp.to_numpy(), E[E.sex == 2].sbp.to_numpy()
w = stats.ttest_ind(men, wom, equal_var=False)
sp = math.sqrt(((len(men) - 1) * men.var(ddof=1) + (len(wom) - 1) * wom.var(ddof=1)) / (len(men) + len(wom) - 2))
print(f'n {len(men)} and {len(wom)}; means {men.mean():.3f} and {wom.mean():.3f}; difference {men.mean() - wom.mean():.3f}; '
      f'Welch t {w.statistic:.3f}, p {w.pvalue:.2e}; CI', np.round(w.confidence_interval(), 3).tolist(),
      f'; standardized difference {(men.mean() - wom.mean()) / sp:.4f}')
print(f'proportion: men {E[E.sex == 1].htn.mean():.4f}, women {E[E.sex == 2].htn.mean():.4f}')

dsdata.save('inference-for-proportions-and-means', dsdata.jsonable(out))
