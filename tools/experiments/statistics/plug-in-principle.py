"""Numbers for the library article plug-in-principle (The Plug-In Principle and Why the Bootstrap Works).

Needs the system Python (NumPy, SciPy, pandas through rsdata/statdata). Runs in about 1 minute.

Data: the 5,146 NHANES 2017-2018 adults with a high-sensitivity C-reactive protein (CRP) value, treated as
a finite population F and sampled i.i.d. WITH replacement (rsdata.crp_population); the unit's running sample
of n = 30 (rsdata.running_sample, default_rng(20261118)); the HbA1c scores of roc-curves-for-diagnostic-tests.

1. The population and the running sample; the exact bootstrap mean and standard error of a mean.
2. Glivenko-Cantelli on CRP: sup |F_n - F| for n = 30 ... 6,400, 30 seeds (default_rng(1000 + s)),
   median and IQR, against the DKW bound with Massart's constant at 95%.
3. The bootstrap against the true sampling distribution: Kolmogorov distances for the root
   sqrt(n)(mean - mu) (bootstrap; normal with the plug-in SD) and for the studentized mean (bootstrap;
   standard normal; t with n - 1 df), n = 10, 30, 100, 400; true laws from 200,000 samples
   (default_rng(99)), bootstrap B = 10,000 per data set, 30 data sets (default_rng(1000 + s)).
4. Standard errors on the running sample: mean (exact and B = 2,000), median, log of the mean (delta
   method against the bootstrap); the true values from 200,000 samples.
5. The sample maximum: P*(max* = max) exactly and by 10,000 resamples; the truth for the population.
6. Worked problems: exact enumeration for three values; the bootstrap maximum; the plug-in AUC on a small
   exact case and on HbA1c; the DKW sample size.

Every number shown on the page is asserted below and checked against the article (pagecheck.Page).
Run: python tools/experiments/statistics/plug-in-principle.py
"""
import itertools
import math
import os
import sys
import time
from collections import Counter
from fractions import Fraction

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsdata as rs  # noqa: E402
from pagecheck import Page  # noqa: E402

t0 = time.time()
page = Page('plug-in-principle')
show = page.show
ROWS_MISSING = []


def check_row(row):
    """A table row built from computed values must appear on the page verbatim (reported at the end)."""
    if row not in (page.body or ''):
        ROWS_MISSING.append(row)
        print('  ROW NOT ON PAGE:', row)


def fsum_mean(v):
    return math.fsum(v) / len(v)


# ---------------------------------------------------------------- 1. population and running sample
pop = rs.crp_population()
N = len(pop)
mu = fsum_mean(pop)
sig = math.sqrt(math.fsum((pop - mu) ** 2) / N)
skew = math.fsum((pop - mu) ** 3) / N / sig ** 3
print(f'population: N {N}, mean {mu:.4f}, SD {sig:.4f}, skewness {skew:.3f}, median {np.median(pop)}, max {pop.max()}')
assert (N, round(mu, 2), round(sig, 2), round(skew, 2)) == (5146, 4.17, 8.20, 7.89)
assert float(np.median(pop)) == 1.94 and float(pop.max()) == 182.82 and int((pop == pop.max()).sum()) == 1
show('N', 5146, 0, near='adults')
show('mu', mu, 2, near='mean')
show('sigma', sig, 2, near='standard deviation')
show('skewness', skew, 2, near='skewness')
show('median', 1.94, 2, near='median')
show('max', 182.82, 2, near='largest')
big = pop > 50
n_big = int(big.sum())
share_big = math.fsum(pop[big]) / math.fsum(pop)
p_any = 1 - (1 - Fraction(n_big, N)) ** 30
print(f'adults above 50 mg/L: {n_big}; share of the total {share_big:.4f}; P(sample of 30 includes one) {float(p_any):.4f}')
assert n_big == 33
show('n above 50', n_big, 0, near='above 50')
show('share above 50 pct', 100 * share_big, 1, near='total CRP')
show('p any above 50', p_any, 3, near='at least one')

n = 30
x = rs.running_sample(n, pop=pop)
xbar = fsum_mean(x)
s = math.sqrt(math.fsum((x - xbar) ** 2) / (n - 1))
sh = math.sqrt(math.fsum((x - xbar) ** 2) / n)
skx = math.fsum((x - xbar) ** 3) / n / sh ** 3
print(f'running sample: mean {xbar:.4f}, s {s:.4f}, sigma-hat {sh:.4f}, median {np.median(x)}, max {x.max()}, '
      f'min {x.min()}, plug-in skewness {skx:.4f}')
print('sorted sample:', ', '.join(f'{v:.2f}' for v in np.sort(x)))
assert round(xbar, 3) == 5.678 and float(x.max()) == 44.63 and int((x == x.max()).sum()) == 1
show('xbar', xbar, 2, near='mean')
show('s', s, 2, near='standard deviation')
show('sigma-hat', sh, 3, near='sqrt{30}')
show('sample median', float(np.median(x)), 3, near='median')
show('sample max', 44.63, 2, near='largest')
show('sample skewness', skx, 2, near='skewness')

se_true = sig / math.sqrt(n)
se_boot = sh / math.sqrt(n)
se_s = s / math.sqrt(n)
print(f'SE of the mean: true sigma/sqrt(n) {se_true:.4f}; ideal bootstrap sigma-hat/sqrt(n) {se_boot:.4f}; '
      f's/sqrt(n) {se_s:.4f}; ratio sqrt((n-1)/n) {math.sqrt((n - 1) / n):.4f}')
show('true SE', se_true, 3)
show('bootstrap SE exact', se_boot, 3)
show('s/sqrt(n)', se_s, 3)
show('sqrt(29/30)', math.sqrt(29 / 30), 4)
show('plug-in median', float(np.sort(x)[14]), 2, near='fifteenth')
show('ratio delta', se_boot / xbar, 3, near='5.678')
show('2 phi(1)', 2 * stats.norm.pdf(1), 3, near='phi(1)')
nb = math.comb(2 * n - 1, n)
print(f'distinct bootstrap samples C(59, 30) = {nb:,} = {nb:.3e}')
show('C(59,30) mantissa', nb / 1e16, 2, near='10^{16}')

# ---------------------------------------------------------------- 2. Glivenko-Cantelli
vals = np.unique(pop)
ps = np.sort(pop)
F_at = np.searchsorted(ps, vals, 'right') / N
F_before = np.searchsorted(ps, vals, 'left') / N


def kolmogorov_to_pop(sample):
    """sup_x |F_n(x) - F(x)|: both are step functions jumping only at population values, so the
    supremum is attained at a value or just before one."""
    v = np.sort(sample)
    a = np.searchsorted(v, vals, 'right') / len(v)
    b = np.searchsorted(v, vals, 'left') / len(v)
    return max(np.abs(a - F_at).max(), np.abs(b - F_before).max())


print('\nGlivenko-Cantelli: n | median D_n [IQR] | sqrt(n) median | DKW 95% eps | seeds above eps')
gc = {}
for m in [30, 100, 400, 1600, 6400]:
    # separate seeds for each size (1,000 m + s), so that the 150 samples are independent, not nested
    d = [kolmogorov_to_pop(pop[np.random.default_rng(1000 * m + sd_).integers(0, N, m)]) for sd_ in range(30)]
    med, q1, q3 = np.percentile(d, [50, 25, 75])
    eps = math.sqrt(math.log(2 / 0.05) / (2 * m))
    above = sum(v > eps for v in d)
    gc[m] = (med, q1, q3, eps, above)
    print(f'{m:5d} | {med:.3f} [{q1:.3f}, {q3:.3f}] | {math.sqrt(m) * med:.2f} | {eps:.3f} | {above}')
    row = f'| {m:,} | {med:.3f} | {q1:.3f} to {q3:.3f} | {math.sqrt(m) * med:.2f} | {eps:.3f} |'
    print('  row:', row)
    check_row(row)
above_total = sum(v[4] for v in gc.values())
p_ge = 1 - stats.binom.cdf(above_total - 1, 150, 0.05)
print(f'samples beyond the DKW band: {above_total} of 150; P(Binomial(150, 0.05) >= {above_total}) = {p_ge:.3f}')
assert above_total == 12
page.text('above total', 'Twelve of the 150')
show('binom tail', p_ge, 3, near='12 or more')
r = [math.sqrt(m) * v[0] for m, v in gc.items()]
show('sqrt n med min', min(r), 2, near='stays between')
show('sqrt n med max', max(r), 2, near='stays between')

# ---------------------------------------------------------------- 3. bootstrap against the truth
M, B = 200_000, 10_000


def ks2(a, b):
    a, b = np.sort(a), np.sort(b)
    z = np.concatenate([a, b])
    return np.abs(np.searchsorted(a, z, 'right') / len(a) - np.searchsorted(b, z, 'right') / len(b)).max()


def ks1(a, cdf):
    a = np.sort(a)
    c = cdf(a)
    k = len(a)
    return max((np.arange(1, k + 1) / k - c).max(), (c - np.arange(k) / k).max())


print('\nKolmogorov distance to the true law (median over 30 data sets [IQR])')
truth_q = {}
dist = {}
for m in [10, 30, 100, 400]:
    g = np.random.default_rng(99)
    R = np.empty(M)
    T = np.empty(M)
    for k in range(0, M, 10_000):
        S = pop[g.integers(0, N, (10_000, m))]
        mm, ss = S.mean(1), S.std(1, ddof=1)
        R[k:k + 10_000] = math.sqrt(m) * (mm - mu)
        T[k:k + 10_000] = math.sqrt(m) * (mm - mu) / ss
    truth_q[m] = np.percentile(T, [2.5, 97.5])
    res = {k: [] for k in ('boot R', 'normal R', 'boot T', 'normal T', 't T')}
    for sd_ in range(30):
        gx = np.random.default_rng(1000 + sd_)
        xs = pop[gx.integers(0, N, m)]
        xb, shh = xs.mean(), xs.std()
        Xs = xs[gx.integers(0, m, (B, m))]
        ms, ss = Xs.mean(1), Xs.std(1, ddof=1)
        Rs = math.sqrt(m) * (ms - xb)
        Ts = np.where(ss > 0, math.sqrt(m) * (ms - xb) / np.where(ss > 0, ss, 1.0), 0.0)
        res['boot R'].append(ks2(Rs, R))
        res['normal R'].append(ks1(R, lambda v: stats.norm.cdf(v / shh)))
        res['boot T'].append(ks2(Ts, T))
        res['normal T'].append(ks1(T, stats.norm.cdf))
        res['t T'].append(ks1(T, lambda v: stats.t.cdf(v, m - 1)))
    dist[m] = {k: np.percentile(v, [50, 25, 75]) for k, v in res.items()}
    print(f'n {m:3d}: ' + '; '.join(f'{k} {v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]' for k, v in dist[m].items())
          + f'; true T 2.5% and 97.5% points {truth_q[m][0]:.2f}, {truth_q[m][1]:.2f}')
    row = f'| {m} | ' + ' | '.join(f'{dist[m][k][0]:.3f}' for k in ('boot R', 'normal R', 'boot T', 'normal T', 't T')) + ' |'
    print('  row:', row)
    check_row(row)
    if m != 100:                       # the page quotes the lower point at 10, 30, 400, the upper at 30
        show(f'T q025 n={m}', truth_q[m][0], 2)
    if m in (10, 400):
        show(f't q025 df={m-1}', stats.t.ppf(0.025, m - 1), 2, near='degrees of freedom')
    if m == 30:
        show(f'T q975 n={m}', truth_q[m][1], 2)
show('boot R IQR lo n=30', dist[30]['boot R'][1], 3, near='interquartile')
show('boot R IQR hi n=30', dist[30]['boot R'][2], 3, near='interquartile')
show('t 0.975 df 29', stats.t.ppf(0.975, 29), 2, near='distribution')
for m in [100, 400]:
    assert dist[m]['boot T'][0] < dist[m]['normal T'][0] / 2 and dist[m]['boot T'][0] < dist[m]['t T'][0] / 2

# ---------------------------------------------------------------- 4. standard errors on the running sample
g = np.random.default_rng(1)
idx = g.integers(0, n, (2000, n))
Xs = x[idx]
bm = Xs.mean(1)
bmed = np.median(Xs, 1)
blog = np.log(bm)
se_bm = bm.std(ddof=1)
se_bmed = bmed.std(ddof=1)
se_blog = blog.std(ddof=1)
delta_log = sh / (math.sqrt(n) * xbar)
med_sets, log_sets = [], []
for sd_ in range(7, 12):                 # five sets of 200,000 samples of 30 (seeds 7 to 11)
    S = pop[np.random.default_rng(sd_).integers(0, N, (200_000, n))]
    med_sets.append(float(np.median(S, 1).std()))
    log_sets.append(float(np.log(S.mean(1)).std()))
true_med_se = float(np.mean(med_sets))
true_log_se = float(np.mean(log_sets))
print(f'true SE of the median of 30, five sets of 200,000: {[round(v, 4) for v in med_sets]}; of log mean: '
      f'{[round(v, 4) for v in log_sets]}')
assert max(med_sets) - min(med_sets) < 0.01 and max(log_sets) - min(log_sets) < 0.005
# Monte Carlo spread of a B = 2,000 bootstrap SE of the running sample's mean (200 replications, seed 777)
gmc = np.random.default_rng(777)
reps = np.array([x[gmc.integers(0, n, (2000, n))].mean(1).std(ddof=1) for _ in range(200)])
mc_mean, mc_sd = float(reps.mean()), float(reps.std(ddof=1))
mc_low = float((reps <= se_bm).mean())
print(f'200 replications of B = 2,000: mean {mc_mean:.4f}, SD {mc_sd:.4f}; share at or below {se_bm:.4f}: {mc_low:.3f}')
show('mc mean', mc_mean, 3, near='replications')
show('mc sd', mc_sd, 2, near='replications')
show('mc low pct', 100 * mc_low, 0, near='replications')
print(f'\nrunning sample, B = 2,000 (default_rng(1)): SE mean {se_bm:.4f} (ideal {se_boot:.4f}); SE median {se_bmed:.4f} '
      f'(true {true_med_se:.4f}); SE log mean {se_blog:.4f}, delta method {delta_log:.4f} (true {true_log_se:.4f})')
show('boot SE mean B2000', se_bm, 3)
show('boot SE median', se_bmed, 3)
show('true SE median', true_med_se, 2, near='about')
show('med set min', min(med_sets), 3, near='seeds 7 to 11')
show('med set max', max(med_sets), 3, near='seeds 7 to 11')
show('boot SE log mean', se_blog, 3)
show('delta SE log mean', delta_log, 3)
show('true SE log mean', true_log_se, 3)

# ---------------------------------------------------------------- 5. the sample maximum
p_star = 1 - Fraction(n - 1, n) ** n
p_true = 1 - (1 - 1 / N) ** n
mc = (x[np.random.default_rng(2).integers(0, n, (10_000, n))].max(1) == x.max()).mean()
print(f'\nP*(max* = 44.63) = 1 - (29/30)^30 = {float(p_star):.4f}; 10,000 resamples {mc:.4f}; '
      f'P(sample of 30 contains the population maximum) = {p_true:.4f}; limit 1 - 1/e = {1 - math.exp(-1):.4f}')
show('p star max', p_star, 4)
show('p star max MC', mc, 4)
show('p true max', p_true, 4)
show('1-1/e', 1 - math.exp(-1), 4)

# ---------------------------------------------------------------- 6. worked problems
print('\n=== Worked problems ===')
three = [Fraction(str(v)) for v in x[:3]]
print('Problem 1: first three draws of the running sample:', [float(v) for v in three])
means = Counter()
for t in itertools.product(range(3), repeat=3):
    means[sum(three[i] for i in t) / 3] += 1
mean3 = sum(three) / 3
var_star = sum(c * (v - mean3) ** 2 for v, c in means.items()) / 27
sig2_3 = sum((v - mean3) ** 2 for v in three) / 3
assert var_star == sig2_3 / 3 and sum(c * v for v, c in means.items()) / 27 == mean3
for v, c in sorted(means.items()):
    print(f'  mean {float(v):.4f}: {c}/27')
print(f'  E* = {float(mean3):.4f}, Var* = {float(var_star):.4f} = sigma-hat^2/3 with sigma-hat^2 = {float(sig2_3):.4f}; '
      f'SE* {math.sqrt(var_star):.4f}')
for v in three:
    show('P1 value', v, 2, section='Worked problems')
for v in means:
    show('P1 mean', v, 2, section='Worked problems')
show('P1 mean3', mean3, 2, section='Worked problems')
for v in three:
    show('P1 dev', v - mean3, 2, section='Worked problems')
    show('P1 dev2', (v - mean3) ** 2, 4, section='Worked problems')
show('P1 var*', var_star, 4, section='Worked problems')
show('P1 sig2', sig2_3, 4, section='Worked problems')
show('P1 se*', math.sqrt(var_star), 3, section='Worked problems')

xs_sorted = sorted(Fraction(str(v)) for v in x)
p29 = Fraction(29, 30) ** 30 - Fraction(28, 30) ** 30
p_le_19 = Fraction(28, 30) ** 30
print(f'Problem 2: P*(max* = 44.63) {float(p_star):.4f}; P*(max* = 19.01) {float(p29):.4f}; '
      f'P*(max* <= 13.28) {float(p_le_19):.4f}; second largest {float(xs_sorted[-2])}, third {float(xs_sorted[-3])}')
assert float(xs_sorted[-2]) == 19.01 and float(xs_sorted[-3]) == 13.28
show('P2 p29', p29, 4, section='Worked problems')
show('P2 p<=', p_le_19, 4, section='Worked problems')

cases, non = [3, 5], [1, 3, 4]
pairs = [(1 if a > b else Fraction(1, 2) if a == b else 0) for a in cases for b in non]
auc_small = Fraction(sum(pairs), len(pairs))
print(f'Problem 3: AUC of cases {cases} vs non-cases {non} = {auc_small} = {float(auc_small):.4f}')
assert auc_small == Fraction(3, 4)
show('P3 auc small', auc_small, 2, section='Worked problems', near='4.5/6')
xa, ya = rs.hba1c_auc_data()
auc_h = rs.auc(xa, ya)
print(f'           HbA1c plug-in AUC {auc_h:.4f}')
show('AUC HbA1c', auc_h, 4, section='Worked problems')

n_dkw = math.log(2 / 0.05) / (2 * 0.05 ** 2)
print(f'Problem 4: DKW n >= ln(40)/(2 * 0.05^2) = {n_dkw:.2f}, so n = {math.ceil(n_dkw)}; ln 40 = {math.log(40):.4f}')
show('ln40', math.log(40), 4, section='Worked problems')
show('n dkw', n_dkw, 1, section='Worked problems')
show('n dkw ceil', math.ceil(n_dkw), 0, section='Worked problems', near='observations')

print(f'\n{time.time() - t0:.0f} s')
assert not ROWS_MISSING, f'{len(ROWS_MISSING)} table rows not on the page'
page.done()
