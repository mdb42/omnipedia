"""Numbers for the MTH 645 article paired-samples-t-test.

Part 1: Student's sleep data as a paired design: each drug's mean and SD, the correlation
  between the two drugs, the identity s_d^2 = s1^2 + s2^2 - 2 r s1 s2, the paired t test, the
  two-sided 95% interval and the one-sided 95% lower bound.
Part 2: the same data analyzed (wrongly) as two independent groups: pooled and Welch t.
Part 3: NHANES 2017-2018 adults with a first and a third systolic reading, as a population of
  pairs: reading 1 minus reading 3. One sample of 40 adults (seed 1) analyzed paired and unpaired.
Part 4: simulation from the NHANES pairs: power of the paired and the unpaired test at several
  n, and the Type I error of both when the population is shifted so that the mean difference
  is zero. 30 seeds x 10,000 samples, median and IQR.
Part 5: normal theory: power of the paired test against a two-sample test on independent
  groups of the same size, as the within-pair correlation varies (the cost of pairing when
  the correlation is small).
Writes data/paired-samples-t-test.json for the figure script.

Run: python tools/experiments/applied-statistics/paired-samples-t-test.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'paired-samples-t-test'
SEEDS = range(30)
REPS = 10_000
out = {}

print('=== Part 1: Student\'s sleep data, paired ===')
x1 = np.array([a for _, a, _ in sd.SLEEP])
x2 = np.array([b for _, _, b in sd.SLEEP])
d = sd.sleep_differences()
n = len(d)
m1, m2, s1, s2 = x1.mean(), x2.mean(), x1.std(ddof=1), x2.std(ddof=1)
r = np.corrcoef(x1, x2)[0, 1]
dbar, sdd = d.mean(), d.std(ddof=1)
print(f'drug 1: mean {m1:.3f}, SD {s1:.4f}; drug 2: mean {m2:.3f}, SD {s2:.4f}; r = {r:.4f}')
print(f'differences: mean {dbar:.3f}, SD {sdd:.4f}; s1^2 + s2^2 - 2 r s1 s2 = {s1**2:.4f} + {s2**2:.4f} '
      f'- 2({r:.4f})({s1:.4f})({s2:.4f}) = {s1**2 + s2**2 - 2*r*s1*s2:.4f} = s_d^2 = {sdd**2:.4f}')
print(f'if r were 0: sqrt(s1^2 + s2^2) = {math.sqrt(s1**2 + s2**2):.4f}')
se = sdd / math.sqrt(n)
tt = dbar / se
p2 = 2 * (1 - sd.t_cdf(abs(tt), n - 1))
t975, t95 = sd.t(0.975, n - 1), sd.t(0.95, n - 1)
print(f'SE = {se:.4f}, t = {tt:.3f}, df {n-1}, two-sided p = {p2:.5f}, one-sided p = {p2/2:.5f}')
print(f'95% CI: {dbar:.3f} +/- {t975:.4f} x {se:.4f} = [{dbar - t975*se:.3f}, {dbar + t975*se:.3f}]')
print(f'one-sided 95% lower bound: {dbar:.3f} - {t95:.4f} x {se:.4f} = {dbar - t95*se:.3f}')
out['sleep'] = dict(x1=x1.tolist(), x2=x2.tolist(), d=d.tolist())

print('\n=== Part 2: the sleep data treated as two independent groups ===')
sp2 = ((n - 1) * s1**2 + (n - 1) * s2**2) / (2 * n - 2)
se_p = math.sqrt(sp2 * (2 / n))
t_p = (m2 - m1) / se_p
p_p = 2 * (1 - sd.t_cdf(abs(t_p), 2 * n - 2))
c = sd.t(0.975, 2 * n - 2)
print(f'pooled: s_p^2 = {sp2:.4f}, s_p = {math.sqrt(sp2):.4f}, SE = {se_p:.4f}, t = {t_p:.3f}, df {2*n-2}, '
      f'p = {p_p:.4f}, 95% CI [{m2-m1 - c*se_p:.3f}, {m2-m1 + c*se_p:.3f}] (t crit {c:.4f})')
v1, v2 = s1**2 / n, s2**2 / n
nu = (v1 + v2) ** 2 / (v1**2 / (n - 1) + v2**2 / (n - 1))
t_w = (m2 - m1) / math.sqrt(v1 + v2)
p_w = 2 * (1 - sd.t_cdf(abs(t_w), nu))
print(f'Welch: t = {t_w:.3f}, nu = {nu:.2f}, p = {p_w:.4f}')
print(f'ratio of SEs, unpaired/paired: {se_p/se:.3f}')

print('\n=== Part 3: NHANES first and third systolic readings ===')
A = sd.nhanes_adults()
P = A.dropna(subset=['sbp1', 'sbp3'])
r1, r3 = P.sbp1.to_numpy(), P.sbp3.to_numpy()
dd = r1 - r3
N = len(dd)
rho = np.corrcoef(r1, r3)[0, 1]
print(f'adults with readings 1 and 3: {N} of {len(A)}; all readings even: '
      f'{bool(np.all(r1 % 2 == 0) and np.all(r3 % 2 == 0))}')
print(f'reading 1: mean {r1.mean():.2f}, SD {r1.std():.2f}; reading 3: mean {r3.mean():.2f}, SD {r3.std():.2f}; '
      f'correlation {rho:.4f}')
print(f'difference 1 - 3: mean {dd.mean():.3f}, SD {dd.std():.3f}; share positive {np.mean(dd > 0):.3f}, '
      f'zero {np.mean(dd == 0):.3f}, negative {np.mean(dd < 0):.3f}')
print(f'check: sqrt(s1^2 + s3^2 - 2 rho s1 s3) = '
      f'{math.sqrt(r1.var() + r3.var() - 2*rho*r1.std()*r3.std()):.3f}; without pairing sqrt(s1^2+s3^2) = '
      f'{math.sqrt(r1.var() + r3.var()):.3f}')
out['nhanes_pairs'] = dict(N=N, mean_d=dd.mean(), sd_d=dd.std(), rho=rho)

ns = 40
rng = np.random.default_rng(1)
idx = rng.choice(N, ns, replace=False)
a, b = r1[idx], r3[idx]
ds = a - b
db, sdd_s = ds.mean(), ds.std(ddof=1)
se_s = sdd_s / math.sqrt(ns)
t_s = db / se_s
p_s = 2 * (1 - sd.t_cdf(abs(t_s), ns - 1))
c = sd.t(0.975, ns - 1)
print(f'sample of {ns} (seed 1): mean reading 1 {a.mean():.2f} (SD {a.std(ddof=1):.2f}), reading 3 {b.mean():.2f} '
      f'(SD {b.std(ddof=1):.2f}), r = {np.corrcoef(a, b)[0, 1]:.4f}')
print(f'  paired: dbar = {db:.3f}, s_d = {sdd_s:.3f}, SE = {se_s:.4f}, t = {t_s:.3f}, df {ns-1}, p = {p_s:.4f}, '
      f'95% CI [{db - c*se_s:.3f}, {db + c*se_s:.3f}] (t crit {c:.4f})')
sp2s = (a.var(ddof=1) + b.var(ddof=1)) / 2
se_u = math.sqrt(sp2s * 2 / ns)
t_u = db / se_u
p_u = 2 * (1 - sd.t_cdf(abs(t_u), 2 * ns - 2))
c2 = sd.t(0.975, 2 * ns - 2)
print(f'  unpaired (pooled): s_p = {math.sqrt(sp2s):.3f}, SE = {se_u:.4f}, t = {t_u:.3f}, df {2*ns-2}, p = {p_u:.4f}, '
      f'95% CI [{db - c2*se_u:.3f}, {db + c2*se_u:.3f}]; SE ratio {se_u/se_s:.2f}')
out['sample40'] = dict(a=a.tolist(), b=b.tolist())


print('\n=== Part 4: simulation from the NHANES pairs ===')


def sim(r1v, r3v, k, seed0):
    res_p, res_u = [], []
    for seed in SEEDS:
        g = np.random.default_rng(seed0 + seed)
        ii = g.integers(0, len(r1v), (REPS, k))
        aa, bb = r1v[ii], r3v[ii]
        dd_ = aa - bb
        tp = dd_.mean(axis=1) / (dd_.std(axis=1, ddof=1) / math.sqrt(k))
        spv = (aa.var(axis=1, ddof=1) + bb.var(axis=1, ddof=1)) / 2
        tu = (aa.mean(axis=1) - bb.mean(axis=1)) / np.sqrt(spv * 2 / k)
        res_p.append(np.mean(np.abs(tp) > sd.t(0.975, k - 1)))
        res_u.append(np.mean(np.abs(tu) > sd.t(0.975, 2 * k - 2)))
    return sd.median_iqr(res_p), sd.median_iqr(res_u)


power = {}
for k in (25, 50, 100, 200, 400):
    (mp, q1p, q3p), (mu, q1u, q3u) = sim(r1, r3, k, 1000 + k)
    power[k] = (mp, mu)
    print(f'n = {k:3d} adults: power paired {mp:.4f} (IQR {q1p:.4f}-{q3p:.4f}); unpaired {mu:.4f} '
          f'(IQR {q1u:.4f}-{q3u:.4f})')
r1c = r1 - dd.mean()          # shift so that the population mean difference is exactly zero
for k in (25, 100):
    (mp, q1p, q3p), (mu, q1u, q3u) = sim(r1c, r3, k, 3000 + k)
    print(f'null true (reading 1 shifted by -{dd.mean():.3f}), n = {k}: Type I paired {mp:.4f} '
          f'(IQR {q1p:.4f}-{q3p:.4f}); unpaired {mu:.4f} (IQR {q1u:.4f}-{q3u:.4f})')
out['power'] = {str(k): v for k, v in power.items()}
# why the unpaired test never rejects: its statistic is (dbar)/(SE built from sqrt(s1^2 + s3^2)), but dbar
# actually varies with the SD of the paired differences, so the statistic's SD is about sd_d / sqrt(s1^2 + s3^2)
sd_tu = dd.std() / math.sqrt(r1.var() + r3.var())
print(f'unpaired t: SD across samples about {sd_tu:.3f}; under the null 1.96 is {1.96 / sd_tu:.1f} of its SDs away')
for k in (25, 400):
    ctr = dd.mean() / (math.sqrt(r1.var() + r3.var()) / math.sqrt(k))
    print(f'  n = {k}: center of the unpaired t about {ctr:.3f}; 1.96 is {(1.96 - ctr) / sd_tu:.1f} SDs away')

print('\n=== Part 5: normal theory, paired vs independent groups of the same size ===')


def paired_power(d_over_sigma, k, rho_, alpha=0.05):
    # differences have SD sigma sqrt(2(1 - rho))
    return sd.t_test_power(d_over_sigma / math.sqrt(2 * (1 - rho_)), k, alpha)


rows = []
for k, ds_ in ((10, 1.0), (30, 0.5)):
    ind = sd.two_sample_t_power(ds_, k, k, 0.05)
    print(f'n = {k} per condition, delta/sigma = {ds_}: two independent groups of {k}: power {ind:.4f}')
    for rho_ in (0.0, 0.05, 0.1, 0.2, 0.5, 0.8, 0.9):
        pp = paired_power(ds_, k, rho_)
        print(f'   rho = {rho_:.2f}: SD of differences = sigma x {math.sqrt(2*(1-rho_)):.4f}; paired power {pp:.4f}')
        rows.append((k, ds_, rho_, pp, ind))
    # break-even correlation
    lo, hi = 0.0, 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        if paired_power(ds_, k, mid) < ind:
            lo = mid
        else:
            hi = mid
    print(f'   break-even rho: {lo:.4f}')
rho_grid = np.linspace(-0.2, 0.95, 47)
out['rho_curve'] = dict(rho=rho_grid.tolist(), paired=[paired_power(1.0, 10, x) for x in rho_grid],
                        indep=sd.two_sample_t_power(1.0, 10, 10, 0.05))
sd.save(SLUG, out)
print('\n== Reference pass (Nov 2026)')
# Worked problem 1: saliva cotinine 12 and 24 hours after one cigarette (an exercise in the
# course text's chapter on the comparison of two means; seven subjects).
rp_c12 = np.array([73, 58, 67, 93, 33, 18, 147], float)
rp_c24 = np.array([24, 27, 49, 59, 0, 11, 43], float)
rp_d = rp_c12 - rp_c24
assert rp_d.tolist() == [49, 31, 18, 34, 33, 7, 104] and rp_d.sum() == 276
rp_n = len(rp_d)
rp_dbar, rp_sd = rp_d.mean(), rp_d.std(ddof=1)
rp_ss = ((rp_d - rp_dbar) ** 2).sum()
rp_se = rp_sd / math.sqrt(rp_n)
rp_t = rp_dbar / rp_se
rp_t95 = sd.t(0.95, rp_n - 1)
rp_p1 = 1 - sd.t_cdf(rp_t, rp_n - 1)
rp_lo = rp_dbar - rp_t95 * rp_se
print(f'cotinine: differences {rp_d.tolist()}, mean {rp_dbar:.4f}, sum of squared deviations {rp_ss:.2f}, '
      f's_d^2 {rp_sd ** 2:.2f}, s_d {rp_sd:.3f}, SE {rp_se:.3f}')
print(f'   t = {rp_t:.3f} on {rp_n - 1} df, one-sided p = {rp_p1:.4f}; t_(6,0.95) = {rp_t95:.4f}; '
      f'one-sided 95% lower bound {rp_lo:.2f}')
assert abs(rp_dbar - 39.4286) < 5e-5 and abs(rp_ss - 5913.71) < 0.01
assert abs(rp_sd ** 2 - 985.62) < 0.01 and abs(rp_sd - 31.395) < 1e-3 and abs(rp_se - 11.866) < 1e-3
assert abs(rp_t - 3.323) < 1e-3 and abs(rp_t95 - 1.9432) < 1e-4
assert abs(rp_lo - 16.37) < 0.01 and abs(rp_p1 - 0.0080) < 1e-4

rp_sq = np.round((rp_d - rp_dbar) ** 2, 2).tolist()
print('   squared deviations', rp_sq, '; t crit x SE =', round(rp_t95 * rp_se, 2), '; sign check (1/2)^7 =', 0.5 ** 7)
assert rp_sq == [91.61, 71.04, 459.18, 29.47, 41.33, 1051.61, 4169.47]
assert abs(rp_t95 * rp_se - 23.06) < 0.005 and abs(0.5 ** 7 - 0.0078) < 5e-5 and bool(np.all(rp_d > 0))
assert abs(math.sqrt(rp_n) - 2.6458) < 5e-5 and abs(round(rp_sd, 2) / round(math.sqrt(rp_n), 4) - 11.866) < 2e-3

# Worked problem 2: the same data, variance identity and the unpaired analysis.
rp_s1, rp_s2 = rp_c12.std(ddof=1), rp_c24.std(ddof=1)
rp_r = np.corrcoef(rp_c12, rp_c24)[0, 1]
rp_cov = ((rp_c12 - rp_c12.mean()) * (rp_c24 - rp_c24.mean())).sum() / (rp_n - 1)
print(f'   means {rp_c12.mean():.3f}, {rp_c24.mean():.3f}; s1^2 {rp_s1 ** 2:.2f}, s2^2 {rp_s2 ** 2:.2f}, '
      f'covariance {rp_cov:.2f}, r {rp_r:.4f}; s1^2 + s2^2 - 2 cov = {rp_s1 ** 2 + rp_s2 ** 2 - 2 * rp_cov:.2f}')
assert abs(rp_s1 ** 2 + rp_s2 ** 2 - 2 * rp_cov - rp_sd ** 2) < 1e-9
assert abs(rp_c12.mean() - 69.857) < 1e-3 and abs(rp_c24.mean() - 30.429) < 1e-3
assert abs(rp_s1 ** 2 - 1782.14) < 0.01 and abs(rp_s2 ** 2 - 445.95) < 0.01
assert abs(rp_cov - 621.24) < 0.01 and abs(rp_r - 0.6969) < 1e-4
rp_sp2 = (rp_s1 ** 2 + rp_s2 ** 2) / 2
rp_seu = math.sqrt(rp_sp2 * 2 / rp_n)
rp_tu = rp_dbar / rp_seu
rp_pu = 1 - sd.t_cdf(rp_tu, 2 * rp_n - 2)
rp_lou = rp_dbar - sd.t(0.95, 2 * rp_n - 2) * rp_seu
print(f'   pairing ignored: s_p^2 {rp_sp2:.2f}, SE {rp_seu:.3f}, t {rp_tu:.3f} on 12 df, one-sided p {rp_pu:.4f}, '
      f't_(12,0.95) {sd.t(0.95, 12):.4f}, lower bound {rp_lou:.2f}; SE ratio {rp_seu / rp_se:.3f}')
assert abs(rp_sp2 - 1114.05) < 0.01 and abs(rp_seu - 17.841) < 1e-3 and abs(rp_tu - 2.210) < 1e-3
assert abs(rp_pu - 0.0236) < 1e-4 and abs(sd.t(0.95, 12) - 1.7823) < 1e-4 and abs(rp_lou - 7.63) < 0.01
assert abs(rp_seu / rp_se - 1.504) < 1e-3

rp_pred = math.sqrt(1 - 2 * rp_cov / (rp_s1 ** 2 + rp_s2 ** 2))
print(f'   sqrt(s1^2 s2^2) = {math.sqrt(rp_s1 ** 2 * rp_s2 ** 2):.2f}; s_p^2 x 2/7 = {rp_sp2 * 2 / 7:.2f}; '
      f'predicted SE ratio {rp_pred:.4f} = 1/{1 / rp_pred:.3f}')
assert abs(math.sqrt(rp_s1 ** 2 * rp_s2 ** 2) - 891.49) < 0.005 and abs(rp_sp2 * 2 / 7 - 318.30) < 0.01
assert abs(round(rp_s1 ** 2, 2) + round(rp_s2 ** 2, 2) - round(2 * rp_cov, 2) - 985.61) < 1e-6 and abs(2 * rp_cov - 1242.48) < 0.005
assert abs(rp_pred - 0.665) < 1e-3 and abs(rp_pred - rp_se / rp_seu) < 1e-12

# Worked problem 3: Student's sleep data against a threshold of half an hour (one-sided).
rp_s = sd.sleep_differences()
rp_ses = rp_s.std(ddof=1) / math.sqrt(10)
rp_ts = (rp_s.mean() - 0.5) / rp_ses
rp_ps = 1 - sd.t_cdf(rp_ts, 9)
print(f'sleep, H0: delta = 0.5: t = (1.580 - 0.5)/{rp_ses:.4f} = {rp_ts:.3f}, one-sided p = {rp_ps:.4f}; '
      f'lower bound {rp_s.mean() - sd.t(0.95, 9) * rp_ses:.3f}')
assert abs(rp_ts - 2.777) < 1e-3 and abs(rp_ps - 0.0108) < 1e-4
assert abs(rp_s.mean() - sd.t(0.95, 9) * rp_ses - 0.867) < 1e-3

rp_t1 = (rp_s.mean() - 1.0) / rp_ses
print(f'   threshold 1 hour: t = {rp_t1:.3f} against t_(9,0.95) = {sd.t(0.95, 9):.4f}; sleep SE ratio paired/unpaired '
      f'{rp_ses / math.sqrt((np.var([a for _, a, _ in sd.SLEEP], ddof=1) + np.var([b for _, _, b in sd.SLEEP], ddof=1)) / 10):.3f}')
assert abs(rp_t1 - 1.491) < 1e-3 and abs(sd.t(0.95, 9) - 1.8331) < 1e-4 and abs(rp_ses - 0.38896) < 1e-5
assert abs(rp_ses / math.sqrt((np.var([a for _, a, _ in sd.SLEEP], ddof=1)
                               + np.var([b for _, _, b in sd.SLEEP], ddof=1)) / 10) - 0.458) < 1e-3

# The ratio of the true to the assumed standard error when pairing is ignored (NHANES pairs):
# sqrt(1 - 2 rho s1 s3 / (s1^2 + s3^2)).
rp_ratio = math.sqrt(1 - 2 * rho * r1.std() * r3.std() / (r1.var() + r3.var()))
print(f'NHANES pairs: true SE / unpaired SE = {rp_ratio:.4f} (5.629/27.58 = {dd.std() / math.sqrt(r1.var() + r3.var()):.4f})')
assert abs(rp_ratio - dd.std() / math.sqrt(r1.var() + r3.var())) < 1e-12 and abs(rp_ratio - 0.204) < 1e-3
print('reference pass: all assertions passed')
