"""Numbers for the Library article "Inferential Statistics in Python" (statistical-inference).

Data: NHANES 2017-2018 adults. The 5,182 eligible adults of psdata.population() serve as a
finite population with a known mean systolic pressure; the 5,533 adults of exploredata.adults()
supply skewed variables (CRP) and the variables for the multiple-testing experiment.
Prints: the sampling distribution of a mean (30 seeds); one sample's estimate, standard error
and intervals from scipy.stats (t.interval, ttest_1samp().confidence_interval, sem, bootstrap
with its defaults) and statsmodels (DescrStatsW); coverage of t, percentile and BCa intervals
for a skewed mean (30 seeds); a permutation test against Welch's t; the null distribution of
p-values; multiple testing with 14 variables under randomly assigned labels (family-wise error
of uncorrected tests, Bonferroni, Holm, Benjamini-Hochberg) and with men against women.
Requires statsmodels: run with numpy, pandas, scipy and statsmodels installed (the numbers in
the article: numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0).
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import statsmodels
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.weightstats import DescrStatsW

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploredata  # noqa: E402
import psdata as ps  # noqa: E402
import dsdata  # noqa: E402

print('numpy', np.__version__, 'pandas', pd.__version__, 'scipy', scipy.__version__, 'statsmodels', statsmodels.__version__)
out = {}
E = ps.population()
y = E.sbp.to_numpy()
N = len(y)
mu, sigma = y.mean(), y.std()
print(f'== population: N {N}, mean sbp {mu:.3f}, sigma (divisor N) {sigma:.3f}')
n = 25
se_f = sigma / math.sqrt(n) * math.sqrt((N - n) / (N - 1))
sd_means, mean_means = [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(seed)
    mm = np.array([y[rng.choice(N, n, replace=False)].mean() for _ in range(4000)])
    sd_means.append(mm.std(ddof=1)); mean_means.append(mm.mean())
print(f'n {n}: SE by formula with fpc {se_f:.4f}; simulated SD of means {ps.fmt(ps.median_iqr(sd_means))}; '
      f'mean of means {ps.fmt(ps.median_iqr(mean_means))}')

print('== one sample of 25 (seed 11)')
rng = np.random.default_rng(11)
x = y[rng.choice(N, n, replace=False)]
xb, s = x.mean(), x.std(ddof=1)
se = stats.sem(x)
print(f'xbar {xb:.3f}; s {s:.3f}; sem {se:.4f}; s/sqrt(n) {s / math.sqrt(n):.4f}; std ddof=0 {x.std():.3f}')
ti = stats.t.interval(0.95, n - 1, loc=xb, scale=se)
print('t.interval', np.round(ti, 3).tolist())
r = stats.ttest_1samp(x, popmean=120)
print(f'ttest_1samp vs 120: t {r.statistic:.4f}, p {r.pvalue:.4f}, df {r.df}; CI', np.round(r.confidence_interval(0.95), 3).tolist())
print('  one-sided greater p', round(stats.ttest_1samp(x, 120, alternative='greater').pvalue, 4),
      ' its CI', np.round(stats.ttest_1samp(x, 120, alternative='greater').confidence_interval(0.95), 3).tolist())
print('norm.interval (z, wrong for small n)', np.round(stats.norm.interval(0.95, loc=xb, scale=se), 3).tolist())
d = DescrStatsW(x)
print('DescrStatsW tconfint_mean', np.round(d.tconfint_mean(), 3).tolist(), 'zconfint_mean', np.round(d.zconfint_mean(), 3).tolist(),
      'std', round(d.std, 3), 'ddof default', d.ddof)
tt = d.ttest_mean(120)
print('DescrStatsW ttest_mean(120)', [round(float(v), 4) for v in tt])
bs = stats.bootstrap((x,), np.mean, rng=np.random.default_rng(0))
print('bootstrap defaults: n_resamples', len(bs.bootstrap_distribution), 'CI (BCa)', np.round(bs.confidence_interval, 3).tolist(),
      'SE', round(bs.standard_error, 4))
bp = stats.bootstrap((x,), np.mean, method='percentile', rng=np.random.default_rng(0))
print('bootstrap percentile CI', np.round(bp.confidence_interval, 3).tolist())
print('covers population mean:', ti[0] <= mu <= ti[1])

print('== coverage for a skewed mean (CRP), n = 20')
a = exploredata.adults()
crp = a.crp.dropna().to_numpy()
mcrp = crp.mean()
print(f'CRP: N {len(crp)}, mean {mcrp:.4f}, skewness {stats.skew(crp):.3f}')
cov = {'t': [], 'percentile': [], 'BCa': []}
reps = 200
for seed in ps.SEEDS:
    rng = np.random.default_rng(300 + seed)
    hit = {k: 0 for k in cov}
    for _ in range(reps):
        xs = crp[rng.choice(len(crp), 20, replace=False)]
        lo, hi = stats.t.interval(0.95, 19, loc=xs.mean(), scale=stats.sem(xs))
        hit['t'] += lo <= mcrp <= hi
        for meth, key in (('percentile', 'percentile'), ('BCa', 'BCa')):
            ci = stats.bootstrap((xs,), np.mean, n_resamples=1999, method=meth, rng=rng).confidence_interval
            hit[key] += ci.low <= mcrp <= ci.high
    for k in cov:
        cov[k].append(hit[k] / reps)
for k, v in cov.items():
    print(f'  {k}: coverage {ps.fmt(ps.median_iqr(v))}')
out['coverage'] = {k: ps.median_iqr(v) for k, v in cov.items()}
# same for systolic pressure, mildly skewed
covs = {'t': []}
for seed in ps.SEEDS:
    rng = np.random.default_rng(400 + seed)
    h = 0
    for _ in range(2000):
        xs = y[rng.choice(N, 20, replace=False)]
        lo, hi = stats.t.interval(0.95, 19, loc=xs.mean(), scale=stats.sem(xs))
        h += lo <= mu <= hi
    covs['t'].append(h / 2000)
print('  systolic pressure, t interval, n = 20:', ps.fmt(ps.median_iqr(covs['t'])))

print('== permutation test against Welch: 15 men, 15 women (seed 5)')
men = E[E.sex == 1].sbp.to_numpy()
wom = E[E.sex == 2].sbp.to_numpy()
print(f'population means: men {men.mean():.3f}, women {wom.mean():.3f}, difference {men.mean() - wom.mean():.3f}')
rng = np.random.default_rng(5)
m15, w15 = men[rng.choice(len(men), 15, replace=False)], wom[rng.choice(len(wom), 15, replace=False)]
print(f'sample means {m15.mean():.3f} and {w15.mean():.3f}; SDs {m15.std(ddof=1):.3f} and {w15.std(ddof=1):.3f}')
wt = stats.ttest_ind(m15, w15, equal_var=False)
pt = stats.ttest_ind(m15, w15)
print(f'Welch t {wt.statistic:.4f} p {wt.pvalue:.4f} df {wt.df:.2f}; pooled (scipy default) t {pt.statistic:.4f} p {pt.pvalue:.4f}')
perm = stats.permutation_test((m15, w15), lambda u, v, axis: np.mean(u, axis=axis) - np.mean(v, axis=axis),
                              n_resamples=99_999, vectorized=True, rng=np.random.default_rng(1))
print(f'permutation test (99,999 resamples): statistic {perm.statistic:.4f}, p {perm.pvalue:.4f}')

print('== p-values under the null and under a real difference')
pn, pa_ = [], []
null_share, alt_share = [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(500 + seed)
    # null: two groups of 30 drawn from the same population
    A = y[rng.choice(N, (2000, 60))]
    p0 = stats.ttest_ind(A[:, :30], A[:, 30:], axis=1, equal_var=False).pvalue
    # alternative: adults 60+ against 18-39, 30 each
    old = E[E.age_group == '60+'].sbp.to_numpy()
    yng = E[E.age_group == '18-39'].sbp.to_numpy()
    B1 = old[rng.choice(len(old), (2000, 10))]
    B2 = yng[rng.choice(len(yng), (2000, 10))]
    p1 = stats.ttest_ind(B1, B2, axis=1, equal_var=False).pvalue
    null_share.append((p0 < 0.05).mean()); alt_share.append((p1 < 0.05).mean())
    if seed == 0:
        out['pvalues'] = {'null': p0.tolist(), 'alt': p1.tolist()}
        print('seed 0 null p-value deciles', np.round(np.quantile(p0, np.linspace(0.1, 0.9, 9)), 3).tolist())
print('null: share p < 0.05', ps.fmt(ps.median_iqr(null_share)))
print('60+ vs 18-39, 10 each: share p < 0.05', ps.fmt(ps.median_iqr(alt_share)),
      f'(population difference {E[E.age_group == "60+"].sbp.mean() - E[E.age_group == "18-39"].sbp.mean():.2f})')

print('== multiple testing')
vars_ = ['sbp', 'dbp', 'height', 'weight', 'bmi', 'waist', 'hba1c', 'chol', 'hdl', 'crp', 'cadmium', 'lead', 'n_rx', 'age']
cc = a[vars_ + ['sex']].dropna().reset_index(drop=True)
print('complete cases', len(cc), 'variables', len(vars_))
Xv = cc[vars_].to_numpy(float)
print('mean absolute correlation among the variables',
      round(float(np.abs(np.corrcoef(Xv.T)[np.triu_indices(len(vars_), 1)]).mean()), 3))
print('statsmodels multipletests default method:', multipletests.__defaults__)
fw = {'none': [], 'bonferroni': [], 'holm': [], 'fdr_bh': []}
for seed in ps.SEEDS:
    rng = np.random.default_rng(600 + seed)
    cnt = {k: 0 for k in fw}
    for _ in range(1000):
        idx = rng.choice(len(cc), 100, replace=False)
        lab = rng.permutation(np.repeat([True, False], 50))
        S = Xv[idx]
        p = stats.ttest_ind(S[lab], S[~lab], axis=0, equal_var=False).pvalue
        cnt['none'] += (p < 0.05).any()
        for meth in ('bonferroni', 'holm', 'fdr_bh'):
            cnt[meth] += multipletests(p, 0.05, method=meth)[0].any()
    for k in fw:
        fw[k].append(cnt[k] / 1000)
for k, v in fw.items():
    print(f'  random labels, any rejection, {k}: {ps.fmt(ps.median_iqr(v))}')
print(f'  1 - 0.95^14 = {1 - 0.95 ** 14:.4f}')
out['fwer'] = {k: ps.median_iqr(v) for k, v in fw.items()}
# men against women, 100 adults (seed 7): real differences in some variables
rng = np.random.default_rng(7)
idx = rng.choice(len(cc), 100, replace=False)
S = cc.iloc[idx]
pv = np.array([stats.ttest_ind(S.loc[S.sex == 1, v], S.loc[S.sex == 2, v], equal_var=False).pvalue for v in vars_])
order = np.argsort(pv)
print('men vs women, 100 adults: sizes', int((S.sex == 1).sum()), int((S.sex == 2).sum()))
rej = {meth: multipletests(pv, 0.05, method=meth) for meth in ('bonferroni', 'holm', 'fdr_bh', 'hs')}
for i in order:
    print(f'  {vars_[i]:8s} p {pv[i]:.5f}  bonf {rej["bonferroni"][1][i]:.4f}  holm {rej["holm"][1][i]:.4f}  '
          f'bh {rej["fdr_bh"][1][i]:.4f}')
print('rejections at 0.05: unadjusted', int((pv < 0.05).sum()), {k: int(v[0].sum()) for k, v in rej.items()})
print('scipy false_discovery_control equals fdr_bh:',
      bool(np.allclose(stats.false_discovery_control(pv), rej['fdr_bh'][1])))
full_p = np.array([stats.ttest_ind(cc.loc[cc.sex == 1, v], cc.loc[cc.sex == 2, v], equal_var=False).pvalue for v in vars_])
print('all complete cases: variables with p < 0.001:', [vars_[i] for i in range(len(vars_)) if full_p[i] < 0.001])

dsdata.save('statistical-inference', dsdata.jsonable(out))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(v, nd):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: adjusted p-values by hand for the 14 tests of men against women
m14 = len(pv)
ps_sorted = pv[order]
holm, bh = np.empty(m14), np.empty(m14)
run = 0.0
for i in range(m14):
    run = max(run, min(1.0, (m14 - i) * ps_sorted[i]))
    holm[i] = run
run = 1.0
for i in range(m14 - 1, -1, -1):
    run = min(run, min(1.0, m14 * ps_sorted[i] / (i + 1)))
    bh[i] = run
assert np.allclose(holm, rej['holm'][1][order]) and np.allclose(bh, rej['fdr_bh'][1][order])
names = [vars_[i] for i in order]
print('P1: sorted variables', names[:6])
print('    p', [f'{v:.5f}' for v in ps_sorted[:6]])
print('    Holm', [f'{v:.4f}' for v in holm[:6]], ' BH', [f'{v:.4f}' for v in bh[:6]])
print(f'    BH for weight without the step-up minimum: {m14 * ps_sorted[3] / 4:.4f}; age gives {m14 * ps_sorted[4] / 5:.4f}')
assert names[:6] == ['height', 'hdl', 'cadmium', 'weight', 'age', 'dbp']
assert rhu(12 * ps_sorted[2], 3) == 0.383 and rhu(m14 * ps_sorted[2] / 3, 3) == 0.149
assert rhu(m14 * ps_sorted[3] / 4, 4) == 0.2025 and rhu(bh[3], 3) == 0.181 and rhu(bh[4], 3) == 0.181
sidak = 1 - 0.95 ** (1 / 14)
print(f'    per-test levels for 14 tests: Bonferroni {0.05 / 14:.6f}, Sidak {sidak:.6f}')
assert rhu(0.05 / 14, 6) == 0.003571 and rhu(sidak, 6) == 0.003657
assert rhu(1 - (1 - sidak) ** 14, 6) == 0.05

# Problem 2: the Monte Carlo error of the permutation p-value.
# SciPy 1.18.1 (_resampling.permutation_test): two-sided p = 2 * min(p_less, p_greater), each one-sided
# p = (count + 1) / (n_resamples + 1) when the test is not exact. Recompute both one-sided values with the
# same Generator seed (same relabelings) and check the doubling.
B = 99_999
stat_fn = lambda u, v, axis: np.mean(u, axis=axis) - np.mean(v, axis=axis)  # noqa: E731
one = {alt: stats.permutation_test((m15, w15), stat_fn, n_resamples=B, vectorized=True, alternative=alt,
                                   rng=np.random.default_rng(1)).pvalue for alt in ('less', 'greater')}
null_d = stats.permutation_test((m15, w15), stat_fn, n_resamples=B, vectorized=True,
                                rng=np.random.default_rng(1)).null_distribution
b_less = int(np.count_nonzero(null_d <= perm.statistic + abs(perm.statistic) * 100 * np.finfo(float).eps))
assert one['less'] == (b_less + 1) / (B + 1)
assert abs(perm.pvalue - 2 * min(one.values())) < 1e-15
p1 = min(one.values())
mc_se = 2 * math.sqrt(p1 * (1 - p1) / B)
n_splits = math.comb(30, 15)
gap = perm.pvalue - wt.pvalue
print(f'P2: one-sided p (less) {one["less"]:.4f}, (greater) {one["greater"]:.4f}; two-sided {perm.pvalue:.4f} = 2 x {p1:.4f}; '
      f'Monte Carlo SE {mc_se:.4f}; gap to Welch {gap:.4f} = {gap / mc_se:.2f} SE; C(30,15) = {n_splits:,}')
assert rhu(p1, 4) == 0.1675 and rhu(mc_se, 4) == 0.0024 and n_splits == 155_117_520
assert rhu(gap, 4) == 0.0033 and rhu(gap / mc_se, 1) == 1.4

# Problem 3: the power of Welch's test for 10 against 10, by formula
old_ = E[E.age_group == '60+'].sbp.to_numpy()
yng_ = E[E.age_group == '18-39'].sbp.to_numpy()
s1, s2 = old_.std(), yng_.std()
delta = old_.mean() - yng_.mean()
se_d = math.sqrt(s1 ** 2 / 10 + s2 ** 2 / 10)
df_w = (s1 ** 2 / 10 + s2 ** 2 / 10) ** 2 / ((s1 ** 2 / 10) ** 2 / 9 + (s2 ** 2 / 10) ** 2 / 9)
ncp = delta / se_d
tc = stats.t.ppf(0.975, df_w)
pow_nct = stats.nct.sf(tc, df_w, ncp) + stats.nct.cdf(-tc, df_w, ncp)
pow_z = stats.norm.sf(1.959963984540054 - ncp) + stats.norm.cdf(-1.959963984540054 - ncp)
print(f'P3: SDs {s1:.2f} and {s2:.2f}; difference {delta:.2f}; SE {se_d:.3f}; df {df_w:.2f}; ncp {ncp:.3f}; '
      f't critical {tc:.3f}; power noncentral t {pow_nct:.3f}; normal approximation {pow_z:.3f}; '
      f'simulated {ps.median_iqr(alt_share)[0]:.3f}')
assert rhu(s1, 2) == 20.93 and rhu(s2, 2) == 12.89 and rhu(delta, 2) == 21.73
assert rhu(se_d, 3) == 7.774 and rhu(df_w, 2) == 14.97 and rhu(ncp, 3) == 2.795 and rhu(tc, 3) == 2.132
assert rhu(pow_nct, 3) == 0.743 and rhu(pow_z, 3) == 0.798
n80 = next(k for k in range(2, 200) if (lambda se, dfk: stats.nct.sf(stats.t.ppf(0.975, dfk), dfk, delta / se))(
    math.sqrt(s1 ** 2 / k + s2 ** 2 / k),
    (s1 ** 2 / k + s2 ** 2 / k) ** 2 / ((s1 ** 2 / k) ** 2 / (k - 1) + (s2 ** 2 / k) ** 2 / (k - 1))) >= 0.8)
print(f'    smallest equal group size with power at least 0.80: {n80}')
assert n80 == 12
print('review pass: all assertions passed')
