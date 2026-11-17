"""Numbers for the MTH 645 article multiple-comparisons-and-bonferroni.

Part 1: the worked sample of one-way-anova (10 adults from each of four NHANES age groups, seed
  1): all six pairwise t statistics with s_W^2, unadjusted p, Bonferroni, Holm and Tukey adjusted
  p-values, the Bonferroni and Tukey critical differences, simultaneous 95% intervals.
Part 2: critical values for all pairwise comparisons, k = 2..8 groups of 10: unadjusted t,
  Bonferroni t, Tukey q / sqrt(2), Scheffe sqrt((k - 1) F).
Part 3: family-wise error rate under the complete null hypothesis (normal populations, n = 10
  per group, k = 2..8, 30 seeds x 10,000 samples): unadjusted pairwise tests, the F-protected
  version (Fisher's LSD), Bonferroni, Holm and Tukey.
Part 4: a partial null (k = 8: two clusters of four equal means): the F test no longer protects.
Part 5: power for the age-group design: normal populations with the NHANES means and a common SD,
  n = 10 per group; per-pair detection rates by method.
Writes data/multiple-comparisons-and-bonferroni.json for the figure script.

Run: python tools/experiments/applied-statistics/multiple-comparisons-and-bonferroni.py
(after one-way-anova.py, whose JSON holds the worked sample)
"""
import itertools
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'multiple-comparisons-and-bonferroni'
HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = range(30)
REPS = 10_000
NAMES = ['18-29', '30-44', '45-59', '60+']
out = {}

W = json.load(open(os.path.join(HERE, 'data', 'one-way-anova.json'), encoding='utf-8'))
S = [np.array(x) for x in W['worked']]


def holm_adjust(p):
    """Holm (1979) step-down adjusted p-values."""
    p = np.asarray(p)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


print('=== Part 1: worked sample, all pairwise comparisons ===')
k = len(S)
n_i = np.array([len(x) for x in S])
n = n_i.sum()
means = np.array([x.mean() for x in S])
sw2 = sum((len(x) - 1) * x.var(ddof=1) for x in S) / (n - k)
df = n - k
pairs = list(itertools.combinations(range(k), 2))
m = len(pairs)
alpha = 0.05
t_unadj = sd.t(1 - alpha / 2, df)
t_bonf = sd.t(1 - alpha / (2 * m), df)
q = sd.qtukey(1 - alpha, k, df)
print(f'k = {k}, n = {n}, df = {df}, s_W^2 = {sw2:.2f}, m = C({k},2) = {m}, alpha* = {alpha / m:.5f}')
print(f't_(36,0.975) = {t_unadj:.4f}; Bonferroni t_(36,1-0.05/12) = {t_bonf:.4f}; '
      f'q_(4,36,0.95) = {q:.4f}, q/sqrt2 = {q / math.sqrt(2):.4f}')
se = math.sqrt(sw2 * (1 / 10 + 1 / 10))
print(f'SE of each difference = sqrt(s_W^2 (1/10 + 1/10)) = {se:.4f}')
print(f'critical differences: unadjusted (LSD) {t_unadj * se:.3f}, Bonferroni {t_bonf * se:.3f}, '
      f'Tukey HSD q sqrt(s_W^2/n) = {q * math.sqrt(sw2 / 10):.3f}')
rows = []
for i, j in pairs:
    d = means[j] - means[i]
    tv = d / math.sqrt(sw2 * (1 / n_i[i] + 1 / n_i[j]))
    p = 2 * (1 - sd.t_cdf(abs(tv), df))
    ptk = 1 - sd.ptukey(abs(tv) * math.sqrt(2), k, df)
    rows.append(dict(pair=f'{NAMES[j]} vs {NAMES[i]}', d=d, t=tv, p=p, p_tukey=ptk,
                     ci_b=(d - t_bonf * se, d + t_bonf * se),
                     ci_t=(d - q / math.sqrt(2) * se, d + q / math.sqrt(2) * se),
                     ci_u=(d - t_unadj * se, d + t_unadj * se)))
holm = holm_adjust([r['p'] for r in rows])
order = np.argsort([r['p'] for r in rows])
for rank, idx in enumerate(order):
    rows[idx]['holm_threshold'] = alpha / (m - rank)
    rows[idx]['holm_rank'] = rank + 1
for r, h in zip(rows, holm):
    r['p_bonf'] = min(1.0, m * r['p'])
    r['p_holm'] = h
    print(f'{r["pair"]}: diff {r["d"]:.3f}, t {r["t"]:.3f}, p {r["p"]:.4f}, Bonferroni {r["p_bonf"]:.4f}, '
          f'Holm {r["p_holm"]:.4f} (rank {r["holm_rank"]}, threshold {r["holm_threshold"]:.4f}), '
          f'Tukey {r["p_tukey"]:.4f}')
    print(f'    95% intervals: unadjusted [{r["ci_u"][0]:.2f}, {r["ci_u"][1]:.2f}], '
          f'Bonferroni [{r["ci_b"][0]:.2f}, {r["ci_b"][1]:.2f}], Tukey [{r["ci_t"][0]:.2f}, {r["ci_t"][1]:.2f}]')
out['worked'] = rows

print('\n=== Part 2: critical values for all pairwise comparisons, n = 10 per group ===')
crit = []
for kk in range(2, 9):
    dfk = 10 * kk - kk
    mm = kk * (kk - 1) // 2
    row = dict(k=kk, m=mm, df=dfk, t=sd.t(0.975, dfk), bonf=sd.t(1 - 0.025 / mm, dfk),
               tukey=sd.qtukey(0.95, kk, dfk) / math.sqrt(2),
               scheffe=math.sqrt((kk - 1) * sd.f(0.95, kk - 1, dfk)))
    crit.append(row)
    print(f'k {kk}: m {mm}, df {dfk}: t {row["t"]:.3f}, Bonferroni {row["bonf"]:.3f}, '
          f'Tukey q/sqrt2 {row["tukey"]:.3f}, Scheffe {row["scheffe"]:.3f}; '
          f'Bonferroni/Tukey interval width ratio {row["bonf"] / row["tukey"]:.3f}')
out['crit'] = crit


def pairwise_t(X, nper):
    """X: (REPS, k, nper). Returns |t| for all pairs (REPS, m), s_W^2, F and the group means."""
    kk = X.shape[1]
    mns = X.mean(axis=2)
    v = X.var(axis=2, ddof=1)
    s2 = v.mean(axis=1)                      # equal n: s_W^2 is the mean of the s_i^2
    grand = mns.mean(axis=1)
    sb2 = nper * ((mns - grand[:, None]) ** 2).sum(axis=1) / (kk - 1)
    idx = list(itertools.combinations(range(kk), 2))
    a = np.array([i for i, _ in idx])
    b = np.array([j for _, j in idx])
    tt = np.abs(mns[:, a] - mns[:, b]) / np.sqrt(s2[:, None] * 2 / nper)
    return tt, s2, sb2 / s2, idx


def holm_reject(tt, dfk):
    """Holm step-down on |t| statistics: rejections, per sample, as a boolean array."""
    mm = tt.shape[1]
    # thresholds on |t| for p < alpha/(m - r): t_{df, 1 - alpha/(2(m - r))}
    thr = np.array([sd.t(1 - 0.05 / (2 * (mm - r)), dfk) for r in range(mm)])
    order = np.argsort(-tt, axis=1)
    sorted_t = np.take_along_axis(tt, order, axis=1)
    passed = np.cumprod(sorted_t > thr[None, :], axis=1).astype(bool)
    rej = np.zeros_like(tt, dtype=bool)
    np.put_along_axis(rej, order, passed, axis=1)
    return rej


print('\n=== Part 3: family-wise error rate under the complete null (normal, n = 10 per group) ===')
fwer = []
for kk in range(2, 9):
    dfk = 10 * kk - kk
    mm = kk * (kk - 1) // 2
    tu, tb = sd.t(0.975, dfk), sd.t(1 - 0.025 / mm, dfk)
    tq = sd.qtukey(0.95, kk, dfk) / math.sqrt(2)
    fc = sd.f(0.95, kk - 1, dfk)
    res = {key: [] for key in ('unadj', 'lsd', 'bonf', 'holm', 'tukey')}
    for seed in SEEDS:
        rr = np.random.default_rng(1000 * kk + seed)
        X = rr.normal(0, 1, (REPS, kk, 10))
        tt, s2, F, _ = pairwise_t(X, 10)
        mx = tt.max(axis=1)
        res['unadj'].append(sd.share(mx > tu))
        res['lsd'].append(sd.share((F > fc) & (mx > tu)))
        res['bonf'].append(sd.share(mx > tb))
        res['holm'].append(sd.share(holm_reject(tt, dfk).any(axis=1)))
        res['tukey'].append(sd.share(mx > tq))
    row = dict(k=kk, m=mm, indep=1 - 0.95 ** mm, **{key: sd.median_iqr(v)[0] for key, v in res.items()})
    fwer.append(row)
    print(f'k {kk} (m {mm}): 1-0.95^m {row["indep"]:.3f}; unadjusted {row["unadj"]:.3f}, '
          f'F-protected {row["lsd"]:.3f}, Bonferroni {row["bonf"]:.3f}, Holm {row["holm"]:.3f}, '
          f'Tukey {row["tukey"]:.3f}  (IQR Tukey {sd.median_iqr(res["tukey"])[1]:.3f}-'
          f'{sd.median_iqr(res["tukey"])[2]:.3f})')
out['fwer'] = fwer

print('\n=== Part 4: partial null, k = 8: means 0,0,0,0,3,3,3,3 (SD 1), n = 10 per group ===')
kk, dfk = 8, 72
mm = 28
mu = np.array([0, 0, 0, 0, 3, 3, 3, 3], float)
idx = list(itertools.combinations(range(kk), 2))
true_null = np.array([mu[i] == mu[j] for i, j in idx])
print(f'{true_null.sum()} of {mm} pairs have equal means')
tu, tb = sd.t(0.975, dfk), sd.t(1 - 0.025 / mm, dfk)
tq = sd.qtukey(0.95, kk, dfk) / math.sqrt(2)
fc = sd.f(0.95, kk - 1, dfk)
res = {key: [] for key in ('F', 'lsd', 'bonf', 'holm', 'tukey')}
for seed in SEEDS:
    rr = np.random.default_rng(9000 + seed)
    X = rr.normal(0, 1, (REPS, kk, 10)) + mu[None, :, None]
    tt, s2, F, _ = pairwise_t(X, 10)
    tn = tt[:, true_null]
    res['F'].append(sd.share(F > fc))
    res['lsd'].append(sd.share((F > fc) & (tn.max(axis=1) > tu)))
    res['bonf'].append(sd.share(tn.max(axis=1) > tb))
    res['holm'].append(sd.share(holm_reject(tt, dfk)[:, true_null].any(axis=1)))
    res['tukey'].append(sd.share(tn.max(axis=1) > tq))
print('F test rejects: {:.3f}; FWER over the 12 true nulls: F-protected LSD {:.3f}, Bonferroni {:.3f}, '
      'Holm {:.3f}, Tukey {:.3f}'.format(*[sd.median_iqr(res[x])[0] for x in ('F', 'lsd', 'bonf', 'holm', 'tukey')]))

print('\n=== Part 5: power for the age-group design (normal, NHANES means, common SD, n = 10) ===')
import statdata  # noqa: E402,F401
A = sd.nhanes_adults()
groups = [(18, 29), (30, 44), (45, 59), (60, 200)]
pops = [A[(A.age >= lo) & (A.age <= hi)].sbp.to_numpy() for lo, hi in groups]
mus = np.array([p.mean() for p in pops])
sigma = math.sqrt(np.mean([p.var() for p in pops]))
print(f'means {np.round(mus, 2).tolist()}, common sigma {sigma:.3f}')
kk, dfk, mm = 4, 36, 6
tu, tb = sd.t(0.975, dfk), sd.t(1 - 0.025 / mm, dfk)
tq = sd.qtukey(0.95, kk, dfk) / math.sqrt(2)
idx = list(itertools.combinations(range(4), 2))
res = {key: [] for key in ('unadj', 'bonf', 'holm', 'tukey')}
for seed in SEEDS:
    rr = np.random.default_rng(7000 + seed)
    X = rr.normal(0, sigma, (REPS, 4, 10)) + mus[None, :, None]
    tt, s2, F, _ = pairwise_t(X, 10)
    res['unadj'].append([sd.share(col) for col in (tt > tu).T])     # one share per pair
    res['bonf'].append([sd.share(col) for col in (tt > tb).T])
    res['holm'].append([sd.share(col) for col in holm_reject(tt, dfk).T])
    res['tukey'].append([sd.share(col) for col in (tt > tq).T])
power = []
for c, (i, j) in enumerate(idx):
    row = dict(pair=f'{NAMES[j]} vs {NAMES[i]}', diff=float(mus[j] - mus[i]),
               **{key: sd.median_iqr([v[c] for v in res[key]])[0] for key in res})
    power.append(row)
    print(f'{row["pair"]}: true difference {row["diff"]:.2f}; unadjusted {row["unadj"]:.3f}, '
          f'Bonferroni {row["bonf"]:.3f}, Holm {row["holm"]:.3f}, Tukey {row["tukey"]:.3f}')
avg = {key: sd.exact_mean([r[key] for r in power]) for key in res}
print('average over the six pairs: ' + ', '.join(f'{key} {v:.3f}' for key, v in avg.items()))
out['power'] = power

sd.save(SLUG, out)
print('\n== Reference pass (Nov 2026)')
# Uses k, n, n_i, means, sw2, se, rows and holm_adjust from Part 1 (the worked sample).
assert k == 4 and n == 40 and len(rows) == 6 and abs(sw2 - 166.20) < 0.005 and abs(se - 5.765) < 5e-4
# Independent tests each at alpha/m: family-wise error rate 1 - (1 - alpha/m)^m <= alpha.
# the independent-tests formula of the article: 1 - 0.95^6 = 0.265
assert abs(1 - (1 - alpha) ** len(rows) - 0.265) < 5e-4

# Scheffe: the largest squared contrast statistic is (k - 1) F, attained at c_i = n_i (xbar_i - xbar).
rp_grand = (n_i * means).sum() / n
rp_ssb = (n_i * (means - rp_grand) ** 2).sum()
rp_F = rp_ssb / (k - 1) / sw2
rp_c = n_i * (means - rp_grand)
assert abs(rp_c.sum()) < 1e-9
rp_tc2 = (rp_c * means).sum() ** 2 / (sw2 * (rp_c ** 2 / n_i).sum())
rp_g = np.random.default_rng(7)
rp_best = 0.0
for _ in range(20_000):
    rp_cc = rp_g.standard_normal(k)
    rp_cc -= rp_cc.mean()
    rp_best = max(rp_best, (rp_cc * means).sum() ** 2 / (sw2 * (rp_cc ** 2 / n_i).sum()))
print(f'worked sample: (k - 1) F = {(k - 1) * rp_F:.4f}; squared statistic of the contrast n_i(xbar_i - xbar) = '
      f'{rp_tc2:.4f}; largest over 20,000 random contrasts = {rp_best:.4f}')
assert abs(rp_tc2 - (k - 1) * rp_F) < 1e-9 and rp_best <= (k - 1) * rp_F + 1e-9

# Example: a significant F test with no significant pairwise difference. Four groups of 10 with
# sample means -0.5, -0.5, 0.5, 0.5 and s_W^2 = 1.
rp_mm = np.array([-0.5, -0.5, 0.5, 0.5])
rp_Fx = 10 * (rp_mm ** 2).sum() / 3 / 1.0
rp_px = 1 - sd.f_cdf(rp_Fx, 3, 36)
rp_hsd = sd.qtukey(0.95, 4, 36) * math.sqrt(1 / 10)
rp_bon = sd.t(1 - 0.05 / 12, 36) * math.sqrt(2 / 10)
rp_tmax = 1.0 / math.sqrt(2 / 10)
print(f'example: SSB = {10 * (rp_mm ** 2).sum():.1f}, F = {rp_Fx:.3f}, p = {rp_px:.4f} (critical {sd.f(0.95, 3, 36):.4f}); '
      f'largest difference 1.0, t = {rp_tmax:.3f}, unadjusted p = {2 * (1 - sd.t_cdf(rp_tmax, 36)):.4f}; HSD = {rp_hsd:.3f}; '
      f'Bonferroni critical difference {rp_bon:.3f}; Tukey p = {1 - sd.ptukey(rp_tmax * math.sqrt(2), 4, 36):.4f}; '
      f'Bonferroni p = {min(1, 6 * 2 * (1 - sd.t_cdf(rp_tmax, 36))):.4f}')
# the contrast (average of the first two) - (average of the last two)
rp_cv = np.array([0.5, 0.5, -0.5, -0.5])
rp_est = (rp_cv * rp_mm).sum()
rp_sec = math.sqrt(1.0 * (rp_cv ** 2 / 10).sum())
rp_sch = math.sqrt(3 * sd.f(0.95, 3, 36))
print(f'   contrast estimate {rp_est:.2f}, SE {rp_sec:.4f}, t = {rp_est / rp_sec:.3f}, Scheffe critical value {rp_sch:.4f}, '
      f'margin {rp_sch * rp_sec:.3f}')

# Worked problem 1: Bonferroni, Holm and Tukey-Kramer on the four smoking groups (data of an
# exercise in the course text's chapter on the analysis of variance; s_W^2 from one-way-anova).
rp_names = ['nonsmokers', 'current smokers', 'exsmokers', 'tobacco chewers']
rp_nn = np.array([269, 53, 28, 9], float)
rp_xb = np.array([115, 114, 118, 126], float)
rp_s = np.array([13.4, 10.1, 11.6, 12.2])
rp_dfw = int(rp_nn.sum()) - 4
rp_sw2 = ((rp_nn - 1) * rp_s ** 2).sum() / rp_dfw
rp_tb = sd.t(1 - 0.05 / 12, rp_dfw)
rp_q = sd.qtukey(0.95, 4, rp_dfw)
print(f'smoking groups: s_W^2 = {rp_sw2:.2f}, df {rp_dfw}; alpha* = {0.05 / 6:.5f}; t_(355,1-0.05/12) = {rp_tb:.4f}; '
      f't_(355,0.975) = {sd.t(0.975, rp_dfw):.4f}; q_(4,355,0.95) = {rp_q:.4f}, q/sqrt2 = {rp_q / math.sqrt(2):.4f}')
rp_rows = []
for rp_i, rp_j in itertools.combinations(range(4), 2):
    rp_dd = rp_xb[rp_j] - rp_xb[rp_i]
    rp_se = math.sqrt(rp_sw2 * (1 / rp_nn[rp_i] + 1 / rp_nn[rp_j]))
    rp_t = rp_dd / rp_se
    rp_p = 2 * (1 - sd.t_cdf(abs(rp_t), rp_dfw))
    rp_rows.append((rp_names[rp_j], rp_names[rp_i], rp_dd, rp_se, rp_t, rp_p,
                    1 - sd.ptukey(abs(rp_t) * math.sqrt(2), 4, rp_dfw)))
rp_holm = holm_adjust([r_[5] for r_ in rp_rows])
for r_, rp_h in sorted(zip(rp_rows, rp_holm), key=lambda z_: z_[0][5]):
    print(f'   {r_[0]} vs {r_[1]}: diff {r_[2]:.0f}, SE {r_[3]:.3f}, t {r_[4]:.3f}, p {r_[5]:.4f}, '
          f'Bonferroni {min(1, 6 * r_[5]):.4f}, Holm {rp_h:.4f}, Tukey-Kramer {r_[6]:.4f}; '
          f'Bonferroni interval [{r_[2] - rp_tb * r_[3]:.2f}, {r_[2] + rp_tb * r_[3]:.2f}]')

# Worked problem 2: a prespecified family of three (the oldest group against each other group).
rp_p3 = sorted(r_['p'] for r_ in rows if r_['pair'].startswith('60+'))
print(f'family of three: p-values {[round(x, 4) for x in rp_p3]}; Bonferroni threshold {0.05 / 3:.4f}; '
      f'adjusted {[round(min(1, 3 * x), 4) for x in rp_p3]}; Holm thresholds {0.05 / 3:.4f}, {0.05 / 2:.4f}, 0.05; '
      f'Holm adjusted {np.round(holm_adjust(rp_p3), 4).tolist()}; t_(36,1-0.05/6) = {sd.t(1 - 0.05 / 6, 36):.4f}; '
      f'critical difference {sd.t(1 - 0.05 / 6, 36) * se:.2f}; interval for 60+ vs 45-59: '
      f'[{15.100 - sd.t(1 - 0.05 / 6, 36) * se:.2f}, {15.100 + sd.t(1 - 0.05 / 6, 36) * se:.2f}]')

# Worked problem 3: Scheffe's interval for a contrast on the worked sample: the two younger groups'
# average minus the two older groups' average.
rp_cv = np.array([0.5, 0.5, -0.5, -0.5])
rp_est = (rp_cv * means).sum()
rp_sec = math.sqrt(sw2 * (rp_cv ** 2 / n_i).sum())
rp_sch = math.sqrt(3 * sd.f(0.95, 3, 36))
print(f'contrast: averages {(means[0] + means[1]) / 2:.3f} and {(means[2] + means[3]) / 2:.3f}, estimate {rp_est:.3f}, '
      f'SE = sqrt({sw2:.2f} x {(rp_cv ** 2 / n_i).sum():.2f}) = {rp_sec:.3f}, t = {rp_est / rp_sec:.3f}; '
      f'F_(3,36,0.95) = {sd.f(0.95, 3, 36):.4f}, Scheffe critical value {rp_sch:.4f}, margin {rp_sch * rp_sec:.2f}, '
      f'interval [{rp_est - rp_sch * rp_sec:.2f}, {rp_est + rp_sch * rp_sec:.2f}]; unadjusted p = '
      f'{2 * (1 - sd.t_cdf(abs(rp_est / rp_sec), 36)):.4f}; unadjusted interval '
      f'[{rp_est - sd.t(0.975, 36) * rp_sec:.2f}, {rp_est + sd.t(0.975, 36) * rp_sec:.2f}]')

# ---- assertions for every number the reference pass added to the article ----
assert abs((k - 1) * rp_F - 17.148) < 5e-4 and abs(rp_F - 5.716) < 5e-4
# the example of a significant F with no significant pair
assert abs(rp_Fx - 3.333) < 5e-4 and abs(rp_px - 0.030) < 5e-4 and abs(sd.f(0.95, 3, 36) - 2.8663) < 5e-5
assert abs(sd.qtukey(0.95, 4, 36) - 3.8088) < 5e-5 and abs(rp_hsd - 1.204) < 5e-4 and rp_hsd > 1.0
assert abs(sd.t(1 - 0.05 / 12, 36) - 2.7920) < 5e-5 and abs(rp_bon - 1.249) < 5e-4 and rp_bon > 1.0
assert abs(1 - sd.ptukey(rp_tmax * math.sqrt(2), 4, 36) - 0.133) < 5e-4
assert abs(min(1, 6 * 2 * (1 - sd.t_cdf(rp_tmax, 36))) - 0.190) < 5e-4
rp_cx = np.array([0.5, 0.5, -0.5, -0.5])
assert abs((rp_cx * rp_mm).sum() + 1.0) < 1e-12 and abs(math.sqrt((rp_cx ** 2 / 10).sum()) - 0.316) < 5e-4
assert abs(-1.0 / math.sqrt((rp_cx ** 2 / 10).sum()) + 3.162) < 5e-4 and abs(rp_sch - 2.932) < 5e-4
# power kept by each procedure in the table of 'What protection costs' (values printed in the article)
rp_big = max(power, key=lambda r_: r_['diff'])
rp_sml = min(power, key=lambda r_: r_['diff'])
print('   share of unadjusted power kept, largest difference:', [round(rp_big[key_] / rp_big['unadj'], 2) for key_ in ('bonf', 'holm', 'tukey')],
      '; smallest:', [round(rp_sml[key_] / rp_sml['unadj'], 2) for key_ in ('bonf', 'holm', 'tukey')])
assert all(0.72 < rp_big[key_] / rp_big['unadj'] < 0.78 for key_ in ('bonf', 'holm', 'tukey'))
assert all(0.23 < rp_sml[key_] / rp_sml['unadj'] < 0.35 for key_ in ('bonf', 'holm', 'tukey'))
# worked problem 1
assert abs(rp_sw2 - 164.09) < 0.005 and rp_dfw == 355 and round(alpha / len(rp_rows), 5) == 0.00833
assert abs(rp_tb - 2.6531) < 5e-5 and abs(sd.t(0.975, 355) - 1.9667) < 5e-5
assert abs(rp_q - 3.6504) < 5e-5 and abs(rp_q / math.sqrt(2) - 2.5812) < 5e-5 and abs(1 / rp_nn[3] + 1 / rp_nn[1] - 0.12998) < 5e-6
rp_sorted = sorted(zip(rp_rows, rp_holm), key=lambda z_: z_[0][5])
rp_expect = [(12, 4.618, 2.598, 0.0098, 0.0585), (11, 4.341, 2.534, 0.0117, 0.0702), (8, 4.908, 1.630, 0.1040, 0.6241),
             (4, 2.993, 1.337, 0.1822, 1.0), (3, 2.544, 1.179, 0.2390, 1.0), (-1, 1.925, -0.519, 0.6038, 1.0)]
for (r_, rp_h), e_ in zip(rp_sorted, rp_expect):
    assert r_[2] == e_[0] and abs(r_[3] - e_[1]) < 5e-4 and abs(r_[4] - e_[2]) < 5e-4 and abs(r_[5] - e_[3]) < 5e-5
    assert abs(min(1, 6 * r_[5]) - e_[4]) < 5e-5
assert rp_sorted[0][0][0] == 'tobacco chewers' and rp_sorted[0][0][1] == 'current smokers'
assert rp_sorted[0][0][5] > 0.05 / 6 and all(h_ > 0.05 for h_ in rp_holm)          # Bonferroni and Holm reject nothing
print(f'   Tukey-Kramer adjusted p, two largest: {rp_sorted[0][0][6]:.5f}, {rp_sorted[1][0][6]:.5f}')
assert round(rp_sorted[0][0][6], 3) == 0.048 and round(rp_sorted[1][0][6], 3) == 0.056
assert sum(abs(r_[4]) > rp_q / math.sqrt(2) for r_ in rp_rows) == 1 and sum(abs(r_[4]) > sd.t(0.975, 355) for r_ in rp_rows) == 2
assert abs(12 - rp_tb * rp_sorted[0][0][3] + 0.25) < 0.005 and abs(12 + rp_tb * rp_sorted[0][0][3] - 24.25) < 0.005
assert 4.3 <= min(r_[3] for r_ in rp_rows if r_[0] == 'tobacco chewers') and max(r_[3] for r_ in rp_rows) < 4.95
assert 1.9 <= min(r_[3] for r_ in rp_rows) and max(r_[3] for r_ in rp_rows if r_[0] != 'tobacco chewers') < 3.0
# worked problem 2
assert [round(x, 4) for x in rp_p3] == [0.0005, 0.0025, 0.0128] and all(x < 0.05 / 3 for x in rp_p3)
assert [round(min(1, 3 * x), 4) for x in rp_p3] == [0.0015, 0.0074, 0.0385]
assert np.round(holm_adjust(rp_p3), 4).tolist() == [0.0015, 0.0049, 0.0128]
assert rp_p3[0] <= 0.05 / 3 and rp_p3[1] <= 0.05 / 2 and rp_p3[2] <= 0.05
rp_c3 = sd.t(1 - 0.05 / 6, 36)
assert abs(rp_c3 - 2.5110) < 5e-5 and abs(se - 5.765) < 5e-4 and abs(rp_c3 * se - 14.48) < 0.005
rp_d43 = means[3] - means[2]
assert abs(rp_d43 - 15.100) < 5e-4 and abs(rp_d43 - rp_c3 * se - 0.62) < 0.005 and abs(rp_d43 + rp_c3 * se - 29.58) < 0.005
# worked problem 3
assert abs((means[0] + means[1]) / 2 - 109.917) < 5e-4 and abs((means[2] + means[3]) / 2 - 122.783) < 5e-4
assert abs(rp_est + 12.867) < 5e-4 and abs(sw2 * 0.1 - 16.620) < 5e-4 and abs(rp_sec - 4.077) < 5e-4
assert abs(rp_sch - 2.9324) < 5e-5 and abs(rp_sch * rp_sec - 11.95) < 0.005
assert abs(rp_est - rp_sch * rp_sec + 24.82) < 0.005 and abs(rp_est + rp_sch * rp_sec + 0.91) < 0.005
assert abs(rp_est / rp_sec + 3.156) < 5e-4 and abs(sd.t(0.975, 36) - 2.0281) < 5e-5
assert abs(rp_est - sd.t(0.975, 36) * rp_sec + 21.13) < 0.005 and abs(rp_est + sd.t(0.975, 36) * rp_sec + 4.60) < 0.005
assert abs(2 * (1 - sd.t_cdf(abs(rp_est / rp_sec), 36)) - 0.0032) < 5e-5
print('reference pass: all assertions passed')
