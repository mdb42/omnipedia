"""Numbers for the library article autocorrelation-and-stationarity (statistics collection, unit
Stochastic Processes and Time Series).

System Python (NumPy, SciPy; pandas for the NCHS loader). Runs in about ten seconds.

Part 1 (Iowa): Iowa's 313 weekly death counts 2014-2019 from all causes and from cancer (NCHS dataset
  3yf8-kanr through tstools.iowa()). Sample autocorrelations of the raw series, of the residuals of a
  least-squares fit of the annual cycle alone and of a linear trend plus the cycle (three harmonics, period
  365.25/7 weeks, the model of overdispersion-and-quasi-likelihood on the linear scale), of the first
  differences and of the lag-52 differences; Box-Pierce and Ljung-Box statistics at 10 and 62 lags (Hyndman
  and Athanasopoulos's rule: 2m capped at T/5); counts of lags 1-52 outside +-1.96/sqrt(n). The share of the
  sum of squares taken by the cycle and trend. The smallest eigenvalue of the 313 x 313 matrix of sample
  autocovariances with divisor n - h and with divisor n.
Part 2 (t-test): the large-sample level of the nominal 5% one-sample t-test for a Gaussian AR(1) as a
  function of phi (exact formula), a finite-n approximation from the exact Var(mean) and E(s^2), and the
  simulated level, n = 52 and 312, seeds 1-30 x 2,000 series; median and IQR over seeds.
Part 3 (sample autocovariance): the exact expectation of the sample autocovariance (divisor n) for an
  AR(1) with phi = 0.6, n = 52, against simulation (seeds 101-130 x 2,000).
Part 4 (noise): sample autocorrelations of i.i.d. normal and of i.i.d. centered exponential noise, n = 52
  and 313 (seeds 201-230 x 2,000): mean of r(1), n Var r(1), share of |r(h)| > 1.96/sqrt(n) over lags
  1-20; Box-Pierce and Ljung-Box rejection rates at 10 lags (5%).
Part 5 (Bartlett's formula): the formula in the form of Boshnakov and Ravagli and in the product form
  checked equal for an AR(1) (phi = 0.6) and an MA(1) (theta = 0.8); n Var r(h) by simulation at n = 1,000
  (seeds 301-330 x 2,000) against w_hh.
Worked problems: exact arithmetic.

Run: python tools/experiments/statistics/autocorrelation-and-stationarity.py
"""
import math
import os
import sys
import time
from fractions import Fraction as Fr

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tstools as ts  # noqa: E402
from pagecheck import Page, fmt as F  # noqa: E402

T0 = time.time()
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')     # table rows contain U+2212
page = Page('autocorrelation-and-stationarity', allow_missing='--draft' in sys.argv)
chk = page.show
Z975 = stats.norm.ppf(0.975)


def med_iqr(v):
    v = np.sort(np.asarray(v, float))
    return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))


def ar1_paths(rng, phi, n, reps, noise='normal'):
    """reps stationary AR(1) paths of length n with gamma(0) = 1 (Gaussian)."""
    s = math.sqrt(1 - phi * phi)
    x = np.empty((reps, n))
    x[:, 0] = rng.standard_normal(reps)
    z = rng.standard_normal((reps, n)) * s
    for t in range(1, n):
        x[:, t] = phi * x[:, t - 1] + z[:, t]
    return x


def acf_rows(x, H):
    d = x - x.mean(axis=1, keepdims=True)
    n = x.shape[1]
    g0 = np.einsum('ij,ij->i', d, d) / n
    return np.column_stack([np.einsum('ij,ij->i', d[:, :n - h], d[:, h:]) / n / g0 for h in range(1, H + 1)])


# ---------------------------------------------------------------- Part 1: Iowa
print('=== Part 1: Iowa ===')
d = ts.iowa()
t = np.arange(313)
X = ts.harmonic_design(t)
Xs = X[:, [0, 2, 3, 4, 5, 6, 7]]
LAGS = (1, 2, 4, 13, 26, 52)
res = {}
for nm in ('allc', 'cancer'):
    y = d[nm]
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    bs, *_ = np.linalg.lstsq(Xs, y, rcond=None)
    res[nm] = {'raw': y, 'season': y - Xs @ bs, 'both': y - X @ b, 'diff': np.diff(y), 'sdiff': y[52:] - y[:-52]}
    res[nm]['R2'] = 1 - np.sum((y - X @ b) ** 2) / np.sum((y - y.mean()) ** 2)
    res[nm]['R2s'] = 1 - np.sum((y - Xs @ bs) ** 2) / np.sum((y - y.mean()) ** 2)
A = res['allc']
C = res['cancer']
chk('mean all', A['raw'].mean(), 1, near='a week')
chk('sd all', A['raw'].std(), 1, near='standard deviation')
chk('mean cancer', C['raw'].mean(), 1, near='cancer')
names = {'raw': 'raw', 'season': 'cycle removed', 'both': 'trend and cycle removed', 'diff': 'first difference',
         'sdiff': 'lag-52 difference'}
for nm, lab in (('allc', 'all causes'), ('cancer', 'cancer')):
    for k in ('raw', 'season', 'both', 'diff', 'sdiff'):
        s = res[nm][k]
        r = ts.acf(s, 62)
        row = '| ' + names[k] + ' | ' + ' | '.join(F(r[h], 2) for h in LAGS) + ' |'
        m = len(s)
        lb10, lb62 = ts.ljung_box(r, m, 10), ts.ljung_box(r, m, 62)
        out = sum(abs(r[h]) > Z975 / math.sqrt(m) for h in range(1, 53))
        print(f'{lab:10s} {names[k]:24s} n={m} {row}  LB10 {lb10:.1f} (p {stats.chi2.sf(lb10, 10):.3g}) '
              f'LB62 {lb62:.1f} (p {stats.chi2.sf(lb62, 62):.3g}) outside {out}')
        page.text(f'acf row {nm} {k}', row, section='Iowa\'s weekly deaths, measured')
        res[nm][k + '_r'] = r
        res[nm][k + '_lb'] = (lb10, lb62, out, m)

# selected values used in the prose
chk('raw r1', A['raw_r'][1], 2, near='0.66')
chk('raw r52 3dp', A['raw_r'][52], 3, near='312')
chk('season r1', A['season_r'][1], 2, near='cycle alone')
chk('both r1', A['both_r'][1], 2, near='trend and the cycle')
chk('both sd', A['both'].std(), 1, near='remainder')
chk('R2 both', A['R2'], 2, near='sum of squares')
chk('R2 season', A['R2s'], 2, near='sum of squares')
chk('R2 season cycle', A['R2s'], 2, near='lags 26 and 52')
chk('raw r26', A['raw_r'][26], 2, near='lags 26 and 52')
chk('cancer R2', C['R2'], 2, near='cancer')
chk('diff r1 all', A['diff_r'][1], 2, near='first difference')
chk('diff r1 cancer', C['diff_r'][1], 2, near='first difference')
chk('sdiff r52 all', A['sdiff_r'][52], 2, near='lag-52 difference')
chk('sdiff r52 cancer', C['sdiff_r'][52], 2, near='lag-52 difference')
for nm, lab in (('allc', 'all'), ('cancer', 'cancer')):
    for k in ('raw', 'both'):
        lb10, lb62, out, m = res[nm][k + '_lb']
        chk(f'LB10 {lab} {k}', lb10, 1, near='Ljung')
        chk(f'LB62 {lab} {k}', lb62, 1, near='Ljung')
        chk(f'out {lab} {k}', out, 0, near='of the 52')
chk('p LB10 cancer raw', stats.chi2.sf(C['raw_lb'][0], 10), 2, near='Ljung')
chk('p LB62 cancer raw', stats.chi2.sf(C['raw_lb'][1], 62), 2, near='Ljung')
chk('p LB10 cancer both', stats.chi2.sf(C['both_lb'][0], 10), 2, near='Ljung')
chk('expected outside', Fr(52) * Fr(5, 100), 1, near='of the 52')

# divisor n - h versus divisor n: smallest eigenvalue of the Toeplitz matrix
y = A['raw']
n = len(y)
dd = y - y.mean()
g_n = np.array([np.dot(dd[:n - h], dd[h:]) / n for h in range(n)])
g_nh = np.array([np.dot(dd[:n - h], dd[h:]) / (n - h) for h in range(n)])
from scipy.linalg import toeplitz  # noqa: E402
ev_n = np.linalg.eigvalsh(toeplitz(g_n)).min()
ev_nh = np.linalg.eigvalsh(toeplitz(g_nh)).min()
print(f'smallest eigenvalue: divisor n {ev_n:.3e}, divisor n-h {ev_nh:.1f}; g_nh(312) = {g_nh[312]:.1f}')
assert ev_n > -1e-6
chk('ev nh', ev_nh, 0, near='smallest eigenvalue')
chk('g312 nh', g_nh[312], 0, near='lag 312')
chk('g312 n', g_n[312], 1, near='lag 312')

# random-phase cycle: Var(mean) = |S|^2/(2 n^2) <= 1/(2 n^2 sin^2(w/2)), checked by direct averaging over U
w = 2 * math.pi / ts.P_YEAR
for n in (52, 313):
    tt_ = np.arange(1, n + 1)
    S = abs(np.exp(1j * w * tt_).sum())
    us = np.linspace(0, 2 * math.pi, 20001)[:-1]
    means = np.cos(w * tt_[None, :] + us[:, None]).mean(axis=1)
    assert abs(np.mean(means ** 2) - S ** 2 / (2 * n * n)) < 1e-12
    assert S ** 2 / (2 * n * n) <= 1 / (2 * n * n * math.sin(w / 2) ** 2) + 1e-15
    print(f'random-phase cycle, n = {n}: n Var(mean) = {S ** 2 / (2 * n):.5f}')

# ---------------------------------------------------------------- Part 2: the t-test
print('=== Part 2: t-test under AR(1) ===')
PHIS = (-0.5, 0.0, 0.2, 0.5, 0.66, 0.9)


def level_limit(phi):
    return 2 * stats.norm.sf(Z975 * math.sqrt((1 - phi) / (1 + phi)))


def level_approx(phi, n):
    # exact Var(mean) (bootstrap-for-dependent-data Theorem 1) and exact E s^2 for gamma(0) = 1
    nv = 1 + 2 * math.fsum((1 - h / n) * phi ** h for h in range(1, n))
    es2 = n * (1 - nv / n) / (n - 1)
    tc = stats.t.ppf(0.975, n - 1)
    return 2 * stats.norm.sf(tc * math.sqrt(es2 / nv))


tt = {}
for n in (52, 312):
    tc = stats.t.ppf(0.975, n - 1)
    for phi in PHIS:
        lv = []
        for seed in range(1, 31):
            rng = np.random.default_rng(seed * 1000 + int(round(phi * 100)) + 50 + n)
            x = ar1_paths(rng, phi, n, 2000)
            tstat = x.mean(axis=1) / (x.std(axis=1, ddof=1) / math.sqrt(n))
            lv.append(Fr(int(np.sum(np.abs(tstat) > tc)), 2000))
        m, q1, q3 = med_iqr([float(v) for v in lv])
        tt[(n, phi)] = (m, q1, q3)
        print(f'n={n} phi={phi:5.2f}: limit {level_limit(phi):.3f}, approx {level_approx(phi, n):.3f}, '
              f'simulated {m:.3f} ({q1:.3f}, {q3:.3f})')
for phi in PHIS:
    row = (f'| {F(phi, 2) if phi not in (0.0, 0.2, 0.5, 0.9) else F(phi, 1)} '
           f'| {F(level_limit(phi), 3)} '
           f'| {F(level_approx(phi, 52), 3)} | {F(np.median([tt[(52, phi)][0]]), 3)} '
           f'| {F(level_approx(phi, 312), 3)} | {F(tt[(312, phi)][0], 3)} |')
    page.text(f't row {phi}', row, section='What dependence does to a t-test')
chk('limit level 0.66 again', level_limit(0.66), 3, section='Worked problems')
chk('sqrt factor 0.66', math.sqrt(0.34 / 1.66), 4, section='Worked problems')
chk('z 0.66', Z975 * math.sqrt(0.34 / 1.66), 3, section='Worked problems')
chk('iqr 312 0.66 lo', tt[(312, 0.66)][1], 3, near='interquartile')
chk('iqr 312 0.66 hi', tt[(312, 0.66)][2], 3, near='interquartile')
chk('ratio 0.9', math.sqrt(1.9 / 0.1), 2, near='0.9')

# ---------------------------------------------------------------- Part 3: bias of the sample autocovariance
print('=== Part 3: E gamma_hat for AR(1), phi = 0.6, n = 52 ===')
phi, n = 0.6, 52
gam = np.array([phi ** abs(k) for k in range(-n, n + 1)])   # gamma(0) = 1
G = toeplitz([phi ** k for k in range(n)])
Cm = np.eye(n) - 1.0 / n
Ac = Cm @ G @ Cm


def exp_ghat(h):
    return np.trace(Ac[h:, :n - h]) / n


sims = {h: [] for h in (1, 2, 5, 10)}
for seed in range(101, 131):
    rng = np.random.default_rng(seed)
    x = ar1_paths(rng, phi, n, 2000)
    dx = x - x.mean(axis=1, keepdims=True)
    for h in sims:
        sims[h].append(float(np.mean(np.einsum('ij,ij->i', dx[:, :n - h], dx[:, h:]) / n)))
for h in (1, 2, 5, 10):
    m, q1, q3 = med_iqr(sims[h])
    e = exp_ghat(h)
    print(f'h={h}: gamma {phi ** h:.4f}, (n-h)/n gamma {(n - h) / n * phi ** h:.4f}, exact E {e:.4f}, sim {m:.4f} ({q1:.4f}, {q3:.4f})')
    page.text(f'bias row {h}', f'| {h} | {F(phi ** h, 3)} | {F((n - h) / n * phi ** h, 3)} '
              f'| {F(e, 3)} | {F(m, 3)} |', section='Estimating the autocovariance function')
e0 = exp_ghat(0)
chk('E g0', e0, 3, near='lag 0')
nvar = 1 + 2 * math.fsum((1 - h / n) * phi ** h for h in range(1, n))
chk('Var mean n=52', nvar / n, 4, near='lag 0')
assert abs(e0 - (1 - nvar / n)) < 1e-12

# ---------------------------------------------------------------- Part 4: noise
print('=== Part 4: sample autocorrelations of i.i.d. noise ===')
noise_rows = {}
for kind in ('normal', 'exponential'):
    for n in (52, 313):
        m1, nv1, outs, bp, lb = [], [], [], [], []
        nvh = {1: [], 10: [], 20: []}
        for seed in range(201, 231):
            rng = np.random.default_rng(seed * 10 + (n == 313) + 2 * (kind == 'exponential'))
            z = rng.standard_normal((2000, n)) if kind == 'normal' else rng.exponential(1.0, (2000, n)) - 1.0
            r = acf_rows(z, 20)
            m1.append(float(np.mean(r[:, 0])))
            nv1.append(float(n * np.var(r[:, 0])))
            for hh in nvh:
                nvh[hh].append(float(n * np.var(r[:, hh - 1])))
            outs.append(float(np.mean(np.abs(r) > Z975 / math.sqrt(n))))
            q_bp = n * np.sum(r[:, :10] ** 2, axis=1)
            q_lb = n * (n + 2) * np.sum(r[:, :10] ** 2 / (n - np.arange(1, 11)), axis=1)
            crit = stats.chi2.ppf(0.95, 10)
            bp.append(float(np.mean(q_bp > crit)))
            lb.append(float(np.mean(q_lb > crit)))
        noise_rows[(kind, n)] = [med_iqr(v) for v in (m1, nv1, outs, bp, lb)]
        if kind == 'normal':
            for hh in nvh:
                print(f'  n Var r({hh}) at n = {n}: {med_iqr(nvh[hh])}')
                chk(f'nvar lag {hh} n {n}', med_iqr(nvh[hh])[0], 2, near='falls further as the lag grows', window=400)
        print(kind, n, [tuple(round(u, 4) for u in v) for v in noise_rows[(kind, n)]])
        mm = noise_rows[(kind, n)]
        page.text(f'noise row {kind} {n}', f'| {kind} | {n} | {F(mm[0][0], 3)} | {F(Fr(-1, n), 3)} | {F(mm[1][0], 2)} '
                  f'| {F(mm[2][0], 3)} | {F(mm[3][0], 3)} | {F(mm[4][0], 3)} |', section='Portmanteau tests')
chk('-1/52', Fr(-1, 52), 4, near='1/n')
# white noise that is not independent: Z_t = W_t W_{t-1}
nv_w, out_w = [], []
for seed in range(401, 431):
    rng = np.random.default_rng(seed)
    w = rng.standard_normal((2000, 314))
    z = w[:, 1:] * w[:, :-1]
    r = acf_rows(z, 1)[:, 0]
    nv_w.append(float(313 * np.var(r)))
    out_w.append(float(np.mean(np.abs(r) > Z975 / math.sqrt(313))))
print('W_t W_{t-1}: n Var r1', med_iqr(nv_w), 'outside', med_iqr(out_w))
chk('ww nvar', med_iqr(nv_w)[0], 2, near='kind of length 313')
chk('ww out', med_iqr(out_w)[0], 3, near='kind of length 313')
chk('sqrt3 note', Fr(3), 0, near='N(0, 3)')

# ---------------------------------------------------------------- Part 5: Bartlett's formula
print("=== Part 5: Bartlett's formula ===")


def w_br(rho, i, j, K):
    # Boshnakov-Ravagli form, sum over k = -K..K; rho a function of an integer lag
    return math.fsum(rho(k + i) * rho(k + j) + rho(k - i) * rho(k + j) + 2 * rho(i) * rho(j) * rho(k) ** 2
                     - 2 * rho(i) * rho(k) * rho(k + j) - 2 * rho(j) * rho(k) * rho(k + i) for k in range(-K, K + 1))


def w_prod(rho, i, j, K):
    return math.fsum((rho(k + i) + rho(k - i) - 2 * rho(i) * rho(k)) * (rho(k + j) + rho(k - j) - 2 * rho(j) * rho(k))
                     for k in range(1, K + 1))


rho_ar = lambda k: 0.6 ** abs(k)  # noqa: E731
th = 0.8
rho_ma = lambda k: 1.0 if k == 0 else (th / (1 + th * th) if abs(k) == 1 else 0.0)  # noqa: E731
for nm, rho in (('AR', rho_ar), ('MA', rho_ma)):
    for i in (1, 2):
        for j in (1, 2):
            a, b = w_br(rho, i, j, 400), w_prod(rho, i, j, 400)
            assert abs(a - b) < 1e-12, (nm, i, j, a, b)
w11_ar = w_prod(rho_ar, 1, 1, 400)
w22_ar = w_prod(rho_ar, 2, 2, 400)
w11_ma = w_prod(rho_ma, 1, 1, 400)
w22_ma = w_prod(rho_ma, 2, 2, 400)
assert abs(w11_ar - (1 - 0.36)) < 1e-12
assert abs(w22_ma - (1 + 2 * rho_ma(1) ** 2)) < 1e-12
print(f'w11 AR {w11_ar:.4f}, w22 AR {w22_ar:.4f}, w11 MA {w11_ma:.4f}, w22 MA {w22_ma:.4f}')
nb = 1000
bart = {}
for nm in ('AR', 'MA'):
    v1, v2 = [], []
    for seed in range(301, 331):
        rng = np.random.default_rng(seed + (nm == 'MA') * 1000)
        if nm == 'AR':
            x = ar1_paths(rng, 0.6, nb, 2000)
        else:
            z = rng.standard_normal((2000, nb + 1))
            x = z[:, 1:] + th * z[:, :-1]
        r = acf_rows(x, 2)
        v1.append(float(nb * np.var(r[:, 0])))
        v2.append(float(nb * np.var(r[:, 1])))
    bart[nm] = (med_iqr(v1), med_iqr(v2))
    print(nm, bart[nm])
page.text('bart AR', f'| AR(1), $\\phi = 0.6$ | {F(w11_ar, 3)} | {F(bart["AR"][0][0], 3)} | {F(w22_ar, 3)} | {F(bart["AR"][1][0], 3)} |',
          section='The sample autocorrelations of independent noise')
page.text('bart MA', f'| MA(1), $\\theta = 0.8$ | {F(w11_ma, 3)} | {F(bart["MA"][0][0], 3)} | {F(w22_ma, 3)} | {F(bart["MA"][1][0], 3)} |',
          section='The sample autocorrelations of independent noise')
chk('rho ma', Fr(8, 10) / (1 + Fr(64, 100)), 4, near='0.8')

# ---------------------------------------------------------------- Worked problems
print('=== Worked problems ===')
# Problem 1: the series 1, 2, 3
xs = [Fr(1), Fr(2), Fr(3)]
mbar = sum(xs) / 3
dv = [v - mbar for v in xs]
gn = [sum(dv[s] * dv[s + h] for s in range(3 - h)) / 3 for h in range(3)]
gnh = [sum(dv[s] * dv[s + h] for s in range(3 - h)) / (3 - h) for h in range(3)]
assert gn == [Fr(2, 3), Fr(0), Fr(-1, 3)] and gnh == [Fr(2, 3), Fr(0), Fr(-1)]
# eigenvalues of [[a,0,c],[0,a,0],[c,0,a]] are a, a + c, a - c
assert gnh[0] + gnh[2] == Fr(-1, 3) and gn[0] + gn[2] == Fr(1, 3)
# vector (1, 0, 1): quadratic form 2 a + 2 c
assert 2 * gnh[0] + 2 * gnh[2] == Fr(-2, 3)
# Problem 3: Ljung-Box by hand for the cancer series, three lags
r3 = [float(C['raw_r'][h]) for h in (1, 2, 3)]
n = 313
q_lb3 = n * (n + 2) * math.fsum(r3[h - 1] ** 2 / (n - h) for h in (1, 2, 3))
q_bp3 = n * math.fsum(v * v for v in r3)
for h in (1, 2, 3):
    chk(f'cancer r{h} 4dp', C['raw_r'][h], 4, section='Worked problems')
    chk(f'cancer r{h}^2', C['raw_r'][h] ** 2, 6, section='Worked problems')
chk('sum sq', math.fsum(v * v for v in r3), 6, section='Worked problems')
chk('lb inner', math.fsum(r3[h - 1] ** 2 / (n - h) for h in (1, 2, 3)), 7, section='Worked problems')
chk('q_lb3', q_lb3, 2, section='Worked problems')
chk('q_bp3', q_bp3, 2, section='Worked problems')
chk('chi2 3 crit', stats.chi2.ppf(0.95, 3), 2, section='Worked problems')
chk('p lb3', stats.chi2.sf(q_lb3, 3), 3, section='Worked problems')
print(f'Problem 3: LB(3) = {q_lb3:.3f}, BP(3) = {q_bp3:.3f}, p = {stats.chi2.sf(q_lb3, 3):.4f}')
# Problem 4: effective sample size / limit level at phi = 0.66 checked above; n Var ratio
chk('nvar ratio 0.66', Fr(166, 34), 3, section='Worked problems')
chk('sqrt ratio 0.66', math.sqrt(166 / 34), 2, section='Worked problems')
chk('chi2 10 crit', stats.chi2.ppf(0.95, 10), 2, near='5% point')
chk('LB10 coef', 313 * 315, 0, section='Worked problems')

page.done()
print(f'done in {time.time() - T0:.0f} s')
