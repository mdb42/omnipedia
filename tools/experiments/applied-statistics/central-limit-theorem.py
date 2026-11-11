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
