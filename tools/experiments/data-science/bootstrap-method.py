"""Numbers for the Library article bootstrap-method.

1. Inclusion: probability that a given case appears in a bootstrap sample, 1 - (1 - 1/n)^n, for
   n = 5, 10, 25, 442; checked by drawing 10,000 bootstrap samples of 442 (seed 742).
2. Diabetes (dsdata.diabetes()): median BMI of the 442 patients; bootstrap SE and 95% percentile
   interval of the median from B = 2,000 resamples. Least-squares slope of progression on BMI:
   classical SE, pairs-bootstrap SE (B = 2,000), heteroskedasticity-robust (HC0) SE; percentile
   interval and the classical t interval. Monte Carlo spread of the bootstrap SE of the slope for
   B = 25, 50, 100, 200, 1,000 (200 repetitions each).
3. Checks by simulation, where the population is known: exponential population with mean 1.
   (a) Median of n = 25: the true SD of the sample median (200,000 samples) against bootstrap SEs
   (B = 1,000) from 1,000 samples. (b) Coverage of nominal 95% intervals for the mean, n = 10, 20,
   40, 80: t interval and bootstrap percentile interval (B = 2,000), 4,000 samples each; and for the
   median, n = 25 and 80, percentile interval. (c) The sample maximum of n = 50 uniform values:
   share of bootstrap maxima equal to the sample maximum.
4. Prediction error. (a) Simulation: x ~ U(0, 1), y = sin(5x) + N(0, 0.3^2), n = 40; cubic least
   squares and 1-nearest-neighbor regression. For 1,000 training sets (seed 742) and B = 200:
   training error, the naive bootstrap estimate (models fitted to bootstrap samples, tested on the
   whole training set), the leave-one-out bootstrap Err(1), the .632 and .632+ estimators, and
   10-fold CV, against the true conditional error Err_T. (b) The no-information example of Hastie
   et al. (2009, sec. 7.11): n = 50 in two equal classes, five standard normal inputs independent
   of the class, 1-nearest-neighbor classification; 200 data sets, B = 200.
   (c) Diabetes, linear regression on ten inputs, B = 200 bootstrap rounds: per-round OOB MSE (mean,
   SD, OOB set sizes), Err(1), the .632 estimate.
Writes data/bootstrap-method.json for tools/figures/bootstrap-method.py.

Run: python tools/experiments/data-science/bootstrap-method.py
"""
import os
import sys

import numpy as np
from numpy.polynomial import legendre as L
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

rng = np.random.default_rng(742)
X, y, names = diabetes()
n = len(y)
out = {}

print('=== 1. Inclusion probability ===')
for m in (5, 10, 25, 442):
    print(f'n = {m}: P(in sample) = {1 - (1 - 1 / m) ** m:.4f}')
idx = rng.integers(0, n, (10_000, n))
distinct = np.array([len(np.unique(r)) for r in idx]) / n
print(f'442: mean share of distinct cases in 10,000 resamples {distinct.mean():.4f} '
      f'(range {distinct.min():.4f}-{distinct.max():.4f}); e^-1 = {np.exp(-1):.4f}')
counts = np.bincount(idx[0], minlength=n)
print('first resample: cases appearing 0,1,2,3,4+ times:', [int(np.sum(counts == k)) for k in range(4)],
      int(np.sum(counts >= 4)))
out['incl'] = dict(share=distinct.mean(), counts0=[int(np.sum(counts == k)) for k in range(5)])

print('\n=== 2. Diabetes: median BMI, slope of progression on BMI ===')
bmi = X[:, 2]
B = 2000
bi = rng.integers(0, n, (B, n))
med = np.median(bmi)
bmed = np.median(bmi[bi], axis=1)
print(f'median BMI {med:.2f}; bootstrap SE {bmed.std(ddof=1):.3f}; 95% percentile interval '
      f'{np.percentile(bmed, 2.5):.2f}-{np.percentile(bmed, 97.5):.2f}; distinct bootstrap medians {len(np.unique(bmed))}')
A = np.column_stack([np.ones(n), bmi])
b = np.linalg.lstsq(A, y, rcond=None)[0]
e = y - A @ b
s2 = e @ e / (n - 2)
XtXi = np.linalg.inv(A.T @ A)
se_cl = np.sqrt(s2 * XtXi[1, 1])
meat = (A * e[:, None] ** 2).T @ A
se_hc0 = np.sqrt((XtXi @ meat @ XtXi)[1, 1])


def slope(ii):
    a, yy = bmi[ii], y[ii]
    ac = a - a.mean()
    return (ac * (yy - yy.mean())).sum() / (ac ** 2).sum()


bsl = np.array([slope(r) for r in bi])
t = stats.t.ppf(0.975, n - 2)
print(f'slope {b[1]:.3f}; classical SE {se_cl:.3f}; bootstrap SE {bsl.std(ddof=1):.3f}; HC0 SE {se_hc0:.3f}')
print(f'percentile interval {np.percentile(bsl, 2.5):.2f}-{np.percentile(bsl, 97.5):.2f}; '
      f't interval {b[1] - t * se_cl:.2f}-{b[1] + t * se_cl:.2f}; bias estimate {bsl.mean() - b[1]:+.3f}')
out['dia'] = dict(med=med, se_med=bmed.std(ddof=1), ci_med=[np.percentile(bmed, 2.5), np.percentile(bmed, 97.5)],
                  nmed=int(len(np.unique(bmed))), slope=b[1], se_cl=se_cl, se_boot=bsl.std(ddof=1), se_hc0=se_hc0,
                  ci_pct=[np.percentile(bsl, 2.5), np.percentile(bsl, 97.5)], ci_t=[b[1] - t * se_cl, b[1] + t * se_cl],
                  boot_slopes=bsl.tolist())
mc = {}
for Bm in (25, 50, 100, 200, 1000):
    ses = [np.std([slope(r) for r in rng.integers(0, n, (Bm, n))], ddof=1) for _ in range(200)]
    mc[Bm] = (float(np.mean(ses)), float(np.std(ses, ddof=1)))
    print(f'B = {Bm:4d}: bootstrap SE of the slope averages {mc[Bm][0]:.3f}, SD across repetitions {mc[Bm][1]:.3f} '
          f'({mc[Bm][1] / mc[Bm][0] * 100:.1f}%)')
out['mcB'] = mc

print('\n=== 3a. SE of the median, exponential population, n = 25 ===')
true_sd = np.median(rng.exponential(1, (200_000, 25)), axis=1).std(ddof=1)
bse = []
for r in range(1000):
    s = rng.exponential(1, 25)
    bse.append(np.median(s[rng.integers(0, 25, (1000, 25))], axis=1).std(ddof=1))
bse = np.array(bse)
print(f'true SD of the sample median {true_sd:.4f}; bootstrap SE: mean {bse.mean():.4f}, median {np.median(bse):.4f}, '
      f'10th-90th {np.percentile(bse, 10):.4f}-{np.percentile(bse, 90):.4f}')
out['medsim'] = dict(true=true_sd, mean=bse.mean(), median=float(np.median(bse)),
                     p10=float(np.percentile(bse, 10)), p90=float(np.percentile(bse, 90)), all=bse.tolist())

print('\n=== 3b. Coverage of 95% intervals, exponential population (mean 1, median ln 2) ===')
cov = {}
for m in (10, 20, 40, 80):
    ct = cp = 0
    R = 4000
    for r in range(R):
        s = rng.exponential(1, m)
        tq = stats.t.ppf(0.975, m - 1)
        se = s.std(ddof=1) / np.sqrt(m)
        ct += (s.mean() - tq * se <= 1 <= s.mean() + tq * se)
        bm = s[rng.integers(0, m, (2000, m))].mean(1)
        lo, hi = np.percentile(bm, [2.5, 97.5])
        cp += (lo <= 1 <= hi)
    cov[m] = (ct / R, cp / R)
    print(f'mean, n = {m:2d}: t interval {ct / R:.3f}, percentile interval {cp / R:.3f}')
covmed = {}
for m in (25, 80):
    c = 0
    R = 4000
    for r in range(R):
        s = rng.exponential(1, m)
        bm = np.median(s[rng.integers(0, m, (2000, m))], axis=1)
        lo, hi = np.percentile(bm, [2.5, 97.5])
        c += (lo <= np.log(2) <= hi)
    covmed[m] = c / R
    print(f'median, n = {m}: percentile interval {c / R:.3f}')
out['cov'] = dict(mean=cov, median=covmed)

print('\n=== 3c. The sample maximum ===')
s = rng.uniform(0, 1, 50)
bmax = s[rng.integers(0, 50, (10_000, 50))].max(1)
print(f'share of bootstrap maxima equal to the sample maximum: {np.mean(bmax == s.max()):.4f} '
      f'(1 - (1 - 1/50)^50 = {1 - 0.98 ** 50:.4f})')
out['max'] = dict(share=float(np.mean(bmax == s.max())), theory=1 - 0.98 ** 50)

print('\n=== 4a. Prediction error estimates, simulation ===')
SIG, NS, RS, BB = 0.3, 40, 1000, 200
grid = np.linspace(0, 1, 2001)
fg = np.sin(5 * grid)


def fit_predict(method, xtr, ytr, xev):
    if method == 'cubic':
        c = np.linalg.lstsq(L.legvander(2 * xtr - 1, 3), ytr, rcond=None)[0]
        return L.legvander(2 * xev - 1, 3) @ c
    return ytr[np.abs(xev[:, None] - xtr[None, :]).argmin(1)]


def boot_estimates(method, x, yy, B, rng):
    m = len(x)
    err = np.mean((fit_predict(method, x, yy, x) - yy) ** 2)
    loss_sum = np.zeros(m)
    loss_cnt = np.zeros(m)
    naive = []
    for _ in range(B):
        ii = rng.integers(0, m, m)
        p = fit_predict(method, x[ii], yy[ii], x)
        L_ = (p - yy) ** 2
        naive.append(L_.mean())
        oob = np.ones(m, bool)
        oob[ii] = False
        loss_sum[oob] += L_[oob]
        loss_cnt[oob] += 1
    ok = loss_cnt > 0
    err1 = np.mean(loss_sum[ok] / loss_cnt[ok])
    e632 = 0.368 * err + 0.632 * err1
    fit_all = fit_predict(method, x, yy, x)
    gamma = np.mean((yy[:, None] - fit_all[None, :]) ** 2)          # no-information error
    err1c = min(err1, gamma)
    R = (err1c - err) / (gamma - err) if (err1c > err and gamma > err) else 0.0
    w = 0.632 / (1 - 0.368 * R)
    e632p = (1 - w) * err + w * err1c
    return dict(train=err, naive=np.mean(naive), err1=err1, e632=e632, e632p=e632p)


def cv10(method, x, yy, rng):
    sq = np.empty(len(x))
    for f in np.array_split(rng.permutation(len(x)), 10):
        msk = np.ones(len(x), bool)
        msk[f] = False
        sq[f] = (fit_predict(method, x[msk], yy[msk], x[f]) - yy[f]) ** 2
    return sq.mean()


pe = {}
for method in ('cubic', '1nn'):
    rec = {k: [] for k in ('train', 'naive', 'err1', 'e632', 'e632p', 'cv10', 'ET')}
    for r in range(RS):
        x = rng.uniform(0, 1, NS)
        yy = np.sin(5 * x) + rng.normal(0, SIG, NS)
        est = boot_estimates(method, x, yy, BB, rng)
        for k, v in est.items():
            rec[k].append(v)
        rec['cv10'].append(cv10(method, x, yy, rng))
        rec['ET'].append(SIG ** 2 + np.mean((fit_predict(method, x, yy, grid) - fg) ** 2))
    rec = {k: np.array(v) for k, v in rec.items()}
    Err = rec['ET'].mean()
    print(f'{method}: expected error {Err:.4f}')
    pe[method] = dict(Err=Err)
    for k in ('train', 'naive', 'err1', 'e632', 'e632p', 'cv10'):
        v = rec[k]
        pe[method][k] = dict(mean=v.mean(), bias=v.mean() - Err, sd=v.std(ddof=1),
                             rms=float(np.sqrt(np.mean((v - rec['ET']) ** 2))))
        print(f'  {k:6s}: mean {v.mean():.4f}  bias {v.mean() - Err:+.4f}  SD {v.std(ddof=1):.4f}  '
              f'RMS diff from Err_T {pe[method][k]["rms"]:.4f}')
out['pe'] = pe

print('\n=== 4b. No-information 1-NN classification ===')
recs = {k: [] for k in ('train', 'naive', 'err1', 'e632', 'e632p')}
cls = np.repeat([0, 1], 25)
for r in range(200):
    Xc = rng.standard_normal((50, 5))
    err = 0.0
    loss_sum = np.zeros(50)
    loss_cnt = np.zeros(50)
    naive = []
    for _ in range(200):
        ii = rng.integers(0, 50, 50)
        d = ((Xc[:, None, :] - Xc[ii][None, :, :]) ** 2).sum(2)
        pred = cls[ii][d.argmin(1)]
        L_ = (pred != cls).astype(float)
        naive.append(L_.mean())
        oob = np.ones(50, bool)
        oob[ii] = False
        loss_sum[oob] += L_[oob]
        loss_cnt[oob] += 1
    ok = loss_cnt > 0
    err1 = np.mean(loss_sum[ok] / loss_cnt[ok])
    p1 = q1 = 0.5
    gamma = p1 * (1 - q1) + (1 - p1) * q1
    err1c = min(err1, gamma)
    R = (err1c - err) / (gamma - err) if err1c > err else 0.0
    w = 0.632 / (1 - 0.368 * R)
    for k, v in (('train', err), ('naive', np.mean(naive)), ('err1', err1), ('e632', 0.632 * err1),
                 ('e632p', (1 - w) * err + w * err1c)):
        recs[k].append(v)
for k, v in recs.items():
    print(f'  {k:6s}: mean {np.mean(v):.3f}')
out['noinfo'] = {k: float(np.mean(v)) for k, v in recs.items()}

print('\n=== 4c. Diabetes, linear regression on ten inputs, 200 bootstrap rounds ===')
A1 = np.column_stack([np.ones(n), X])
bfull = np.linalg.lstsq(A1, y, rcond=None)[0]
train = np.mean((A1 @ bfull - y) ** 2)
per_round, sizes = [], []
loss_sum = np.zeros(n)
loss_cnt = np.zeros(n)
for _ in range(200):
    ii = rng.integers(0, n, n)
    oob = np.ones(n, bool)
    oob[ii] = False
    bb = np.linalg.lstsq(A1[ii], y[ii], rcond=None)[0]
    L_ = (A1 @ bb - y) ** 2
    per_round.append(L_[oob].mean())
    sizes.append(int(oob.sum()))
    loss_sum[oob] += L_[oob]
    loss_cnt[oob] += 1
per_round = np.array(per_round)
err1 = np.mean(loss_sum / loss_cnt)
print(f'training MSE {train:.1f}; per-round OOB MSE mean {per_round.mean():.1f} SD {per_round.std(ddof=1):.1f} '
      f'2.5-97.5 pct {np.percentile(per_round, 2.5):.1f}-{np.percentile(per_round, 97.5):.1f}; '
      f'OOB sizes {min(sizes)}-{max(sizes)} (mean {np.mean(sizes):.1f})')
print(f'Err(1) {err1:.1f}; .632 estimate {0.368 * train + 0.632 * err1:.1f}; min OOB count per case {loss_cnt.min():.0f}')
out['dia_pe'] = dict(train=train, mean=per_round.mean(), sd=per_round.std(ddof=1), lo=np.percentile(per_round, 2.5),
                     hi=np.percentile(per_round, 97.5), smin=min(sizes), smax=max(sizes), smean=float(np.mean(sizes)),
                     err1=err1, e632=0.368 * train + 0.632 * err1)

save('bootstrap-method', out)

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact value (a Fraction, or the exact decimal expansion of a float)."""
    if isinstance(v, Fraction):
        v = Decimal(v.numerator) / Decimal(v.denominator)
    return float(Decimal(v).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: how often a case appears in a bootstrap sample of n = 442: Binomial(442, 1/442).
N442 = 442
pj = [math.comb(N442, j) * Fraction(1, N442) ** j * Fraction(N442 - 1, N442) ** (N442 - j) for j in range(4)]
exp_counts = [N442 * p_ for p_ in pj] + [N442 * (1 - sum(pj))]
print('Problem 1: expected numbers of patients appearing 0, 1, 2, 3, 4+ times: '
      + ', '.join(f'{float(c_):.1f}' for c_ in exp_counts) + '; first resample: 156, 179, 74, 21, 12')
assert [rnd(c_, 1) for c_ in exp_counts] == [162.4, 162.8, 81.4, 27.1, 8.3]
pois = [math.exp(-1) / math.factorial(j) for j in range(4)]
assert all(abs(float(pj[j]) - pois[j]) < 0.001 for j in range(4))
distinct = N442 * (1 - Fraction(N442 - 1, N442) ** N442)
print(f'  expected distinct patients {float(distinct):.1f}; Poisson(1) probabilities ' + ', '.join(f'{p_:.4f}' for p_ in pois))
assert rnd(distinct, 1) == 279.6
chi2 = math.fsum((o - float(e)) ** 2 / float(e) for o, e in zip([156, 179, 74, 21, 12], exp_counts))
print(f'  chi-squared of the first resample against the expected counts: {chi2:.2f} on 4 df, p = {stats.chi2.sf(chi2, 4):.2f}')
assert rnd(chi2, 2) == 5.52 and rnd(stats.chi2.sf(chi2, 4), 2) == 0.24

# Problem 2: Monte Carlo error of a bootstrap SE: relative SD about 1 / sqrt(2 (B - 1)) for normal replicates.
rel_obs = {B_: mc[B_][1] / mc[B_][0] for B_ in mc}     # the section's own relative SDs, unrounded
for B_, ob in rel_obs.items():
    th = 1 / math.sqrt(2 * (B_ - 1))
    print(f'Problem 2: B = {B_:4d}: 1/sqrt(2(B-1)) = {th:.4f}; observed {ob:.4f}; ratio - 1 = {ob / th - 1:+.3f}')
assert [rnd(v, 3) for v in rel_obs.values()] == [0.144, 0.107, 0.075, 0.049, 0.024]
max_rel = max(abs(ob / (1 / math.sqrt(2 * (B_ - 1))) - 1) for B_, ob in rel_obs.items())
print(f'  largest relative difference {max_rel:.3f}')
assert rnd(max_rel, 3) == 0.065 and rnd(0.024 * math.sqrt(2 * 999) - 1, 3) == 0.073
assert sum(ob >= 1 / math.sqrt(2 * (B_ - 1)) for B_, ob in rel_obs.items()) == 3   # unrounded: 50, 100, 1,000 above
assert rnd(1 / math.sqrt(398), 3) == 0.050
assert rnd(1 / math.sqrt(2 * 24), 3) == 0.144 and rnd(1 / math.sqrt(2 * 99), 3) == 0.071
assert rnd(1 / math.sqrt(2 * 999), 3) == 0.022 and rnd(1 / math.sqrt(2 * 199), 3) == 0.050
rs_mc = np.random.default_rng(742)
s_sim = rs_mc.normal(size=(20_000, 100)).std(1, ddof=1)
assert abs(s_sim.std() - 1 / math.sqrt(2 * 99)) < 0.002

# Problem 3: the bootstrap distribution of the maximum of n = 50 values does not depend on the data.
n50 = 50
pm = [Fraction(n50 - j, n50) ** n50 - Fraction(n50 - j - 1, n50) ** n50 for j in range(3)]
print('Problem 3: P*(max* = x_(n)), x_(n-1), x_(n-2): ' + ', '.join(f'{float(p_):.4f}' for p_ in pm)
      + f'; total {float(sum(pm)):.4f}')
assert rnd(pm[0], 4) == 0.6358 and rnd(pm[1], 4) == 0.2343 and rnd(pm[2], 4) == 0.0846
assert rnd(sum(pm), 4) == 0.9547
true_p = 1 - (1 - Fraction(1, 50)) ** 50        # P(n(1 - M) <= 1) for the true sampling distribution
print(f'  true P(n(1 - M) <= 1) = {float(true_p):.4f}; limit 1 - 1/e = {1 - math.exp(-1):.4f}; true P(M = 1) = 0')
assert rnd(true_p, 4) == 0.6358
print('review-pass asserts passed')

print('\n== Second-opinion pass (Nov 2026): headline numbers asserted')
# Exact SD of the median of 25 exponential(1) values: X_(13), variance sum_{k=13}^{25} 1/k^2 (Renyi).
exact_sd_med = math.sqrt(math.fsum(1 / k ** 2 for k in range(13, 26)))
print(f'exact SD of the sample median, n = 25 exponential: {exact_sd_med:.4f} (simulated {true_sd:.4f})')
assert rnd(exact_sd_med, 4) == 0.2019 and rnd(true_sd, 4) == 0.2014
assert out['medsim']['mean'] / exact_sd_med < 1.08 and out['medsim']['median'] / exact_sd_med < 1.08
d_ = out['dia']
assert rnd(d_['med'], 2) == 25.70 and rnd(d_['se_med'], 3) == 0.215 and d_['nmed'] == 34
assert [rnd(v, 2) for v in d_['ci_med']] == [25.35, 26.20]
assert rnd(d_['slope'], 3) == 10.233 and rnd(d_['se_cl'], 3) == 0.674 and rnd(d_['se_boot'], 3) == 0.607
assert rnd(d_['se_hc0'], 3) == 0.613 and [rnd(v, 2) for v in d_['ci_pct']] == [9.04, 11.44]
assert [rnd(v, 2) for v in d_['ci_t']] == [8.91, 11.56] and rnd(np.mean(d_['boot_slopes']) - d_['slope'], 3) == 0.024
assert out['incl']['counts0'][:4] == [156, 179, 74, 21] and rnd(out['incl']['share'], 4) == 0.6327
assert {B_: (rnd(m_, 3), rnd(s_, 3)) for B_, (m_, s_) in mc.items()} == {
    25: (0.615, 0.089), 50: (0.610, 0.065), 100: (0.617, 0.046), 200: (0.614, 0.030), 1000: (0.616, 0.015)}
assert {m_: (rnd(a_, 3), rnd(b_, 3)) for m_, (a_, b_) in cov.items()} == {
    10: (0.896, 0.854), 20: (0.919, 0.903), 40: (0.938, 0.933), 80: (0.940, 0.934)}
assert rnd(covmed[25], 3) == 0.952 and rnd(covmed[80], 3) == 0.946 and rnd(out['max']['share'], 3) == 0.632
page_pe = {'cubic': (0.1051, {'train': 0.0828, 'naive': 0.0941, 'err1': 0.1190, 'e632': 0.1056, 'e632p': 0.1060,
                              'cv10': 0.1060}),
           '1nn': (0.1844, {'train': 0.0000, 'naive': 0.0690, 'err1': 0.1900, 'e632': 0.1201, 'e632p': 0.1285,
                            'cv10': 0.1851})}
for meth, (Err_, rows_) in page_pe.items():
    assert rnd(pe[meth]['Err'], 4) == Err_
    for k_, v_ in rows_.items():
        assert rnd(pe[meth][k_]['mean'], 4) == v_, (meth, k_)
assert rnd(1 - pe['1nn']['e632']['mean'] / pe['1nn']['Err'], 2) == 0.35
assert rnd(1 - pe['1nn']['e632p']['mean'] / pe['1nn']['Err'], 2) == 0.30
ni = out['noinfo']
assert (rnd(ni['naive'], 3), rnd(ni['e632'], 3), rnd(ni['err1'], 3), rnd(ni['e632p'], 3)) == (0.184, 0.319, 0.505, 0.466)
dp = out['dia_pe']
assert (rnd(dp['train'], 1), rnd(dp['mean'], 1), rnd(dp['sd'], 1), rnd(dp['err1'], 1), rnd(dp['e632'], 1)) == (
    2859.7, 3081.3, 255.6, 3074.2, 2995.3)
assert (dp['smin'], dp['smax'], rnd(dp['smean'], 1)) == (140, 181, 162.9)
# Le Cam's bound for Bin(442, 1/442) against Poisson(1): n p^2 = 1/442.
assert rnd(1 / 442, 4) == 0.0023
print('second-opinion asserts passed')
