"""Numbers for the library article bootstrap-confidence-intervals
(Bootstrap Confidence Intervals: Percentile, Basic, Studentized and BCa).

Needs the system Python (NumPy, SciPy, pandas through rsdata/statdata). The coverage experiment (section 3)
took 36 minutes (2,166 s) on the shared machine; `--reuse` skips it and reads data/bootstrap-confidence-intervals.json,
which a full run writes.

Data: the CRP population of the Resampling Methods unit (rsdata.crp_population, 5,146 NHANES 2017-2018 adults,
sampled i.i.d. with replacement), its running sample of 30 (default_rng(20261118)), and the HbA1c scores of the
115 cases and 1,860 non-cases of roc-curves-for-diagnostic-tests.

Conventions. Level 95%, alpha/2 = 0.025 in each tail. The Monte Carlo p-quantile of B replicates is the
ceil(pB)-th smallest (clamped to 1..B). BCa: z0 = Phi^{-1}(share of replicates below the estimate),
acceleration from the jackknife (Efron and Hastie 2016, eq. 11.40), which for the mean is the plug-in skewness
over 6 sqrt(n); endpoint levels Phi(z0 + (z0 + z_p)/(1 - a(z0 + z_p))).

1. The running sample: t, percentile, basic, studentized and BCa intervals (B = 2,000, default_rng(2026));
   the BCa constants; the same intervals from scipy.stats.bootstrap for comparison; the log scale.
2. The BCa model checked by simulation: under phi-hat = phi + (1 + a phi)(Z - z0) the BCa limits computed from
   the exact bootstrap distribution cover with the nominal probability.
3. Coverage on CRP: n = 10, 20, 50, 100, 200, 400; 30 runs (default_rng(10,000 n + run)) of 2,000 samples each,
   B = 2,000 resamples per sample; coverage, misses on each side, median length; median and IQR over runs.
4. The HbA1c AUC: DeLong interval; percentile, basic, BC and studentized (DeLong SE in each resample) from
   B = 2,000 resamples stratified by disease, 30 seeds (default_rng(seed)); median and IQR of the endpoints.
5. Worked problems.

Run: python tools/experiments/statistics/bootstrap-confidence-intervals.py [--reuse]
"""
import json
import math
import os
import sys
import time
from fractions import Fraction

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rsdata as rs  # noqa: E402
from pagecheck import Page  # noqa: E402

SLUG = 'bootstrap-confidence-intervals'
DATA = os.path.join(HERE, 'data', f'{SLUG}.json')
REUSE = '--reuse' in sys.argv
QUICK = '--quick' in sys.argv          # development only: one size, two runs, nothing saved
t0 = time.time()
page = Page(SLUG)
show = page.show
z = stats.norm.ppf
Phi = stats.norm.cdf
ALPHA = 0.05
B = 2000


def oq(sorted_vals, p):
    """Monte Carlo p-quantile: the ceil(pB)-th smallest of the sorted replicates (clamped to 1..B)."""
    k = min(max(math.ceil(p * len(sorted_vals)), 1), len(sorted_vals))
    return sorted_vals[k - 1]


def bca_levels(z0, a, ps=(ALPHA / 2, 1 - ALPHA / 2)):
    return [Phi(z0 + (z0 + z(p)) / (1 - a * (z0 + z(p)))) for p in ps]


# ---------------------------------------------------------------- 1. the running sample
pop = rs.crp_population()
N = len(pop)
mu = math.fsum(pop) / N
n = 30
x = rs.running_sample(n, pop=pop)
xb = math.fsum(x) / n
s = math.sqrt(math.fsum((x - xb) ** 2) / (n - 1))
se = s / math.sqrt(n)
sh = math.sqrt(math.fsum((x - xb) ** 2) / n)
gam = math.fsum((x - xb) ** 3) / n / sh ** 3
tq = stats.t.ppf(1 - ALPHA / 2, n - 1)
g = np.random.default_rng(2026)
Xs = x[g.integers(0, n, (B, n))]
ms = Xs.mean(1)
ss = Xs.std(1, ddof=1)
msort = np.sort(ms)
Tsort = np.sort((ms - xb) / (ss / math.sqrt(n)))
d = x - xb
a_jack = math.fsum(d ** 3) / (6 * math.fsum(d ** 2) ** 1.5)
assert abs(a_jack - gam / (6 * math.sqrt(n))) < 1e-12
p0 = Fraction(int((ms < xb).sum()), B)
assert int((ms == xb).sum()) == 0
z0 = z(float(p0))
lv = bca_levels(z0, a_jack)
ints = {
    't': (xb - tq * se, xb + tq * se),
    'percentile': (oq(msort, 0.025), oq(msort, 0.975)),
    'basic': (2 * xb - oq(msort, 0.975), 2 * xb - oq(msort, 0.025)),
    'studentized': (xb - oq(Tsort, 0.975) * se, xb - oq(Tsort, 0.025) * se),
    'BC': (oq(msort, Phi(2 * z0 + z(0.025))), oq(msort, Phi(2 * z0 + z(0.975)))),
    'BCa': (oq(msort, lv[0]), oq(msort, lv[1])),
}
print(f'running sample: mean {xb:.4f}, s {s:.4f}, SE {se:.4f}, t quantile {tq:.4f}, plug-in skewness {gam:.4f}')
print(f'bootstrap (B = 2,000, seed 2026): SE {ms.std(ddof=1):.4f}; 2.5% and 97.5% points of the means '
      f'{oq(msort, .025):.4f}, {oq(msort, .975):.4f}; of T* {oq(Tsort, .025):.4f}, {oq(Tsort, .975):.4f}')
print(f'BCa: share below {p0} = {float(p0):.4f}, z0 {z0:.4f}, a {a_jack:.4f}; levels {lv[0]:.4f}, {lv[1]:.4f} '
      f'(order statistics {math.ceil(lv[0] * B)} and {math.ceil(lv[1] * B)})')
for k, (lo, hi) in ints.items():
    print(f'  {k:12s} ({lo:.2f}, {hi:.2f})  length {hi - lo:.2f}  covers mu = {mu:.2f}: {lo <= mu <= hi}')
running = dict(ints=ints, z0=z0, a=a_jack, p0=float(p0), levels=lv,
               tq=(oq(Tsort, .025), oq(Tsort, .975)), mq=(oq(msort, .025), oq(msort, .975)))
# scipy for comparison (its own resamples)
for meth in ('percentile', 'basic', 'BCa'):
    r = stats.bootstrap((x,), np.mean, n_resamples=B, method=meth, rng=np.random.default_rng(2026))
    lo, hi = r.confidence_interval
    ours = ints[meth if meth != 'BCa' else 'BCa']
    print(f'  scipy {meth:10s} ({lo:.2f}, {hi:.2f})')
    assert abs(lo - ours[0]) < 0.35 and abs(hi - ours[1]) < 0.8
# log scale: percentile limits transform exactly; the studentized interval does not
lp = (math.log(ints['percentile'][0]), math.log(ints['percentile'][1]))
lms = np.log(ms)
lsort = np.sort(lms)
assert abs(oq(lsort, .025) - lp[0]) < 1e-12 and abs(oq(lsort, .975) - lp[1]) < 1e-12
se_log = se / xb
Tl = np.sort((lms - math.log(xb)) / (ss / math.sqrt(n) / ms))
stud_log = (math.log(xb) - oq(Tl, .975) * se_log, math.log(xb) - oq(Tl, .025) * se_log)
print(f'log scale: percentile ({lp[0]:.4f}, {lp[1]:.4f}) = log of ({ints["percentile"][0]:.2f}, {ints["percentile"][1]:.2f}); '
      f'studentized on the log scale with SE s/(sqrt(n) mean): ({stud_log[0]:.4f}, {stud_log[1]:.4f}), back-transformed '
      f'({math.exp(stud_log[0]):.2f}, {math.exp(stud_log[1]):.2f})')
running['stud_log'] = stud_log

# ---------------------------------------------------------------- 2. the BCa model, checked by simulation
print('\nBCa under its own model: coverage of the one-sided limits from 400,000 draws')
model_rows = []
for (a_m, z0_m, phi) in [(0.1, 0.1, 1.0), (0.1, -0.2, 3.0), (-0.05, 0.15, 2.0)]:
    gz = np.random.default_rng(5)
    Z = gz.standard_normal(400_000)
    sig = 1 + a_m * phi
    phat = phi + sig * (Z - z0_m)
    keep = 1 + a_m * phat > 0
    cov = []
    for p in (0.025, 0.975):
        w = z0_m + z(p)
        # the exact bootstrap distribution at phi-hat is phi-hat + (1 + a phi-hat)(Z* - z0); its quantile at
        # level beta = Phi(z0 + w/(1 - a w)) is phi-hat + (1 + a phi-hat)(z0 + w/(1 - a w) - z0)
        beta_z = z0_m + w / (1 - a_m * w)
        lim = phat + (1 + a_m * phat) * (beta_z - z0_m)
        cov.append(float(np.mean(phi < lim[keep])))
    model_rows.append((a_m, z0_m, phi, cov, float(keep.mean())))
    print(f'  a {a_m}, z0 {z0_m}, phi {phi}: P(phi < limit at 0.025) {cov[0]:.4f}, at 0.975 {cov[1]:.4f}; '
          f'share with 1 + a phi-hat > 0: {keep.mean():.5f}')
    assert abs(cov[0] - 0.025) < 0.002 and abs(cov[1] - 0.975) < 0.002

# ---------------------------------------------------------------- 3. coverage on CRP
METHODS = ['t', 'percentile', 'basic', 'studentized', 'BCa']
SIZES = [10, 20, 50, 100, 200, 400]
R = 2000


def coverage_run(m, run):
    gq = np.random.default_rng(10_000 * m + run)
    hits = {k: [0, 0, 0] for k in METHODS}
    lens = {k: [] for k in METHODS}
    tqm = stats.t.ppf(1 - ALPHA / 2, m - 1)
    CH = min(200, 4_000_000 // (B * m))
    assert R % CH == 0
    for _ in range(R // CH):
        X = pop[gq.integers(0, N, (CH, m))]
        xbar = X.mean(1)
        sm = X.std(1, ddof=1)
        sem = sm / math.sqrt(m)
        idx = gq.integers(0, m, (CH, B, m))
        XS = np.take_along_axis(X[:, None, :], idx, 2)
        mm = XS.mean(2)
        sd_ = XS.std(2, ddof=1)
        srt = np.sort(mm, 1)
        diff = mm - xbar[:, None]
        with np.errstate(divide='ignore', invalid='ignore'):
            Ts = np.where(sd_ > 0, diff / (sd_ / math.sqrt(m)), np.where(diff > 0, np.inf, np.where(diff < 0, -np.inf, 0.0)))
        Tsrt = np.sort(Ts, 1)
        k_lo, k_hi = math.ceil(0.025 * B) - 1, math.ceil(0.975 * B) - 1
        dev = X - xbar[:, None]
        am = (dev ** 3).sum(1) / (6 * ((dev ** 2).sum(1)) ** 1.5)
        pz = (mm < xbar[:, None]).mean(1)
        pz = np.clip(pz, 1 / (2 * B), 1 - 1 / (2 * B))
        zz = z(pz)
        b_lo = Phi(zz + (zz + z(0.025)) / (1 - am * (zz + z(0.025))))
        b_hi = Phi(zz + (zz + z(0.975)) / (1 - am * (zz + z(0.975))))
        kb_lo = np.clip(np.ceil(b_lo * B).astype(int), 1, B) - 1
        kb_hi = np.clip(np.ceil(b_hi * B).astype(int), 1, B) - 1
        rows = np.arange(CH)
        lims = {
            't': (xbar - tqm * sem, xbar + tqm * sem),
            'percentile': (srt[:, k_lo], srt[:, k_hi]),
            'basic': (2 * xbar - srt[:, k_hi], 2 * xbar - srt[:, k_lo]),
            'studentized': (xbar - Tsrt[:, k_hi] * sem, xbar - Tsrt[:, k_lo] * sem),
            'BCa': (srt[rows, kb_lo], srt[rows, kb_hi]),
        }
        for k, (lo, hi) in lims.items():
            hits[k][0] += int(((lo <= mu) & (mu <= hi)).sum())
            hits[k][1] += int((mu < lo).sum())
            hits[k][2] += int((mu > hi).sum())
            lens[k].append(hi - lo)
    return {k: dict(cover=hits[k][0], low=hits[k][1], high=hits[k][2],
                    median_length=float(np.median(np.concatenate(lens[k])))) for k in METHODS}


if REUSE:
    saved = json.load(open(DATA))
    cover = {int(k): v for k, v in saved['coverage'].items()}
else:
    cover = {}
    for m in SIZES:
        cover[m] = [coverage_run(m, run) for run in range(2 if QUICK else 30)]
        if QUICK:
            break
        print(f'  n = {m} done, {time.time() - t0:.0f} s', flush=True)


def med_iqr_share(counts):
    vals = [rs.share(c, R) for c in counts]
    return rs.median_iqr(vals)


print('\nCoverage of nominal 95% intervals for the CRP mean (median over 30 runs of 2,000 samples [IQR]); '
      'misses below (mu < lower) and above (mu > upper); median length')
cov_table = {}
for m in cover:
    for k in METHODS:
        c = med_iqr_share([r[k]['cover'] for r in cover[m]])
        lo = med_iqr_share([r[k]['low'] for r in cover[m]])
        hi = med_iqr_share([r[k]['high'] for r in cover[m]])
        ln = float(np.median([r[k]['median_length'] for r in cover[m]]))
        cov_table[(m, k)] = (c, lo, hi, ln)
        print(f'  n {m:3d} {k:12s} {c[0]:.3f} [{c[1]:.3f}, {c[2]:.3f}]  mu below lower {lo[0]:.3f}  '
              f'mu above upper {hi[0]:.3f}  length {ln:.2f}')

# ---------------------------------------------------------------- 4. the HbA1c AUC
xa, ya = rs.hba1c_auc_data()
A = rs.auc(xa, ya)
se_d = rs.delong_se(xa, ya)
print(f'\nHbA1c AUC {A:.4f}, DeLong SE {se_d:.4f}, interval ({A - 1.96 * se_d:.3f}, {A + 1.96 * se_d:.3f})')
auc_rows = []
for seed in range(3 if QUICK else 30):
    ga = np.random.default_rng(seed)
    As = np.empty(B)
    Ss = np.empty(B)
    for b in range(B):
        xs = xa[ga.integers(0, len(xa), len(xa))]
        ys = ya[ga.integers(0, len(ya), len(ya))]
        As[b] = rs.auc(xs, ys)
        Ss[b] = rs.delong_se(xs, ys)
    srt = np.sort(As)
    Tt = np.sort((As - A) / Ss)
    pz = (As < A).mean()
    zz = z(pz)
    auc_rows.append([oq(srt, .025), oq(srt, .975), 2 * A - oq(srt, .975), 2 * A - oq(srt, .025),
                     oq(srt, Phi(2 * zz + z(.025))), oq(srt, Phi(2 * zz + z(.975))),
                     A - oq(Tt, .975) * se_d, A - oq(Tt, .025) * se_d, zz, As.std(ddof=1), float((As == A).mean())])
ar = np.array(auc_rows)
auc_med = np.median(ar, 0)
auc_q1, auc_q3 = np.percentile(ar, 25, 0), np.percentile(ar, 75, 0)
names = ['percentile lo', 'percentile hi', 'basic lo', 'basic hi', 'BC lo', 'BC hi', 'studentized lo',
         'studentized hi', 'z0', 'bootstrap SE', 'share tied']
for k, nm in enumerate(names):
    print(f'  {nm:15s} median {auc_med[k]:.4f} [{auc_q1[k]:.4f}, {auc_q3[k]:.4f}]')

if not REUSE and not QUICK:
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    json.dump({'coverage': {str(k): v for k, v in cover.items()}}, open(DATA, 'w'), indent=0)

# ---------------------------------------------------------------- 5. worked problems
print('\n=== Worked problems ===')
three = [Fraction(str(v)) for v in x[:3]]
m3 = sum(three) / 3
loo = [(sum(three) - v) / 2 for v in three]
dif = [m3 - v for v in loo]
a3 = float(sum(v ** 3 for v in dif)) / (6 * float(sum(v ** 2 for v in dif)) ** 1.5)
sh3 = math.sqrt(float(sum((v - m3) ** 2 for v in three) / 3))
g3 = float(sum((v - m3) ** 3 for v in three) / 3) / sh3 ** 3
print(f'P2: values {[float(v) for v in three]}, leave-one-out means {[float(v) for v in loo]}, '
      f'differences {[float(v) for v in dif]}; sum of cubes {float(sum(v ** 3 for v in dif)):.4f}, '
      f'sum of squares {float(sum(v ** 2 for v in dif)):.4f}; a = {a3:.4f}; skewness {g3:.4f}, /(6 sqrt 3) = {g3 / (6 * math.sqrt(3)):.4f}')
assert abs(a3 - g3 / (6 * math.sqrt(3))) < 1e-12
se_z0 = math.sqrt(0.25 / B) / stats.norm.pdf(0)
print(f'P3: Monte Carlo SE of z0 at p0 = 1/2: sqrt(1/4 / {B}) / phi(0) = {se_z0:.4f}; 1.2533 / sqrt(B) with '
      f'sqrt(pi/2) = {math.sqrt(math.pi / 2):.4f}')
p3 = {}
for dz in (-se_z0, se_z0):
    lv3 = bca_levels(z0 + dz, a_jack)
    p3[dz > 0] = (lv3, oq(msort, lv3[0]), oq(msort, lv3[1]))
    print(f'    z0 = {z0 + dz:.4f}: levels {lv3[0]:.4f}, {lv3[1]:.4f} -> order statistics {math.ceil(lv3[0] * B)}, '
          f'{math.ceil(lv3[1] * B)} -> BCa ({oq(msort, lv3[0]):.2f}, {oq(msort, lv3[1]):.2f})')

print(f'\n{time.time() - t0:.0f} s')

# ---------------------------------------------------------------- page checks
# opening and running sample
show('xbar', xb, 2, near='mean')
show('se', se, 3, near='sqrt{30}')
show('t lo', ints['t'][0], 2, near='$t$ interval')
show('t hi', ints['t'][1], 2, near='$t$ interval')
for k in ('percentile', 'basic', 'studentized', 'BCa', 'BC'):
    for v in ints[k]:
        show(f'{k} limit', v, 2)
show('mean q025', running['mq'][0], 2, near='2.5%')
show('mean q975', running['mq'][1], 2, near='97.5%')
show('T* q025', running['tq'][0], 2, near='T^*')
show('T* q975', running['tq'][1], 2, near='T^*')
show('t table', tq, 3, near='29 degrees')
show('stud above', ints['studentized'][1] - xb, 2, near='above')
show('stud below', xb - ints['studentized'][0], 2, near='below')
show('log stud lo', math.exp(stud_log[0]), 2, near='log scale')
show('log stud hi', math.exp(stud_log[1]), 2, near='log scale')
show('n below', int((ms < xb).sum()), 0, near='bootstrap means')
show('p0', p0, 2, near='share')
show('z0', z0, 4)
show('a', a_jack, 4)
show('gamma', gam, 4)
show('lv lo', lv[0], 4)
show('lv hi', lv[1], 4)
show('k lo', math.ceil(lv[0] * B), 0, near='141st')
show('k hi', math.ceil(lv[1] * B), 0, near='1,993rd')
show('BC lo level', Phi(2 * z0 + z(0.025)), 4, section='Worked problems')
show('BC hi level', Phi(2 * z0 + z(0.975)), 4, section='Worked problems')
show('above share pct', 100 * (1 - lv[1]), 2, near='seven replicates')
w1, w2 = z0 + z(0.025), z0 + z(0.975)
for v in (z0, z(0.975), w1, 1 - a_jack * w1, z0 + w1 / (1 - a_jack * w1), w2, 1 - a_jack * w2, z0 + w2 / (1 - a_jack * w2), a_jack):
    show('P1 five places', abs(v), 5, section='Worked problems')
# BCa model check
for (a_m, z0_m, phi, covs, kp) in model_rows:
    show('model cov lo pct', 100 * covs[0], 2, near='seed 5')
    show('model cov hi pct', 100 * covs[1], 2, near='seed 5')
# log scale
show('log perc lo', lp[0], 4, section='Worked problems')
show('log perc hi', lp[1], 4, section='Worked problems')
show('log stud lo', stud_log[0], 4, section='Worked problems')
show('log stud hi', stud_log[1], 4, section='Worked problems')
# worked problem 2
for v in loo + dif:
    page.text('P2 jack', f'{float(abs(v)):g}', section='Worked problems')
show('P2 cubes', sum(v ** 3 for v in dif), 4, section='Worked problems')
show('P2 squares', sum(v ** 2 for v in dif), 4, section='Worked problems')
show('P2 a', a3, 4, section='Worked problems')
show('P2 skew', g3, 4, section='Worked problems')
# worked problem 3
show('se z0', se_z0, 4, section='Worked problems')
show('sqrt pi/2', math.sqrt(math.pi / 2), 4, section='Worked problems')
for up in (False, True):
    lv3, lo3, hi3 = p3[up]
    show('P3 lv lo', lv3[0], 4, section='Worked problems')
    show('P3 lv hi', lv3[1], 4, section='Worked problems')
    show('P3 lo', lo3, 2, section='Worked problems')
    show('P3 hi', hi3, 2, section='Worked problems')
# coverage tables
for m in SIZES:
    for col, j in (('cover', 0), ('high', 2)):
        row = f'| {m} | ' + ' | '.join(f'{cov_table[(m, k)][j][0]:.3f}' for k in METHODS) + ' |'
        assert row in page.body, row
iqr_w = max(float(cov_table[(m, k)][0][2] - cov_table[(m, k)][0][1]) for m in SIZES for k in METHODS)
show('max IQR width', iqr_w, 3, near='at most')
lows = {k: max(float(cov_table[(m, k)][1][0]) for m in SIZES) for k in METHODS}
show('max low t', lows['t'], 3, near='at most')
show('max low any', max(lows.values()), 3, near='any interval')
for k in METHODS:
    for m in (100, 200, 400):
        show(f'excess {k} {m}', float(cov_table[(m, k)][2][0]) - 0.025, 3, section='Coverage on C-reactive protein')
show('len stud 10', cov_table[(10, 'studentized')][3], 2, near='median length')
show('len t 10', cov_table[(10, 't')][3], 2, near='median length')
show('bca lows lo', float(cov_table[(10, 'BCa')][1][0]), 3, near='lower misses')
show('bca lows hi', float(cov_table[(400, 'BCa')][1][0]), 3, near='lower misses')
show('bca-perc 20', 100 * float(cov_table[(20, 'BCa')][0][0] - cov_table[(20, 'percentile')][0][0]), 1, near='points at')
show('bca-perc 400', 100 * float(cov_table[(400, 'BCa')][0][0] - cov_table[(400, 'percentile')][0][0]), 1, near='points at')
diffs = [100 * float(cov_table[(m, 'percentile')][0][0] - cov_table[(m, 'basic')][0][0]) for m in SIZES]
show('perc-basic min', min(diffs), 1, near='points of coverage')
show('perc-basic max', max(diffs), 1, near='points of coverage')
for m, k in ((10, 'studentized'), (400, 'studentized'), (10, 'BCa'), (400, 'BCa'), (10, 't'), (400, 't'), (50, 't'), (50, 'percentile')):
    show(f'pct {m} {k}', 100 * float(cov_table[(m, k)][0][0]), 1)
# AUC
show('auc', A, 4, section='A second example: the area under an ROC curve')
show('delong se', se_d, 4, near="DeLong's")
for row in (f'| DeLong, $\\hat\\theta \\pm 1.96\\,\\widehat{{\\operatorname{{se}}}}$ | {A - 1.96 * se_d:.3f} | {A + 1.96 * se_d:.3f} |',
            f'| percentile | {auc_med[0]:.3f} | {auc_med[1]:.3f} |', f'| basic | {auc_med[2]:.3f} | {auc_med[3]:.3f} |',
            f'| BC | {auc_med[4]:.3f} | {auc_med[5]:.3f} |', f'| studentized | {auc_med[6]:.3f} | {auc_med[7]:.3f} |'):
    assert row in page.body, row
show('auc iqr max', max(auc_q3[:8] - auc_q1[:8]), 3, near='seeds are at most')
show('auc boot se', auc_med[9], 4, near='bootstrap standard error')
show('auc z0', auc_med[8], 3, near='hat z_0')
show('auc z0 q1', auc_q1[8], 3, near='interquartile')
show('auc z0 q3', auc_q3[8], 3, near='interquartile')
page.done()
