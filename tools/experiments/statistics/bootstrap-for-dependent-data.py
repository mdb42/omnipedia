"""Numbers for the library article bootstrap-for-dependent-data (statistics collection, unit Resampling
Methods).

System Python (NumPy, pandas for the NCHS and NHANES loaders). Runs in about three minutes.

Part 1: Iowa's weekly deaths from all causes and from cancer, 2014-2019 (NCHS dataset 3yf8-kanr through
  ledata.iowa_weekly(); the first 312 of the 313 weeks, six blocks of 52): sample autocorrelations;
  the standard error of the mean weekly count by the i.i.d. bootstrap (exact), by the circular block
  bootstrap for block lengths 1 to 104 (exact formula, checked by simulation), by the moving block
  bootstrap, by non-overlapping blocks and by the stationary bootstrap (simulation, 2,000 resamples,
  30 seeds, median). The same exact SEs after removing, by least squares, a linear trend, an annual
  cycle (three harmonics, period 365.25/7 weeks) or both; the uncorrelated-data prediction
  E[n Var*] = sigma^2 (1 - l/n) applied to the cancer series.
Part 2: an AR(1) series with phi = 0.6 and n = 312 (normal errors): exact variance of the mean;
  coverage of mean +/- 1.96 SE with the i.i.d. bootstrap SE and the circular block bootstrap SE for
  several block lengths; 30 seeds x 2,000 series; median and IQR. The exact expectation of the CBB
  variance (trace of a quadratic form), and the identity above checked exactly with an identity
  covariance matrix.
Part 3: clusters. NHANES 2017-2018 adults with all three systolic readings (4,730 adults): the
  intraclass correlation; one sample of 200 adults (600 readings, seed 7): standard errors of the
  mean reading by the reading-level bootstrap, the cluster bootstrap and the two-stage bootstrap
  (exact formulas, checked by simulation); the true standard error and coverage over repeated samples
  of G = 200 and G = 10 adults (30 seeds x 2,000 samples).
Worked problems: numbers for the article's problems.

Run: python tools/experiments/statistics/bootstrap-for-dependent-data.py
"""
import math
import os
import sys
import time
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import ledata  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

T0 = time.time()
page = Page('bootstrap-for-dependent-data', allow_missing='--draft' in sys.argv)
chk = page.show
Z975 = 1.959963984540054


def circ_acov(x):
    """Circular autocovariances gamma_c(h), h = 0..n-1, divisor n, about the mean."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    return np.array([np.dot(x, np.roll(x, -h)) / n for h in range(n)])


def acov(x, h):
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    return np.dot(x[:n - h], x[h:]) / n


def cbb_var(gc, n, l):
    """Exact circular block bootstrap variance of the mean (n a multiple of l)."""
    assert n % l == 0
    tot = gc[0] + 2 * math.fsum((1 - h / l) * gc[h] for h in range(1, l))
    return tot / n


def expected_nvar(Gam, l):
    # E[n Var_*] = sum_h w_h E[gamma_c(h)], E[gamma_c(h)] = (1/n) sum_s A[s+h, s], A = C Gam C, C the centering matrix
    nn = Gam.shape[0]
    C = np.eye(nn) - 1 / nn
    A = C @ Gam @ C
    eg = [np.trace(np.roll(A, -h, axis=0)) / nn for h in range(l)]
    return eg[0] + 2 * math.fsum((1 - h / l) * eg[h] for h in range(1, l))


# ---------------------------------------------------------------- Part 1
print('=== Part 1: Iowa weekly deaths ===')
cancer, allc = ledata.iowa_weekly()
x = allc[:312].astype(float)
xc = cancer[:312].astype(float)
n = len(x)
for nm, s in (('all causes', x), ('cancer', xc)):
    rho = [acov(s, h) / acov(s, 0) for h in (1, 2, 4, 13, 26, 52)]
    print(f'{nm}: mean {s.mean():.2f}, SD (divisor n) {s.std():.2f}, acf lags 1,2,4,13,26,52: {np.round(rho, 3).tolist()}')
chk('mean all', x.mean(), 1, near='deaths a week')
chk('sd all', x.std(), 1, near='standard deviation')
chk('rho1 all', acov(x, 1) / acov(x, 0), 2, near='lag 1')
chk('rho26 all', acov(x, 26) / acov(x, 0), 2, near='26')
chk('rho52 all', acov(x, 52) / acov(x, 0), 2, near='52')
chk('rho1 cancer', acov(xc, 1) / acov(xc, 0), 2, near='cancer')
chk('mean cancer', xc.mean(), 1, near='cancer')

gc = circ_acov(x)
gcc = circ_acov(xc)
iid_se = math.sqrt(gc[0] / n)
print(f'i.i.d. bootstrap SE (exact) all causes {iid_se:.3f}; cancer {math.sqrt(gcc[0] / n):.3f}')
chk('iid se', iid_se, 2, near='ordinary bootstrap')
assert cbb_var(gc, n, n) < 1e-9 and abs(gc.sum()) < 1e-6      # Worked problem 4
chk('iid se cancer', math.sqrt(gcc[0] / n), 2, near='cancer')
Ls = [1, 2, 4, 8, 13, 26, 52, 78, 104, 156]
rows = []
for l in Ls:
    se_a = math.sqrt(cbb_var(gc, n, l))
    se_c = math.sqrt(cbb_var(gcc, n, l))
    rows.append((l, se_a, se_c))
    print(f'  l = {l:3d}: CBB SE all {se_a:7.3f} (x {se_a / iid_se:.2f}); cancer {se_c:.3f}')
    if l in (4, 13, 26, 52, 104):
        page.text(f'cbb row {l}', f'| {l} | {n // l} | {se_a:.2f} | {se_a / iid_se:.2f} | {se_c:.2f} |')
ratios = [se_a / iid_se for (l, se_a, _) in rows if 4 <= l <= 104]
chk('min ratio', min(ratios), 1, near='between about')
chk('max ratio', max(ratios), 1, near='between about')
ses = [se_a for (l, se_a, _) in rows if 2 <= l <= 104]
chk('min se', min(ses), 1, near='from 3.4 to')
chk('max se', max(ses), 1, near='from 3.4 to')
# check the exact formula by simulation, and the MBB, NBB and stationary bootstrap
rng = np.random.default_rng(0)


def boot_means(series, l, B, rng, kind):
    nn = len(series)
    k = nn // l
    if kind == 'cbb':
        ext = np.concatenate([series, series[:l]])
        starts = rng.integers(0, nn, size=(B, k))
    elif kind == 'mbb':
        ext = series
        starts = rng.integers(0, nn - l + 1, size=(B, k))
    elif kind == 'nbb':
        ext = series
        starts = l * rng.integers(0, k, size=(B, k))
    cs = np.concatenate([[0.0], np.cumsum(ext)])
    bm = (cs[starts + l] - cs[starts]) / l
    return bm.mean(1)


def stationary_means(series, mean_len, B, rng):
    nn = len(series)
    p = 1 / mean_len
    out = np.empty(B)
    for b in range(B):
        idx = np.empty(nn, int)
        idx[0] = rng.integers(nn)
        new = rng.random(nn) < p
        starts = rng.integers(0, nn, size=nn)
        for t in range(1, nn):
            idx[t] = starts[t] if new[t] else (idx[t - 1] + 1) % nn
        out[b] = series[idx].mean()
    return out


sim = {}
for l in (13, 52):
    for kind in ('cbb', 'mbb', 'nbb'):
        ses = [boot_means(x, l, 2000, np.random.default_rng(100 + s), kind).std(ddof=1) for s in range(30)]
        sim[(kind, l)] = sd.median_iqr(ses)
    ses = [stationary_means(x, l, 2000, np.random.default_rng(200 + s)).std(ddof=1) for s in range(30)]
    sim[('sb', l)] = sd.median_iqr(ses)
    for kind in ('cbb', 'mbb', 'nbb', 'sb'):
        med, q1, q3 = sim[(kind, l)]
        print(f'  l = {l}: {kind} simulated SE median {med:.3f} (IQR {q1:.3f} to {q3:.3f})')
    page.text(f'kinds row {l}', f'| {l} | {math.sqrt(cbb_var(gc, n, l)):.2f} | {sim[("cbb", l)][0]:.2f} | '
              f'{sim[("mbb", l)][0]:.2f} | {sim[("nbb", l)][0]:.2f} | {sim[("sb", l)][0]:.2f} |')
    assert abs(sim[('cbb', l)][0] / math.sqrt(cbb_var(gc, n, l)) - 1) < 0.03
# yearly means: six independent-looking pieces
years = x.reshape(6, 52).mean(1)
print('yearly means', np.round(years, 1).tolist(), f'SE from six yearly means {years.std(ddof=1) / math.sqrt(6):.2f}')
chk('se yearly', years.std(ddof=1) / math.sqrt(6), 2, near='six yearly')

# What drives the block-length dependence? Remove, by least squares, a linear trend, an annual cycle
# (three harmonics, period 365.25/7 = 52.18 weeks), or both, and recompute the exact CBB standard errors.
tt = np.arange(n, dtype=float)
per = 365.25 / 7
harm = [f(2 * math.pi * k * tt / per) for k in (1, 2, 3) for f in (np.cos, np.sin)]
designs_ = {
    'trend removed': np.column_stack([np.ones(n), tt]),
    'season removed': np.column_stack([np.ones(n)] + harm),
    'both removed': np.column_stack([np.ones(n), tt] + harm),
}
Lsd = [1, 4, 13, 26, 52, 104]
decomp = {'raw': [math.sqrt(cbb_var(gc, n, l)) for l in Lsd]}
for nm, Xd in designs_.items():
    coef, *_ = np.linalg.lstsq(Xd, x, rcond=None)
    res = x - Xd @ coef
    gr = circ_acov(res)
    decomp[nm] = [math.sqrt(cbb_var(gr, n, l)) for l in Lsd]
    print(f'{nm}: residual SD {res.std():.1f}, lag-1 acf {acov(res, 1) / acov(res, 0):.2f}, '
          f'CBB SEs {[round(v, 2) for v in decomp[nm]]}')
    if nm == 'both removed':
        chk('resid sd', res.std(), 1, near='remainder')
        chk('resid acf1', acov(res, 1) / acov(res, 0), 2, near='remainder')
        chk('resid min', min(decomp[nm]), 1, near='remainder')
        chk('resid max', max(decomp[nm]), 1, near='remainder')
        # The fit itself biases the remainder's bootstrap variance downward. For white noise of variance 1
        # passed through the same least-squares fit, the residuals have covariance R = I - X X^+, and the
        # exact expected n Var_* is expected_nvar(R, l), against the true n Var(mean) = 1.
        Rm = np.eye(n) - Xd @ np.linalg.pinv(Xd)
        fac = [expected_nvar(Rm, l) for l in Lsd]
        corr_ = [v / math.sqrt(f) for v, f in zip(decomp[nm], fac)]
        print('white noise through the fit, E[n Var*]:', [round(f, 3) for f in fac])
        print('Proposition 1 (no fit), 1 - l/n:      ', [round(1 - l / n, 3) for l in Lsd])
        print('remainder SEs divided by sqrt(factor):', [round(v, 2) for v in corr_])
        for l, f in zip(Lsd, fac):
            if l in (52, 104):
                chk(f'wn factor {l}', f, 2, near='white noise')
                chk(f'prop1 factor {l}', Fr(n - l, n), 2, near='white noise')
        page.text('corrected row', '| both removed, allowing for the fit | ' + ' | '.join(f'{u:.2f}' for u in corr_) + ' |')
        mid = [c for l, c in zip(Lsd, corr_) if 13 <= l <= 52]
        chk('corr min', min(mid), 1, near='llowing for the fit in this way')
        chk('corr max', max(mid), 1, near='llowing for the fit in this way')
        assert all(c > iid_se for c in mid)          # 'slightly above the raw 2.65'
    if nm == 'season removed':
        chk('season-removed acf1', acov(res, 1) / acov(res, 0), 2, near='cycle cuts')
for nm, v in decomp.items():
    page.text(f'decomp {nm}', f'| {nm} | ' + ' | '.join(f'{u:.2f}' for u in v) + ' |')
# the exact downward bias for uncorrelated data, E[n Var_*] = sigma^2 (1 - l/n), applied to the cancer series
for l in (52, 104):
    pred = math.sqrt(gcc[0] / n) * math.sqrt((1 - l / n) / (1 - 1 / n))
    print(f'cancer: uncorrelated-data prediction at l = {l}: {pred:.3f} (observed {math.sqrt(cbb_var(gcc, n, l)):.3f})')
    chk(f'cancer pred {l}', pred, 2, near='would predict')

# ---------------------------------------------------------------- Part 2
print('\n=== Part 2: AR(1), phi = 0.6, n = 312 ===')
phi, N2 = 0.6, 312
g0 = 1 / (1 - phi ** 2)
hs = np.arange(1, N2)
var_true = (g0 * N2 + 2 * g0 * np.sum((N2 - hs) * phi ** hs)) / N2 ** 2
lrv = 1 / (1 - phi) ** 2
print(f'exact SD of the mean {math.sqrt(var_true):.4f}; long-run sqrt(lrv/n) {math.sqrt(lrv / N2):.4f}; '
      f'iid limit sqrt(g0/n) {math.sqrt(g0 / N2):.4f}; ratio gamma0/lrv {(1 - phi) / (1 + phi):.4f}')
chk('ar ratio', Fr(2, 8), 2, near='0.4/1.6')
chk('ar sd mean', math.sqrt(var_true), 4, near='exact')
chk('ar iid sd', math.sqrt(g0 / N2), 4, near='ordinary bootstrap estimates')
pred1 = 2 * sd.N01.cdf(Z975 * math.sqrt(g0 / N2) / math.sqrt(var_true)) - 1
print(f'coverage predicted for l = 1 from the large-sample SE ratio: {pred1:.4f}')
chk('pred cov l=1', pred1, 2, near='predicts')
chk('effective n', Fr(312, 4), 0, section='Worked problems', near='About')
Ls2 = [1, 2, 4, 8, 13, 26, 52]


# the identity E[n Var_*] = sigma^2 (1 - l/n) for uncorrelated data, checked exactly with Gam = I
for l in (1, 2, 13, 52, 104, 156):
    assert abs(expected_nvar(np.eye(N2), l) - (1 - l / N2)) < 1e-9
GamAR = g0 * phi ** np.abs(np.subtract.outer(np.arange(N2), np.arange(N2)))
varbar = GamAR.sum() / N2 ** 2
assert abs(varbar - var_true) < 1e-12


def general_formula(Gam, l):
    # Proposition 1: E[n Var_*] = sum_{|h|<l} (1 - |h|/l) c(h) - l Var(mean), c(h) = (1/n) sum_s Cov(X_s, X_{s+h}) on the circle
    nn = Gam.shape[0]
    c = [np.trace(np.roll(Gam, -h, axis=0)) / nn for h in range(l)]
    return c[0] + 2 * math.fsum((1 - h / l) * c[h] for h in range(1, l)) - l * Gam.sum() / nn ** 2


for l in Ls2:
    assert abs(general_formula(GamAR, l) - expected_nvar(GamAR, l)) < 1e-9
for l in (13, 26, 52):
    print(f'  centering term l Var(mean) at l = {l}: {l * var_true:.3f}')
    chk(f'centering {l}', l * var_true, 3, near='centering term')
for l in Ls2:
    ev = expected_nvar(GamAR, l)
    sig_l = g0 * (1 + 2 * math.fsum((1 - h / l) * phi ** h for h in range(1, l)))
    print(f'  AR(1) l = {l:2d}: E[n Var*] {ev:.3f}, sigma_l^2 {sig_l:.3f}, sqrt(E Var*) {math.sqrt(ev / N2):.4f}')
    if l in (13, 26, 52):
        chk(f'ar expected se {l}', math.sqrt(ev / N2), 3, near='square root is')
chk('ar lrv', lrv, 2, near='long-run variance is')
cov = {l: [] for l in Ls2}
mse = {l: [] for l in Ls2}
for seed in range(30):
    rg = np.random.default_rng(300 + seed)
    R = 2000
    e = rg.standard_normal((R, N2 + 200))
    s = np.empty_like(e)
    s[:, 0] = e[:, 0] * math.sqrt(g0)
    for t in range(1, N2 + 200):
        s[:, t] = phi * s[:, t - 1] + e[:, t]
    s = s[:, 200:]
    c = s - s.mean(1, keepdims=True)
    F = np.fft.rfft(c, axis=1)
    gcs = np.fft.irfft(np.abs(F) ** 2, n=N2, axis=1) / N2          # circular autocovariances
    mu_hat = s.mean(1)
    for l in Ls2:
        w = np.zeros(N2)
        w[0] = 1
        for h in range(1, l):
            w[h] = 2 * (1 - h / l)
        v = gcs @ w / N2
        cov[l].append(sd.share(np.abs(mu_hat) <= Z975 * np.sqrt(v)))
        mse[l].append(float(np.median(np.sqrt(v))))
for l in Ls2:
    med, q1, q3 = sd.median_iqr(cov[l])
    print(f'  l = {l:2d}: coverage {med:.3f} (IQR {q1:.3f} to {q3:.3f}); median SE {np.median(mse[l]):.4f}')
    page.text(f'ar row {l}', f'| {l} | {np.median(mse[l]):.3f} | {med:.3f} | {q1:.3f} to {q3:.3f} |')

# ---------------------------------------------------------------- Part 3
print('\n=== Part 3: three readings per adult ===')
A = sd.nhanes_adults()
R3 = A[['sbp1', 'sbp2', 'sbp3']].dropna().to_numpy(float)
Gpop, m = R3.shape
popmean = R3.mean()
cm = R3.mean(1)
within = ((R3 - cm[:, None]) ** 2).sum() / (Gpop * (m - 1))
total = R3.var()
# ANOVA estimate of the intraclass correlation (one-way random effects, equal sizes)
msb = m * cm.var(ddof=1)
msw = within
icc = (msb - msw) / (msb + (m - 1) * msw)
deff = 1 + (m - 1) * icc
print(f'{Gpop} adults, {Gpop * m} readings, mean {popmean:.3f}; ICC {icc:.4f}; design effect {deff:.3f}')
chk('Gpop', Gpop, 0, thousands=True, near='adults')
chk('icc', icc, 3, near='intraclass')
chk('deff', deff, 2, near='design effect')
rg = np.random.default_rng(7)
G = 200
smp = R3[rg.choice(Gpop, G, replace=False)]
xbar = smp.mean()
cmeans = smp.mean(1)
v_read = smp.var() / (G * m)                                  # i.i.d. bootstrap of readings
v_clu = ((cmeans - xbar) ** 2).sum() / G ** 2                 # cluster bootstrap
wv = ((smp - cmeans[:, None]) ** 2).mean(1)                   # plug-in within-cluster variances
v_two = v_clu + wv.sum() / (G ** 2 * m)                       # two-stage bootstrap
print(f'sample mean {xbar:.3f}; SE: readings {math.sqrt(v_read):.3f}, cluster {math.sqrt(v_clu):.3f}, '
      f'two-stage {math.sqrt(v_two):.3f}; ratio of variances cluster/readings {v_clu / v_read:.3f}')
chk('xbar', xbar, 2, near='sample')
chk('se read', math.sqrt(v_read), 3, near='readings')
chk('se clu', math.sqrt(v_clu), 3, near='cluster')
chk('se two', math.sqrt(v_two), 3, near='two-stage')
chk('var ratio', v_clu / v_read, 2, near='ratio')
chk('equiv readings', G * m / (v_clu / v_read), 0, near='as much as')
# simulation check of the three formulas
B = 4000
r0 = np.random.default_rng(11)
flat = smp.ravel()
sim_read = flat[r0.integers(0, G * m, size=(B, G * m))].mean(1).std()
ic = r0.integers(0, G, size=(B, G))
sim_clu = smp[ic].mean((1, 2)).std()
jj = r0.integers(0, m, size=(B, G, m))
sim_two = np.take_along_axis(smp[ic], jj, axis=2).mean((1, 2)).std()
print(f'simulated SEs: {sim_read:.3f} {sim_clu:.3f} {sim_two:.3f}')
assert abs(sim_read / math.sqrt(v_read) - 1) < 0.04 and abs(sim_clu / math.sqrt(v_clu) - 1) < 0.04
assert abs(sim_two / math.sqrt(v_two) - 1) < 0.04
# true SE and coverage, sampling adults with replacement from the population (i.i.d. clusters)
for Gs in (200, 10):
    true_sd = []
    covs = {'readings': [], 'cluster': [], 'cluster, t': [], 'two-stage': []}
    for seed in range(30):
        r = np.random.default_rng(4000 + Gs + seed)
        K = 2000
        S_ = R3[r.integers(0, Gpop, size=(K, Gs))]
        xb = S_.mean((1, 2))
        cmn = S_.mean(2)
        vr = S_.reshape(K, -1).var(1) / (Gs * m)
        vc = ((cmn - xb[:, None]) ** 2).sum(1) / Gs ** 2
        wv_ = ((S_ - cmn[:, :, None]) ** 2).mean(2)
        vt = vc + wv_.sum(1) / (Gs ** 2 * m)
        err = np.abs(xb - popmean)
        true_sd.append(xb.std())
        covs['readings'].append(sd.share(err <= Z975 * np.sqrt(vr)))
        covs['cluster'].append(sd.share(err <= Z975 * np.sqrt(vc)))
        covs['cluster, t'].append(sd.share(err <= sd.t(0.975, Gs - 1) * np.sqrt(vc * Gs / (Gs - 1))))
        covs['two-stage'].append(sd.share(err <= Z975 * np.sqrt(vt)))
    print(f'G = {Gs}: true SD of the mean {np.median(true_sd):.3f}')
    page.show(f'true sd G={Gs}', float(np.median(true_sd)), 3, near=f'{Gs} adults')
    cells = []
    for k, v in covs.items():
        med, q1, q3 = sd.median_iqr(v)
        print(f'   {k:12s} coverage {med:.3f} (IQR {q1:.3f} to {q3:.3f})')
        cells.append(f'{med:.3f}')
    page.text(f'cov row {Gs}', f'| {Gs} | ' + ' | '.join(cells) + ' |')
print(f'expected factor (G-1)/G for G = 10: {9 / 10}; t quantile 9 df {sd.t(0.975, 9):.3f}')
chk('t9', sd.t(0.975, 9), 3, near='t_{9')

# ---------------------------------------------------------------- Worked problems
print('\n=== Worked problems ===')
# Problem 1: CBB variance of the mean for a short series by hand
w = np.array([3.0, 5.0, 4.0, 8.0, 6.0, 4.0])
gw = circ_acov(w)
v2 = cbb_var(gw, 6, 2)
# brute force: all 6^3 choices of block starts
starts = np.array(np.meshgrid(*[range(6)] * 3, indexing='ij')).reshape(3, -1).T
ext = np.concatenate([w, w[:2]])
bm = np.array([np.mean([ext[s:s + 2] for s in row]) for row in starts])
assert abs(bm.var() - v2) < 1e-12
print(f'series {w.tolist()}: mean {w.mean()}; circular acov {np.round(gw, 4).tolist()}; CBB(l=2) var {v2:.5f}; '
      f'iid var {gw[0] / 6:.5f}')
for h in range(3):
    if h < 2:
        chk(f'gw{h}', gw[h], 4, section='Worked problems')
chk('v2', v2, 4, section='Worked problems')
chk('v iid', gw[0] / 6, 4, section='Worked problems')

# Problem 3: three clusters, exactly
cl = [[Fr(1), Fr(3)], [Fr(4), Fr(4)], [Fr(7), Fr(9)]]
allv = [v for c in cl for v in c]
mu3 = sum(allv) / 6
v1_ = sum((v - mu3) ** 2 for v in allv) / 6 / 6
cms = [sum(c) / 2 for c in cl]
v2_ = sum((c - mu3) ** 2 for c in cms) / 9
w3 = [sum((v - cm_) ** 2 for v in c) / 2 for c, cm_ in zip(cl, cms)]
v3_ = v2_ + sum(w3) / (9 * 2)
print(f'three clusters: {float(v1_):.4f} {float(v2_):.4f} {float(v3_):.4f}')
for lab, val in (('P3 obs', v1_), ('P3 cluster', v2_), ('P3 two-stage', v3_),
                 ('P3 sum sq', sum((v - mu3) ** 2 for v in allv)),
                 ('P3 sigma2', sum((v - mu3) ** 2 for v in allv) / 6), ('P3 cm ss', sum((c - mu3) ** 2 for c in cms)),
                 ('P3 add', sum(w3) / 18)):
    chk(lab, val, 4, section='Worked problems')
print(f'\n[{time.time() - T0:.0f} s]')
page.done()
