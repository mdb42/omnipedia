"""Numbers for the MTH 645 article power-and-sample-size-for-a-mean.

Part 1: the power of the z test (sigma known) and the t test (noncentral t, statdata.nct_cdf)
  for the NHANES example: adults aged 60 and over (mean 136.85, SD 21.02 mm Hg) tested against
  the all-adult mean 126.36, at several n; simulated power from the real population.
Part 2: sample size for a target power: the z formula, the NIST t iteration, and the exact
  smallest n by the noncentral t, for (a) the NHANES example with a 5 mm Hg difference and
  sigma 21.02, (b) a new sleep-drug trial (delta 0.5 h, sigma_d 1.23 h), (c) the NIST
  handbook's one-sided example (delta = sigma, alpha 0.05, beta 0.10). Simulated power at the
  chosen n.
Part 3: a table of n by standardized difference and power (two-sided, alpha 0.05).
Part 4: what power depends on: one- vs two-sided, alpha, a planning sigma that is too small,
  attrition.
Part 5: "observed power" as a function of the p-value (z test), and the replication arithmetic.
Part 6: curves for the figures.
Simulations: 30 seeds x 10,000 samples, median and IQR.
Writes data/power-and-sample-size-for-a-mean.json for the figure script.

Run: python tools/experiments/applied-statistics/power-and-sample-size-for-a-mean.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'power-and-sample-size-for-a-mean'
SEEDS = range(30)
REPS = 10_000

pop, age = sd.nhanes_sbp()
mu0 = pop.mean()
old = pop[age >= 60]
mu1, s_old = old.mean(), old.std()
delta = mu1 - mu0
print(f'mu0 = {mu0:.2f}, mu1 (aged 60+) = {mu1:.2f}, sigma = {s_old:.2f}, delta = {delta:.2f}, '
      f'delta/sigma = {delta / s_old:.4f}')


def sim_power(sampler, n, m0, alpha=0.05, sided=2, seed0=0):
    out = []
    c = sd.t(1 - alpha / 2, n - 1) if sided == 2 else sd.t(1 - alpha, n - 1)
    for seed in SEEDS:
        r = np.random.default_rng(seed0 + seed)
        x = sampler(r, n)
        tt = (x.mean(axis=1) - m0) / (x.std(axis=1, ddof=1) / math.sqrt(n))
        out.append(np.mean(np.abs(tt) > c) if sided == 2 else np.mean(tt > c))
    return sd.median_iqr(out)


print('\n=== Part 1: power for the aged-60+ example (two-sided, alpha 0.05) ===')
lam_unit = delta / s_old
for n in (5, 10, 25, 50):
    lam = lam_unit * math.sqrt(n)
    zc = sd.z(0.975)
    upper = sd.N01.cdf(lam - zc)
    lower = sd.N01.cdf(-lam - zc)
    m, q1, q3 = sim_power(lambda r, k: r.choice(old, (REPS, k)), n, mu0, seed0=6000)
    print(f'n = {n:2d}: lambda = delta sqrt(n)/sigma = {lam:.3f}; z power = Phi({lam:.3f} - 1.960) + '
          f'Phi(-{lam:.3f} - 1.960) = {upper:.4f} + {lower:.6f} = {upper + lower:.4f}; '
          f't power (normal) = {sd.t_test_power(lam_unit, n, 0.05):.4f}; simulated {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 2: sample size ===')


def n_z(d_over_s, alpha, power, sided=2):
    za = sd.z(1 - alpha / 2) if sided == 2 else sd.z(1 - alpha)
    raw = ((za + sd.z(power)) / d_over_s) ** 2
    return raw, math.ceil(raw)


def n_nist_iter(d_over_s, alpha, power, sided=2, start=None):
    nn = start
    steps = []
    for _ in range(20):
        ta = sd.t(1 - alpha / 2, nn - 1) if sided == 2 else sd.t(1 - alpha, nn - 1)
        tb = sd.t(power, nn - 1)
        raw = ((ta + tb) / d_over_s) ** 2
        nxt = math.ceil(raw)
        steps.append((nn, ta, tb, raw, nxt))
        if nxt == nn:
            break
        nn = nxt
    return steps


def n_exact(d_over_s, alpha, power, sided=2):
    nn = 2
    while sd.t_test_power(d_over_s, nn, alpha, sided) < power:
        nn += 1
    return nn


cases = {
    'sbp5': (5.0 / s_old, 0.05, 0.80, 2),
    'sbp5_90': (5.0 / s_old, 0.05, 0.90, 2),
    'sleep': (0.5 / 1.23, 0.05, 0.80, 2),
    'sleep_90': (0.5 / 1.23, 0.05, 0.90, 2),
    'nist': (1.0, 0.05, 0.90, 1),
    'old_delta': (lam_unit, 0.05, 0.80, 2),
}
out2 = {}
for name, (ds, a, pw, sided) in cases.items():
    raw, nz = n_z(ds, a, pw, sided)
    steps = n_nist_iter(ds, a, pw, sided, start=nz)
    ne = n_exact(ds, a, pw, sided)
    print(f'[{name}] delta/sigma = {ds:.4f}, alpha {a}, power {pw}, {sided}-sided')
    print(f'   z formula: (({sd.z(1 - a / 2) if sided == 2 else sd.z(1 - a):.4f} + {sd.z(pw):.4f}) / {ds:.4f})^2 '
          f'= {raw:.3f} -> {nz}; t power at n = {nz}: {sd.t_test_power(ds, nz, a, sided):.4f}')
    for nn, ta, tb, r_, nxt in steps:
        print(f'   NIST t iteration: n = {nn}: t_a = {ta:.4f}, t_b = {tb:.4f}, n = {r_:.3f} -> {nxt}')
    print(f'   exact (noncentral t) smallest n: {ne}, power {sd.t_test_power(ds, ne, a, sided):.4f}; '
          f'at n - 1 = {ne - 1}: {sd.t_test_power(ds, ne - 1, a, sided):.4f}')
    out2[name] = (nz, ne)

m, q1, q3 = sim_power(lambda r, k: r.normal(0.5, 1.23, (REPS, k)), out2['sleep'][1], 0.0, seed0=6500)
print(f'sleep trial, normal differences (mean 0.5, SD 1.23), n = {out2["sleep"][1]}: simulated power {m:.4f} '
      f'(IQR {q1:.4f}-{q3:.4f})')
m, q1, q3 = sim_power(lambda r, k: r.normal(0.5, 1.23, (REPS, k)), out2['sleep'][0], 0.0, seed0=6600)
print(f'   at the z-formula n = {out2["sleep"][0]}: simulated power {m:.4f} (IQR {q1:.4f}-{q3:.4f})')
# NHANES 5 mm Hg: shift the aged-60+ population so that its mean is mu0 + 5
shifted = old - mu1 + mu0 + 5.0
ne = out2['sbp5'][1]
m, q1, q3 = sim_power(lambda r, k: r.choice(shifted, (REPS, k)), ne, mu0, seed0=6700)
print(f'aged-60+ population shifted to mean mu0 + 5, n = {ne}: simulated power {m:.4f} (IQR {q1:.4f}-{q3:.4f})')
ne = out2['old_delta'][1]
m, q1, q3 = sim_power(lambda r, k: r.choice(old, (REPS, k)), ne, mu0, seed0=6800)
print(f'aged-60+ population itself (delta {delta:.2f}), n = {ne}: simulated power {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 3: table, two-sided alpha 0.05 ===')
table = []
for ds in (0.2, 0.25, 0.5, 0.75, 1.0):
    row = [ds]
    for pw in (0.8, 0.9):
        raw, nz = n_z(ds, 0.05, pw)
        ne = n_exact(ds, 0.05, pw)
        row += [nz, ne]
        print(f'  delta/sigma = {ds}: power {pw}: z formula {raw:.2f} -> {nz}; exact t {ne}')
    table.append(row)
print(f'  (z_0.975 + z_0.80)^2 = {(sd.z(0.975) + sd.z(0.8)) ** 2:.4f}; (z_0.975 + z_0.90)^2 = '
      f'{(sd.z(0.975) + sd.z(0.9)) ** 2:.4f}')

print('\n=== Part 4: what power depends on (sbp5 design) ===')
ds = 5.0 / s_old
nz = out2['sbp5'][1]
print(f'  n = {nz}, two-sided alpha 0.05: t power {sd.t_test_power(ds, nz, 0.05):.4f}')
print(f'  same n, one-sided alpha 0.05: {sd.t_test_power(ds, nz, 0.05, 1):.4f}; one-sided n for 80%: '
      f'z {n_z(ds, 0.05, 0.8, 1)[1]}, exact {n_exact(ds, 0.05, 0.8, 1)}')
print(f'  same n, two-sided alpha 0.01: {sd.t_test_power(ds, nz, 0.01):.4f}; n for 80% at 0.01: '
      f'exact {n_exact(ds, 0.01, 0.8)}')
for infl in (1.1, 1.25):
    print(f'  true sigma {infl} x planning value: power {sd.t_test_power(ds / infl, nz, 0.05):.4f}')
for half in (2.5,):
    print(f'  true difference {half} mm Hg instead of 5: power {sd.t_test_power(half / s_old, nz, 0.05):.4f}; '
          f'n needed for 80%: exact {n_exact(half / s_old, 0.05, 0.8)}')
d_out = 0.15
print(f'  attrition 15%: recruit n / (1 - 0.15) = {nz / (1 - d_out):.2f} -> {math.ceil(nz / (1 - d_out))}')

print('\n=== Part 5: observed power and replication ===')
zc = sd.z(0.975)
obs = []
for p in (0.5, 0.2, 0.1, 0.05, 0.01, 0.005, 0.001):
    zo = sd.z(1 - p / 2)
    pw = sd.N01.cdf(zo - zc) + sd.N01.cdf(-zo - zc)
    obs.append((p, zo, pw))
    print(f'  two-sided p = {p}: |z| = {zo:.3f}, "observed power" = {pw:.4f}')
print(f'  two studies each with power 0.8: both significant {0.8 * 0.8:.2f}; exactly one {2 * 0.8 * 0.2:.2f}')
print(f'  power 0.5: both {0.25:.2f}, exactly one {0.5:.2f}')

print('\n=== Part 6: curves ===')
diffs = np.round(np.linspace(-15, 15, 121), 3)
curves = {}
for n in (10, 25, 50):
    curves[n] = [sd.t_test_power(dd / s_old, n, 0.05) for dd in diffs]
    print(f'  n = {n}: power at difference 5: {sd.t_test_power(5 / s_old, n, 0.05):.4f}, '
          f'at 10.49: {sd.t_test_power(lam_unit, n, 0.05):.4f}')
ns = list(range(2, 121))
pn = {'5': [sd.t_test_power(5.0 / s_old, k, 0.05) for k in ns],
      'delta': [sd.t_test_power(lam_unit, k, 0.05) for k in ns]}
print(f'  power at n = 120: difference 5: {pn["5"][-1]:.4f}; difference {delta:.2f}: {pn["delta"][-1]:.4f}')

sd.save(SLUG, {
    'diffs': diffs.tolist(), 'curves': {str(k): v for k, v in curves.items()},
    'ns': ns, 'pn': pn, 'sigma': s_old, 'lam_unit': lam_unit, 'obs': obs,
})
