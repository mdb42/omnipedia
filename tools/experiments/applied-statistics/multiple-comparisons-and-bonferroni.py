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
        res['unadj'].append((mx > tu).mean())
        res['lsd'].append(((F > fc) & (mx > tu)).mean())
        res['bonf'].append((mx > tb).mean())
        res['holm'].append(holm_reject(tt, dfk).any(axis=1).mean())
        res['tukey'].append((mx > tq).mean())
    row = dict(k=kk, m=mm, indep=1 - 0.95 ** mm, **{key: float(np.median(v)) for key, v in res.items()})
    fwer.append(row)
    print(f'k {kk} (m {mm}): 1-0.95^m {row["indep"]:.3f}; unadjusted {row["unadj"]:.3f}, '
          f'F-protected {row["lsd"]:.3f}, Bonferroni {row["bonf"]:.3f}, Holm {row["holm"]:.3f}, '
          f'Tukey {row["tukey"]:.3f}  (IQR Tukey {np.percentile(res["tukey"], 25):.3f}-'
          f'{np.percentile(res["tukey"], 75):.3f})')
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
    res['F'].append((F > fc).mean())
    res['lsd'].append(((F > fc) & (tn.max(axis=1) > tu)).mean())
    res['bonf'].append((tn.max(axis=1) > tb).mean())
    res['holm'].append(holm_reject(tt, dfk)[:, true_null].any(axis=1).mean())
    res['tukey'].append((tn.max(axis=1) > tq).mean())
print('F test rejects: {:.3f}; FWER over the 12 true nulls: F-protected LSD {:.3f}, Bonferroni {:.3f}, '
      'Holm {:.3f}, Tukey {:.3f}'.format(*[float(np.median(res[x])) for x in ('F', 'lsd', 'bonf', 'holm', 'tukey')]))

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
    res['unadj'].append((tt > tu).mean(axis=0))
    res['bonf'].append((tt > tb).mean(axis=0))
    res['holm'].append(holm_reject(tt, dfk).mean(axis=0))
    res['tukey'].append((tt > tq).mean(axis=0))
power = []
for c, (i, j) in enumerate(idx):
    row = dict(pair=f'{NAMES[j]} vs {NAMES[i]}', diff=float(mus[j] - mus[i]),
               **{key: float(np.median([v[c] for v in res[key]])) for key in res})
    power.append(row)
    print(f'{row["pair"]}: true difference {row["diff"]:.2f}; unadjusted {row["unadj"]:.3f}, '
          f'Bonferroni {row["bonf"]:.3f}, Holm {row["holm"]:.3f}, Tukey {row["tukey"]:.3f}')
avg = {key: float(np.mean([r[key] for r in power])) for key in res}
print('average over the six pairs: ' + ', '.join(f'{key} {v:.3f}' for key, v in avg.items()))
out['power'] = power

sd.save(SLUG, out)
