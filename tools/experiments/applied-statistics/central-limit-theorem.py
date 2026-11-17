"""Numbers for the MTH 645 article central-limit-theorem.

Populations
- Exponential with mean 1: the mean of n draws is Gamma(n, scale 1/n) exactly, so the
  distribution function of the standardized mean is computed exactly (scipy.special.gammainc),
  not simulated.
- NHANES 2017-2018 adults (age 18 and over): systolic blood pressure (statdata.nhanes_sbp, the
  5,247 adults of the other articles) and high-sensitivity C-reactive protein (HSCRP_J,
  LBXHSCRP, mg/L; results below the detection limit of 0.15 mg/L are stored by NHANES as
  0.15/sqrt(2)). Each is treated as a finite population and sampled with replacement.
- Cauchy (standard), Pareto with shape 1.5 and minimum 1 (finite mean 3, infinite variance),
  and two dependent sequences: AR(1) with coefficient 0.5 and unit variance, and a shared
  component X_i = W + E_i with W exponential minus 1 and E_i standard normal.
Simulations use 30 seeds; tables report the median over seeds and the interquartile range.

Prints: exact distances between the standardized exponential mean and the normal, with
tail probabilities and the Berry-Esseen bound; the moment generating function of the
standardized exponential mean; NHANES skewness and tail shares of sample means for several n;
IQR of sample means for Cauchy, Pareto and exponential populations; the dependent cases.
Writes data/central-limit-theorem.json for the figure script.

Run: python tools/experiments/applied-statistics/central-limit-theorem.py
"""
import math
import os
import sys

import numpy as np
from scipy.special import gammainc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'central-limit-theorem'
SEEDS = range(30)
REPS = 10_000
sd.NHANES['HSCRP_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HSCRP_J.xpt',
    '19109fab0661ba23352bdf17dd9828bbd5dd8be34759888a2a64d9e33397bfe6')
Phi = np.vectorize(sd.N01.cdf)
out = {}


def skewness(x, axis=None):
    m = x.mean(axis=axis, keepdims=True)
    s = x.std(axis=axis, keepdims=True)
    return (((x - m) / s) ** 3).mean(axis=axis)


# ---------------------------------------------------------------- exponential, exact
print('=== Exponential population (mean 1, SD 1, skewness 2): exact distribution of the mean ===')
rho = 12 / math.e - 2
grid_rho = np.linspace(0, 60, 600_001)
num_rho = np.trapezoid(np.abs(grid_rho - 1) ** 3 * np.exp(-grid_rho), grid_rho)
print(f'third absolute central moment rho = E|X - 1|^3 = 12/e - 2 = {rho:.4f} (numerical {num_rho:.4f})')
C_UP = 0.4748
C_LO = (math.sqrt(10) + 3) / (6 * math.sqrt(2 * math.pi))
print(f'Berry-Esseen constant: upper 0.4748 (Shevtsova 2011); Esseen (1956) lower bound (sqrt(10)+3)/(6 sqrt(2 pi)) = {C_LO:.4f}')
z = np.linspace(-8, 8, 160_001)
phi_z = Phi(z)
exp_rows = []
dens = {}
for n in (1, 2, 5, 10, 30, 100, 1000, 10000):
    x = n + z * math.sqrt(n)
    F = np.where(x > 0, gammainc(n, np.maximum(x, 0)), 0.0)
    D = np.abs(F - phi_z)
    k = int(D.argmax())
    up = 1 - gammainc(n, n + 1.96 * math.sqrt(n))
    lo = gammainc(n, max(n - 1.96 * math.sqrt(n), 0))
    bound = C_UP * rho / math.sqrt(n)
    exp_rows.append((n, float(D.max()), float(z[k]), bound, up, lo))
    print(f'n = {n:5d}: sup|F_n - Phi| = {D.max():.4f} at z = {z[k]:.2f}; sqrt(n) x distance = {math.sqrt(n) * D.max():.4f}; '
          f'Berry-Esseen bound {bound:.4f} ({bound / D.max():.2f} x the gap); P(Z > 1.96) = {up:.4f}, P(Z < -1.96) = {lo:.4f}, '
          f'two-sided {up + lo:.4f}; skewness of the mean 2/sqrt(n) = {2 / math.sqrt(n):.4f}')
    if n in (1, 5, 30):
        # density of Z_n = sqrt(n)(Xbar - 1): Xbar ~ Gamma(n, 1/n)
        zz = np.linspace(-3.5, 4.5, 801)
        xb = 1 + zz / math.sqrt(n)
        with np.errstate(divide='ignore', invalid='ignore'):
            logf = (n * math.log(n) + (n - 1) * np.log(np.where(xb > 0, xb, 1)) - n * xb - math.lgamma(n))
            f = np.where(xb > 0, np.exp(logf), 0.0) / math.sqrt(n)
        dens[str(n)] = f.tolist()
        dens['z'] = zz.tolist()
print(f'Edgeworth constant for the exponential, (skewness/6) x max|(1 - z^2) phi(z)| = (2/6) phi(0) = {2 / 6 / math.sqrt(2 * math.pi):.4f}')
out['exp_rows'] = exp_rows
out['dens'] = dens

print('\n=== Moment generating function of the standardized exponential mean at t = 0.5 ===')
t = 0.5
print(f'limit e^(t^2/2) = {math.exp(t * t / 2):.4f}')
for n in (1, 10, 100, 1000, 10000):
    s = t / math.sqrt(n)
    M = (math.exp(-s) / (1 - s)) ** n
    print(f'n = {n:5d}: [M(t/sqrt(n))]^n = {M:.4f}')

# ---------------------------------------------------------------- NHANES
print('\n=== NHANES populations ===')
sbp, _ = sd.nhanes_sbp()
demo = sd.read_xpt('DEMO_J.xpt')
crp_t = sd.read_xpt('HSCRP_J.xpt').merge(demo[['SEQN', 'RIDAGEYR']], on='SEQN')
crp_t = crp_t[(crp_t.RIDAGEYR >= 18) & crp_t.LBXHSCRP.notna()]
crp = crp_t.LBXHSCRP.to_numpy()
pops = {'sbp': sbp, 'crp': crp}
for name, p in pops.items():
    m, s = p.mean(), p.std()
    print(f'{name}: N = {len(p)}, mean {m:.3f}, SD {s:.3f}, median {np.median(p):.2f}, min {p.min():.3f}, '
          f'max {p.max():.2f}, skewness {skewness(p):.3f}, excess kurtosis {((p - m) ** 4).mean() / s ** 4 - 3:.1f}')
print(f'crp: below detection limit (LBDHRPLC = 1): {(crp_t.LBDHRPLC == 1).sum()}; '
      f'share above 10 mg/L: {(crp > 10).mean():.4f}; top 1% of adults hold {np.sort(crp)[len(crp) - len(crp) // 100:].sum() / crp.sum():.3f} of the total')
print(f'n at which skewness/sqrt(n) = 0.2: sbp {(skewness(sbp) / 0.2) ** 2:.0f}, crp {(skewness(crp) / 0.2) ** 2:.0f}')

nh_rows = []
nh_hist = {}
for name, p in pops.items():
    mu, sig, g = p.mean(), p.std(), skewness(p)
    for n in (5, 30, 100, 400, 1000):
        sk, up, lo = [], [], []
        for seed in SEEDS:
            r = np.random.default_rng(1_000_000 * (name == 'crp') + 1000 * n + seed)
            m = r.choice(p, (REPS, n)).mean(axis=1)
            zs = (m - mu) / (sig / math.sqrt(n))
            sk.append(skewness(m)); up.append((zs > 1.96).mean()); lo.append((zs < -1.96).mean())
            if seed == 0 and n in (30, 400):
                nh_hist[f'{name}_{n}'] = np.histogram(zs, bins=np.linspace(-5, 7, 97))[0].tolist()
        a, b, c = sd.median_iqr(sk), sd.median_iqr(up), sd.median_iqr(lo)
        nh_rows.append((name, n, a[0], g / math.sqrt(n), b[0], c[0]))
        print(f'{name} n = {n:4d}: skewness of means {a[0]:.3f} (IQR {a[1]:.3f} to {a[2]:.3f}; theory {g / math.sqrt(n):.3f}); '
              f'share above +1.96 SE {b[0]:.4f} (IQR {b[1]:.4f} to {b[2]:.4f}); '
              f'below -1.96 SE {c[0]:.4f} (IQR {c[1]:.4f} to {c[2]:.4f})')
out['nh_rows'] = nh_rows
out['nh_hist'] = nh_hist
out['nh_edges'] = np.linspace(-5, 7, 97).tolist()
out['crp_counts'] = np.histogram(crp, bins=np.arange(0, 60.5, 1))[0].tolist()
out['crp_beyond'] = int((crp >= 60).sum())
print(f"crp: adults at or above 60 mg/L (beyond the figure's axis): {out['crp_beyond']}")
out['crp_mean'] = float(crp.mean())

# ---------------------------------------------------------------- heavy tails
print('\n=== Interquartile range of the sample mean: 30 seeds x 2,000 samples ===')
iqr_rows = {}
for name in ('exponential', 'pareto', 'cauchy'):
    meds = []
    for n in (1, 10, 100, 1000):
        vals, beyond = [], []
        for seed in SEEDS:
            r = np.random.default_rng(3_000_000 + 10_000 * len(name) + 10 * n + seed)
            if name == 'exponential':
                x = r.exponential(1.0, (2000, n))
            elif name == 'pareto':
                x = r.pareto(1.5, (2000, n)) + 1.0
            else:
                x = r.standard_cauchy((2000, n))
            m = x.mean(axis=1)
            q1, q3 = np.percentile(m, [25, 75])
            vals.append(q3 - q1)
            if name == 'cauchy':
                beyond.append((np.abs(m) > 1).mean())
        med, a, b = sd.median_iqr(vals)
        meds.append(med)
        extra = f'; share |mean| > 1: {np.median(beyond):.3f}' if name == 'cauchy' else ''
        print(f'{name:11s} n = {n:4d}: IQR of means {med:.4f} (IQR over seeds {a:.4f} to {b:.4f}){extra}')
    ratios = [meds[i] / meds[i + 1] for i in range(3)]
    print(f'  {name}: ratio of IQRs per tenfold n: ' + ', '.join(f'{v:.2f}' for v in ratios))
    iqr_rows[name] = meds
print(f'expected ratio per tenfold n: finite variance sqrt(10) = {math.sqrt(10):.3f}; '
      f'Pareto 1.5 10^(1/3) = {10 ** (1 / 3):.3f}; Cauchy 1')
print(f'Cauchy IQR is exactly 2 (quartiles -1 and 1) for every n; exponential, normal theory 2 x 0.6745/sqrt(n): '
      + ', '.join(f'{2 * sd.z(0.75) / math.sqrt(n):.4f}' for n in (1, 10, 100, 1000)))
out['iqr'] = iqr_rows

# ---------------------------------------------------------------- dependence
print('\n=== Dependence ===')
phi_ar = 0.5
for n in (25, 100):
    exact = math.sqrt((n + 2 * sum((n - k) * phi_ar ** k for k in range(1, n))) / n ** 2)
    sds, sks = [], []
    for seed in SEEDS:
        r = np.random.default_rng(4_000_000 + 100 * n + seed)
        e = r.normal(size=(REPS, n)) * math.sqrt(1 - phi_ar ** 2)
        x = np.empty((REPS, n))
        x[:, 0] = r.normal(size=REPS)
        for i in range(1, n):
            x[:, i] = phi_ar * x[:, i - 1] + e[:, i]
        m = x.mean(axis=1)
        sds.append(m.std()); sks.append(skewness(m))
    a = sd.median_iqr(sds)
    print(f'AR(1), coefficient 0.5, unit variance, n = {n}: SD of mean {a[0]:.4f} (IQR {a[1]:.4f} to {a[2]:.4f}); '
          f'exact {exact:.4f}; independent formula 1/sqrt(n) = {1 / math.sqrt(n):.4f}; ratio {exact * math.sqrt(n):.3f}; '
          f'large-n ratio sqrt((1+0.5)/(1-0.5)) = {math.sqrt(3):.3f}')
for n in (1, 10, 100, 1000):
    sds, sks = [], []
    for seed in SEEDS:
        r = np.random.default_rng(5_000_000 + 10 * n + seed)
        w = r.exponential(1.0, REPS) - 1
        m = w + r.normal(size=(REPS, n)).mean(axis=1)
        sds.append(m.std()); sks.append(skewness(m))
    a, b = sd.median_iqr(sds), sd.median_iqr(sks)
    print(f'shared component, n = {n:4d}: SD of mean {a[0]:.4f} (theory sqrt(1 + 1/n) = {math.sqrt(1 + 1 / n):.4f}); '
          f'skewness of mean {b[0]:.3f} (IQR {b[1]:.3f} to {b[2]:.3f}; theory 2/(1 + 1/n)^1.5 = {2 / (1 + 1 / n) ** 1.5:.3f})')

sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
N01 = sd.N01
# rho for the exponential: the two pieces of the integral, and rho/sigma^3 >= 1.
g1 = np.linspace(0, 1, 200_001)
piece1 = np.trapezoid((1 - g1) ** 3 * np.exp(-g1), g1)
assert abs(piece1 - (6 / math.e - 2)) < 1e-9 and abs(rho - (piece1 + 6 / math.e)) < 1e-9
anti = lambda u_: math.exp(u_) * (u_ ** 3 - 3 * u_ ** 2 + 6 * u_ - 6)             # noqa: E731  claimed antiderivative of u^3 e^u
for u_ in (0.0, 0.3, 0.7, 1.0):
    assert abs((anti(u_ + 1e-6) - anti(u_ - 1e-6)) / 2e-6 - u_ ** 3 * math.exp(u_)) < 1e-6
assert abs((anti(1.0) - anti(0.0)) / math.e - piece1) < 1e-9
for name, p in pops.items():
    yy = (p - p.mean()) / p.std()
    print(f'{name}: rho/sigma^3 = {(np.abs(yy) ** 3).mean():.3f} (at least 1)')
# Moment generating function of the exponential, and the remainder r(s) = M_Y(s) - 1 - s^2/2 = o(s^2).
gx = np.linspace(0, 200, 2_000_001)
for t_ in (0.5, -1.0, 0.25):
    assert abs(np.trapezoid(np.exp(t_ * gx) * np.exp(-gx), gx) - 1 / (1 - t_)) < 1e-6
prev = None
for s_ in (0.1, 0.01, 0.001):
    r_s = math.exp(-s_) / (1 - s_) - 1 - s_ ** 2 / 2
    assert abs(r_s) / s_ ** 2 < 0.5 * s_ / 0.1 + 1e-9                               # r(s)/s^2 shrinks like s
    assert prev is None or abs(r_s) / s_ ** 2 < prev
    prev = abs(r_s) / s_ ** 2
for x_ in (-3.0, -0.5, 0.2, 1.0, 4.0):                                             # Taylor remainder bound
    assert abs(math.exp(x_) - 1 - x_ - x_ * x_ / 2) <= abs(x_) ** 3 * math.exp(abs(x_)) / 6 + 1e-15
# Pareto(1.5) mean 3 (numerically, on a log grid); Cauchy quartile at 1.
u = np.linspace(0, 60, 6_000_001)
assert abs(np.trapezoid(np.exp(u) * 1.5 * np.exp(-2.5 * u) * np.exp(u), u) - 3) < 1e-5
assert abs(0.5 + math.atan(1) / math.pi - 0.75) < 1e-15
# Chebyshev and the weak law on blood pressure: P(|mean - mu| >= 2) for n = 400.
mu_s, sig_s = sbp.mean(), sbp.std()
cheb = sig_s ** 2 / (400 * 2 ** 2)
shares = []
for seed in SEEDS:
    r = np.random.default_rng(7_000_000 + seed)
    m = r.choice(sbp, (REPS, 400)).mean(axis=1)
    shares.append((np.abs(m - mu_s) >= 2).mean())
a = sd.median_iqr(shares)
normal_2 = 2 * (1 - N01.cdf(2 / (sig_s / 20)))
print(f'weak law, sbp, n = 400, eps = 2: Chebyshev bound {cheb:.3f}; simulated share {a[0]:.4f} '
      f'(IQR {a[1]:.4f} to {a[2]:.4f}); normal approximation {normal_2:.4f}; SE {sig_s / 20:.3f}')
assert round(cheb, 3) == 0.253
# The first Edgeworth term at z = +-1.96 for blood pressure means of 30 (with sigma).
g_sbp = float(skewness(sbp))
e_term = g_sbp * (1 - 1.96 ** 2) * N01.pdf(1.96) / (6 * math.sqrt(30))
edge_up, edge_lo = 1 - (N01.cdf(1.96) + e_term), N01.cdf(-1.96) + e_term
print(f'Edgeworth, sbp, n = 30, gamma {g_sbp:.3f}: term {e_term:.4f}; tails above {edge_up:.4f}, below {edge_lo:.4f}')
assert round(g_sbp, 3) == 1.038 and round(edge_up, 4) == 0.0302 and round(edge_lo, 4) == 0.0198
# Slutsky: the mean standardized with s instead of sigma, blood pressure.
slut = {}
for n in (30, 400):
    up_s, lo_s, up_z, lo_z, rs = [], [], [], [], []
    for seed in SEEDS:
        r = np.random.default_rng(8_000_000 + 1000 * n + seed)
        x = r.choice(sbp, (REPS, n))
        m, s_ = x.mean(axis=1), x.std(axis=1, ddof=1)
        t_stat = (m - mu_s) / (s_ / math.sqrt(n))
        z_stat = (m - mu_s) / (sig_s / math.sqrt(n))
        up_s.append((t_stat > 1.96).mean()); lo_s.append((t_stat < -1.96).mean())
        up_z.append((z_stat > 1.96).mean()); lo_z.append((z_stat < -1.96).mean())
        rs.append((np.abs(s_ / sig_s - 1) > 0.1).mean())
    slut[n] = [np.median(v) for v in (up_s, lo_s, up_z, lo_z, rs)]
    print(f'Slutsky, sbp, n = {n}: with s: above +1.96 {slut[n][0]:.4f}, below -1.96 {slut[n][1]:.4f}, both '
          f'{slut[n][0] + slut[n][1]:.4f}; with sigma: above {slut[n][2]:.4f}, below {slut[n][3]:.4f}; '
          f'share of samples with |s/sigma - 1| > 0.1: {slut[n][4]:.4f}')
assert slut[400][4] < slut[30][4] and abs(slut[400][0] + slut[400][1] - 0.05) < abs(slut[30][0] + slut[30][1] - 0.05)
# AR(1): the exact variance formula against a direct double sum; n = 4 by hand.
for n in (4, 25, 100):
    direct = sum(phi_ar ** abs(i - j) for i in range(n) for j in range(n)) / n ** 2
    formula = (n + 2 * sum((n - k) * phi_ar ** k for k in range(1, n))) / n ** 2
    assert abs(direct - formula) < 1e-12
v4 = (4 + 2 * (3 * 0.5 + 2 * 0.25 + 1 * 0.125)) / 16
lim = (1 + phi_ar) / (1 - phi_ar)
print(f'AR(1): n = 4 variance {v4:.6f}, SD {math.sqrt(v4):.4f}, ratio to 1/sqrt(4) {math.sqrt(v4) / 0.5:.3f}; '
      f'n = 25 SD {math.sqrt((25 + 2 * sum((25 - k) * 0.5 ** k for k in range(1, 25))) / 625):.4f}; '
      f'n Var for n = 25, 100, 10000: '
      + ', '.join(f'{(n + 2 * sum((n - k) * 0.5 ** k for k in range(1, n))) / n:.4f}' for n in (25, 100, 10000))
      + f'; limit {lim:.1f}')
assert v4 == 0.515625 and round(math.sqrt(v4), 4) == 0.7181 and round(math.sqrt(v4) / 0.5, 3) == 1.436
assert abs((10000 + 2 * sum((10000 - k) * 0.5 ** k for k in range(1, 10000))) / 10000 - 3) < 1e-3

print('-- Worked problems')
# Problem 1: albumin, mean 29.5, SD 9.25 mg/100 ml, samples of 20.
se_a = 9.25 / math.sqrt(20)
za, zb, zc, zd = (33 - 29.5) / se_a, (28 - 29.5) / se_a, (29 - 29.5) / se_a, (31 - 29.5) / se_a
pa, pb, pc = 1 - N01.cdf(za), N01.cdf(zb), N01.cdf(zd) - N01.cdf(zc)
print(f'P1: SE = {se_a:.4f}; sqrt(20) = {math.sqrt(20):.3f}; z(33) = {za:.3f}, P(mean > 33) = {pa:.4f}; '
      f'z(28) = {zb:.3f}, P(mean < 28) = {pb:.4f}; z(29) = {zc:.3f}, z(31) = {zd:.3f}, '
      f'Phi = {N01.cdf(zc):.4f}, {N01.cdf(zd):.4f}, P(29 < mean < 31) = {pc:.4f}')
assert round(se_a, 4) == 2.0684 and round(math.sqrt(20), 3) == 4.472
assert round(za, 3) == 1.692 and round(pa, 4) == 0.0453
assert round(zb, 3) == -0.725 and round(pb, 4) == 0.2342
assert round(zc, 3) == -0.242 and round(zd, 3) == 0.725 and round(pc, 4) == 0.3613
assert round(N01.cdf(zc), 4) == 0.4045 and round(N01.cdf(zd), 4) == 0.7658
# Problem 2: the mean of 10 exponential observations exceeds 1.5: exact, normal, Edgeworth.
pois15 = [math.exp(-15) * 15 ** k / math.factorial(k) for k in range(10)]
exact10 = sum(pois15)
assert abs(exact10 - (1 - gammainc(10, 15))) < 1e-12
z10 = (1.5 - 1) / (1 / math.sqrt(10))
norm10 = 1 - N01.cdf(z10)
edge = 2 * (1 - z10 ** 2) * N01.pdf(z10) / (6 * math.sqrt(10))
print(f'P2: P(Poisson(15) <= 9) = {exact10:.4f}; z = {z10:.3f}; normal {norm10:.4f}; phi(z) = {N01.pdf(z10):.4f}; '
      f'Edgeworth term {edge:.4f}; corrected upper tail {norm10 - edge:.4f}')
assert round(exact10, 4) == 0.0699 and round(z10, 3) == 1.581 and round(norm10, 4) == 0.0569
assert round(N01.pdf(z10), 4) == 0.1143 and round(edge, 4) == -0.0181 and round(norm10 - edge, 4) == 0.0750
# Problem 3: CRP skewness of 0.5; Berry-Esseen for the exponential at n = 400.
g_crp = float(skewness(crp))
n_half = (g_crp / 0.5) ** 2
n4 = 400
x4 = n4 + z * math.sqrt(n4)
gap4 = float(np.abs(np.where(x4 > 0, gammainc(n4, np.maximum(x4, 0)), 0.0) - phi_z).max())
be4 = C_UP * rho / math.sqrt(n4)
print(f'P3: CRP skewness {g_crp:.3f} (unrounded {g_crp:.4f}); (gamma/0.5)^2 = {n_half:.1f}; at 249: {g_crp / math.sqrt(249):.4f}, at 250: '
      f'{g_crp / math.sqrt(250):.4f}; exponential n = 400: bound {be4:.4f}; exact gap {gap4:.4f}; '
      f'Edgeworth leading term {2 / 6 / math.sqrt(2 * math.pi) / 20:.4f}; ratio {be4 / gap4:.2f}')
assert round(g_crp, 4) == 7.8924 and round(n_half, 1) == 249.2 and round((7.8924 / 0.5) ** 2, 1) == 249.2
assert round(g_crp / math.sqrt(249), 4) == 0.5002 and round(g_crp / math.sqrt(250), 4) == 0.4992
assert g_crp / math.sqrt(249) > 0.5 > g_crp / math.sqrt(250)
assert round(be4, 4) == 0.0573 and round(gap4, 4) == 0.0066 and gap4 <= be4 and round(be4 / gap4, 2) == 8.62
assert [round(float(v), 4) for v in slut[30][:4]] == [0.0161, 0.0496, 0.0299, 0.0195]
assert [round(float(v), 4) for v in slut[400][:4]] == [0.0211, 0.0296, 0.0263, 0.0232]
assert round(float(a[0]), 4) == 0.0464 and round(normal_2, 4) == 0.0469
assert round(float(slut[30][4]), 2) == 0.57 and round(float(slut[400][4]), 3) == 0.036
bracket25 = 25 + 2 * sum((25 - k) * 0.5 ** k for k in range(1, 25))
assert round(bracket25, 4) == 71.0 and round(bracket25 / 625, 4) == 0.1136
assert abs(np.trapezoid(gx ** 3 * np.exp(-gx), gx) - 6) < 1e-6                     # E[X^3] = 6 for the exponential
yb = (sbp - sbp.mean()) / sbp.std()
yc = (crp - crp.mean()) / crp.std()
assert round(float((np.abs(yb) ** 3).mean()), 3) == 1.868 and round(float((np.abs(yc) ** 3).mean()), 3) == 7.960
print('reference pass checks passed')
